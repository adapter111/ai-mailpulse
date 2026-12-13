from fastapi import APIRouter, HTTPException, status

from app.api.dependencies import CurrentUser, SessionDep
from app.api.requests import RequestId
from app.schemas.learning import CorrectionUpdate, LearningOverview, LearningUpdate
from app.services import learning

router = APIRouter(prefix="/learning", tags=["learning"])


@router.get("")
def get_learning(session: SessionDep, user: CurrentUser) -> LearningOverview:
    """How often people agree with the AI, and the corrections it learns from."""
    return learning.get_overview(session, user)


@router.patch("")
def update_learning(
    body: LearningUpdate, session: SessionDep, user: CurrentUser
) -> LearningOverview:
    """Turn learning from corrections on or off."""
    return learning.set_enabled(session, user, body.enabled)


@router.patch("/corrections/{request_id}")
def update_correction(
    request_id: RequestId, body: CorrectionUpdate, session: SessionDep, user: CurrentUser
) -> LearningOverview:
    """Choose whether the AI may get this correction as an example."""
    overview = learning.set_use_as_example(session, user, request_id, body.use_as_example)
    if overview is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "This correction doesn't exist anymore. Reload the page."
        )
    return overview
