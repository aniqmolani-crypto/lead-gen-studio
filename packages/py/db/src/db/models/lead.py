from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import Column, DateTime, Text
from sqlmodel import Field, SQLModel


class Lead(SQLModel, table=True):
    __tablename__ = "leads"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    dedupe_key: str = Field(max_length=500, unique=True)
    business_name: str = Field(max_length=200)
    category: str | None = Field(default=None, max_length=120)
    city: str | None = Field(default=None, max_length=120)
    country: str | None = Field(default=None, max_length=120)
    address: str | None = Field(default=None, max_length=500)
    phone: str | None = Field(default=None, max_length=80)
    email: str | None = Field(default=None, max_length=320)
    facebook_url: str | None = Field(default=None, max_length=2000)
    instagram_url: str | None = Field(default=None, max_length=2000)
    google_maps_url: str | None = Field(default=None, max_length=2000)
    website_status: str = Field(default="unknown", max_length=32)
    research_source: str | None = Field(default=None, max_length=2000)
    lead_score: str = Field(default="low", max_length=16)
    email_status: str = Field(default="pending", max_length=32)
    email_sent_date: datetime | None = Field(
        default=None, sa_column=Column(DateTime(timezone=True), nullable=True)
    )
    follow_up_date: datetime | None = Field(
        default=None, sa_column=Column(DateTime(timezone=True), nullable=True)
    )
    response_status: str = Field(default="no_response", max_length=32)
    gmail_draft_id: str | None = Field(default=None, max_length=200)
    email_subject: str | None = Field(default=None, max_length=200)
    email_body: str | None = Field(default=None, sa_column=Column(Text, nullable=True))
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )


class Suppression(SQLModel, table=True):
    __tablename__ = "suppressions"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    email: str = Field(max_length=320, unique=True)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
