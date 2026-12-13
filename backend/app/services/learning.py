"""Learns from corrections: picks examples for the AI and measures how often it is right."""

from dataclasses import dataclass

from sqlalchemy import Select, func, or_, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session, aliased

from app.models import AIAnalysis, CustomerRequest, Import, User
from app.models.enums import Category, Priority, ReviewStatus
from app.schemas.audit import EntityType
from app.schemas.learning import Agreement, CategoryAgreement, Correction, LearningOverview
from app.services import audit
from app.services.bin import live_request
from app.services.requests import lock_request

# Enough to show a pattern, without making every call much longer.
EXAMPLE_LIMIT = 10
MAX_EXAMPLE_LENGTH = 500
LIST_LIMIT = 50


@dataclass(frozen=True)
class Example:
    """A message the AI got wrong, with its own answer and the person's."""

    message: str
    ai_category: Category
    ai_priority: Priority
    category: Category
    priority: Priority


# A corrected request can be analyzed again. The correction counts until the new result is reviewed.
ReviewedAnalysis = aliased(
    AIAnalysis,
    select(AIAnalysis)
    .where(AIAnalysis.review_status != ReviewStatus.PENDING)
    .ext(distinct_on(AIAnalysis.request_id))
    .order_by(AIAnalysis.request_id, AIAnalysis.id.desc())
    .subquery(),
)

_category_changed = CustomerRequest.category != ReviewedAnalysis.category
_priority_changed = CustomerRequest.priority != ReviewedAnalysis.priority


def _reviewed(query: Select, user_id: int) -> Select:
    return (
        query.select_from(CustomerRequest)
        .join(Import)
        .join(ReviewedAnalysis, ReviewedAnalysis.request_id == CustomerRequest.id)
        .where(Import.user_id == user_id, live_request)
    )


def _corrected(query: Select, user_id: int) -> Select:
    return _reviewed(query, user_id).where(
        ReviewedAnalysis.review_status == ReviewStatus.MODIFIED,
        or_(_category_changed, _priority_changed),
    )


_NEWEST_FIRST = (ReviewedAnalysis.reviewed_at.desc().nulls_last(), ReviewedAnalysis.id.desc())


def get_examples(
    session: Session, user_id: int, without_request: int | None = None
) -> list[Example]:
    """The newest corrections that may be used, or none if learning is off.

    `without_request` leaves out a request that is being analyzed again. Its own correction would
    give the answer away.
    """
    if not session.scalar(select(User.learning_enabled).where(User.id == user_id)):
        return []
    query = _corrected(select(CustomerRequest, ReviewedAnalysis), user_id).where(
        ReviewedAnalysis.use_as_example
    )
    if without_request is not None:
        query = query.where(CustomerRequest.id != without_request)
    return [
        Example(
            message=request.customer_message[:MAX_EXAMPLE_LENGTH],
            ai_category=analysis.category,
            ai_priority=analysis.priority,
            category=request.category,
            priority=request.priority,
        )
        for request, analysis in session.execute(
            query.order_by(*_NEWEST_FIRST).limit(EXAMPLE_LIMIT)
        )
    ]


def get_overview(session: Session, user: User) -> LearningOverview:
    agreed = ReviewedAnalysis.review_status == ReviewStatus.ACCEPTED
    rejected = ReviewedAnalysis.review_status == ReviewStatus.REJECTED
    had_examples = ReviewedAnalysis.example_count > 0
    count = func.count()
    totals = session.execute(
        _reviewed(
            select(
                count.label("reviewed"),
                count.filter(agreed).label("agreed"),
                count.filter(rejected).label("rejected"),
                count.filter(~rejected, _category_changed).label("category_changes"),
                count.filter(~rejected, _priority_changed).label("priority_changes"),
                count.filter(had_examples).label("helped"),
                count.filter(had_examples, agreed).label("helped_agreed"),
            ),
            user.id,
        )
    ).one()
    # Rejecting doesn't say which category would have been right.
    categories = session.execute(
        _reviewed(
            select(ReviewedAnalysis.category, count, count.filter(~_category_changed)), user.id
        )
        .where(~rejected)
        .group_by(ReviewedAnalysis.category)
    )
    by_category = [
        CategoryAgreement(category=category, **_agreement(reviewed, right).model_dump())
        for category, reviewed, right in categories
    ]
    return LearningOverview(
        enabled=user.learning_enabled,
        example_limit=EXAMPLE_LIMIT,
        overall=_agreement(totals.reviewed, totals.agreed),
        category_changes=totals.category_changes,
        priority_changes=totals.priority_changes,
        rejected=totals.rejected,
        by_category=sorted(by_category, key=lambda item: (item.percent, -item.reviewed)),
        without_examples=_agreement(
            totals.reviewed - totals.helped, totals.agreed - totals.helped_agreed
        ),
        with_examples=_agreement(totals.helped, totals.helped_agreed),
        corrections=_list_corrections(session, user),
        total_corrections=session.scalar(_corrected(select(count), user.id)),
    )


def _agreement(reviewed: int, agreed: int) -> Agreement:
    percent = round(100 * agreed / reviewed) if reviewed else None
    # "100%" would hide a mistake.
    if percent == 100 and agreed < reviewed:
        percent = 99
    return Agreement(reviewed=reviewed, agreed=agreed, percent=percent)


def _list_corrections(session: Session, user: User) -> list[Correction]:
    rows = session.execute(
        _corrected(select(CustomerRequest, ReviewedAnalysis), user.id)
        .order_by(*_NEWEST_FIRST)
        .limit(LIST_LIMIT)
    ).all()
    allowed = [request.id for request, analysis in rows if analysis.use_as_example]
    sent = set(allowed[:EXAMPLE_LIMIT]) if user.learning_enabled else set()
    return [
        Correction(
            request_id=request.id,
            external_id=request.external_id,
            customer_message=request.customer_message,
            summary=analysis.summary,
            ai_category=analysis.category,
            ai_priority=analysis.priority,
            category=request.category,
            priority=request.priority,
            corrected_at=analysis.reviewed_at,
            use_as_example=analysis.use_as_example,
            sent=request.id in sent,
        )
        for request, analysis in rows
    ]


def set_enabled(session: Session, user: User, enabled: bool) -> LearningOverview:
    user.learning_enabled = enabled
    session.commit()
    return get_overview(session, user)


def set_use_as_example(
    session: Session, user: User, request_id: int, use: bool
) -> LearningOverview | None:
    """Allow or refuse a correction as an example. Returns None if there is no such correction."""
    if lock_request(session, user, request_id) is None:
        return None
    analysis_id = session.scalar(
        _corrected(select(ReviewedAnalysis.id), user.id).where(CustomerRequest.id == request_id)
    )
    if analysis_id is None:
        return None
    analysis = session.get(AIAnalysis, analysis_id, populate_existing=True)
    if analysis.use_as_example != use:
        analysis.use_as_example = use
        audit.record(
            session,
            user.id,
            EntityType.REQUEST,
            request_id,
            "example_allowed" if use else "example_refused",
        )
    session.commit()
    return get_overview(session, user)
