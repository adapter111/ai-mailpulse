"""Records who changed what, and reads it back."""

from math import ceil
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import ActionItem, AuditLog, BusinessReport, CustomerRequest, User
from app.schemas.audit import AuditEntry, AuditListItem, AuditPage, EntityType

PAGE_SIZE = 50
RECORD_LIMIT = 100

_NAMES = {
    EntityType.REQUEST: (CustomerRequest.id, CustomerRequest.external_id),
    EntityType.REPORT: (BusinessReport.id, BusinessReport.title),
    EntityType.ACTION: (ActionItem.id, ActionItem.title),
}


def record(
    session: Session,
    user_id: int,
    entity_type: EntityType,
    entity_id: int,
    action: str,
    old: dict[str, Any] | None = None,
    new: dict[str, Any] | None = None,
) -> None:
    """Add an entry. It is saved when the caller commits, together with the change itself."""
    session.add(
        AuditLog(
            user_id=user_id,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            old_value=old,
            new_value=new,
        )
    )


def list_entries(
    session: Session, user: User, entity_type: EntityType | None, page: int
) -> AuditPage:
    """One page of the user's entries, newest first. Past the end, the last page."""
    conditions = [AuditLog.user_id == user.id]
    if entity_type:
        conditions.append(AuditLog.entity_type == entity_type)
    total = session.scalar(select(func.count()).select_from(AuditLog).where(*conditions))
    pages = max(1, ceil(total / PAGE_SIZE))
    page = min(page, pages)
    entries = session.scalars(
        select(AuditLog)
        .where(*conditions)
        .order_by(AuditLog.id.desc())
        .limit(PAGE_SIZE)
        .offset((page - 1) * PAGE_SIZE)
    ).all()

    names: dict[tuple[str, int], str | None] = {}
    for kind, (id_column, name_column) in _NAMES.items():
        if ids := {entry.entity_id for entry in entries if entry.entity_type == kind}:
            rows = session.execute(select(id_column, name_column).where(id_column.in_(ids)))
            names |= {(kind, record_id): name for record_id, name in rows}
    return AuditPage(
        items=[
            AuditListItem(
                **AuditEntry.model_validate(entry).model_dump(),
                entity_type=entry.entity_type,
                entity_id=entry.entity_id,
                entity_name=names.get((entry.entity_type, entry.entity_id)),
            )
            for entry in entries
        ],
        total=total,
        page=page,
        pages=pages,
    )


def get_history(session: Session, entity_type: EntityType, entity_id: int) -> list[AuditEntry]:
    """The latest entries about one record, newest first."""
    entries = session.scalars(
        select(AuditLog)
        .where(AuditLog.entity_type == entity_type, AuditLog.entity_id == entity_id)
        .order_by(AuditLog.id.desc())
        .limit(RECORD_LIMIT)
    )
    return [AuditEntry.model_validate(entry) for entry in entries]
