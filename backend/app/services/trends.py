"""Finds changes over time. Everything here is calculated; the AI isn't involved."""

from collections import Counter
from datetime import UTC, date, datetime, timedelta
from math import sqrt

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CustomerRequest, User
from app.models.enums import Category, Priority, Sentiment
from app.schemas.trends import Trend, TrendOverview, WeekCounts
from app.services.requests import LatestAnalysis, with_latest_analysis

MAX_WEEKS = 26
MAX_PERIOD_WEEKS = 4
# Smaller changes are likely to be chance: for random arrivals, about 1 in 20 would pass.
MIN_SIGNIFICANCE = 2.0
# With fewer analyzed, a category could seem to change only because of what was analyzed.
MIN_ANALYZED_SHARE = 0.9


def get_trends(
    session: Session,
    user: User,
    import_id: int | None = None,
    request_ids: list[int] | None = None,
) -> TrendOverview:
    """Compare the latest weeks with the same number of weeks before them.

    Weeks are counted back from the latest request, so the last one is always complete. Requests
    without a date, or with a date in the future, are left out.
    """
    rows = session.execute(
        with_latest_analysis(
            select(
                CustomerRequest.submitted_at,
                CustomerRequest.category,
                CustomerRequest.priority,
                LatestAnalysis.sentiment,
            ),
            user,
            import_id,
            request_ids,
        ).where(CustomerRequest.submitted_at <= datetime.now(UTC))
    ).all()
    dated = [(row.submitted_at.astimezone(UTC).date(), row) for row in rows]
    if not dated:
        return TrendOverview(weeks=[], period_weeks=0, trends=[], analysis_complete=False)

    last = max(day for day, _ in dated)
    days = (last - min(day for day, _ in dated)).days + 1
    # An incomplete first week is dropped, unless it is all there is.
    week_count = min(max(1, days // 7), MAX_WEEKS)
    weeks: list[list] = [[] for _ in range(week_count)]
    for day, row in dated:
        age = (last - day).days // 7
        if age < week_count:
            weeks[-1 - age].append(row)

    period = min(week_count // 2, MAX_PERIOD_WEEKS)
    trends: list[Trend] = []
    complete = False
    if period:
        previous = [row for week in weeks[-2 * period : -period] for row in week]
        recent = [row for week in weeks[-period:] for row in week]
        compared = previous + recent
        analyzed = sum(row.category is not None for row in compared)
        complete = analyzed >= MIN_ANALYZED_SHARE * len(compared)
        trends = _find_trends(previous, recent, include_details=complete)

    return TrendOverview(
        weeks=[
            _count_week(week, last - timedelta(days=7 * (week_count - 1 - index)))
            for index, week in enumerate(weeks)
        ],
        period_weeks=period,
        trends=trends,
        analysis_complete=complete,
    )


def compare(kind: str, value: str | None, previous: int, recent: int) -> Trend | None:
    """Describe the change, or return None if it could easily be chance."""
    if previous == recent or abs(recent - previous) / sqrt(previous + recent) < MIN_SIGNIFICANCE:
        return None
    return Trend(
        kind=kind,
        value=value,
        previous=previous,
        recent=recent,
        change_percent=round(100 * (recent - previous) / previous) if previous else None,
        direction="rising" if recent > previous else "falling",
    )


def _find_trends(previous: list, recent: list, include_details: bool) -> list[Trend]:
    found = [compare("total", None, len(previous), len(recent))]
    if include_details:
        for kind, values in (
            ("category", Category),
            ("priority", Priority),
            ("sentiment", Sentiment),
        ):
            before = Counter(getattr(row, kind) for row in previous)
            after = Counter(getattr(row, kind) for row in recent)
            found += [compare(kind, value, before[value], after[value]) for value in values]
    # Largest change in number of requests first.
    return sorted(
        (trend for trend in found if trend), key=lambda trend: -abs(trend.recent - trend.previous)
    )


def _count_week(rows: list, end: date) -> WeekCounts:
    counts = Counter(row.category for row in rows)
    return WeekCounts(
        start=end - timedelta(days=6),
        end=end,
        total=len(rows),
        by_category={category: counts[category] for category in Category},
    )
