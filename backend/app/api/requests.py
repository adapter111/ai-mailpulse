from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from app.api.dependencies import CurrentUser, SessionDep
from app.models.enums import Category, Priority, RequestStatus, Sentiment
from app.schemas.requests import RequestDetail, RequestFilters, RequestPage, RequestUpdate
from app.services import requests

router = APIRouter(prefix="/requests", tags=["requests"])

MAX_ID = 2**31 - 1
RequestId = Annotated[int, Path(gt=0, le=MAX_ID)]


def get_filters(
    search: Annotated[str | None, Query(max_length=200, pattern=r"^[^\x00]*$")] = None,
    category: Category | None = None,
    priority: Priority | None = None,
    sentiment: Sentiment | None = None,
    request_status: Annotated[RequestStatus | None, Query(alias="status")] = None,
    needs_review: bool = False,
) -> RequestFilters:
    return RequestFilters(
        search=search,
        category=category,
        priority=priority,
        sentiment=sentiment,
        status=request_status,
        needs_review=needs_review,
    )


def _found(request: RequestDetail | None) -> RequestDetail:
    if request is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This request doesn't exist.")
    return request


@router.get("")
def list_requests(
    session: SessionDep,
    user: CurrentUser,
    filters: Annotated[RequestFilters, Depends(get_filters)],
    page: Annotated[int, Query(gt=0, le=1_000_000)] = 1,
) -> RequestPage:
    """Search and filter requests, most recently sent first."""
    return requests.list_requests(session, user, filters, page)


@router.get("/{request_id}")
def get_request(request_id: RequestId, session: SessionDep, user: CurrentUser) -> RequestDetail:
    """A request with its latest analysis."""
    return _found(requests.get_request(session, user, request_id))


@router.patch("/{request_id}")
def update_request(
    request_id: RequestId, body: RequestUpdate, session: SessionDep, user: CurrentUser
) -> RequestDetail:
    """Change the status. The change is recorded in the audit log."""
    return _found(requests.change_status(session, user, request_id, body.status))
