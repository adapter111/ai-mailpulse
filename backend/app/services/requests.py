from datetime import UTC, datetime
from math import ceil

from sqlalchemy import Select, and_, func, not_, or_, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session, aliased

from app.models import AIAnalysis, CustomerRequest, Import, RequestNote, User
from app.models.enums import RequestStatus, ReviewStatus
from app.schemas.audit import EntityType
from app.schemas.bin import MAX_SELECTED
from app.schemas.requests import (
    AnalysisRead,
    NoteRead,
    RequestDetail,
    RequestFilters,
    RequestListItem,
    RequestPage,
    RequestUpdate,
    RequestView,
    ReviewCreate,
)
from app.services import audit
from app.services.bin import live_request

PAGE_SIZE = 25
OPEN_STATUSES = (RequestStatus.NEW, RequestStatus.IN_PROGRESS)


class OutdatedReview(Exception):
    """The reviewed AI result isn't the latest one."""


# A request can be analyzed more than once; only its latest analysis counts.
LatestAnalysis = aliased(
    AIAnalysis,
    select(AIAnalysis)
    .ext(distinct_on(AIAnalysis.request_id))
    .order_by(AIAnalysis.request_id, AIAnalysis.id.desc())
    .subquery(),
)

is_open = CustomerRequest.status.in_(OPEN_STATUSES)

# Which requests each tab shows. The All tab shows every one.
_VIEW_CONDITIONS = {
    RequestView.NEW: CustomerRequest.status == RequestStatus.NEW,
    RequestView.IN_PROGRESS: CustomerRequest.status == RequestStatus.IN_PROGRESS,
    RequestView.RESOLVED: not_(is_open),
}

# Moving a request on from "new" shows that someone has looked at it.
needs_review = and_(
    LatestAnalysis.requires_human_review,
    LatestAnalysis.review_status == ReviewStatus.PENDING,
    CustomerRequest.status == RequestStatus.NEW,
)


def with_latest_analysis(
    query: Select, user: User, import_id: int | None = None, request_ids: list[int] | None = None
) -> Select:
    """Limit a query to the user's requests, or to one import or some requests, and join each
    latest analysis."""
    query = (
        query.select_from(CustomerRequest)
        .join(Import)
        .outerjoin(LatestAnalysis, LatestAnalysis.request_id == CustomerRequest.id)
        .where(Import.user_id == user.id, live_request)
    )
    if import_id is not None:
        query = query.where(Import.id == import_id)
    if request_ids is not None:
        query = query.where(CustomerRequest.id.in_(request_ids))
    return query


_NEWEST_FIRST = (CustomerRequest.submitted_at.desc().nulls_last(), CustomerRequest.id.desc())


def list_requests(session: Session, user: User, filters: RequestFilters, page: int) -> RequestPage:
    """One page of matching requests, most recently sent first. Past the end, the last page."""
    conditions = _conditions(filters)
    total = session.scalar(with_latest_analysis(select(func.count()), user).where(*conditions))
    pages = max(1, ceil(total / PAGE_SIZE))
    page = min(page, pages)
    everywhere = filters.model_copy(update={"view": RequestView.ALL, "status": None})
    tab_counts = [func.count().filter(condition) for condition in _VIEW_CONDITIONS.values()]
    all_, *counts = session.execute(
        with_latest_analysis(select(func.count(), *tab_counts), user).where(
            *_conditions(everywhere)
        )
    ).one()
    rows = session.execute(
        with_latest_analysis(
            select(CustomerRequest, LatestAnalysis, func.coalesce(needs_review, False)), user
        )
        .where(*conditions)
        .order_by(*_NEWEST_FIRST)
        .limit(PAGE_SIZE)
        .offset((page - 1) * PAGE_SIZE)
    )
    return RequestPage(
        items=[
            RequestListItem(
                id=request.id,
                external_id=request.external_id,
                customer_message=request.customer_message,
                summary=analysis.summary if analysis else None,
                sentiment=analysis.sentiment if analysis else None,
                language=analysis.language if analysis else None,
                needs_review=review,
                category=request.category,
                priority=request.priority,
                status=request.status,
                submitted_at=request.submitted_at,
            )
            for request, analysis, review in rows
        ],
        total=total,
        view_counts=dict(zip(_VIEW_CONDITIONS, counts, strict=True)) | {RequestView.ALL: all_},
        page=page,
        pages=pages,
    )


