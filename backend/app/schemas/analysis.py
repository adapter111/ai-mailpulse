from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.models.enums import Category, ConfidenceLevel, Priority, Sentiment

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1_000)]


class Classification(BaseModel):
    """What the AI must return for one message. Anything else is rejected."""

    category: Category
    priority: Priority
    sentiment: Sentiment
    summary: ShortText
    suggested_action: ShortText
    requires_human_review: bool
    confidence_level: ConfidenceLevel
    reasoning: ShortText


class AnalysisStart(BaseModel):
    # How many requests to analyze. Leave empty for all that remain.
    limit: int | None = Field(default=None, gt=0)


class AnalysisJob(BaseModel):
    """The current or most recent run since the backend started."""

    running: bool
    total: int
    completed: int = 0
    failed: int = 0
    # Why the run ended early, if it did.
    message: str | None = None


class AnalysisOverview(BaseModel):
    configured: bool
    model: str
    pending: int
    completed: int
    failed: int
    job: AnalysisJob | None
