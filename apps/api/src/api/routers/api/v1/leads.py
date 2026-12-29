from typing import Annotated
from uuid import UUID

from db.accessors import leads as lead_store
from fastapi import APIRouter, HTTPException, Path, Query
from leads.schemas import (
    EmailStatus,
    LeadListResponse,
    LeadRead,
    LeadUpdate,
    ResponseStatus,
    SuppressRequest,
)

router = APIRouter(tags=["leads"])


@router.get("", operation_id="list_leads", response_model=LeadListResponse)
async def list_leads(
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    response_status: ResponseStatus | None = None,
    email_status: EmailStatus | None = None,
) -> LeadListResponse:
    items, total = await lead_store.list_leads(
        limit=limit,
        offset=offset,
        response_status=response_status.value if response_status else None,
        email_status=email_status.value if email_status else None,
    )
    return LeadListResponse(items=[lead_store.to_lead_read(item) for item in items], total=total)


@router.get("/{lead_id}", operation_id="get_lead", response_model=LeadRead)
async def get_lead(lead_id: Annotated[UUID, Path()]) -> LeadRead:
    lead = await lead_store.get_lead(lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")
    return lead_store.to_lead_read(lead)


@router.patch("/{lead_id}", operation_id="update_lead", response_model=LeadRead)
async def update_lead(
    lead_id: Annotated[UUID, Path()], changes: LeadUpdate
) -> LeadRead:
    lead = await lead_store.update_lead(lead_id, changes)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")
    return lead_store.to_lead_read(lead)


@router.post("/suppress", operation_id="suppress_lead")
async def suppress_lead(request: SuppressRequest) -> dict[str, int]:
    updated = await lead_store.suppress_email(request.email)
    return {"updated": updated}
