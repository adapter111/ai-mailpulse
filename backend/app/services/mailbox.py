"""The mailbox: its settings, and checking it for emails that become requests."""

import asyncio
import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from threading import Lock

from sqlalchemy import or_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_engine
from app.models import CustomerRequest, Import, Mailbox, User
from app.models.enums import AnalysisStatus, ImportSource, ImportStatus
from app.schemas.audit import EntityType
from app.schemas.mailbox import MailboxRead, MailboxUpdate, MailCheckResult
from app.services import audit
from app.services.analysis import AlreadyRunning, AnalysisRunner, SessionFactory
from app.services.analysis import runner as analysis_runner
from app.services.bin import live_request
from app.services.csv_import import MAX_MESSAGE_LENGTH, hash_message
from app.services.gemini import Classifier, GeminiClient
from app.services.mail_reader import (
    Email,
    ImapReader,
    MailError,
    MailReader,
    Position,
    guess_server,
)

logger = logging.getLogger(__name__)

TICK_SECONDS = 60

# One check at a time, so the timer and the button can't import the same emails twice.
_checking = Lock()


class CheckRunning(Exception):
    pass


class NotReady(Exception):
    """The mailbox can't be checked yet. The message is shown to the user."""


@dataclass
class Analysis:
    """What is needed to analyze new emails right away."""

    classifier: Classifier | None
    runner: AnalysisRunner
    session_factory: SessionFactory


def get_mailbox(session: Session, user: User) -> Mailbox:
    mailbox = session.get(Mailbox, user.id)
    if mailbox is None:
        mailbox = Mailbox(user_id=user.id)
        session.add(mailbox)
        session.flush()
        session.refresh(mailbox)
    return mailbox


def describe(mailbox: Mailbox, settings: Settings) -> MailboxRead:
    return MailboxRead(
        address=mailbox.address,
        server=mailbox.server,
        suggested_server=guess_server(mailbox.address) if mailbox.address else None,
        subject_prefix=mailbox.subject_prefix,
        check_automatically=mailbox.check_automatically,
        check_interval_minutes=mailbox.check_interval_minutes,
        analyze_automatically=mailbox.analyze_automatically,
        password_set=settings.mailbox_configured,
        gemini_configured=settings.gemini_configured,
        last_checked_at=mailbox.last_checked_at,
        last_error=mailbox.last_error,
    )


def read_settings(session: Session, user: User, settings: Settings) -> MailboxRead:
    mailbox = get_mailbox(session, user)
    session.commit()
    return describe(mailbox, settings)


def update_settings(
    session: Session, user: User, settings: Settings, update: MailboxUpdate
) -> MailboxRead:
    mailbox = session.scalar(
        select(Mailbox).where(Mailbox.user_id == user.id).with_for_update()
    ) or get_mailbox(session, user)
    changes = update.model_dump(exclude_unset=True)
    if {"address", "server"} & changes.keys() and (
        changes.get("address", mailbox.address) != mailbox.address
        or changes.get("server", mailbox.server) != mailbox.server
    ):
        # Another mailbox: start again as on the first check.
        mailbox.uid_validity = mailbox.last_uid = None
        mailbox.last_error = None
    for field, value in changes.items():
        setattr(mailbox, field, value)
    session.commit()
    return describe(mailbox, settings)


def check(
    session: Session, user: User, settings: Settings, reader: MailReader, analysis: Analysis
) -> MailCheckResult:
    """Import new emails whose subject starts with the prefix. Raises CheckRunning if another
    check isn't finished, NotReady if something must be set first, and MailError if the
    mailbox couldn't be read. The error is saved for the Email page too."""
    if not _checking.acquire(blocking=False):
        raise CheckRunning
    try:
        return _check(session, user, settings, reader, analysis)
    finally:
        _checking.release()


def _check(
    session: Session, user: User, settings: Settings, reader: MailReader, analysis: Analysis
) -> MailCheckResult:
    mailbox = get_mailbox(session, user)
    address, prefix = mailbox.address, mailbox.subject_prefix
    if not address:
        raise NotReady("Add an email address first.")
    server = mailbox.server or guess_server(address)
    position = (
        Position(mailbox.uid_validity, mailbox.last_uid)
        if mailbox.uid_validity is not None and mailbox.last_uid is not None
        else None
    )
    password = settings.mailbox_password.get_secret_value()
    # Don't keep a database transaction open while waiting for the mail server.
    session.commit()

    if not password:
        error = MailError("Add MAILBOX_PASSWORD to .env in the project folder, then restart.")
        _save_error(session, user, error)
        raise error
    try:
        result = reader.fetch(server, address, password, prefix, position)
    except MailError as error:
        _save_error(session, user, error)
        raise

    mailbox = session.scalars(
        select(Mailbox).where(Mailbox.user_id == user.id).with_for_update()
    ).one()
    # Someone may have changed the mailbox meanwhile. Then the position belongs to the old one.
    if (mailbox.address, mailbox.server or guess_server(mailbox.address or "")) == (
        address,
        server,
    ) and result.position:
        mailbox.uid_validity = result.position.uid_validity
        mailbox.last_uid = result.position.last_uid
    mailbox.last_checked_at = datetime.now(UTC)
    mailbox.last_error = None
    imported, duplicates, skipped, import_id = _save_emails(session, user, address, result.emails)
    session.commit()

    started = False
    if import_id and mailbox.analyze_automatically:
        started = _start_analysis(session, import_id, analysis)
    return MailCheckResult(
        imported=imported,
        duplicates=duplicates,
        skipped=skipped,
        more=result.more,
        analysis_started=started,
        mailbox=describe(mailbox, settings),
    )


