from datetime import date
from typing import Literal

from pydantic import BaseModel

from app.models.enums import Category


class WeekCounts(BaseModel):
    start: date
    end: date
    # Every request sent that week, analyzed or not.
    total: int
    by_category: dict[Category, int]


class Trend(BaseModel):
    """A change between two equally long periods that is too large to be ordinary variation."""

    kind: Literal["total", "category", "priority", "sentiment"]
    # The category, priority or sentiment. Empty for the total.
    value: str | None
    previous: int
    recent: int
    # Empty when there was nothing before to compare with.
    change_percent: int | None
    direction: Literal["rising", "falling"]


class TrendOverview(BaseModel):
    weeks: list[WeekCounts]
    # The last this many weeks are compared with the same number of weeks before them.
    period_weeks: int
    trends: list[Trend]
    # False while too few requests are analyzed to compare categories fairly.
    analysis_complete: bool
