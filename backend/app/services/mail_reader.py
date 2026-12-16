"""Reads emails over IMAP and turns them into text. Nothing here touches the database.

The inbox is opened read-only, and only `BODY.PEEK` is fetched, so emails are never marked as
read, moved or deleted.
"""

import imaplib
import re
import socket
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from email import message_from_bytes, policy
from email.message import EmailMessage
from email.utils import parseaddr
from html.parser import HTMLParser
from typing import Protocol

IMAP_PORT = 993
TIMEOUT_SECONDS = 30
# The first check also looks at emails from the past few days, not only new ones.
FIRST_CHECK_DAYS = 7
# Limits for one check. The rest is picked up by the next check.
MAX_SCANNED = 500
MAX_MATCHED = 50
CHUNK = 50

MAX_SENDER_LENGTH = 320
MAX_EMAIL_ID_LENGTH = 255

# Servers of common providers. Others are guessed as imap.<domain>.
KNOWN_SERVERS = {
    "gmail.com": "imap.gmail.com",
    "googlemail.com": "imap.gmail.com",
    "outlook.com": "outlook.office365.com",
    "hotmail.com": "outlook.office365.com",
    "live.com": "outlook.office365.com",
    "icloud.com": "imap.mail.me.com",
    "me.com": "imap.mail.me.com",
    "mac.com": "imap.mail.me.com",
    "yahoo.com": "imap.mail.yahoo.com",
    "aol.com": "imap.aol.com",
    "gmx.com": "imap.gmx.com",
    "wp.pl": "imap.wp.pl",
    "o2.pl": "poczta.o2.pl",
    "interia.pl": "poczta.interia.pl",
    "onet.pl": "imap.poczta.onet.pl",
}

_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_UID = re.compile(rb"UID (\d+)")


class MailError(Exception):
    """The mailbox couldn't be read. The message is shown to the user."""


@dataclass(frozen=True)
class Position:
    """The last email looked at, by UID."""

    uid_validity: int
    last_uid: int


@dataclass(frozen=True)
class Email:
    email_id: str | None
    sender: str | None
    # Without the prefix.
    subject: str
    body: str
    sent_at: datetime | None

    @property
    def text(self) -> str:
        """What becomes the request's message."""
        return "\n\n".join(part for part in (self.subject, self.body) if part)


@dataclass(frozen=True)
class FetchResult:
    emails: list[Email]
    # None if nothing was looked at during a first check, so the next one starts the same way.
    position: Position | None
    # Whether a limit was reached, so that more emails wait.
    more: bool


class MailReader(Protocol):
    def fetch(
        self, server: str, address: str, password: str, prefix: str, position: Position | None
    ) -> FetchResult: ...


def guess_server(address: str) -> str:
    domain = address.rpartition("@")[2].strip().lower()
    return KNOWN_SERVERS.get(domain, f"imap.{domain}")


def has_prefix(subject: str, prefix: str) -> bool:
    return subject.lstrip().casefold().startswith(prefix.casefold())


class ImapReader:
    def __init__(self, connect: Callable[..., imaplib.IMAP4] = imaplib.IMAP4_SSL) -> None:
        self._connect = connect

    def fetch(
        self, server: str, address: str, password: str, prefix: str, position: Position | None
    ) -> FetchResult:
        try:
            imap = self._connect(server, IMAP_PORT, timeout=TIMEOUT_SECONDS)
        except (OSError, imaplib.IMAP4.error) as error:
            raise MailError(_explain_connection(server, error)) from None
        try:
            try:
                imap.login(address, password)
            except imaplib.IMAP4.error:
                raise MailError(
                    "The mail server refused the address or password. Check MAILBOX_PASSWORD in "
                    ".env. Gmail, iCloud and most others need an app password, not your usual one."
                ) from None
            return self._read(imap, prefix, position)
        except (OSError, imaplib.IMAP4.error) as error:
            raise MailError(f"The mail server stopped answering as expected: {error}") from None
        finally:
            try:
                imap.logout()
            except OSError, imaplib.IMAP4.error:
                pass

    def _read(self, imap: imaplib.IMAP4, prefix: str, position: Position | None) -> FetchResult:
        _check(imap.select("INBOX", readonly=True))
        # Read from the answer to SELECT. Its status is the code's name, not OK.
        _, data = imap.response("UIDVALIDITY")
        if not data or data[0] is None:
            raise imaplib.IMAP4.error("the server didn't say which UIDs are valid")
        uid_validity = int(data[0])
        if position and position.uid_validity == uid_validity:
            last_uid = position.last_uid
            # `n:*` also returns the newest email when there is none after n, so filter again.
            uids = [uid for uid in _search(imap, f"UID {last_uid + 1}:*") if uid > last_uid]
        else:
            last_uid = None
            uids = _search(imap, f"SINCE {_imap_date(date.today() - timedelta(FIRST_CHECK_DAYS))}")

        scanned = uids[:MAX_SCANNED]
        more = len(uids) > len(scanned)
        matched = []
        for uid, header in _fetch(imap, scanned, "BODY.PEEK[HEADER.FIELDS (SUBJECT)]"):
            subject = str(message_from_bytes(header, policy=policy.default)["Subject"] or "")
            if has_prefix(subject, prefix):
                matched.append(uid)
            if len(matched) == MAX_MATCHED:
                # Stop here, so the next check carries on after this email.
                more = more or uid != scanned[-1]
                scanned = [seen for seen in scanned if seen <= uid]
                break

        emails = [parse_email(raw, prefix) for _, raw in _fetch(imap, matched, "BODY.PEEK[]")]
        if scanned:
            last_uid = max(scanned)
        return FetchResult(
            emails=emails,
            position=None if last_uid is None else Position(uid_validity, last_uid),
            more=more,
        )


