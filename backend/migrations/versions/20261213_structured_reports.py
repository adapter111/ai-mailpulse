"""structured reports

Revision ID: 3f1c9a7be204
Revises: d656661a13df
Create Date: 2026-12-13
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "3f1c9a7be204"
down_revision = "d656661a13df"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # to_jsonb accepts any text. No reports could be created before this version.
    op.alter_column(
        "business_reports",
        "report_content",
        existing_type=sa.Text(),
        type_=postgresql.JSONB(),
        existing_nullable=False,
        postgresql_using="to_jsonb(report_content)",
    )


def downgrade() -> None:
    op.alter_column(
        "business_reports",
        "report_content",
        existing_type=postgresql.JSONB(),
        type_=sa.Text(),
        existing_nullable=False,
        postgresql_using="report_content::text",
    )
