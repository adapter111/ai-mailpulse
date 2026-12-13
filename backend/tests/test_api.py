import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import Settings
from app.core.database import get_session
from app.main import app
from app.models import AIAnalysis, CustomerRequest, Import


def add_request(import_: Import, *, status: str = "new", reviews: list[tuple[bool, str]] = ()):
    request = CustomerRequest(
        import_=import_,
        customer_message="Where is my parcel?",
        content_hash="0" * 64,
        status=status,
    )
    for requires_human_review, review_status in reviews:
        request.analyses.append(
            AIAnalysis(
                model_name="test",
                category="delivery",
                priority="high",
                sentiment="negative",
                summary="Late parcel",
                suggested_action="Contact courier",
                confidence_level="high",
                reasoning="Asks about a parcel",
                requires_human_review=requires_human_review,
                raw_response={},
                review_status=review_status,
            )
        )


def test_health_reports_key_presence_without_leaking_it(client: TestClient):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": True, "gemini_configured": True}
    assert "test-secret-key" not in response.text


def test_health_is_503_when_database_is_down(client: TestClient):
    unreachable = create_engine("postgresql+psycopg://nobody@127.0.0.1:1/none")
    app.dependency_overrides[get_session] = lambda: Session(unreachable)
    response = client.get("/api/health")
    assert response.status_code == 503
    assert response.json()["database"] is False


@pytest.mark.parametrize(("key", "expected"), [("", False), ("  ", False), ("abc", True)])
def test_gemini_configured(key: str, expected: bool):
    assert Settings(_env_file=None, gemini_api_key=key).gemini_configured is expected


def test_summary_is_zero_on_an_empty_database(client: TestClient):
    assert client.get("/api/dashboard/summary").json() == {
        "total_requests": 0,
        "open_requests": 0,
        "new_requests": 0,
        "needs_review": 0,
        "total_imports": 0,
    }


def test_summary_counts(client: TestClient, session: Session):
    import_ = Import(user_id=get_current_user(session).id, filename="sample.csv")
    add_request(import_, reviews=[(True, "pending")])
    add_request(import_, status="in_progress", reviews=[(True, "accepted")])
    # Only the latest analysis counts, so this one no longer needs review.
    add_request(import_, status="resolved", reviews=[(True, "pending"), (False, "pending")])
    add_request(import_, status="closed")
    session.add(import_)
    session.flush()

    assert client.get("/api/dashboard/summary").json() == {
        "total_requests": 4,
        "open_requests": 2,
        # The other open one is in progress.
        "new_requests": 1,
        "needs_review": 1,
        "total_imports": 1,
    }
