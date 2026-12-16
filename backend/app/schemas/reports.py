from datetime import date, datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ApprovalStatus, Category, Priority, Sentiment
from app.schemas.analysis import ShortText
from app.schemas.dashboard import Share
from app.schemas.trends import Trend

MAX_LAST = 100


class Problem(BaseModel):
    title: ShortText
    detail: ShortText


class DraftAction(BaseModel):
    title: Annotated[ShortText, Field(max_length=200)]
    description: ShortText
    priority: Priority
    # The kind of request this action is about, if it is about one.
    category: Category | None
    next_step: ShortText


class ReportContent(BaseModel):
    key_problems: list[Problem] = Field(min_length=1, max_length=5)
    sentiment_overview: ShortText
    trend_overview: ShortText
    risks: list[ShortText] = Field(min_length=1, max_length=5)
    recommendations: list[ShortText] = Field(min_length=1, max_length=5)


class ReportDraft(ReportContent):
    """What the AI must return. All numbers are calculated before it is asked."""

    executive_summary: ShortText
    actions: list[DraftAction] = Field(min_length=1, max_length=5)


class ReportStatistics(BaseModel):
    """The calculated figures a report is based on."""

    total_requests: int
    analyzed_requests: int
    open_requests: int
    needs_review: int
    first_date: date | None
    last_date: date | None
    by_category: list[Share[Category]]
    by_priority: list[Share[Priority]]
    by_sentiment: list[Share[Sentiment]]
    period_weeks: int
    trends: list[Trend]
    # Numbers the AI wrote that aren't among the figures it was given.
    unverified_numbers: list[str] = []


class ReportCreate(BaseModel):
    import_id: int = Field(gt=0, le=2**31 - 1)
    # Only the newest requests of the import, such as the last 10 emails. All when empty.
    last: int | None = Field(default=None, ge=1, le=MAX_LAST)


class ReportListItem(BaseModel):
    id: int
    title: str
    filename: str
    executive_summary: str
    created_at: datetime


class ActionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    report_id: int
    title: str
    description: str
    priority: Priority
    source_data: dict[str, Any]
    suggested_next_step: str
    approval_status: ApprovalStatus
    created_at: datetime


class ReportRead(ReportListItem):
    content: ReportContent
    statistics: ReportStatistics
    actions: list[ActionRead]


class ActionUpdate(BaseModel):
    approval_status: ApprovalStatus


ExportFormat = Literal["md", "pdf"]
