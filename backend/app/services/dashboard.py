from collections.abc import Iterable

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session

from app.models import CustomerRequest, Import, User
from app.models.enums import Category, Priority, RequestStatus, Sentiment
from app.schemas.dashboard import DashboardBreakdown, DashboardSummary, Share
from app.services.requests import LatestAnalysis, is_open, needs_review, with_latest_analysis


def get_summary(session: Session, user: User) -> DashboardSummary:
    total, open_, new, review = session.execute(
        with_latest_analysis(
            select(
                func.count(),
                func.count().filter(is_open),
                func.count().filter(CustomerRequest.status == RequestStatus.NEW),
                func.count().filter(needs_review),
            ),
            user,
        )
    ).one()
    imports = session.scalar(
        select(func.count())
        .select_from(Import)
        .where(Import.user_id == user.id, Import.deleted_at.is_(None))
    )
    return DashboardSummary(
        total_requests=total,
        open_requests=open_,
        new_requests=new,
        needs_review=review,
        total_imports=imports,
    )


def get_breakdown(
    session: Session,
    user: User,
    import_id: int | None = None,
    request_ids: list[int] | None = None,
) -> DashboardBreakdown:
    def count_by(column: ColumnElement) -> dict:
        return _count_by(session, user, import_id, request_ids, column)

    categories = count_by(CustomerRequest.category)
    languages = count_by(LatestAnalysis.language)
    return DashboardBreakdown(
        by_category=_shares(Category, categories),
        by_priority=_shares(Priority, count_by(CustomerRequest.priority)),
        by_sentiment=_shares(Sentiment, count_by(LatestAnalysis.sentiment)),
        by_language=_shares(
            sorted(filter(None, languages), key=lambda code: (-languages[code], code)), languages
        ),
        uncategorized=categories.get(None, 0),
    )


def _count_by(
    session: Session,
    user: User,
    import_id: int | None,
    request_ids: list[int] | None,
    column: ColumnElement,
) -> dict:
    rows = session.execute(
        with_latest_analysis(select(column, func.count()), user, import_id, request_ids).group_by(
            column
        )
    )
    return {value: count for value, count in rows}


def _shares[T: str](values: Iterable[T], counts: dict[T | None, int]) -> list[Share[T]]:
    values = list(values)
    total = sum(counts.get(value, 0) for value in values)
    return [
        Share(
            value=value,
            count=counts.get(value, 0),
            percent=round(100 * counts.get(value, 0) / total, 1) if total else 0,
        )
        for value in values
    ]
