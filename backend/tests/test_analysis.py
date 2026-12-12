from contextlib import nullcontext

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.analysis import get_classifier, get_runner, get_session_factory
from app.api.dependencies import get_current_user
from app.core.config import Settings, get_settings
from app.main import app
from app.models import AIAnalysis, CustomerRequest, Import
from app.schemas.analysis import AnalysisJob, Classification
from app.services.analysis import AnalysisRunner
from app.services.csv_import import hash_message
from app.services.gemini import AIResult, AIServiceError
from tests.test_gemini import VALID


class FakeClassifier:
    """Answers from the message text: "bad" never works, "spoiler" ruins its whole batch."""

    model = "fake"

    def __init__(self) -> None:
        self.calls: list[list[str]] = []
        self.error: Exception | None = None

    def classify(self, messages: list[str]) -> list[AIResult | None]:
        self.calls.append(messages)
        if self.error:
            raise self.error
        if len(messages) > 1 and any("spoiler" in message for message in messages):
            return [None] * len(messages)
        return [self._answer(message) for message in messages]

    def _answer(self, message: str) -> AIResult | None:
        if "bad" in message:
            return None
        raw = VALID | ({"priority": "critical"} if "fire" in message else {})
        return AIResult(Classification.model_validate(raw), raw)


class InlineRunner(AnalysisRunner):
    def _launch(self, work) -> None:
        work()


@pytest.fixture
def classifier(client: TestClient, session: Session) -> FakeClassifier:
    fake, runner = FakeClassifier(), InlineRunner()
    app.dependency_overrides[get_classifier] = lambda: fake
    app.dependency_overrides[get_runner] = lambda: runner
    app.dependency_overrides[get_session_factory] = lambda: lambda: nullcontext(session)
    return fake


def add_requests(session: Session, *messages: str) -> list[CustomerRequest]:
    import_ = Import(user_id=get_current_user(session).id, filename="test.csv")
    import_.requests = [
        CustomerRequest(customer_message=message, content_hash=hash_message(message))
        for message in messages
    ]
    session.add(import_)
    session.commit()
    return import_.requests


def start(client: TestClient, limit: int | None = None) -> dict:
    response = client.post("/api/analysis", json={"limit": limit})
    assert response.status_code == 202
    return response.json()


def test_results_are_saved(client: TestClient, session: Session, classifier: FakeClassifier):
    late, fire = add_requests(session, "late parcel", "it caught fire")
    overview = start(client)
    assert (overview["pending"], overview["completed"], overview["failed"]) == (0, 2, 0)
    assert overview["job"] == {
        "running": False, "total": 2, "completed": 2, "failed": 0, "message": None,
    }  # fmt: skip
    assert (late.category, late.priority) == ("delivery", "high")
    assert late.analyses[0].model_name == "fake"
    assert late.analyses[0].raw_response == VALID
    assert late.analyses[0].requires_human_review is False
    # The AI said no review was needed, but critical requests always get one.
    assert fire.analyses[0].requires_human_review is True
    assert client.get("/api/dashboard/summary").json()["needs_review"] == 1


def test_limit_and_batches(client: TestClient, session: Session, classifier: FakeClassifier):
    add_requests(session, *(f"message {number}" for number in range(25)))
    assert start(client, limit=12)["pending"] == 13
    assert [len(call) for call in classifier.calls] == [10, 2]
    start(client)
    assert client.get("/api/analysis").json()["completed"] == 25


def test_one_message_cannot_spoil_the_others(
    client: TestClient, session: Session, classifier: FakeClassifier
):
    add_requests(session, "fine", "spoiler", "bad")
    overview = start(client)
    assert (overview["completed"], overview["failed"]) == (2, 1)
    assert classifier.calls == [["fine", "spoiler", "bad"], ["fine"], ["spoiler"], ["bad"]]


def test_failures_are_retried_after_new_requests(
    client: TestClient, session: Session, classifier: FakeClassifier
):
    add_requests(session, "bad")
    start(client)
    add_requests(session, "new")
    classifier.calls.clear()
    start(client, limit=1)
    assert classifier.calls == [["new"]]


def test_identical_messages_are_sent_once(
    client: TestClient, session: Session, classifier: FakeClassifier
):
    add_requests(session, "Where is it?", "where is  IT?")
    start(client)
    add_requests(session, "where is it?")
    start(client)
    assert [len(call) for call in classifier.calls] == [1]
    assert len(session.scalars(select(AIAnalysis)).all()) == 3


def test_human_choices_are_kept(client: TestClient, session: Session, classifier: FakeClassifier):
    (request,) = add_requests(session, "late parcel")
    request.category = "refund"
    session.commit()
    start(client)
    assert (request.category, request.priority) == ("refund", "high")
    assert request.analyses[0].category == "delivery"


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (AIServiceError("Limit reached."), "Limit reached."),
        (RuntimeError("secret detail"), "unexpected error"),
    ],
)
def test_service_errors_end_the_run_without_failing_requests(
    client: TestClient, session: Session, classifier: FakeClassifier, error, message
):
    add_requests(session, "one", "two")
    classifier.error = error
    overview = start(client)
    assert (overview["pending"], overview["failed"]) == (2, 0)
    assert overview["job"]["running"] is False
    assert message in overview["job"]["message"]
    assert "secret detail" not in overview["job"]["message"]


def test_stop_keeps_finished_batches(
    client: TestClient, session: Session, classifier: FakeClassifier
):
    add_requests(session, *(f"message {number}" for number in range(25)))
    answer = classifier.classify

    def stop_during_first_batch(messages):
        client.post("/api/analysis/stop")
        return answer(messages)

    classifier.classify = stop_during_first_batch
    overview = start(client)
    assert (overview["completed"], overview["pending"]) == (10, 15)
    assert "Stopped" in overview["job"]["message"]


def test_cannot_start_twice(client: TestClient, session: Session, classifier: FakeClassifier):
    add_requests(session, "one")
    busy = AnalysisRunner()
    busy._job = AnalysisJob(running=True, total=1)
    app.dependency_overrides[get_runner] = lambda: busy
    assert client.post("/api/analysis", json={}).status_code == 409
    assert classifier.calls == []


def test_nothing_to_analyze(client: TestClient, classifier: FakeClassifier):
    response = client.post("/api/analysis", json={})
    assert response.status_code == 422
    assert "already been analyzed" in response.json()["detail"]


def test_missing_key_is_explained(client: TestClient):
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, gemini_api_key="")
    assert client.get("/api/analysis").json()["configured"] is False
    response = client.post("/api/analysis", json={})
    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["detail"]
