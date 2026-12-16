import json
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.analysis import get_client
from app.api.dependencies import get_current_user
from app.core.config import Settings
from app.main import app
from app.models import AIAnalysis, AuditLog, BusinessReport, CustomerRequest, Import, User
from app.schemas.reports import ReportDraft
from app.services.gemini import AIServiceError, GeminiClient
from app.services.reports import find_unverified_numbers
from tests.test_gemini import VALID

DRAFT = {
    "executive_summary": "Late deliveries are the main problem, with 2 requests (66.7%).",
    "key_problems": [{"title": "Late parcels", "detail": "Customers wait for parcels."}],
    "sentiment_overview": "Most customers are unhappy.",
    "trend_overview": "No clear trend was found.",
    "risks": ["Customers could leave. ![x](http://evil.example/x.png) <script>"],
    "recommendations": ["Reply to every late order within 24 hours."],
    "actions": [
        {
            "title": "Review the courier",
            "description": "Parcels arrive late in Łódź.",
            "priority": "high",
            "category": "delivery",
            "next_step": "Ask for delivery times",
        },
        {
            "title": "Thank the team",
            "description": "General",
            "priority": "low",
            "category": None,
            "next_step": "Write an email",
        },
    ],
}


class FakeWriter:
    model = "fake"

    def __init__(self) -> None:
        self.facts: list[dict] = []
        self.draft = DRAFT
        self.error: Exception | None = None

    def write_report(self, facts: str) -> ReportDraft:
        self.facts.append(json.loads(facts))
        if self.error:
            raise self.error
        return ReportDraft.model_validate(self.draft)


@pytest.fixture
def writer(client: TestClient) -> FakeWriter:
    fake = FakeWriter()
    app.dependency_overrides[get_client] = lambda: fake
    return fake


def add_import(session: Session, user: User, *categories: str | None) -> Import:
    import_ = Import(user_id=user.id, filename="list ż.csv")
    import_.requests = [
        CustomerRequest(
            customer_message="Hi",
            content_hash="0" * 64,
            category=category,
            priority="high" if category else None,
            analyses=[AIAnalysis(model_name="t", raw_response={}, **VALID)] if category else [],
        )
        for category in categories
    ]
    session.add(import_)
    session.commit()
    return import_


@pytest.fixture
def import_(session: Session) -> Import:
    return add_import(session, get_current_user(session), "delivery", "delivery", "refund", None)


def create(client: TestClient, import_: Import) -> dict:
    response = client.post("/api/reports", json={"import_id": import_.id})
    assert response.status_code == 201
    return response.json()


def test_report_uses_calculated_figures(
    client: TestClient, session: Session, writer: FakeWriter, import_: Import
):
    # Another import must not affect the figures.
    add_import(session, get_current_user(session), "payment", "payment")
    report = create(client, import_)

    (facts,) = writer.facts
    assert facts["figures"]["total_requests"] == 4
    assert facts["figures"]["analyzed_requests"] == 3
    assert facts["figures"]["by_category"][0] == {
        "value": "delivery", "count": 2, "percent": 66.7,
    }  # fmt: skip
    assert "unverified_numbers" not in facts["figures"]
    assert len(facts["examples"]) == 3

    assert report["statistics"]["unverified_numbers"] == []
    assert report["content"]["risks"] == DRAFT["risks"]
    courier, thanks = report["actions"]
    assert courier["source_data"] == {
        "category": "delivery", "count": 2, "percent": 66.7, "trend": None,
    }  # fmt: skip
    assert courier["approval_status"] == "pending"
    assert thanks["source_data"] == {}
    assert client.get(f"/api/reports/{report['id']}").json() == report
    assert [item["id"] for item in client.get("/api/reports").json()] == [report["id"]]
    assert session.scalars(select(AuditLog.action)).all() == ["report_generated"]


def test_invented_numbers_are_flagged():
    facts = '{"total": 1234, "percent": 31.8}'
    draft = DRAFT | {
        "executive_summary": "Of 1,234 requests, 31.8% are late, up 45%.",
        "recommendations": ["Reply within 24 hours."],
    }
    assert find_unverified_numbers(ReportDraft.model_validate(draft), facts) == ["45"]


def test_report_problems_are_explained(
    client: TestClient, session: Session, writer: FakeWriter, import_: Import
):
    empty = add_import(session, get_current_user(session), None)
    response = client.post("/api/reports", json={"import_id": empty.id})
    assert response.status_code == 422
    assert writer.facts == []

    writer.error = AIServiceError("Limit reached.")
    response = client.post("/api/reports", json={"import_id": import_.id})
    assert (response.status_code, response.json()["detail"]) == (503, "Limit reached.")
    assert session.scalars(select(BusinessReport)).all() == []


def test_other_users_data_is_hidden(
    client: TestClient, session: Session, writer: FakeWriter, import_: Import
):
    report = create(client, import_)
    other = User(email="other@example.com")
    session.add(other)
    session.flush()
    theirs = add_import(session, other, "delivery")
    assert client.post("/api/reports", json={"import_id": theirs.id}).status_code == 404

    import_.user_id = other.id
    session.commit()
    assert client.get("/api/reports").json() == []
    assert client.get("/api/actions").json() == []
    assert client.get(f"/api/reports/{report['id']}").status_code == 404
    assert client.get(f"/api/reports/{report['id']}/export?format=md").status_code == 404
    action_url = f"/api/actions/{report['actions'][0]['id']}"
    assert client.patch(action_url, json={"approval_status": "approved"}).status_code == 404


