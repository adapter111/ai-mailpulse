"""Deleted imports, requests, reports and log entries. They can be restored for one day.

Deleting an import hides its requests and reports too. They aren't marked themselves, so
restoring the import brings back exactly what it held before.
"""

import asyncio
import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import Select, and_, delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_engine
from app.models import AuditLog, BusinessReport, CustomerRequest, Import, User
from app.schemas.audit import EntityType
from app.schemas.bin import BinItem, BinKind
from app.services import audit

logger = logging.getLogger(__name__)

KEEP_FOR = timedelta(days=1)
PURGE_INTERVAL_SECONDS = 600
LIST_LIMIT = 500

_MODELS = {
    BinKind.IMPORT: Import,
    BinKind.REQUEST: CustomerRequest,
    BinKind.REPORT: BusinessReport,
    BinKind.LOG: AuditLog,
}

# Conditions for records that aren't in the bin. Both need a join with `Import`.
live_request = and_(CustomerRequest.deleted_at.is_(None), Import.deleted_at.is_(None))
live_report = and_(BusinessReport.deleted_at.is_(None), Import.deleted_at.is_(None))


def move_to_bin(session: Session, user: User, kind: BinKind, record_id: int) -> bool:
    """Returns False if there is no such record, or it is already in the bin."""
    model = _MODELS[kind]
    record = _lock(session, model, _owned(kind, user).where(model.deleted_at.is_(None)), record_id)
    if record is None:
        return False
    record.deleted_at = datetime.now(UTC)
    _log(session, user, kind, record_id, "deleted")
    session.commit()
    return True


def restore(session: Session, user: User, kind: BinKind, record_id: int) -> bool:
    """Returns False if the record isn't in the bin, or its day is over."""
    record = _lock(session, _MODELS[kind], _in_bin(kind, user), record_id)
    if record is None:
        return False
    record.deleted_at = None
    _log(session, user, kind, record_id, "restored")
    session.commit()
    return True


def delete_for_good(session: Session, user: User, kind: BinKind, record_id: int) -> bool:
    """Returns False if the record isn't in the bin. Only what is in the bin can be deleted."""
    model = _MODELS[kind]
    if _lock(session, model, _in_bin(kind, user), record_id) is None:
        return False
    # The database also deletes what belongs to it, such as notes and analyses.
    session.execute(delete(model).where(model.id == record_id))
    _log(session, user, kind, record_id, "deleted_for_good")
    session.commit()
    return True


def list_items(session: Session, user: User) -> list[BinItem]:
    """What can be restored, most recently deleted first."""
    records = [
        (kind, record)
        for kind, model in _MODELS.items()
        for record in session.scalars(
            _in_bin(kind, user).order_by(model.deleted_at.desc(), model.id).limit(LIST_LIMIT)
        )
    ]
    entries = audit.describe(session, [item for kind, item in records if kind == BinKind.LOG])
    by_id = {entry.id: entry for entry in entries}
    items = [
        BinItem(
            kind=kind,
            id=record.id,
            name=_get_name(record),
            entry=by_id[record.id] if kind == BinKind.LOG else None,
            deleted_at=record.deleted_at,
            expires_at=record.deleted_at + KEEP_FOR,
        )
        for kind, record in records
    ]
    return sorted(items, key=lambda item: item.deleted_at, reverse=True)


def purge(session: Session) -> int:
    """Delete everything whose day is over, for good. Returns how many records were due."""
    cutoff = datetime.now(UTC) - KEEP_FOR
    # The database also deletes what belongs to them, such as notes and analyses.
    count = sum(
        session.execute(delete(model).where(model.deleted_at <= cutoff)).rowcount
        for model in _MODELS.values()
    )
    session.commit()
    return count


async def purge_regularly() -> None:
    """Runs for as long as the backend does."""
    while True:
        try:
            if count := await asyncio.to_thread(_purge_once):
                logger.info("Deleted %s expired records from the bin", count)
        except SQLAlchemyError:
            # The database may be stopped, or its tables not up to date yet. Try again later.
            logger.warning("The bin couldn't be emptied. Trying again later.")
        await asyncio.sleep(PURGE_INTERVAL_SECONDS)


def _purge_once() -> int:
    with Session(get_engine()) as session:
        return purge(session)


def _owned(kind: BinKind, user: User) -> Select:
    """The user's records. Leaves out what is hidden because its import is in the bin."""
    if kind == BinKind.IMPORT:
        return select(Import).where(Import.user_id == user.id)
    if kind == BinKind.LOG:
        return select(AuditLog).where(AuditLog.user_id == user.id)
    model = _MODELS[kind]
    return (
        select(model)
        .join(Import, model.import_id == Import.id)
        .where(Import.user_id == user.id, Import.deleted_at.is_(None))
    )


def _in_bin(kind: BinKind, user: User) -> Select:
    return _owned(kind, user).where(_MODELS[kind].deleted_at > datetime.now(UTC) - KEEP_FOR)


def _lock(session: Session, model: type, query: Select, record_id: int):
    return session.scalar(
        query.where(model.id == record_id)
        .with_for_update(of=model)
        .execution_options(populate_existing=True)
    )


def _log(session: Session, user: User, kind: BinKind, record_id: int, action: str) -> None:
    # An entry about every deleted entry would mean the log could never be cleaned up.
    if kind != BinKind.LOG:
        audit.record(session, user.id, EntityType(kind.value), record_id, action)


def _get_name(record: Import | CustomerRequest | BusinessReport | AuditLog) -> str | None:
    match record:
        case Import():
            return record.filename
        case CustomerRequest():
            return record.external_id or record.customer_message[:100]
        case BusinessReport():
            return record.title
    return None
