"""emails become requests

Revision ID: a9e4c3b27d61
Revises: 7c2d85f3b1ea
Create Date: 2026-12-16
"""

import sqlalchemy as sa
from alembic import op

revision = "a9e4c3b27d61"
down_revision = "7c2d85f3b1ea"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "mailboxes",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("address", sa.String(length=320), nullable=True),
        sa.Column("server", sa.String(length=255), nullable=True),
        sa.Column("subject_prefix", sa.String(length=50), server_default="!ops", nullable=False),
        sa.Column("check_automatically", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("check_interval_minutes", sa.Integer(), server_default="5", nullable=False),
        sa.Column("analyze_automatically", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("uid_validity", sa.BigInteger(), nullable=True),
        sa.Column("last_uid", sa.BigInteger(), nullable=True),
        sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_mailboxes_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_mailboxes")),
    )
    op.add_column(
        "imports",
        sa.Column(
            "source",
            sa.Enum(
                "csv", "email", name="source", native_enum=False, create_constraint=True, length=32
            ),
            server_default="csv",
            nullable=False,
        ),
    )
    op.add_column("requests", sa.Column("sender", sa.String(length=320), nullable=True))
    op.add_column("requests", sa.Column("email_id", sa.String(length=255), nullable=True))
    op.create_index(op.f("ix_requests_email_id"), "requests", ["email_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_requests_email_id"), table_name="requests")
    op.drop_column("requests", "email_id")
    op.drop_column("requests", "sender")
    op.drop_column("imports", "source")
    op.drop_table("mailboxes")
