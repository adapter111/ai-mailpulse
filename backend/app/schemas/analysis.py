import re
from typing import Annotated, Self

from pydantic import BaseModel, BeforeValidator, Field, StringConstraints, model_validator

from app.models.enums import Category, ConfidenceLevel, Priority, Sentiment

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1_000)]

UNKNOWN_LANGUAGE = "und"


def _clean_language(value: object) -> str:
    """Turn "PL" or "pt-BR" into "pl" or "pt". A wrong code isn't worth losing a result for."""
    code = re.split(r"[-_]", str(value).strip().lower())[0]
    return code if re.fullmatch(r"[a-z]{2,3}", code) else UNKNOWN_LANGUAGE


Language = Annotated[str, BeforeValidator(_clean_language)]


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
    language: Language
    # In English. Empty if the message already is.
    translation: str | None

    @model_validator(mode="after")
    def drop_needless_translation(self) -> Self:
        text = (self.translation or "").strip()
        self.translation = text if text and self.language != "en" else None
        return self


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
