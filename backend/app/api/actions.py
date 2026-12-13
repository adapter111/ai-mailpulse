from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status

from app.api.dependencies import CurrentUser, SessionDep
from app.models.enums import ApprovalStatus
from app.schemas.reports import ActionRead, ActionUpdate
from app.services import actions

router = APIRouter(prefix="/actions", tags=["actions"])


@router.get("")
def list_actions(
    session: SessionDep, user: CurrentUser, approval_status: ApprovalStatus | None = None
) -> list[ActionRead]:
    """Actions suggested by reports, newest report first."""
    return actions.list_actions(session, user, approval_status)


@router.patch("/{action_id}")
def decide(
    action_id: Annotated[int, Path(gt=0, le=2**31 - 1)],
    body: ActionUpdate,
    session: SessionDep,
    user: CurrentUser,
) -> ActionRead:
    """Approve or reject an action, or mark an approved one as done. Recorded in the audit log."""
    try:
        action = actions.decide(session, user, action_id, body.approval_status)
    except actions.NotAllowed as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    if action is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This action doesn't exist.")
    return action
