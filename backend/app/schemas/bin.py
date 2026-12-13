from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel

from app.schemas.audit import AuditListItem


class BinKind(StrEnum):
    IMPORT = "import"
    REQUEST = "request"
    REPORT = "report"
    LOG = "log"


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
