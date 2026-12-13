from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies import CurrentUser, SessionDep
from app.schemas.audit import AuditPage, EntityType
from app.services import audit

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("")
def list_entries(
    session: SessionDep,
    user: CurrentUser,
    entity_type: Annotated[EntityType | None, Query(alias="type")] = None,
    page: Annotated[int, Query(gt=0, le=1_000_000)] = 1,
) -> AuditPage:
    """Everything that was changed or decided, newest first."""
    return audit.list_entries(session, user, entity_type, page)


@router.get("/ids")
def list_ids(
    session: SessionDep,
    user: CurrentUser,
    entity_type: Annotated[EntityType | None, Query(alias="type")] = None,
) -> list[int]:
    """The IDs of all entries, to select them at once."""
    return audit.list_ids(session, user, entity_type)
