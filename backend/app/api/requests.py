from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from app.api.analysis import ClientDep
from app.api.dependencies import CurrentUser, SessionDep
from app.models.enums import Category, Priority, RequestStatus, Sentiment
from app.schemas.requests import (
    NoteWrite,
    RequestDetail,
    RequestFilters,
    RequestPage,
    RequestUpdate,
    RequestView,
    ReviewCreate,
)
from app.services import analysis, requests
from app.services.gemini import AIServiceError

router = APIRouter(prefix="/requests", tags=["requests"])

MAX_ID = 2**31 - 1
RequestId = Annotated[int, Path(gt=0, le=MAX_ID)]
NoteId = Annotated[int, Path(gt=0, le=MAX_ID)]


def get_filters(
    view: RequestView = RequestView.ALL,
    search: Annotated[str | None, Query(max_length=200, pattern=r"^[^\x00]*$")] = None,
    category: Category | None = None,
    priority: Priority | None = None,
    sentiment: Sentiment | None = None,
    request_status: Annotated[RequestStatus | None, Query(alias="status")] = None,
    language: Annotated[str | None, Query(pattern=r"^[a-z]{2,3}$")] = None,
    needs_review: bool = False,
) -> RequestFilters:
    return RequestFilters(
        view=view,
        search=search,
        category=category,
        priority=priority,
        sentiment=sentiment,
        status=request_status,
        language=language,
        needs_review=needs_review,
    )


def _found(request: RequestDetail | None) -> RequestDetail:
    if request is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This request doesn't exist.")
    return request


def _note_found(request: RequestDetail | None) -> RequestDetail:
    if request is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "This note doesn't exist anymore. Reload the page."
        )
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


@router.get("/ids")
def list_ids(
    session: SessionDep,
    user: CurrentUser,
    filters: Annotated[RequestFilters, Depends(get_filters)],
) -> list[int]:
    """The IDs of all matching requests, to select them at once."""
    return requests.list_ids(session, user, filters)


@router.get("/{request_id}")
def get_request(request_id: RequestId, session: SessionDep, user: CurrentUser) -> RequestDetail:
    """A request with its analyses, notes and history."""
    return _found(requests.get_request(session, user, request_id))


@router.patch("/{request_id}")
def update_request(
    request_id: RequestId, body: RequestUpdate, session: SessionDep, user: CurrentUser
) -> RequestDetail:
    """Change the status, category or priority. Each change is recorded in the audit log."""
    return _found(requests.update_request(session, user, request_id, body))


@router.post("/{request_id}/review")
def review_analysis(
    request_id: RequestId, body: ReviewCreate, session: SessionDep, user: CurrentUser
) -> RequestDetail:
    """Accept or reject the latest AI result. Accepting uses its category and priority."""
    try:
        return _found(requests.review_analysis(session, user, request_id, body))
    except requests.OutdatedReview:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "There is a newer AI result. Reload the page to see it."
        ) from None


@router.post("/{request_id}/notes", status_code=status.HTTP_201_CREATED)
def add_note(
    request_id: RequestId, body: NoteWrite, session: SessionDep, user: CurrentUser
) -> RequestDetail:
    return _found(requests.add_note(session, user, request_id, body.content))


@router.patch("/{request_id}/notes/{note_id}")
def edit_note(
    request_id: RequestId,
    note_id: NoteId,
    body: NoteWrite,
    session: SessionDep,
    user: CurrentUser,
) -> RequestDetail:
    return _note_found(requests.edit_note(session, user, request_id, note_id, body.content))


@router.delete("/{request_id}/notes/{note_id}")
def delete_note(
    request_id: RequestId, note_id: NoteId, session: SessionDep, user: CurrentUser
) -> RequestDetail:
    """Delete a note for good. Returns the request without it."""
    return _note_found(requests.delete_note(session, user, request_id, note_id))


@router.post("/{request_id}/analysis", status_code=status.HTTP_201_CREATED)
def analyze_again(
    request_id: RequestId, session: SessionDep, user: CurrentUser, client: ClientDep
) -> RequestDetail:
    """Analyze one request again. This calls Gemini once; earlier results are kept."""
    try:
        analysis.analyze_again(session, user, client, request_id)
    except analysis.NoValidAnswer:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, "The AI gave no valid answer. Nothing was changed."
        ) from None
    except AIServiceError as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(error)) from error
    return _found(requests.get_request(session, user, request_id))
