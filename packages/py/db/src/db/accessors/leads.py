import re
from datetime import UTC, datetime
from uuid import UUID

from db.engine import get_session_maker
from db.models.lead import Lead, Suppression
from leads.schemas import DraftContent, LeadRead, LeadResearchItem, LeadUpdate
from sqlalchemy import func
from sqlmodel import select


def make_dedupe_key(item: LeadResearchItem) -> str:
    parts = [item.business_name, item.city or "", item.country or ""]
    normalized = " ".join(parts).lower()
    return re.sub(r"[^a-z0-9]+", " ", normalized).strip()


def _enum_value(value):
    return value.value if hasattr(value, "value") else value


async def upsert_lead(item: LeadResearchItem) -> tuple[bool, Lead]:
    key = make_dedupe_key(item)
    async with get_session_maker()() as session:
        result = await session.execute(select(Lead).where(Lead.dedupe_key == key))
        lead = result.scalar_one_or_none()
        created = lead is None
        if lead is None:
            lead = Lead(dedupe_key=key, business_name=item.business_name)
            session.add(lead)
        for field in (
            "business_name",
            "category",
            "city",
            "country",
            "address",
            "phone",
            "email",
            "facebook_url",
            "instagram_url",
            "google_maps_url",
            "research_source",
        ):
            value = getattr(item, field)
            if value is not None:
                setattr(lead, field, value)
        lead.website_status = _enum_value(item.website_status)
        lead.lead_score = _enum_value(item.lead_score)
        lead.updated_at = datetime.now(UTC)
        await session.commit()
        await session.refresh(lead)
        return created, lead


async def get_lead(lead_id: UUID) -> Lead | None:
    async with get_session_maker()() as session:
        return await session.get(Lead, lead_id)


async def get_leads_by_ids(lead_ids: list[UUID]) -> list[Lead]:
    async with get_session_maker()() as session:
        result = await session.execute(select(Lead).where(Lead.id.in_(lead_ids)))
        return list(result.scalars().all())


async def list_leads(
    *,
    limit: int,
    offset: int,
    response_status: str | None = None,
    email_status: str | None = None,
) -> tuple[list[Lead], int]:
    filters = []
    if response_status is not None:
        filters.append(Lead.response_status == response_status)
    if email_status is not None:
        filters.append(Lead.email_status == email_status)
    async with get_session_maker()() as session:
        total = await session.scalar(select(func.count()).select_from(Lead).where(*filters))
        result = await session.execute(
            select(Lead)
            .where(*filters)
            .order_by(Lead.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all()), total or 0


async def count_leads() -> int:
    async with get_session_maker()() as session:
        return await session.scalar(select(func.count()).select_from(Lead)) or 0


async def update_lead(lead_id: UUID, changes: LeadUpdate) -> Lead | None:
    async with get_session_maker()() as session:
        lead = await session.get(Lead, lead_id)
        if lead is None:
            return None
        for field, value in changes.model_dump(exclude_unset=True).items():
            if value is not None:
                setattr(lead, field, _enum_value(value))
        lead.updated_at = datetime.now(UTC)
        await session.commit()
        await session.refresh(lead)
        return lead


async def record_gmail_draft(
    lead_id: UUID, draft_id: str | None, content: DraftContent
) -> Lead | None:
    async with get_session_maker()() as session:
        lead = await session.get(Lead, lead_id)
        if lead is None:
            return None
        lead.gmail_draft_id = draft_id
        lead.email_status = "draft_created"
        lead.email_subject = content.subject
        lead.email_body = content.body
        lead.updated_at = datetime.now(UTC)
        await session.commit()
        await session.refresh(lead)
        return lead


async def is_email_suppressed(email: str) -> bool:
    async with get_session_maker()() as session:
        result = await session.execute(
            select(Suppression.id).where(func.lower(Suppression.email) == email.lower())
        )
        return result.first() is not None


async def suppress_email(email: str) -> int:
    normalized = email.strip().lower()
    async with get_session_maker()() as session:
        result = await session.execute(
            select(Suppression).where(func.lower(Suppression.email) == normalized)
        )
        if result.scalar_one_or_none() is None:
            session.add(Suppression(email=normalized))
        now = datetime.now(UTC)
        result = await session.execute(
            select(Lead).where(func.lower(Lead.email) == normalized)
        )
        updated = 0
        for lead in result.scalars().all():
            lead.response_status = "opted_out"
            lead.email_status = "skipped"
            lead.updated_at = now
            updated += 1
        await session.commit()
        return updated


def to_lead_read(lead: Lead) -> LeadRead:
    return LeadRead.model_validate(lead)
