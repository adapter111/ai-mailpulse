from enum import StrEnum


class Category(StrEnum):
    DELIVERY = "delivery"
    REFUND = "refund"
    PAYMENT = "payment"
    PRODUCT_QUESTION = "product_question"
    PRODUCT_COMPLAINT = "product_complaint"
    TECHNICAL_ISSUE = "technical_issue"
    POSITIVE_FEEDBACK = "positive_feedback"
    OTHER = "other"


class Priority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Sentiment(StrEnum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"


class ConfidenceLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class RequestStatus(StrEnum):
    NEW = "new"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class ImportStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ImportSource(StrEnum):
    CSV = "csv"
    EMAIL = "email"


class AnalysisStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class ReviewStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    MODIFIED = "modified"
    REJECTED = "rejected"


class ApprovalStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    # Approved, and a person confirmed that the work is finished.
    DONE = "done"
    REJECTED = "rejected"
