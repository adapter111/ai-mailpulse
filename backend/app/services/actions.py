from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.models import ActionItem, AuditLog, BusinessReport, Import, User
from app.models.enums import ApprovalStatus

LIST_LIMIT = 200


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
    """Save a person's decision and record who made it. Returns None if there is no such action."""
    action = session.scalar(
        _user_actions(user)
        .where(ActionItem.id == action_id)
        .with_for_update(of=ActionItem)
        .execution_options(populate_existing=True)
    )
    if action is None:
        return None
    if action.approval_status != approval_status:
        session.add(
            AuditLog(
                user_id=user.id,
                entity_type="action",
                entity_id=action.id,
                action="approval_changed",
                old_value={"approval_status": action.approval_status},
                new_value={"approval_status": approval_status},
            )
        )
        action.approval_status = approval_status
    session.commit()
    return action


def _user_actions(user: User) -> Select:
    return select(ActionItem).join(BusinessReport).join(Import).where(Import.user_id == user.id)