def _save_error(session: Session, user: User, error: MailError) -> None:
    mailbox = get_mailbox(session, user)
    mailbox.last_checked_at = datetime.now(UTC)
    mailbox.last_error = str(error)
    session.commit()


def _save_emails(
    session: Session, user: User, address: str, emails: list[Email]
) -> tuple[int, int, int, int | None]:
    """Save new emails as requests. Returns how many were imported, duplicates and skipped,
    and the email import's ID."""
    # One import at a time per user, as for CSV files.
    session.execute(select(User.id).where(User.id == user.id).with_for_update())
    import_ = session.scalar(
        select(Import)
        .where(
            Import.user_id == user.id,
            Import.source == ImportSource.EMAIL,
            Import.deleted_at.is_(None),
        )
        .order_by(Import.id.desc())
        .limit(1)
    )
    if not emails:
        return 0, 0, 0, import_.id if import_ else None

    if import_ is None:
        import_ = Import(
            user_id=user.id,
            filename=f"Email: {address}"[:255],
            source=ImportSource.EMAIL,
            status=ImportStatus.COMPLETED,
            total_records=0,
            processed_records=0,
            failed_records=0,
            duplicate_records=0,
        )
        session.add(import_)
        session.flush()

    seen = _existing(session, user, emails)
    new, duplicates, skipped = [], 0, 0
    for email in emails:
        message = email.text[:MAX_MESSAGE_LENGTH].strip()
        if not message:
            skipped += 1
            continue
        content_hash = hash_message(message)
        key = email.email_id or (email.sent_at, content_hash)
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        new.append(
            CustomerRequest(
                import_id=import_.id,
                customer_message=message,
                content_hash=content_hash,
                submitted_at=email.sent_at,
                sender=email.sender,
                email_id=email.email_id,
            )
        )

    import_.total_records += len(emails)
    import_.processed_records += len(new)
    import_.duplicate_records += duplicates
    import_.failed_records += skipped
    session.add_all(new)
    if new:
        audit.record(
            session,
            user.id,
            EntityType.IMPORT,
            import_.id,
            "emails_imported",
            new={"count": len(new)},
        )
    return len(new), duplicates, skipped, import_.id


def _existing(session: Session, user: User, emails: list[Email]) -> set:
    """Keys of emails that are already requests: the Message-ID, or the date and text."""
    ids = {email.email_id for email in emails if email.email_id}
    hashes = {hash_message(email.text[:MAX_MESSAGE_LENGTH].strip()) for email in emails}
    rows = session.execute(
        select(CustomerRequest.email_id, CustomerRequest.submitted_at, CustomerRequest.content_hash)
        .join(Import)
        .where(
            Import.user_id == user.id,
            live_request,
            or_(CustomerRequest.email_id.in_(ids), CustomerRequest.content_hash.in_(hashes)),
        )
    )
    return {
        email_id or (submitted_at, content_hash) for email_id, submitted_at, content_hash in rows
    }


def _start_analysis(session: Session, import_id: int, analysis: Analysis) -> bool:
    """Analyze the email requests that wait. Earlier failures are left for the Requests page."""
    if analysis.classifier is None:
        return False
    request_ids = list(
        session.scalars(
            select(CustomerRequest.id)
            .join(Import)
            .where(
                CustomerRequest.import_id == import_id,
                live_request,
                CustomerRequest.analysis_status == AnalysisStatus.PENDING,
            )
            .order_by(CustomerRequest.id)
        )
    )
    session.commit()
    if not request_ids:
        return False
    try:
        analysis.runner.start(analysis.session_factory, analysis.classifier, request_ids)
    except AlreadyRunning:
        # They stay waiting, and the next check tries again.
        return False
    return True


async def check_regularly() -> None:
    """Checks every mailbox that is due, for as long as the backend runs."""
    while True:
        try:
            await asyncio.to_thread(_check_due)
        except SQLAlchemyError:
            # The database may be stopped, or its tables not up to date yet. Try again later.
            logger.warning("The mailbox couldn't be checked. Trying again later.")
        await asyncio.sleep(TICK_SECONDS)


def _check_due() -> None:
    settings = get_settings()
    now = datetime.now(UTC)
    with Session(get_engine()) as session:
        due = [
            mailbox.user_id
            for mailbox in session.scalars(
                select(Mailbox).where(Mailbox.check_automatically, Mailbox.address.is_not(None))
            )
            if mailbox.last_checked_at is None
            or mailbox.last_checked_at <= now - timedelta(minutes=mailbox.check_interval_minutes)
        ]
        for user_id in due:
            user = session.get(User, user_id)
            if user is None:
                continue
            analysis = Analysis(
                classifier=GeminiClient(settings) if settings.gemini_configured else None,
                runner=analysis_runner,
                session_factory=lambda: Session(get_engine()),
            )
            try:
                result = check(session, user, settings, ImapReader(), analysis)
            except MailError, NotReady, CheckRunning:
                # Saved for the Email page, or the button is checking at the moment.
                continue
            if result.imported:
                logger.info("Imported %s emails", result.imported)
