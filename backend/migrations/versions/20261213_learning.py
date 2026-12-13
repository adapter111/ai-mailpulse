"""learning from corrections

Revision ID: e41b6f0a9d58
Revises: c5a90e17d3f2
Create Date: 2026-12-13
"""

import sqlalchemy as sa
from alembic import op

revision = "e41b6f0a9d58"
down_revision = "c5a90e17d3f2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("learning_enabled", sa.Boolean(), server_default="true", nullable=False),
    )
    op.add_column(
        "ai_analyses",
        sa.Column("use_as_example", sa.Boolean(), server_default="true", nullable=False),
    )
    # Results from before this version were made without examples.
    op.add_column(
        "ai_analyses",
        sa.Column("example_count", sa.Integer(), server_default="0", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("ai_analyses", "example_count")
    op.drop_column("ai_analyses", "use_as_example")
    op.drop_column("users", "learning_enabled")