def test_decisions_are_saved_and_logged(
    client: TestClient, session: Session, writer: FakeWriter, import_: Import
):
    first, second = create(client, import_)["actions"]
    for _ in range(2):
        response = client.patch(f"/api/actions/{first['id']}", json={"approval_status": "approved"})
        assert response.json()["approval_status"] == "approved"
    pending = client.get("/api/actions", params={"approval_status": "pending"}).json()
    assert [action["id"] for action in pending] == [second["id"]]
    (entry,) = session.scalars(select(AuditLog).where(AuditLog.entity_type == "action")).all()
    assert entry.new_value == {"approval_status": "approved"}


def test_markdown_export_shows_ai_text_literally(
    client: TestClient, writer: FakeWriter, import_: Import
):
    report = create(client, import_)
    response = client.get(f"/api/reports/{report['id']}/export?format=md")
    assert response.headers["content-type"].startswith("text/markdown")
    assert f'filename="report-{report["id"]}.md"' in response.headers["content-disposition"]
    assert "# Customer request report: list ż.csv" in response.text
    assert "| Delivery | 2 | 66.7% |" in response.text
    # Text copied from a customer must not become an image or HTML.
    assert "![x](" not in response.text
    assert "\\<script\\>" in response.text


def test_pdf_export(client: TestClient, writer: FakeWriter, import_: Import):
    report = create(client, import_)
    response = client.get(f"/api/reports/{report['id']}/export?format=pdf")
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF-")
    assert client.get(f"/api/reports/{report['id']}/export?format=doc").status_code == 422


def test_unusable_report_is_tried_twice(monkeypatch):
    client = GeminiClient(Settings(_env_file=None, gemini_api_key="test"))
    answers = iter(["not json", json.dumps(DRAFT)])
    monkeypatch.setattr(client, "_generate", lambda *_: next(answers))
    assert client.write_report("{}").executive_summary == DRAFT["executive_summary"]

    monkeypatch.setattr(client, "_generate", lambda *_: None)
    with pytest.raises(AIServiceError, match="usable report"):
        client.write_report("{}")


def test_approved_actions_can_be_done(
    client: TestClient, session: Session, writer: FakeWriter, import_: Import
):
    first, second = create(client, import_)["actions"]

    def set_status(action: dict, status: str) -> int:
        url = f"/api/actions/{action['id']}"
        return client.patch(url, json={"approval_status": status}).status_code

    def ids(status: str) -> list[int]:
        actions = client.get("/api/actions", params={"approval_status": status}).json()
        return [action["id"] for action in actions]

    # It has to be approved first.
    assert set_status(first, "done") == 409
    assert set_status(second, "rejected") == 200
    assert set_status(second, "done") == 409

    assert set_status(first, "approved") == 200
    assert set_status(first, "done") == 200
    assert (ids("approved"), ids("done")) == ([], [first["id"]])
    assert len(client.get("/api/actions").json()) == 2

    # Taking it back makes it approved again.
    assert set_status(first, "rejected") == 409
    assert set_status(first, "approved") == 200
    assert (ids("approved"), ids("done")) == ([first["id"]], [])
    changes = session.scalars(
        select(AuditLog)
        .where(AuditLog.entity_type == "action", AuditLog.entity_id == first["id"])
        .order_by(AuditLog.id)
    )
    assert [entry.new_value["approval_status"] for entry in changes] == [
        "approved",
        "done",
        "approved",
    ]


def test_report_on_the_last_emails(client: TestClient, session: Session, writer: FakeWriter):
    user = get_current_user(session)
    emails = Import(user_id=user.id, filename="Email: ops@example.com", source="email")
    emails.requests = [
        CustomerRequest(
            customer_message=f"Email {day}",
            content_hash=f"{day:064d}",
            category=category,
            priority="high",
            submitted_at=datetime(2026, 12, day, tzinfo=UTC),
            analyses=[AIAnalysis(model_name="t", raw_response={}, **VALID)],
        )
        # The oldest one is the only refund, so it must be left out.
        for day, category in ((1, "refund"), (3, "delivery"), (2, "delivery"))
    ]
    session.add(emails)
    session.commit()

    response = client.post("/api/reports", json={"import_id": emails.id, "last": 2})
    assert response.status_code == 201
    report = response.json()
    assert report["title"] == "Customer request report: last 2 emails"
    (facts,) = writer.facts
    assert facts["figures"]["total_requests"] == 2
    assert [item["value"] for item in facts["figures"]["by_category"] if item["count"]] == [
        "delivery"
    ]
    assert len(facts["examples"]) == 2
    entry = session.scalars(select(AuditLog)).one()
    assert entry.new_value["last"] == 2


def test_last_must_be_reasonable(client: TestClient, writer: FakeWriter, import_: Import):
    for last in (0, 101):
        response = client.post("/api/reports", json={"import_id": import_.id, "last": last})
        assert response.status_code == 422
    assert writer.facts == []
