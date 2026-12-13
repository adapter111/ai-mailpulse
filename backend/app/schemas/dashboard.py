from pydantic import BaseModel

from app.models.enums import Category, Priority, Sentiment


class DashboardSummary(BaseModel):
    total_requests: int
    open_requests: int
    # With the status "new", as in the New tab.
    new_requests: int
    needs_review: int
    total_imports: int


class Share[T](BaseModel):
    value: T
    count: int
    # Percentage of the requests that have a value, rounded to one decimal.
    percent: float


class DashboardBreakdown(BaseModel):
    """Every possible value is listed, including those with no requests, except for languages."""

    by_category: list[Share[Category]]
    by_priority: list[Share[Priority]]
    by_sentiment: list[Share[Sentiment]]
    # Only languages that occur, most frequent first.
    by_language: list[Share[str]]
    # Requests left out of the charts because they have no category yet.
    uncategorized: int
