from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.analysis import RunnerDep, get_optional_client, get_session_factory
from app.api.dependencies import CurrentUser, SessionDep, SettingsDep
from app.schemas.mailbox import MailboxRead, MailboxUpdate, MailCheckResult
from app.services import mailbox
from app.services.analysis import SessionFactory
from app.services.gemini import Classifier
from app.services.mail_reader import ImapReader, MailError, MailReader

router = APIRouter(prefix="/mailbox", tags=["mailbox"])


def get_reader() -> MailReader:
    return ImapReader()


@router.get("")
def get_mailbox(session: SessionDep, user: CurrentUser, settings: SettingsDep) -> MailboxRead:
    """The address that is checked for emails, and how the last check went."""
    return mailbox.read_settings(session, user, settings)


@router.patch("")
def update_mailbox(
    body: MailboxUpdate, session: SessionDep, user: CurrentUser, settings: SettingsDep
) -> MailboxRead:
    return mailbox.update_settings(session, user, settings, body)


@router.post("/check")
def check_mailbox(
    session: SessionDep,
    user: CurrentUser,
    settings: SettingsDep,
    reader: Annotated[MailReader, Depends(get_reader)],
    classifier: Annotated[Classifier | None, Depends(get_optional_client)],
    runner: RunnerDep,
    session_factory: Annotated[SessionFactory, Depends(get_session_factory)],
) -> MailCheckResult:
    """Import new emails whose subject starts with the prefix now. Calls Gemini if
    analyzing automatically is on and there are new emails."""
    try:
        return mailbox.check(
            session, user, settings, reader, mailbox.Analysis(classifier, runner, session_factory)
        )
    except mailbox.CheckRunning:
        raise HTTPException(status.HTTP_409_CONFLICT, "The mailbox is being checked.") from None
    except mailbox.NotReady as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from None
    except MailError as error:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(error)) from None
