"""bin

Revision ID: 8b27d4e0c915
Revises: 3f1c9a7be204
Create Date: 2026-12-13
"""

import sqlalchemy as sa
from alembic import op

revision = "8b27d4e0c915"
down_revision = "3f1c9a7be204"
branch_labels = None
depends_on = None

TABLES = ("imports", "requests", "business_reports", "audit_logs")
FIELDS = ("category", "priority")


def upgrade() -> None:
    for table in TABLES:
        op.add_column(table, sa.Column("deleted_at", sa.DateTime(timezone=True)))
    for field in FIELDS:
        op.add_column(
            "requests",
            sa.Column(f"{field}_confirmed", sa.Boolean(), server_default="false", nullable=False),
        )
        # Until now, the audit log was the only record of what a person chose.
        op.execute(
            f"UPDATE requests SET {field}_confirmed = true WHERE id IN (SELECT entity_id "
            f"FROM audit_logs WHERE entity_type = 'request' AND action = '{field}_changed')"
        )


def downgrade() -> None:
    for field in FIELDS:
        op.drop_column("requests", f"{field}_confirmed")
    for table in TABLES:
        op.drop_column(table, "deleted_at")
