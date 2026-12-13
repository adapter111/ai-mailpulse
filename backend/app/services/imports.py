from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CustomerRequest, Import, User
from app.models.enums import ImportStatus
from app.schemas.imports import ColumnMapping, ImportCheck, ImportPreview, RowIssue
from app.services.bin import live_request
from app.services.csv_import import (
    CheckedRows,
    CsvError,
    ParsedCsv,
    Row,
    check_rows,
    parse_csv,
    suggest_mapping,
)

SAMPLE_ROWS = 5
MAX_ISSUES = 20
HISTORY_LIMIT = 50


@dataclass
class ImportPlan:
    new: list[Row]
    duplicates: list[Row]
    checked: CheckedRows


def preview_import(
    session: Session, user: User, filename: str, content: bytes, mapping: ColumnMapping | None
) -> ImportPreview:
    """Describe the file and what importing it would do. Uses a suggested mapping if none given."""
    parsed = parse_csv(content)
    columns = parsed.data.columns.tolist()
    mapping = mapping or suggest_mapping(columns)
    check = None
    if mapping.customer_message:
        check = _describe(_plan(session, user, parsed, mapping))
    return ImportPreview(
        filename=filename,
        total_rows=len(parsed.data),
        columns=columns,
        sample_rows=parsed.data.head(SAMPLE_ROWS).to_numpy().tolist(),
        missing_values={column: int((parsed.data[column] == "").sum()) for column in columns},
        mapping=mapping,
        check=check,
    )


def create_import(
    session: Session, user: User, filename: str, content: bytes, mapping: ColumnMapping
) -> Import:
    parsed = parse_csv(content)
    # One import at a time per user, so simultaneous uploads can't both add the same rows.
    session.execute(select(User.id).where(User.id == user.id).with_for_update())
    plan = _plan(session, user, parsed, mapping)
    if not plan.new:
        raise CsvError("There are no new requests to import from this file.")

    import_ = Import(
        user_id=user.id,
        filename=filename,
        total_records=len(parsed.data),
        processed_records=len(plan.new),
        failed_records=len(plan.checked.failures),
        duplicate_records=len(plan.duplicates),
        status=ImportStatus.COMPLETED,
    )
    import_.requests = [
        CustomerRequest(
            external_id=row.external_id,
            customer_message=row.customer_message,
            content_hash=row.content_hash,
            submitted_at=row.submitted_at,
        )
        for row in plan.new
    ]
    session.add(import_)
    session.commit()
    return import_


def list_imports(session: Session, user: User) -> list[Import]:
    query = (
        select(Import)
        .where(Import.user_id == user.id, Import.deleted_at.is_(None))
        .order_by(Import.id.desc())
        .limit(HISTORY_LIMIT)
    )
    return list(session.scalars(query))


def _plan(session: Session, user: User, parsed: ParsedCsv, mapping: ColumnMapping) -> ImportPlan:
    checked = check_rows(parsed, mapping)
    seen = _existing_keys(session, user, checked.valid)
    new, duplicates = [], []
    for row in checked.valid:
        if row.duplicate_key in seen:
            duplicates.append(row)
        else:
            seen.add(row.duplicate_key)
            new.append(row)
    return ImportPlan(new=new, duplicates=duplicates, checked=checked)


def _existing_keys(session: Session, user: User, rows: list[Row]) -> set[tuple]:
    """Keys of already imported requests that share a message with any of these rows."""
    existing = session.execute(
        select(
            CustomerRequest.external_id,
            CustomerRequest.submitted_at,
            CustomerRequest.content_hash,
        )
        .join(Import)
        .where(
            Import.user_id == user.id,
            # A deleted file can be imported again.
            live_request,
            CustomerRequest.content_hash.in_({row.content_hash for row in rows}),
        )
    )
    return {
        Row(
            line=0,
            customer_message="",
            content_hash=content_hash,
            external_id=external_id,
            submitted_at=submitted_at,
        ).duplicate_key
        for external_id, submitted_at, content_hash in existing
    }


def _describe(plan: ImportPlan) -> ImportCheck:
    issues = [
        *(RowIssue(line=line, reason=reason) for line, reason in plan.checked.failures),
        *(
            RowIssue(line=line, reason="The date can't be read, so it will be left empty.")
            for line in plan.checked.unreadable_dates
        ),
        *(
            RowIssue(line=row.line, reason="Duplicate of another request; it will be skipped.")
            for row in plan.duplicates
        ),
    ]
    return ImportCheck(
        ready=len(plan.new),
        duplicates=len(plan.duplicates),
        failed=len(plan.checked.failures),
        unreadable_dates=len(plan.checked.unreadable_dates),
        issues=sorted(issues, key=lambda issue: issue.line)[:MAX_ISSUES],
    )
