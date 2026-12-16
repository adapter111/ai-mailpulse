import imaplib
import socket
from datetime import UTC, datetime

import pytest

from app.services.mail_reader import (
    MAX_MATCHED,
    ImapReader,
    MailError,
    Position,
    guess_server,
    has_prefix,
    html_to_text,
    parse_email,
)


def raw_email(subject: str, body: str = "Hello", **headers: str) -> bytes:
    lines = [f"Subject: {subject}", "From: Anna Nowak <Anna@Example.com>"]
    lines += [f"{name.replace('_', '-')}: {value}" for name, value in headers.items()]
    lines += ["Content-Type: text/plain; charset=utf-8", "", body]
    return "\r\n".join(lines).encode()


class FakeImap:
    """A mail server with an inbox of (UID, raw email)."""

    def __init__(self, emails: dict[int, bytes], uid_validity: int = 7, password: str = "pw"):
        self.emails = emails
        self.uid_validity = uid_validity
        self.password = password
        self.searches: list[str] = []
        self.fetched: list[str] = []
        self.readonly = None
        self.logged_out = False

    def __call__(self, host, port, timeout):
        self.host = host
        return self

    def login(self, user, password):
        if password != self.password:
            raise imaplib.IMAP4.error("[AUTHENTICATIONFAILED] Invalid credentials")
        return "OK", [b"Logged in"]

    def select(self, mailbox, readonly=False):
        self.readonly = readonly
        return "OK", [str(len(self.emails)).encode()]

    def response(self, code):
        return code, [str(self.uid_validity).encode()]

    def uid(self, command, *args):
        if command == "SEARCH":
            self.searches.append(args[0])
            if args[0].startswith("UID "):
                start = int(args[0][4:].split(":")[0])
                uids = [uid for uid in self.emails if uid >= start] or [max(self.emails)]
            else:
                uids = list(self.emails)
            return "OK", [" ".join(map(str, sorted(uids))).encode()]
        uids, item = args
        self.fetched.append(item)
        data = []
        for uid in map(int, uids.split(",")):
            raw = self.emails[uid]
            if "HEADER.FIELDS" in item:
                raw = raw.split(b"\r\n")[0] + b"\r\n\r\n"
            data += [(f"{uid} (UID {uid} BODY[] {{{len(raw)}}}".encode(), raw), b")"]
        return "OK", data

    def logout(self):
        self.logged_out = True


def test_prefix_is_matched_at_the_start_without_case():
    assert has_prefix("  !OPS Late parcel", "!ops")
    assert not has_prefix("Re: !ops Late parcel", "!ops")


def test_server_is_guessed_from_the_address():
    assert guess_server("me@gmail.com") == "imap.gmail.com"
    assert guess_server("me@shop.example") == "imap.shop.example"


def test_email_is_parsed_without_its_prefix():
    email = parse_email(
        raw_email(
            "=?utf-8?q?!ops_Zam=C3=B3wienie?=",
            "Where is my parcel?\r\n\r\n\r\n\r\nThanks",
            Message_ID="<abc@example.com>",
            Date="Tue, 15 Dec 2026 10:00:00 +0100",
        ),
        "!ops",
    )
    assert email.subject == "Zamówienie"
    assert email.text == "Zamówienie\n\nWhere is my parcel?\n\nThanks"
    assert email.sender == "anna@example.com"
    assert email.email_id == "<abc@example.com>"
    assert email.sent_at == datetime(2026, 12, 15, 9, tzinfo=UTC)


def test_email_without_date_or_id():
    email = parse_email(raw_email("!ops: Help"), "!ops")
    assert (email.subject, email.sent_at, email.email_id) == ("Help", None, None)


def test_html_becomes_text():
    html = "<html><head><style>p{}</style></head><p>Hi&nbsp;there</p><p>Line<br>two</p></html>"
    assert html_to_text(html) == "Hi there\n\nLine\ntwo"


def test_first_check_reads_recent_matching_emails_without_changing_them():
    imap = FakeImap({3: raw_email("Newsletter"), 5: raw_email("!ops Refund", "Money back")})
    result = ImapReader(imap).fetch("imap.test", "a@test", "pw", "!ops", None)
    assert imap.searches[0].startswith("SINCE ")
    assert imap.readonly is True
    assert all("PEEK" in item for item in imap.fetched)
    assert [email.text for email in result.emails] == ["Refund\n\nMoney back"]
    assert result.position == Position(7, 5)
    assert not result.more
    assert imap.logged_out


def test_later_checks_continue_after_the_last_email():
    imap = FakeImap({5: raw_email("!ops Old"), 6: raw_email("!ops New")})
    result = ImapReader(imap).fetch("imap.test", "a@test", "pw", "!ops", Position(7, 5))
    assert imap.searches == ["UID 6:*"]
    assert [email.subject for email in result.emails] == ["New"]
    assert result.position == Position(7, 6)


def test_nothing_new_keeps_the_position():
    imap = FakeImap({5: raw_email("!ops Old")})
    result = ImapReader(imap).fetch("imap.test", "a@test", "pw", "!ops", Position(7, 5))
    assert result.emails == []
    assert result.position == Position(7, 5)


def test_new_uid_validity_starts_again():
    imap = FakeImap({1: raw_email("!ops Hi")}, uid_validity=8)
    result = ImapReader(imap).fetch("imap.test", "a@test", "pw", "!ops", Position(7, 99))
    assert imap.searches[0].startswith("SINCE ")
    assert result.position == Position(8, 1)


def test_first_check_with_nothing_found_has_no_position():
    imap = FakeImap({})
    assert ImapReader(imap).fetch("imap.test", "a@test", "pw", "!ops", None).position is None


def test_too_many_matches_wait_for_the_next_check():
    imap = FakeImap({uid: raw_email(f"!ops {uid}") for uid in range(1, MAX_MATCHED + 6)})
    result = ImapReader(imap).fetch("imap.test", "a@test", "pw", "!ops", None)
    assert len(result.emails) == MAX_MATCHED
    assert result.position == Position(7, MAX_MATCHED)
    assert result.more


def test_wrong_password_is_explained():
    imap = FakeImap({}, password="right")
    with pytest.raises(MailError, match="app password"):
        ImapReader(imap).fetch("imap.test", "a@test", "wrong", "!ops", None)
    assert imap.logged_out


def test_unknown_server_is_explained():
    def connect(*_, **__):
        raise socket.gaierror("nodename nor servname provided")

    with pytest.raises(MailError, match="wasn't found"):
        ImapReader(connect).fetch("imap.nowhere", "a@test", "pw", "!ops", None)
