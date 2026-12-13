"""Learning from corrections: which examples the AI gets, and how often it is right."""

import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import CustomerRequest, User
from app.services.gemini import GeminiClient
from app.services.learning import EXAMPLE_LIMIT, MAX_EXAMPLE_LENGTH, Example
from tests.conftest import FakeClassifier
from tests.test_analysis import add_requests, start
from tests.test_gemini import VALID, answer
from tests.test_review import change, events, get, review


def analyze(client: TestClient, session: Session, *messages: str) -> list[int]:
    requests = add_requests(session, *messages)
    start(client)
    return [request.id for request in requests]


def overview(client: TestClient) -> dict:
    return client.get("/api/learning").json()


def allow(client: TestClient, request_id: int, use: bool) -> dict:
    response = client.patch(f"/api/learning/corrections/{request_id}", json={"use_as_example": use})
    assert response.status_code == 200
    return response.json()


def test_corrections_are_sent_as_examples(
    client: TestClient, session: Session, classifier: FakeClassifier
):
    corrected, accepted, rejected, _ = analyze(client, session, "wrong size", "a", "b", "c")
    assert classifier.examples == []
    change(client, corrected, category="refund", priority="medium")
    review(client, accepted, "accepted")
    review(client, rejected, "rejected")

    (new,) = analyze(client, session, "too small")
    assert classifier.examples == [Example("wrong size", "delivery", "high", "refund", "medium")]
    assert get(client, new)["analysis"]["example_count"] == 1
    assert get(client, corrected)["analysis"]["example_count"] == 0


def test_only_the_newest_corrections_are_sent(
    client: TestClient, session: Session, classifier: FakeClassifier
):
    ids = analyze(client, session, *(f"message {n}" for n in range(EXAMPLE_LIMIT + 2)), "x" * 2_000)
    for request_id in ids:
        change(client, request_id, priority="low")
    analyze(client, session, "new")
    assert len(classifier.examples) == EXAMPLE_LIMIT
    assert classifier.examples[0].message == "x" * MAX_EXAMPLE_LENGTH
    assert classifier.examples[-1].message == "message 3"

    corrections = overview(client)["corrections"]
    assert [item["request_id"] for item in corrections] == ids[::-1]
    assert [item["sent"] for item in corrections] == [True] * EXAMPLE_LIMIT + [False] * 3
    # Refusing one makes room for the next.
    corrections = allow(client, ids[-1], False)["corrections"]
    assert [item["sent"] for item in corrections] == [False] + [True] * EXAMPLE_LIMIT + [False] * 2


def test_a_correction_can_be_refused(
    client: TestClient, session: Session, classifier: FakeClassifier
):
    (request_id,) = analyze(client, session, "wrong size")
    change(client, request_id, category="refund")
    for _ in range(2):
        assert allow(client, request_id, False)["corrections"][0]["use_as_example"] is False
    assert events(get(client, request_id))[0] == "example_refused"
    assert events(get(client, request_id)).count("example_refused") == 1
    analyze(client, session, "new")
    assert classifier.examples == []
    # It still counts as a mistake.
    assert overview(client)["category_changes"] == 1

    allow(client, request_id, True)
    analyze(client, session, "newer")
    assert len(classifier.examples) == 1


def test_learning_can_be_turned_off(
    client: TestClient, session: Session, classifier: FakeClassifier
):
    (request_id,) = analyze(client, session, "wrong size")
    change(client, request_id, category="refund")
    result = client.patch("/api/learning", json={"enabled": False}).json()
    assert result["enabled"] is False
    assert result["corrections"][0]["sent"] is False
    analyze(client, session, "new")
    assert classifier.examples == []


def test_analyzing_again_does_not_give_the_answer_away(
    client: TestClient, session: Session, classifier: FakeClassifier
):
    first, second = analyze(client, session, "wrong size", "too small")
    change(client, first, category="refund")
    change(client, second, category="refund")
    assert client.post(f"/api/requests/{first}/analysis").status_code == 201
    assert [example.message for example in classifier.examples] == ["too small"]
    # The correction stays an example until the new result is reviewed.
    assert overview(client)["total_corrections"] == 2
    review(client, first, "accepted")
    assert overview(client)["total_corrections"] == 1