def parse_email(raw: bytes, prefix: str) -> Email:
    message = message_from_bytes(raw, policy=policy.default)
    subject = " ".join(str(message["Subject"] or "").split())
    if has_prefix(subject, prefix):
        subject = subject[len(prefix) :].strip(" :-")
    sender = parseaddr(str(message["From"] or ""))[1].lower() or None
    email_id = str(message["Message-ID"] or "").strip() or None
    return Email(
        email_id=email_id[:MAX_EMAIL_ID_LENGTH] if email_id else None,
        sender=sender[:MAX_SENDER_LENGTH] if sender else None,
        subject=subject,
        body=_body(message),
        sent_at=_sent_at(message),
    )


def _body(message: EmailMessage) -> str:
    part = message.get_body(preferencelist=("plain", "html"))
    if part is None:
        return ""
    try:
        content = part.get_content()
    except LookupError, ValueError:
        # An unknown or wrong character set.
        content = (part.get_payload(decode=True) or b"").decode("utf-8", errors="replace")
    if not isinstance(content, str):
        return ""
    if part.get_content_type() == "text/html":
        content = html_to_text(content)
    lines = [line.rstrip() for line in content.replace("\r\n", "\n").split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def _sent_at(message: EmailMessage) -> datetime | None:
    header = message["Date"]
    sent_at = getattr(header, "datetime", None)
    if sent_at is None:
        return None
    # A date without a time zone is taken as UTC.
    return sent_at if sent_at.tzinfo else sent_at.replace(tzinfo=UTC)


class _TextParser(HTMLParser):
    BLOCKS = {"br", "p", "div", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote"}
    HIDDEN = {"script", "style", "head", "title"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in self.HIDDEN:
            self.hidden += 1
        elif tag in self.BLOCKS:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self.HIDDEN:
            self.hidden = max(0, self.hidden - 1)
        elif tag in self.BLOCKS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.hidden:
            self.parts.append(re.sub(r"\s+", " ", data))


def html_to_text(html: str) -> str:
    parser = _TextParser()
    parser.feed(html)
    parser.close()
    lines = (line.strip() for line in "".join(parser.parts).split("\n"))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def _check(response: tuple) -> list:
    status, data = response
    if status != "OK" or not data or data[0] is None:
        raise imaplib.IMAP4.error(f"unexpected answer: {status}")
    return data


def _search(imap: imaplib.IMAP4, criteria: str) -> list[int]:
    data = _check(imap.uid("SEARCH", criteria))
    return sorted(int(uid) for uid in data[0].split())


def _fetch(imap: imaplib.IMAP4, uids: list[int], item: str) -> Iterable[tuple[int, bytes]]:
    """Yield (UID, content) in UID order."""
    for start in range(0, len(uids), CHUNK):
        chunk = uids[start : start + CHUNK]
        data = _check(imap.uid("FETCH", ",".join(map(str, chunk)), f"(UID {item})"))
        found = {}
        for index, part in enumerate(data):
            if not isinstance(part, tuple):
                continue
            match = _UID.search(part[0])
            # Some servers name the UID after the content instead of before it.
            if match is None and index + 1 < len(data) and isinstance(data[index + 1], bytes):
                match = _UID.search(data[index + 1])
            if match:
                found[int(match[1])] = part[1]
        yield from ((uid, found[uid]) for uid in chunk if uid in found)


def _imap_date(day: date) -> str:
    # Not strftime, whose month names depend on the computer's language.
    return f"{day.day:02d}-{_MONTHS[day.month - 1]}-{day.year}"


def _explain_connection(server: str, error: Exception) -> str:
    if isinstance(error, socket.gaierror):
        return f"The mail server {server} wasn't found. Check its name on the Email page."
    if isinstance(error, TimeoutError):
        return f"The mail server {server} didn't answer in time. Check your internet connection."
    return f"Couldn't connect to the mail server {server}: {error}"
