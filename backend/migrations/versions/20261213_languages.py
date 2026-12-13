"""languages

Revision ID: c5a90e17d3f2
Revises: 8b27d4e0c915
Create Date: 2026-12-13
"""

import sqlalchemy as sa
from alembic import op

revision = "c5a90e17d3f2"
down_revision = "8b27d4e0c915"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Empty for results from before this version.
    op.add_column("ai_analyses", sa.Column("language", sa.String(3)))
    op.add_column("ai_analyses", sa.Column("translation", sa.Text()))


def downgrade() -> None:
    op.drop_column("ai_analyses", "translation")
    op.drop_column("ai_analyses", "language")