def test_deleted_and_foreign_corrections_are_left_out(
    client: TestClient, session: Session, classifier: FakeClassifier
):
    mine, foreign = analyze(client, session, "wrong size", "theirs")
    change(client, mine, category="refund")
    change(client, foreign, category="refund")
    other = User(email="other@example.com")
    session.add(other)
    session.flush()
    import_ = session.get(CustomerRequest, foreign).import_
    moved = type(import_)(user_id=other.id, filename="other.csv")
    session.add(moved)
    session.get(CustomerRequest, foreign).import_ = moved
    session.commit()
    assert [item["request_id"] for item in overview(client)["corrections"]] == [mine]
    body = {"use_as_example": False}
    assert client.patch(f"/api/learning/corrections/{foreign}", json=body).status_code == 404

    client.post(f"/api/bin/request/{mine}")
    assert overview(client)["overall"] == {"reviewed": 0, "agreed": 0, "percent": None}
    assert client.patch(f"/api/learning/corrections/{mine}", json=body).status_code == 404
    analyze(client, session, "new")
    assert classifier.examples == []


def test_only_corrections_can_be_examples(
    client: TestClient, session: Session, classifier: FakeClassifier
):
    accepted, pending = analyze(client, session, "a", "b")
    review(client, accepted, "accepted")
    for request_id in (accepted, pending, 999_999):
        response = client.patch(
            f"/api/learning/corrections/{request_id}", json={"use_as_example": True}
        )
        assert response.status_code == 404


def test_accuracy(client: TestClient, session: Session, classifier: FakeClassifier):
    ids = analyze(client, session, *(f"message {number}" for number in range(6)))
    for request_id in ids[:2]:
        review(client, request_id, "accepted")
    change(client, ids[2], category="refund")
    change(client, ids[3], priority="low")
    review(client, ids[4], "rejected")

    classifier.changes = {"category": "payment"}
    (helped,) = analyze(client, session, "new")
    review(client, helped, "accepted")

    result = overview(client)
    assert result["overall"] == {"reviewed": 6, "agreed": 3, "percent": 50}
    assert result["without_examples"] == {"reviewed": 5, "agreed": 2, "percent": 40}
    assert result["with_examples"] == {"reviewed": 1, "agreed": 1, "percent": 100}
    changes = (result["category_changes"], result["priority_changes"], result["rejected"])
    assert changes == (1, 1, 1)
    # A changed priority doesn't make the category wrong.
    assert result["by_category"] == [
        {"category": "delivery", "reviewed": 4, "agreed": 3, "percent": 75},
        {"category": "payment", "reviewed": 1, "agreed": 1, "percent": 100},
    ]


@pytest.mark.parametrize("decision", ["modified", "rejected"])
def test_results_a_person_disagreed_with_are_not_reused(
    client: TestClient, session: Session, classifier: FakeClassifier, decision: str
):
    (request_id,) = analyze(client, session, "Wrong size")
    if decision == "modified":
        change(client, request_id, category="refund")
    else:
        review(client, request_id, "rejected")
    analyze(client, session, "wrong size")
    assert classifier.calls == [["Wrong size"], ["wrong size"]]


def test_what_gemini_receives(monkeypatch):
    client = GeminiClient(Settings(_env_file=None, gemini_api_key="test"))
    client._seconds_between_calls = 0
    sent = []

    class Response:
        text = answer({"id": 1, **VALID})

    def generate(**call):
        sent.append(call)
        return Response

    monkeypatch.setattr(client._client.models, "generate_content", generate)
    assert client.classify(["Hello"])[0].example_count == 0
    example = Example("Zły rozmiar", "delivery", "high", "refund", "medium")
    assert client.classify(["Hello"], [example])[0].example_count == 1

    plain, taught = sent
    assert [json.loads(part) for part in plain["contents"]] == [[{"id": 1, "text": "Hello"}]]
    assert "corrections:" not in plain["config"].system_instruction
    corrections, messages = (json.loads(part) for part in taught["contents"])
    assert corrections == [
        {
            "text": "Zły rozmiar",
            "yours": {"category": "delivery", "priority": "high"},
            "correct": {"category": "refund", "priority": "medium"},
        }
    ]
    assert messages == [{"id": 1, "text": "Hello"}]
    # What customers wrote never becomes part of the instructions.
    assert "Zły rozmiar" not in taught["config"].system_instruction
    assert "corrections:" in taught["config"].system_instruction