def list_ids(session: Session, user: User, filters: RequestFilters) -> list[int]:
    """All matching requests, so they can be selected at once."""
    return list(
        session.scalars(
            with_latest_analysis(select(CustomerRequest.id), user)
            .where(*_conditions(filters))
            .order_by(*_NEWEST_FIRST)
            .limit(MAX_SELECTED)
        )
    )


def get_request(session: Session, user: User, request_id: int) -> RequestDetail | None:
    row = session.execute(
        with_latest_analysis(select(CustomerRequest, Import.filename), user).where(
            CustomerRequest.id == request_id
        )
    ).one_or_none()
    if row is None:
        return None
    request, filename = row
    analyses = [
        AnalysisRead.model_validate(analysis)
        for analysis in session.scalars(
            select(AIAnalysis)
            .where(AIAnalysis.request_id == request_id)
            .order_by(AIAnalysis.id.desc())
        )
    ]
    notes = session.scalars(
        select(RequestNote)
        .where(RequestNote.request_id == request_id)
        .order_by(RequestNote.id.desc())
    )
    return RequestDetail(
        id=request.id,
        external_id=request.external_id,
        customer_message=request.customer_message,
        category=request.category,
        priority=request.priority,
        status=request.status,
        analysis_status=request.analysis_status,
        submitted_at=request.submitted_at,
        imported_at=request.created_at,
        filename=filename,
        sender=request.sender,
        analysis=analyses[0] if analyses else None,
        earlier_analyses=analyses[1:],
        notes=[NoteRead.model_validate(note) for note in notes],
        history=audit.get_history(session, EntityType.REQUEST, request_id),
    )


def update_request(
    session: Session, user: User, request_id: int, changes: RequestUpdate
) -> RequestDetail | None:
    """Change values and record who changed them. Returns None if there is no such request."""
    request = lock_request(session, user, request_id)
    if request is None:
        return None
    was_open = request.status in OPEN_STATUSES
    changed = _set_values(session, user, request, changes.model_dump(exclude_none=True))
    analysis = _get_latest_analysis(session, request_id)
    # Choosing a category or priority yourself is also a review of the AI's choice.
    if (
        analysis
        and changed & {"category", "priority"}
        and analysis.review_status != ReviewStatus.REJECTED
    ):
        matches = (request.category, request.priority) == (analysis.category, analysis.priority)
        _set_review(
            session, user, analysis, ReviewStatus.ACCEPTED if matches else ReviewStatus.MODIFIED
        )
    if analysis and was_open != (request.status in OPEN_STATUSES):
        _review_by_resolving(session, user, request, analysis)
    session.commit()
    return get_request(session, user, request_id)


def _review_by_resolving(
    session: Session, user: User, request: CustomerRequest, analysis: AIAnalysis
) -> None:
    """Resolving a request with the AI's category and priority counts as agreeing with them.
    Reopening it takes that back."""
    # A failed analysis has no category to agree with.
    if analysis.category is None or (request.category, request.priority) != (
        analysis.category,
        analysis.priority,
    ):
        return
    resolved = request.status not in OPEN_STATUSES
    before, after = ReviewStatus.PENDING, ReviewStatus.ACCEPTED
    if not resolved:
        before, after = after, before
    if analysis.review_status == before:
        _set_review(session, user, analysis, after)


def review_analysis(
    session: Session, user: User, request_id: int, review: ReviewCreate
) -> RequestDetail | None:
    """Accept or reject the latest AI result, or take the decision back.

    Accepting uses the AI's category and priority. Rejecting leaves the current ones.
    """
    request = lock_request(session, user, request_id)
    if request is None:
        return None
    analysis = _get_latest_analysis(session, request_id)
    if analysis is None or analysis.id != review.analysis_id:
        raise OutdatedReview
    if review.decision == ReviewStatus.ACCEPTED:
        suggested = {"category": analysis.category, "priority": analysis.priority}
        _set_values(session, user, request, suggested)
    _set_review(session, user, analysis, review.decision)
    session.commit()
    return get_request(session, user, request_id)


