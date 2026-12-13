from datetime import datetime

from pydantic import BaseModel

from app.models.enums import Category, Priority


class Correction(BaseModel):
    """A request where a person changed the AI's category or priority."""

    request_id: int
    external_id: str | None
    customer_message: str
    summary: str
    ai_category: Category
    ai_priority: Priority
    category: Category
    priority: Priority
    corrected_at: datetime
    # Whether the person allows it as an example.
    use_as_example: bool
    # Whether it is among the examples the AI gets at the moment.
    sent: bool


class Agreement(BaseModel):
    """How often people agreed with the AI, out of the results they reviewed."""

    reviewed: int
    agreed: int
    # Empty if nothing was reviewed.
    percent: int | None


class CategoryAgreement(Agreement):
    # The category the AI chose.
    category: Category


class LearningOverview(BaseModel):
    enabled: bool
    # The most examples the AI gets at once.
    example_limit: int
    overall: Agreement
    category_changes: int
    priority_changes: int
    rejected: int
    # Whether the category was right. Weakest first, and only those that were reviewed.
    by_category: list[CategoryAgreement]
    without_examples: Agreement
    with_examples: Agreement
    # The newest corrections.
    corrections: list[Correction]
    total_corrections: int


class LearningUpdate(BaseModel):
    enabled: bool


class CorrectionUpdate(BaseModel):
    use_as_example: bool
