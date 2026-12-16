import re
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

_ADDRESS = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
_SERVER = re.compile(
    r"[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?(\.[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?)+"
)


def _address(value: str | None) -> str | None:
    value = (value or "").strip()
    if not value:
        return None
    if not _ADDRESS.fullmatch(value):
        raise ValueError("Enter an email address such as ops@example.com.")
    return value


def _server(value: str | None) -> str | None:
    value = (value or "").strip().lower()
    if not value:
        return None
    if not _SERVER.fullmatch(value):
        raise ValueError("Enter a server name such as imap.example.com.")
    return value


def _prefix(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("The subject prefix can't be empty.")
    return value


class MailboxRead(BaseModel):
    address: str | None
    # As saved. Empty means the suggested one is used.
    server: str | None
    suggested_server: str | None
    subject_prefix: str
    check_automatically: bool
    check_interval_minutes: int
    analyze_automatically: bool
    # Whether MAILBOX_PASSWORD is in .env. The password itself never leaves the backend.
    password_set: bool
    gemini_configured: bool
    last_checked_at: datetime | None
    last_error: str | None


class MailboxUpdate(BaseModel):
    """Only the fields that are given change."""

    address: Annotated[str | None, Field(max_length=320), AfterValidator(_address)] = None
    server: Annotated[str | None, Field(max_length=255), AfterValidator(_server)] = None
    subject_prefix: Annotated[str, Field(max_length=50), AfterValidator(_prefix)] = "!ops"
    check_automatically: bool = False
    check_interval_minutes: int = Field(default=5, ge=1, le=1440)
    analyze_automatically: bool = False


class MailCheckResult(BaseModel):
    imported: int
    duplicates: int
    # Emails with neither a subject nor text.
    skipped: int
    # Whether more emails wait for the next check.
    more: bool
    analysis_started: bool
    mailbox: MailboxRead
