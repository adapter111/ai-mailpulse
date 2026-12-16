from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAt, Deletable, enum_column
from app.models.enums import (
    AnalysisStatus,
    ApprovalStatus,
    Category,
    ConfidenceLevel,
    ImportSource,
    ImportStatus,
    Priority,
    RequestStatus,
    ReviewStatus,
    Sentiment,
)


class User(CreatedAt, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    # Empty for the built-in demo user: the MVP has no login.
    password_hash: Mapped[str | None] = mapped_column(String(255))
    # Whether the AI gets this person's corrections as examples.
    learning_enabled: Mapped[bool] = mapped_column(server_default="true")


class Import(CreatedAt, Deletable, Base):
    __tablename__ = "imports"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    filename: Mapped[str] = mapped_column(String(255))
    total_records: Mapped[int] = mapped_column(server_default="0")
    processed_records: Mapped[int] = mapped_column(server_default="0")
    failed_records: Mapped[int] = mapped_column(server_default="0")
    duplicate_records: Mapped[int] = mapped_column(server_default="0")
    status: Mapped[ImportStatus] = mapped_column(
        enum_column(ImportStatus, "status"), server_default=ImportStatus.PENDING.value
    )
    # A CSV file, or the emails from the mailbox. All emails go into one import.
    source: Mapped[ImportSource] = mapped_column(
        enum_column(ImportSource, "source"), server_default=ImportSource.CSV.value
    )

    requests: Mapped[list[CustomerRequest]] = relationship(
        back_populates="import_", cascade="all, delete-orphan", passive_deletes=True
    )


class CustomerRequest(CreatedAt, Deletable, Base):
    """A customer message. Category and priority are the current values a person can edit;
    what the AI originally suggested stays in `ai_analyses`."""

    __tablename__ = "requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    import_id: Mapped[int] = mapped_column(ForeignKey("imports.id", ondelete="CASCADE"), index=True)
    external_id: Mapped[str | None] = mapped_column(String(255))
    customer_message: Mapped[str] = mapped_column(Text)
    # SHA-256 of the normalized message, for duplicate detection and reusing analyses.
    content_hash: Mapped[str] = mapped_column(String(64), index=True)
    category: Mapped[Category | None] = mapped_column(enum_column(Category, "category"), index=True)
    priority: Mapped[Priority | None] = mapped_column(enum_column(Priority, "priority"), index=True)
    # Whether a person chose the value, so that a new analysis doesn't replace it.
    category_confirmed: Mapped[bool] = mapped_column(server_default="false")
    priority_confirmed: Mapped[bool] = mapped_column(server_default="false")
    status: Mapped[RequestStatus] = mapped_column(
        enum_column(RequestStatus, "status"),
        server_default=RequestStatus.NEW.value,
        index=True,
    )
    # When the customer sent the message. `created_at` is when it was imported.
    submitted_at: Mapped[datetime | None] = mapped_column(index=True)
    analysis_status: Mapped[AnalysisStatus] = mapped_column(
        enum_column(AnalysisStatus, "analysis_status"),
        server_default=AnalysisStatus.PENDING.value,
        index=True,
    )
    # Only for emails: who sent it, and its Message-ID header, which tells duplicates apart.
    # The sender is shown to people but never sent to the AI.
    sender: Mapped[str | None] = mapped_column(String(320))
    email_id: Mapped[str | None] = mapped_column(String(255), index=True)

    import_: Mapped[Import] = relationship(back_populates="requests")
    analyses: Mapped[list[AIAnalysis]] = relationship(
        back_populates="request", cascade="all, delete-orphan", passive_deletes=True
    )
    notes: Mapped[list[RequestNote]] = relationship(
        back_populates="request", cascade="all, delete-orphan", passive_deletes=True
    )


class RequestNote(CreatedAt, Base):
    __tablename__ = "request_notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(
        ForeignKey("requests.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    content: Mapped[str] = mapped_column(Text)

    request: Mapped[CustomerRequest] = relationship(back_populates="notes")


class AIAnalysis(CreatedAt, Base):
    """One AI result. Re-analysis adds a row, so earlier results remain as history."""

    __tablename__ = "ai_analyses"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(
        ForeignKey("requests.id", ondelete="CASCADE"), index=True
    )
    model_name: Mapped[str] = mapped_column(String(100))
    category: Mapped[Category] = mapped_column(enum_column(Category, "category"))
    priority: Mapped[Priority] = mapped_column(enum_column(Priority, "priority"))
    sentiment: Mapped[Sentiment] = mapped_column(enum_column(Sentiment, "sentiment"))
    summary: Mapped[str] = mapped_column(Text)
    suggested_action: Mapped[str] = mapped_column(Text)
    confidence_level: Mapped[ConfidenceLevel] = mapped_column(
        enum_column(ConfidenceLevel, "confidence_level")
    )
    reasoning: Mapped[str] = mapped_column(Text)
    requires_human_review: Mapped[bool]
    # A code such as "pl", or "und" if the language can't be told. Both are empty for results from
    # before languages were added, and there is no translation for English messages.
    language: Mapped[str | None] = mapped_column(String(3))
    translation: Mapped[str | None] = mapped_column(Text)
    raw_response: Mapped[dict[str, Any]] = mapped_column(JSONB)
    review_status: Mapped[ReviewStatus] = mapped_column(
        enum_column(ReviewStatus, "review_status"), server_default=ReviewStatus.PENDING.value
    )
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    reviewed_at: Mapped[datetime | None]
    # Whether a correction of this result may be an example. See `app/services/learning.py`.
    use_as_example: Mapped[bool] = mapped_column(server_default="true")
    # How many examples the AI got for this result.
    example_count: Mapped[int] = mapped_column(server_default="0")

    request: Mapped[CustomerRequest] = relationship(back_populates="analyses")


class BusinessReport(CreatedAt, Deletable, Base):
    __tablename__ = "business_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    import_id: Mapped[int] = mapped_column(ForeignKey("imports.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(255))
    executive_summary: Mapped[str] = mapped_column(Text)
    # The written sections. Markdown and PDF files are made from this when downloaded.
    report_content: Mapped[dict[str, Any]] = mapped_column(JSONB)
    # The Python-calculated figures the report was written from.
    statistics: Mapped[dict[str, Any]] = mapped_column(JSONB)

    actions: Mapped[list[ActionItem]] = relationship(
        back_populates="report",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ActionItem.id",
    )


class ActionItem(CreatedAt, Base):
    """A task in the Business Action Center."""

    __tablename__ = "action_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(
        ForeignKey("business_reports.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
    priority: Mapped[Priority] = mapped_column(enum_column(Priority, "priority"))
    source_data: Mapped[dict[str, Any]] = mapped_column(JSONB)
    suggested_next_step: Mapped[str] = mapped_column(Text)
    approval_status: Mapped[ApprovalStatus] = mapped_column(
        enum_column(ApprovalStatus, "approval_status"),
        server_default=ApprovalStatus.PENDING.value,
    )

    report: Mapped[BusinessReport] = relationship(back_populates="actions")


class AuditLog(CreatedAt, Deletable, Base):
    """Who changed what. Rows point at a record by type and id rather than by foreign key,
    so the log survives deletion and can cover requests, reports and actions alike."""

    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_logs_entity", "entity_type", "entity_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    entity_type: Mapped[str] = mapped_column(String(50))
    entity_id: Mapped[int]
    action: Mapped[str] = mapped_column(String(100))
    old_value: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    new_value: Mapped[dict[str, Any] | None] = mapped_column(JSONB)


class Mailbox(Base):
    """The email address whose inbox is checked for requests. The password is in `.env`."""

    __tablename__ = "mailboxes"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    address: Mapped[str | None] = mapped_column(String(320))
    # The IMAP server. When empty, it is guessed from the address.
    server: Mapped[str | None] = mapped_column(String(255))
    # Only emails whose subject starts with this become requests. Case doesn't matter.
    subject_prefix: Mapped[str] = mapped_column(String(50), server_default="!ops")
    check_automatically: Mapped[bool] = mapped_column(server_default="false")
    check_interval_minutes: Mapped[int] = mapped_column(server_default="5")
    analyze_automatically: Mapped[bool] = mapped_column(server_default="false")
    # Where the last check stopped, so each email is looked at once. IMAP numbers emails with
    # UIDs, which stay valid for as long as the server's UIDVALIDITY stays the same.
    uid_validity: Mapped[int | None] = mapped_column(BigInteger)
    last_uid: Mapped[int | None] = mapped_column(BigInteger)
    last_checked_at: Mapped[datetime | None]
    # Why the last check failed, in words for the user. Empty if it worked.
    last_error: Mapped[str | None] = mapped_column(Text)