def add_note(session: Session, user: User, request_id: int, content: str) -> RequestDetail | None:
    request = lock_request(session, user, request_id)
    if request is None:
        return None
    session.add(RequestNote(request_id=request.id, user_id=user.id, content=content))
    audit.record(session, user.id, EntityType.REQUEST, request.id, "note_added")
    session.commit()
    return get_request(session, user, request_id)


def edit_note(
    session: Session, user: User, request_id: int, note_id: int, content: str
) -> RequestDetail | None:
    """Replace the text of a note. Returns None if there is no such request or note."""
    note = _lock_note(session, user, request_id, note_id)
    if note is None:
        return None
    if note.content != content:
        note.content = content
        audit.record(session, user.id, EntityType.REQUEST, request_id, "note_edited")
    session.commit()
    return get_request(session, user, request_id)


def delete_note(
    session: Session, user: User, request_id: int, note_id: int
) -> RequestDetail | None:
    """Delete a note for good. The audit log keeps that it happened, but not the text."""
    note = _lock_note(session, user, request_id, note_id)
    if note is None:
        return None
    session.delete(note)
    audit.record(session, user.id, EntityType.REQUEST, request_id, "note_deleted")
    session.commit()
    return get_request(session, user, request_id)


def _lock_note(session: Session, user: User, request_id: int, note_id: int) -> RequestNote | None:
    if lock_request(session, user, request_id) is None:
        return None
    return session.scalar(
        select(RequestNote)
        .where(RequestNote.id == note_id, RequestNote.request_id == request_id)
        .execution_options(populate_existing=True)
    )


def lock_request(session: Session, user: User, request_id: int) -> CustomerRequest | None:
    """Get a request for changing. Two changes at once must each log the right old value."""
    return session.scalar(
        select(CustomerRequest)
        .join(Import)
        .where(CustomerRequest.id == request_id, Import.user_id == user.id, live_request)
        .with_for_update(of=CustomerRequest)
        .execution_options(populate_existing=True)
    )


def _get_latest_analysis(session: Session, request_id: int) -> AIAnalysis | None:
    return session.scalar(
        select(AIAnalysis)
        .where(AIAnalysis.request_id == request_id)
        .order_by(AIAnalysis.id.desc())
        .limit(1)
        .execution_options(populate_existing=True)
    )


def _set_values(
    session: Session, user: User, request: CustomerRequest, values: dict[str, str]
) -> set[str]:
    """Set the values that differ and log each one. Returns the names of those changed."""
    changed = set()
    for field, value in values.items():
        old = getattr(request, field)
        if old != value:
            audit.record(
                session,
                user.id,
                EntityType.REQUEST,
                request.id,
                f"{field}_changed",
                old={field: old},
                new={field: value},
            )
            setattr(request, field, value)
            if field in ("category", "priority"):
                setattr(request, f"{field}_confirmed", True)
            changed.add(field)
    return changed


def _set_review(
    session: Session, user: User, analysis: AIAnalysis, review_status: ReviewStatus
) -> None:
    if analysis.review_status == review_status:
        return
    audit.record(
        session,
        user.id,
        EntityType.REQUEST,
        analysis.request_id,
        "review_changed",
        old={"review_status": analysis.review_status},
        new={"review_status": review_status},
    )
    reviewed = review_status != ReviewStatus.PENDING
    analysis.review_status = review_status
    analysis.reviewed_by = user.id if reviewed else None
    analysis.reviewed_at = datetime.now(UTC) if reviewed else None


def _conditions(filters: RequestFilters) -> list:
    conditions = []
    if search := (filters.search or "").strip():
        conditions.append(
            or_(
                *(
                    column.icontains(search, autoescape=True)
                    for column in (
                        CustomerRequest.customer_message,
                        CustomerRequest.external_id,
                        LatestAnalysis.summary,
                        LatestAnalysis.translation,
                    )
                )
            )
        )
    for column, value in (
        (CustomerRequest.category, filters.category),
        (CustomerRequest.priority, filters.priority),
        (CustomerRequest.status, filters.status),
        (LatestAnalysis.sentiment, filters.sentiment),
        (LatestAnalysis.language, filters.language),
    ):
        if value is not None:
            conditions.append(column == value)
    if filters.view != RequestView.ALL:
        conditions.append(_VIEW_CONDITIONS[filters.view])
    if filters.needs_review:
        conditions.append(needs_review)
    return conditions
