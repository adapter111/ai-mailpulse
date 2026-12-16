from datetime import datetime
from enum import StrEnum
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

from app.models.enums import (
    AnalysisStatus,
    Category,
    ConfidenceLevel,
    Priority,
    RequestStatus,
    ReviewStatus,
    Sentiment,
)
from app.schemas.audit import AuditEntry


class RequestView(StrEnum):
    """The tabs on the Requests page. Resolved also holds closed requests."""

    NEW = "new"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    ALL = "all"


class RequestFilters(BaseModel):
    view: RequestView = RequestView.ALL
    search: str | None = None
    category: Category | None = None
    priority: Priority | None = None
    sentiment: Sentiment | None = None
    status: RequestStatus | None = None
    language: str | None = None
    needs_review: bool = False


class RequestListItem(BaseModel):
    id: int
    external_id: str | None
    customer_message: str
    # From the latest analysis, if there is one.
    summary: str | None
    sentiment: Sentiment | None
    language: str | None
    needs_review: bool
    category: Category | None
    priority: Priority | None
    status: RequestStatus
    submitted_at: datetime | None


class RequestPage(BaseModel):
    items: list[RequestListItem]
    total: int
    # How many requests each tab has with the same filters, apart from the status.
    view_counts: dict[RequestView, int]
    page: int
    pages: int


class AnalysisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: int
    model_name: str
    category: Category
    priority: Priority
    sentiment: Sentiment
    summary: str
    suggested_action: str
    confidence_level: ConfidenceLevel
    reasoning: str
    language: str | None
    translation: str | None
    requires_human_review: bool
    review_status: ReviewStatus
    # How many earlier corrections the AI got as examples.
    example_count: int
    created_at: datetime


class NoteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    content: str
    created_at: datetime


class RequestDetail(BaseModel):
    id: int
    external_id: str | None
    customer_message: str
    category: Category | None
    priority: Priority | None
    status: RequestStatus
    analysis_status: AnalysisStatus
    submitted_at: datetime | None
    imported_at: datetime
    filename: str
    # Only for emails.
    sender: str | None
    analysis: AnalysisRead | None
    # Replaced results, newest first.
    earlier_analyses: list[AnalysisRead]
    notes: list[NoteRead]
    history: list[AuditEntry]


class RequestUpdate(BaseModel):
    """Only the values to change."""

    status: RequestStatus | None = None
    category: Category | None = None
    priority: Priority | None = None

    @model_validator(mode="after")
    def check_not_empty(self) -> Self:
        if not self.model_dump(exclude_none=True):
            raise ValueError("Give a status, category or priority.")
        return self


class ReviewCreate(BaseModel):
    # The result the person looked at, in case a newer one has replaced it.
    analysis_id: int
    # "pending" takes an earlier decision back.
    decision: Literal[ReviewStatus.ACCEPTED, ReviewStatus.REJECTED, ReviewStatus.PENDING]


class NoteWrite(BaseModel):
    content: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, min_length=1, max_length=5_000, pattern=r"^[^\x00]*$"
        ),
    ]
