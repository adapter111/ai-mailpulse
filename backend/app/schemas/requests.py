from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import (
    AnalysisStatus,
    Category,
    ConfidenceLevel,
    Priority,
    RequestStatus,
    ReviewStatus,
    Sentiment,
)


class RequestFilters(BaseModel):
    search: str | None = None
    category: Category | None = None
    priority: Priority | None = None
    sentiment: Sentiment | None = None
    status: RequestStatus | None = None
    needs_review: bool = False


class RequestListItem(BaseModel):
    id: int
    external_id: str | None
    customer_message: str
    # From the latest analysis, if there is one.
    summary: str | None
    sentiment: Sentiment | None
    needs_review: bool
    category: Category | None
    priority: Priority | None
    status: RequestStatus
    submitted_at: datetime | None


class RequestPage(BaseModel):
    items: list[RequestListItem]
    total: int
    page: int
    pages: int


class AnalysisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    model_name: str
    category: Category
    priority: Priority
    sentiment: Sentiment
    summary: str
    suggested_action: str
    confidence_level: ConfidenceLevel
    reasoning: str
    requires_human_review: bool
    review_status: ReviewStatus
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
    analysis: AnalysisRead | None


class RequestUpdate(BaseModel):
    status: RequestStatus
