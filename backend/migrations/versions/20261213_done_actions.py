"""actions can be done

Revision ID: 7c2d85f3b1ea
Revises: e41b6f0a9d58
Create Date: 2026-12-13
"""

from alembic import op

revision = "7c2d85f3b1ea"
down_revision = "e41b6f0a9d58"
branch_labels = None
depends_on = None

CONSTRAINT = op.f("ck_action_items_approval_status")


def _allow(*values: str) -> None:
    op.drop_constraint(CONSTRAINT, "action_items", type_="check")
    allowed = ", ".join(f"'{value}'" for value in values)
    op.create_check_constraint(CONSTRAINT, "action_items", f"approval_status IN ({allowed})")


def upgrade() -> None:
    _allow("pending", "approved", "done", "rejected")


def downgrade() -> None:
    op.execute(
        "UPDATE action_items SET approval_status = 'approved' WHERE approval_status = 'done'"
    )
    _allow("pending", "approved", "rejected")
