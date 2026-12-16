from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.analysis import get_optional_client
from app.api.mailbox import get_reader
from app.core.config import Settings, get_settings
from app.main import app
from app.models import AuditLog, CustomerRequest, Mailbox
from app.models.enums import AnalysisStatus
from app.services.mail_reader import Email, FetchResult, MailError, Position
from tests.conftest import FakeClassifier


class FakeReader:
    def __init__(self) -> None:
        self.emails: list[Email] = []
        self.error: MailError | None = None
        self.calls: list[tuple] = []

    def fetch(self, server, address, password, prefix, position):
        self.calls.append((server, address, password, prefix, position))
        if self.error:
            raise self.error
        return FetchResult(self.emails, Position(1, 10 + len(self.calls)), more=False)


def email(subject: str, email_id: str | None = "<1@test>", body: str = "Where is it?") -> Email:
    return Email(
        email_id=email_id,
        sender="anna@example.com",
        subject=subject,
        body=body,
        sent_at=datetime(2026, 12, 15, tzinfo=UTC),
    )


@pytest.fixture
def reader(client: TestClient) -> Iterator[FakeReader]:
    fake = FakeReader()
    app.dependency_overrides[get_reader] = lambda: fake
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None, gemini_api_key="test-secret-key", mailbox_password="mail-secret"
    )
    # Never the real AI, unless a test asks for the stand-in.
    app.dependency_overrides.setdefault(get_optional_client, lambda: None)
    yield fake


def set_up(client: TestClient, **changes) -> dict:
    response = client.patch("/api/mailbox", json={"address": "ops@gmail.com"} | changes)
    assert response.status_code == 200, response.text
    return response.json()


def test_defaults_and_password_is_never_shown(client: TestClient, reader: FakeReader):
    mailbox = client.get("/api/mailbox").json()
    assert mailbox["address"] is None
    assert mailbox["subject_prefix"] == "!ops"
    assert mailbox["password_set"] is True
    assert not mailbox["check_automatically"] and not mailbox["analyze_automatically"]
    assert "mail-secret" not in str(mailbox)


def test_settings_are_saved_and_checked(client: TestClient, reader: FakeReader):
    mailbox = set_up(client, subject_prefix="  #ticket ", server="")
    assert mailbox["subject_prefix"] == "#ticket"
    assert mailbox["server"] is None
    assert mailbox["suggested_server"] == "imap.gmail.com"
    for body in ({"address": "nope"}, {"subject_prefix": " "}, {"check_interval_minutes": 0}):
        assert client.patch("/api/mailbox", json=body).status_code == 422


def test_check_needs_an_address(client: TestClient, reader: FakeReader):
    response = client.post("/api/mailbox/check")
    assert response.status_code == 422
    assert reader.calls == []


def test_check_without_password_is_saved_as_an_error(client: TestClient, reader: FakeReader):
    set_up(client)
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
    response = client.post("/api/mailbox/check")
    assert response.status_code == 502
    assert "MAILBOX_PASSWORD" in response.json()["detail"]
    assert "MAILBOX_PASSWORD" in client.get("/api/mailbox").json()["last_error"]


def test_matching_emails_become_requests(client: TestClient, session: Session, reader: FakeReader):
    set_up(client)
    reader.emails = [email("Late parcel"), email("", "<2@test>", body=""), email("Late parcel")]
    result = client.post("/api/mailbox/check").json()
    assert (result["imported"], result["skipped"], result["duplicates"]) == (1, 1, 1)
    assert not result["analysis_started"]
    assert reader.calls[0][:4] == ("imap.gmail.com", "ops@gmail.com", "mail-secret", "!ops")

    request = session.scalars(select(CustomerRequest)).one()
    assert request.customer_message == "Late parcel\n\nWhere is it?"
    assert request.analysis_status == AnalysisStatus.PENDING
    detail = client.get(f"/api/requests/{request.id}").json()
    assert detail["sender"] == "anna@example.com"
    assert detail["filename"] == "Email: ops@gmail.com"

    [history] = client.get("/api/imports").json()
    assert history["source"] == "email"
    assert history["processed_records"] == 1
    assert session.scalars(select(AuditLog.action)).all() == ["emails_imported"]


def test_next_check_continues_and_skips_known_emails(
    client: TestClient, session: Session, reader: FakeReader
):
    set_up(client)
    reader.emails = [email("Late parcel")]
    client.post("/api/mailbox/check")
    reader.emails = [email("Late parcel"), email("Refund", "<2@test>")]
    result = client.post("/api/mailbox/check").json()
    assert (result["imported"], result["duplicates"]) == (1, 1)
    assert reader.calls[1][4] == Position(1, 11)
    assert len(session.scalars(select(CustomerRequest)).all()) == 2
    assert len(client.get("/api/imports").json()) == 1
    assert client.get("/api/mailbox").json()["last_error"] is None


def test_deleted_email_import_starts_a_new_one(client: TestClient, reader: FakeReader):
    set_up(client)
    reader.emails = [email("Late parcel")]
    client.post("/api/mailbox/check")
    [first] = client.get("/api/imports").json()
    client.post(f"/api/bin/import/{first['id']}")
    result = client.post("/api/mailbox/check").json()
    assert result["imported"] == 1
    assert [item["id"] for item in client.get("/api/imports").json()] != [first["id"]]


def test_new_address_starts_again(client: TestClient, session: Session, reader: FakeReader):
    set_up(client)
    client.post("/api/mailbox/check")
    set_up(client, address="other@gmail.com")
    client.post("/api/mailbox/check")
    assert reader.calls[1][4] is None
    set_up(client, address="other@gmail.com", subject_prefix="#x")
    assert session.get(Mailbox, session.scalars(select(Mailbox.user_id)).one()).last_uid == 12


def test_mail_errors_are_shown(client: TestClient, reader: FakeReader):
    set_up(client)
    reader.error = MailError("The mail server refused the address or password.")
    response = client.post("/api/mailbox/check")
    assert response.status_code == 502
    assert client.get("/api/mailbox").json()["last_error"].startswith("The mail server refused")


def test_new_emails_are_analyzed_when_asked(
    client: TestClient, session: Session, reader: FakeReader, classifier: FakeClassifier
):
    set_up(client)
    reader.emails = [email("Late parcel")]
    assert not client.post("/api/mailbox/check").json()["analysis_started"]
    assert classifier.calls == []

    set_up(client, analyze_automatically=True)
    reader.emails = [email("Refund", "<2@test>")]
    assert client.post("/api/mailbox/check").json()["analysis_started"]
    # The one from before waited, so it goes along too. The sender is never sent.
    assert classifier.calls == [["Late parcel\n\nWhere is it?", "Refund\n\nWhere is it?"]]
    statuses = session.scalars(select(CustomerRequest.analysis_status)).all()
    assert set(statuses) == {AnalysisStatus.COMPLETED}
