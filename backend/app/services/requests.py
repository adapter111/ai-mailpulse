from math import ceil

from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session, aliased

from app.models import AIAnalysis, AuditLog, CustomerRequest, Import, User
from app.models.enums import RequestStatus, ReviewStatus
from app.schemas.requests import (
    AnalysisRead,
    RequestDetail,
    RequestFilters,
    RequestListItem,
    RequestPage,
)

PAGE_SIZE = 25

# A request can be analyzed more than once; only its latest analysis counts.
LatestAnalysis = aliased(
    AIAnalysis,
    select(AIAnalysis)
    .ext(distinct_on(AIAnalysis.request_id))
    .order_by(AIAnalysis.request_id, AIAnalysis.id.desc())
    .subquery(),
)

needs_review = and_(
    LatestAnalysis.requires_human_review, LatestAnalysis.review_status == ReviewStatus.PENDING
)


def with_latest_analysis(query: Select, user: User, import_id: int | None = None) -> Select:
    """Limit a query to the user's requests, or to one import, and join each latest analysis."""
    query = (
        query.select_from(CustomerRequest)
        .join(Import)
        .outerjoin(LatestAnalysis, LatestAnalysis.request_id == CustomerRequest.id)
        .where(Import.user_id == user.id)
    )
    return query if import_id is None else query.where(Import.id == import_id)


def list_requests(session: Session, user: User, filters: RequestFilters, page: int) -> RequestPage:
    """One page of matching requests, most recently sent first. Past the end, the last page."""
    conditions = _conditions(filters)
    total = session.scalar(with_latest_analysis(select(func.count()), user).where(*conditions))
    pages = max(1, ceil(total / PAGE_SIZE))
    page = min(page, pages)
    rows = session.execute(
        with_latest_analysis(
            select(CustomerRequest, LatestAnalysis, func.coalesce(needs_review, False)), user
        )
        .where(*conditions)
        .order_by(CustomerRequest.submitted_at.desc().nulls_last(), CustomerRequest.id.desc())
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
                needs_review=review,
                category=request.category,
                priority=request.priority,
                status=request.status,
                submitted_at=request.submitted_at,
            )
            for request, analysis, review in rows
        ],
        total=total,
        page=page,
        pages=pages,
    )


def get_request(session: Session, user: User, request_id: int) -> RequestDetail | None:
    row = session.execute(
        with_latest_analysis(select(CustomerRequest, LatestAnalysis, Import.filename), user).where(
            CustomerRequest.id == request_id
        )
    ).one_or_none()
    if row is None:
        return None
    request, analysis, filename = row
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
        analysis=AnalysisRead.model_validate(analysis) if analysis else None,
    )


def change_status(
    session: Session, user: User, request_id: int, status: RequestStatus
) -> RequestDetail | None:
    """Change the status and record who changed it. Returns None if there is no such request."""
    request = session.scalar(
        select(CustomerRequest)
        .join(Import)
        .where(CustomerRequest.id == request_id, Import.user_id == user.id)
        # Two changes at once must each be logged with the right old value.
        .with_for_update(of=CustomerRequest)
        .execution_options(populate_existing=True)
    )
    if request is None:
        return None
    if request.status != status:
        session.add(
            AuditLog(
                user_id=user.id,
                entity_type="request",
                entity_id=request.id,
                action="status_changed",
                old_value={"status": request.status},
                new_value={"status": status},
            )
        )
        request.status = status
    session.commit()
    return get_request(session, user, request_id)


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
                    )
                )
            )
        )
    for column, value in (
        (CustomerRequest.category, filters.category),
        (CustomerRequest.priority, filters.priority),
        (CustomerRequest.status, filters.status),
        (LatestAnalysis.sentiment, filters.sentiment),
    ):
        if value is not None:
            conditions.append(column == value)
    if filters.needs_review:
        conditions.append(needs_review)
    return conditions
