from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import ImportSource, ImportStatus


class ColumnMapping(BaseModel):
    """Which CSV column fills each field."""

    customer_message: str | None = None
    external_id: str | None = None
    submitted_at: str | None = None


class RowIssue(BaseModel):
    line: int
    reason: str


class ImportCheck(BaseModel):
    """What importing the file with a given mapping would do."""

    ready: int
    duplicates: int
    failed: int
    unreadable_dates: int
    # The first few problems only; the counts above cover every row.
    issues: list[RowIssue]


class ImportPreview(BaseModel):
    filename: str
    total_rows: int
    columns: list[str]
    sample_rows: list[list[str]]
    missing_values: dict[str, int]
    mapping: ColumnMapping
    # Empty until a message column is chosen.
    check: ImportCheck | None


class ImportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    total_records: int
    processed_records: int
    failed_records: int
    duplicate_records: int
    status: ImportStatus
    source: ImportSource
    created_at: datetime
