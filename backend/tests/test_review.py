"""Reviewing AI results, notes, re-analysis and the audit log."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.models import AuditLog, CustomerRequest, Import, User
from app.services.gemini import AIServiceError
from tests.conftest import FakeClassifier
from tests.test_analysis import add_requests, start
from tests.test_requests_api import make_request


@pytest.fixture
def request_id(session: Session) -> int:
    """A request the AI called delivery and high priority, and flagged for review."""
    item = make_request(
        "T-1",
        "Where is my parcel?",
        category="delivery",
        priority="high",
        analyses=[{"requires_human_review": True}],
    )
    session.add(Import(user_id=get_current_user(session).id, filename="a.csv", requests=[item]))
    session.commit()
    return item.id


def get(client: TestClient, request_id: int) -> dict:
    return client.get(f"/api/requests/{request_id}").json()


def change(client: TestClient, request_id: int, **values) -> dict:
    response = client.patch(f"/api/requests/{request_id}", json=values)
    assert response.status_code == 200
    return response.json()


def review(client: TestClient, request_id: int, decision: str) -> dict:
    analysis_id = get(client, request_id)["analysis"]["id"]
    response = client.post(
        f"/api/requests/{request_id}/review",
        json={"analysis_id": analysis_id, "decision": decision},
    )
    assert response.status_code == 200
    return response.json()


def count_needs_review(client: TestClient) -> int:
    return client.get("/api/dashboard/summary").json()["needs_review"]


def events(detail: dict) -> list[str]:
    return [entry["action"] for entry in detail["history"]]


def test_accept_and_take_back(client: TestClient, session: Session, request_id: int):
    assert count_needs_review(client) == 1
    for _ in range(2):
        detail = review(client, request_id, "accepted")
    assert detail["analysis"]["review_status"] == "accepted"
    assert events(detail) == ["review_changed"]
    assert count_needs_review(client) == 0
    analysis = session.get(CustomerRequest, request_id).analyses[0]
    assert analysis.reviewed_by == get_current_user(session).id
    assert analysis.reviewed_at is not None

    assert review(client, request_id, "pending")["analysis"]["review_status"] == "pending"
    assert analysis.reviewed_by is None
    assert count_needs_review(client) == 1


def test_correction_keeps_what_the_ai_said(client: TestClient, request_id: int):
    detail = change(client, request_id, priority="low")
    assert (detail["priority"], detail["analysis"]["priority"]) == ("low", "high")
    assert detail["analysis"]["review_status"] == "modified"
    assert events(detail) == ["review_changed", "priority_changed"]
    assert detail["history"][1]["old_value"] == {"priority": "high"}
    assert detail["history"][1]["new_value"] == {"priority": "low"}
    # Choosing the AI's value again means the AI was right.
    assert change(client, request_id, priority="high")["analysis"]["review_status"] == "accepted"


def test_accepting_restores_the_ai_values(client: TestClient, request_id: int):
    change(client, request_id, category="refund", priority="low")
    detail = review(client, request_id, "accepted")
    assert (detail["category"], detail["priority"]) == ("delivery", "high")


def test_rejecting_keeps_values_and_decision(client: TestClient, request_id: int):
    detail = review(client, request_id, "rejected")
    assert (detail["category"], detail["priority"]) == ("delivery", "high")
    assert change(client, request_id, category="refund")["analysis"]["review_status"] == "rejected"
    assert count_needs_review(client) == 0


def test_status_change_is_not_a_review(client: TestClient, request_id: int):
    detail = change(client, request_id, status="in_progress")
    assert detail["analysis"]["review_status"] == "pending"


def test_invalid_changes(client: TestClient, request_id: int):
    url = f"/api/requests/{request_id}"
    assert client.patch(url, json={}).status_code == 422
    assert client.patch(url, json={"category": "nope"}).status_code == 422
    analysis_id = get(client, request_id)["analysis"]["id"]
    for decision, used_id, expected in (
        ("modified", analysis_id, 422),
        ("accepted", analysis_id + 1, 409),
    ):
        body = {"analysis_id": used_id, "decision": decision}
        assert client.post(f"{url}/review", json=body).status_code == expected


def test_notes(client: TestClient, request_id: int):
    url = f"/api/requests/{request_id}/notes"
    for content in ("  Called the courier.  ", "Refund sent."):
        assert client.post(url, json={"content": content}).status_code == 201
    detail = get(client, request_id)
    assert [note["content"] for note in detail["notes"]] == ["Refund sent.", "Called the courier."]
    assert events(detail) == ["note_added", "note_added"]
    for content in ("   ", "x" * 5_001, "a\0b"):
        assert client.post(url, json={"content": content}).status_code == 422


def test_edit_and_delete_notes(client: TestClient, request_id: int):
    url = f"/api/requests/{request_id}/notes"
    for content in ("first", "second"):
        detail = client.post(url, json={"content": content}).json()
    second, first = (note["id"] for note in detail["notes"])

    for _ in range(2):
        detail = client.patch(f"{url}/{first}", json={"content": " changed "}).json()
    assert [note["content"] for note in detail["notes"]] == ["second", "changed"]
    detail = client.delete(f"{url}/{second}").json()
    assert [note["id"] for note in detail["notes"]] == [first]
    # Saving the same text again isn't a change, and the log never holds the text itself.
    assert events(detail) == ["note_deleted", "note_edited", "note_added", "note_added"]
    assert all(entry["old_value"] is entry["new_value"] is None for entry in detail["history"])

    assert client.patch(f"{url}/{first}", json={"content": " "}).status_code == 422
    assert client.patch(f"{url}/{second}", json={"content": "x"}).status_code == 404
    assert client.delete(f"{url}/{second}").status_code == 404


def test_notes_belong_to_one_request(client: TestClient, session: Session, request_id: int):
    (other,) = add_requests(session, "another message")
    created = client.post(f"/api/requests/{request_id}/notes", json={"content": "mine"}).json()
    wrong = f"/api/requests/{other.id}/notes/{created['notes'][0]['id']}"
    assert client.patch(wrong, json={"content": "x"}).status_code == 404
    assert client.delete(wrong).status_code == 404
    assert get(client, request_id)["notes"] == created["notes"]


def test_analyzing_again_keeps_history(
    client: TestClient,
    request_id: int,
    classifier: FakeClassifier,
):
    classifier.changes = {"category": "refund", "priority": "medium"}
    response = client.post(f"/api/requests/{request_id}/analysis")
    assert response.status_code == 201
    detail = response.json()
    assert classifier.calls == [["Where is my parcel?"]]
    assert (detail["category"], detail["priority"]) == ("refund", "medium")
    assert detail["analysis"]["category"] == "refund"
    assert [item["category"] for item in detail["earlier_analyses"]] == ["delivery"]
    assert detail["history"][0]["action"] == "analyzed_again"
    assert detail["history"][0]["old_value"] == {"category": "delivery", "priority": "high"}


@pytest.mark.parametrize("confirm", ["accept", "correct", "reject_and_correct"])
def test_analyzing_again_keeps_human_choices(
    client: TestClient,
    request_id: int,
    classifier: FakeClassifier,
    confirm: str,
):
    if confirm == "accept":
        review(client, request_id, "accepted")
    if confirm == "reject_and_correct":
        review(client, request_id, "rejected")
    if confirm != "accept":
        change(client, request_id, category="payment")
    classifier.changes = {"category": "refund", "priority": "medium"}
    for _ in range(2):
        client.post(f"/api/requests/{request_id}/analysis")
    detail = get(client, request_id)
    assert detail["category"] == ("delivery" if confirm == "accept" else "payment")
    # A rejected result's priority was never confirmed, so the new one replaces it.
    assert detail["priority"] == ("medium" if confirm == "reject_and_correct" else "high")
    assert detail["analysis"]["review_status"] == "pending"


def test_value_set_before_the_first_analysis_is_kept(
    client: TestClient,
    session: Session,
    classifier: FakeClassifier,
):
    (request,) = add_requests(session, "late parcel")
    assert change(client, request.id, category="refund")["analysis"] is None
    start(client)
    client.post(f"/api/requests/{request.id}/analysis")
    detail = get(client, request.id)
    assert (detail["category"], detail["priority"]) == ("refund", "high")
    assert len(detail["earlier_analyses"]) == 1


def test_failed_analysis_changes_nothing(
    client: TestClient,
    session: Session,
    request_id: int,
    classifier: FakeClassifier,
):
    before = get(client, request_id)
    classifier.error = AIServiceError("Limit reached.")
    response = client.post(f"/api/requests/{request_id}/analysis")
    assert (response.status_code, response.json()["detail"]) == (503, "Limit reached.")
    classifier.error = None
    session.get(CustomerRequest, request_id).customer_message = "bad"
    session.commit()
    assert client.post(f"/api/requests/{request_id}/analysis").status_code == 502
    assert get(client, request_id) == before | {"customer_message": "bad"}


def test_other_users_requests_are_hidden(
    client: TestClient,
    session: Session,
    classifier: FakeClassifier,
):
    other = User(email="other@example.com")
    session.add(other)
    session.flush()
    item = make_request("X-1", "Someone else's", analyses=[{}])
    session.add(Import(user_id=other.id, filename="x.csv", requests=[item]))
    session.flush()
    session.add(AuditLog(user_id=other.id, entity_type="request", entity_id=item.id, action="x"))
    session.commit()
    url = f"/api/requests/{item.id}"
    body = {"analysis_id": item.analyses[0].id, "decision": "accepted"}
    assert client.post(f"{url}/review", json=body).status_code == 404
    assert client.post(f"{url}/notes", json={"content": "Hi"}).status_code == 404
    assert client.post(f"{url}/analysis").status_code == 404
    assert classifier.calls == []
    assert client.get("/api/audit").json()["total"] == 0


def test_audit_log(client: TestClient, session: Session, request_id: int):
    change(client, request_id, status="in_progress")
    user_id = get_current_user(session).id
    session.add_all(
        AuditLog(user_id=user_id, entity_type="report", entity_id=999, action="report_generated")
        for _ in range(50)
    )
    session.commit()
    page = client.get("/api/audit").json()
    assert (page["total"], page["pages"], len(page["items"])) == (51, 2, 50)
    # The report was deleted, so only its entry is left.
    assert page["items"][0]["entity_name"] is None
    (entry,) = client.get("/api/audit", params={"page": 99}).json()["items"]
    assert (entry["entity_type"], entry["entity_id"]) == ("request", request_id)
    assert (entry["entity_name"], entry["action"]) == ("T-1", "status_changed")
    assert client.get("/api/audit", params={"type": "request"}).json()["total"] == 1
    assert client.get("/api/audit", params={"type": "nope"}).status_code == 422
