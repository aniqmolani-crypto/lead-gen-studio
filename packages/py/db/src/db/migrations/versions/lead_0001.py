from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "lead_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = "lead"
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "leads",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("dedupe_key", sa.String(length=500), nullable=False),
        sa.Column("business_name", sa.String(length=200), nullable=False),
        sa.Column("category", sa.String(length=120), nullable=True),
        sa.Column("city", sa.String(length=120), nullable=True),
        sa.Column("country", sa.String(length=120), nullable=True),
        sa.Column("address", sa.String(length=500), nullable=True),
        sa.Column("phone", sa.String(length=80), nullable=True),
        sa.Column("email", sa.String(length=320), nullable=True),
        sa.Column("facebook_url", sa.String(length=2000), nullable=True),
        sa.Column("instagram_url", sa.String(length=2000), nullable=True),
        sa.Column("google_maps_url", sa.String(length=2000), nullable=True),
        sa.Column("website_status", sa.String(length=32), nullable=False),
        sa.Column("research_source", sa.String(length=2000), nullable=True),
        sa.Column("lead_score", sa.String(length=16), nullable=False),
        sa.Column("email_status", sa.String(length=32), nullable=False),
        sa.Column("email_sent_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("follow_up_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("response_status", sa.String(length=32), nullable=False),
        sa.Column("gmail_draft_id", sa.String(length=200), nullable=True),
        sa.Column("email_subject", sa.String(length=200), nullable=True),
        sa.Column("email_body", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dedupe_key"),
    )
    op.create_table(
        "suppressions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )


def downgrade() -> None:
    op.drop_table("suppressions")
    op.drop_table("leads")
