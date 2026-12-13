from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.models import ActionItem, BusinessReport, Import, User
from app.models.enums import ApprovalStatus
from app.schemas.audit import EntityType
from app.services import audit
from app.services.bin import live_report

LIST_LIMIT = 200


class NotAllowed(Exception):
    """The action can't change to this status. The message is shown to the user."""


def list_actions(
    session: Session, user: User, approval_status: ApprovalStatus | None
) -> list[ActionItem]:
    """Newest report first, in the order the report listed them."""
    query = _user_actions(user)
    if approval_status:
        query = query.where(ActionItem.approval_status == approval_status)
    return list(
        session.scalars(
            query.order_by(ActionItem.report_id.desc(), ActionItem.id).limit(LIST_LIMIT)
        )
    )


def decide(
    session: Session, user: User, action_id: int, approval_status: ApprovalStatus
) -> ActionItem | None:
    """Save a person's decision and record who made it. Returns None if there is no such action.

    Raises NotAllowed if an action would be done without being approved first.
    """
    action = session.scalar(
        _user_actions(user)
        .where(ActionItem.id == action_id)
        .with_for_update(of=ActionItem)
        .execution_options(populate_existing=True)
    )
    if action is None:
        return None
    if action.approval_status != approval_status:
        _check_order(action.approval_status, approval_status)
        audit.record(
            session,
            user.id,
            EntityType.ACTION,
            action.id,
            "approval_changed",
            old={"approval_status": action.approval_status},
            new={"approval_status": approval_status},
        )
        action.approval_status = approval_status
    session.commit()
    return action


def _check_order(old: ApprovalStatus, new: ApprovalStatus) -> None:
    """Done comes after approved, and taking it back leads to approved again."""
    if new == ApprovalStatus.DONE and old != ApprovalStatus.APPROVED:
        raise NotAllowed("Only approved actions can be marked as done. Reload the page.")
    if old == ApprovalStatus.DONE and new != ApprovalStatus.APPROVED:
        raise NotAllowed("This action is already done. Reload the page.")


def _user_actions(user: User) -> Select:
    return (
        select(ActionItem)
        .join(BusinessReport)
        .join(Import)
        .where(Import.user_id == user.id, live_report)
    )
