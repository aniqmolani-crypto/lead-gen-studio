from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class LeadScore(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class WebsiteStatus(StrEnum):
    UNKNOWN = "unknown"
    NO_WEBSITE = "no_website"
    HAS_WEBSITE = "has_website"


class EmailStatus(StrEnum):
    PENDING = "pending"
    DRAFT_CREATED = "draft_created"
    SENT = "sent"
    FAILED = "failed"
    SKIPPED = "skipped"


class ResponseStatus(StrEnum):
    NO_RESPONSE = "no_response"
    INTERESTED = "interested"
    DECLINED = "declined"
    OPTED_OUT = "opted_out"


class LeadResearchItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    business_name: str = Field(min_length=1, max_length=200)
    category: str | None = Field(default=None, max_length=120)
    city: str | None = Field(default=None, max_length=120)
    country: str | None = Field(default=None, max_length=120)
    address: str | None = Field(default=None, max_length=500)
    phone: str | None = Field(default=None, max_length=80)
    email: str | None = Field(default=None, max_length=320)
    facebook_url: str | None = Field(default=None, max_length=2000)
    instagram_url: str | None = Field(default=None, max_length=2000)
    google_maps_url: str | None = Field(default=None, max_length=2000)
    website_status: WebsiteStatus = WebsiteStatus.UNKNOWN
    research_source: str | None = Field(default=None, max_length=2000)
    lead_score: LeadScore = LeadScore.LOW


class LeadResearchResult(BaseModel):
    leads: list[LeadResearchItem] = Field(default_factory=list, max_length=100)


class ResearchInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    batch_size: int = Field(default=25, ge=1, le=100)
    countries: list[str] = Field(default_factory=list, max_length=50)


class ResearchResult(BaseModel):
    saved: int
    duplicates: int
    total_leads: int


class DraftContent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=10000)


class DraftInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lead_ids: list[UUID] = Field(min_length=1, max_length=50)
    sender_name: str = Field(min_length=1, max_length=120)
    company_name: str = Field(min_length=1, max_length=120)
    contact_info: str = Field(min_length=1, max_length=500)


class DraftResult(BaseModel):
    lead_id: UUID
    status: EmailStatus
    gmail_draft_id: str | None = None
    reason: str | None = None


class DraftsResult(BaseModel):
    drafts: list[DraftResult]


class LeadRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    business_name: str
    category: str | None = None
    city: str | None = None
    country: str | None = None
    address: str | None = None
    phone: str | None = None
    email: str | None = None
    facebook_url: str | None = None
    instagram_url: str | None = None
    google_maps_url: str | None = None
    website_status: WebsiteStatus
    research_source: str | None = None
    lead_score: LeadScore
    email_status: EmailStatus
    email_sent_date: datetime | None = None
    follow_up_date: datetime | None = None
    response_status: ResponseStatus
    gmail_draft_id: str | None = None
    email_subject: str | None = None
    created_at: datetime
    updated_at: datetime


class LeadUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lead_score: LeadScore | None = None
    website_status: WebsiteStatus | None = None
    email_status: EmailStatus | None = None
    email_sent_date: datetime | None = None
    follow_up_date: datetime | None = None
    response_status: ResponseStatus | None = None


class LeadListResponse(BaseModel):
    items: list[LeadRead]
    total: int


class SuppressRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=320)


class WorkflowStartResponse(BaseModel):
    execution_id: str
    workflow: str
    status: str
