from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict


class EntityType(StrEnum):
    REQUEST = "request"
    REPORT = "report"
    ACTION = "action"


class AuditEntry(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    action: str
    old_value: dict[str, Any] | None
    new_value: dict[str, Any] | None
    created_at: datetime


class AuditListItem(AuditEntry):
    entity_type: EntityType
    entity_id: int
    # What the record is called now. Empty if it was deleted or has no name.
    entity_name: str | None


class AuditPage(BaseModel):
    items: list[AuditListItem]
    total: int
    page: int
    pages: int
