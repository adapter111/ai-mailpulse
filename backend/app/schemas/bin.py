from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field

from app.schemas.audit import AuditListItem

# How many records can be selected and changed at once.
MAX_SELECTED = 10_000


class BinKind(StrEnum):
    IMPORT = "import"
    REQUEST = "request"
    REPORT = "report"
    LOG = "log"


class BinAction(StrEnum):
    DELETE = "delete"
    RESTORE = "restore"
    DELETE_FOR_GOOD = "delete_for_good"


class BinTarget(BaseModel):
    kind: BinKind
    id: int = Field(gt=0, le=2**31 - 1)


class BinChange(BaseModel):
    action: BinAction
    items: list[BinTarget] = Field(min_length=1, max_length=MAX_SELECTED)


class BinChangeResult(BaseModel):
    changed: int


class BinItem(BaseModel):
    kind: BinKind
    id: int
    # File name, request ID or message, or report title. Empty for log entries.
    name: str | None
    # The deleted log entry, if it is one.
    entry: AuditListItem | None
    deleted_at: datetime
    # When it is deleted for good.
    expires_at: datetime
