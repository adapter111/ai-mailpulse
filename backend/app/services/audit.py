"""Records who changed what, and reads it back."""

from collections.abc import Sequence
from math import ceil
from typing import Any

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.models import ActionItem, AuditLog, BusinessReport, CustomerRequest, Import, User
from app.schemas.audit import AuditEntry, AuditListItem, AuditPage, EntityType
from app.schemas.bin import MAX_SELECTED

PAGE_SIZE = 50
RECORD_LIMIT = 100

# For each type of record: its ID, its name and whether it isn't in the bin.
_RECORDS = {
    EntityType.IMPORT: select(Import.id, Import.filename, Import.deleted_at.is_(None)),
    EntityType.REQUEST: select(
        CustomerRequest.id,
        CustomerRequest.external_id,
        and_(CustomerRequest.deleted_at.is_(None), Import.deleted_at.is_(None)),
    ).join(Import),
    EntityType.REPORT: select(
        BusinessReport.id,
        BusinessReport.title,
        and_(BusinessReport.deleted_at.is_(None), Import.deleted_at.is_(None)),
    ).join(Import),
    EntityType.ACTION: select(
        ActionItem.id,
        ActionItem.title,
        and_(BusinessReport.deleted_at.is_(None), Import.deleted_at.is_(None)),
    )
    .join(BusinessReport)
    .join(Import),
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
    conditions = _conditions(user, entity_type)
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

    return AuditPage(items=describe(session, entries), total=total, page=page, pages=pages)


def list_ids(session: Session, user: User, entity_type: EntityType | None) -> list[int]:
    """All of the user's entries, so they can be selected at once."""
    return list(
        session.scalars(
            select(AuditLog.id)
            .where(*_conditions(user, entity_type))
            .order_by(AuditLog.id.desc())
            .limit(MAX_SELECTED)
        )
    )


def _conditions(user: User, entity_type: EntityType | None) -> list:
    conditions = [AuditLog.user_id == user.id, AuditLog.deleted_at.is_(None)]
    if entity_type:
        conditions.append(AuditLog.entity_type == entity_type)
    return conditions


def describe(session: Session, entries: Sequence[AuditLog]) -> list[AuditListItem]:
    """Add the name of the record that each entry is about."""
    found: dict[tuple[str, int], tuple[str | None, bool]] = {}
    for kind, query in _RECORDS.items():
        if ids := {entry.entity_id for entry in entries if entry.entity_type == kind}:
            rows = session.execute(query.where(query.selected_columns[0].in_(ids)))
            found |= {(kind, record_id): (name, exists) for record_id, name, exists in rows}
    items = []
    for entry in entries:
        name, exists = found.get((entry.entity_type, entry.entity_id), (None, False))
        items.append(
            AuditListItem(
                **AuditEntry.model_validate(entry).model_dump(),
                entity_type=entry.entity_type,
                entity_id=entry.entity_id,
                entity_name=name,
                entity_exists=exists,
            )
        )
    return items


def get_history(session: Session, entity_type: EntityType, entity_id: int) -> list[AuditEntry]:
    """The latest entries about one record, newest first."""
    entries = session.scalars(
        select(AuditLog)
        .where(
            AuditLog.entity_type == entity_type,
            AuditLog.entity_id == entity_id,
            AuditLog.deleted_at.is_(None),
        )
        .order_by(AuditLog.id.desc())
        .limit(RECORD_LIMIT)
    )
    return [AuditEntry.model_validate(entry) for entry in entries]
