from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.models import AIAnalysis, AuditLog, CustomerRequest, Import, User
from tests.test_gemini import VALID


def make_request(external_id: str, message: str, day: int | None = None, **values):
    """A request. `analyses` lists overrides for each of its analyses, oldest first."""
    analyses = values.pop("analyses", [])
    return CustomerRequest(
        external_id=external_id,
        customer_message=message,
        content_hash="0" * 64,
        submitted_at=datetime(2026, 11, day, tzinfo=UTC) if day else None,
        analyses=[
            AIAnalysis(model_name="test", raw_response={}, **(VALID | changes))
            for changes in analyses
        ],
        **values,
    )


@pytest.fixture
def requests(session: Session) -> dict[str, CustomerRequest]:
    items = [
        make_request(
            "T-1", "Where is my parcel?", 1, category="delivery", priority="high", analyses=[{}]
        ),
        make_request(
            "T-2", "Charged twice, 100% sure", 3, category="payment", priority="critical",
            status="resolved", analyses=[{"requires_human_review": True}],
        ),
        # Analyzed twice: only the second result counts.
        make_request(
            "T-3", "Thanks!", 2, category="positive_feedback", priority="low",
            analyses=[
                {"requires_human_review": True},
                {"sentiment": "positive", "summary": "Happy customer"},
            ],
        ),
        make_request("T-4", "Not analyzed yet"),
    ]  # fmt: skip
    session.add(Import(user_id=get_current_user(session).id, filename="own.csv", requests=items))
    other = User(email="other@example.com")
    session.add(other)
    session.flush()
    session.add(
        Import(
            user_id=other.id,
            filename="other.csv",
            requests=[make_request("X-1", "Someone else's", category="other", analyses=[{}])],
        )
    )
    session.commit()
    return {item.external_id: item for item in session.scalars(select(CustomerRequest))}


def ids(client: TestClient, **params) -> list[str]:
    response = client.get("/api/requests", params=params)
    assert response.status_code == 200
    return [item["external_id"] for item in response.json()["items"]]


def test_list_is_newest_first_with_undated_last(client: TestClient, requests):
    page = client.get("/api/requests").json()
    assert [item["external_id"] for item in page["items"]] == ["T-2", "T-3", "T-1", "T-4"]
    assert (page["total"], page["page"], page["pages"]) == (4, 1, 1)
    thanks, pending = page["items"][1], page["items"][3]
    assert thanks["summary"] == "Happy customer"
    assert thanks["sentiment"] == "positive"
    assert thanks["needs_review"] is False
    assert pending["summary"] is None
    assert pending["needs_review"] is False


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"category": "delivery"}, ["T-1"]),
        ({"priority": "critical"}, ["T-2"]),
        ({"status": "resolved"}, ["T-2"]),
        ({"sentiment": "positive"}, ["T-3"]),
        # Flagged, but already resolved.
        ({"needs_review": True}, []),
        ({"search": "WHERE is"}, ["T-1"]),
        ({"search": "t-4"}, ["T-4"]),
        ({"search": "happy"}, ["T-3"]),
        # % is an ordinary character, not a wildcard.
        ({"search": "100%"}, ["T-2"]),
        ({"search": "t%s"}, []),
        ({"sentiment": "negative", "priority": "high"}, ["T-1"]),
    ],
)
def test_filters(client: TestClient, requests, params: dict, expected: list[str]):
    assert ids(client, **params) == expected


def test_pages(client: TestClient, session: Session):
    items = [make_request(f"N-{number}", "Hello") for number in range(30)]
    session.add(Import(user_id=get_current_user(session).id, filename="a.csv", requests=items))
    session.commit()
    first, second = ids(client), ids(client, page=2)
    assert (len(first), len(second)) == (25, 5)
    assert len({*first, *second}) == 30
    assert client.get("/api/requests").json()["pages"] == 2
    # Past the end, the last page is returned.
    assert client.get("/api/requests", params={"page": 99}).json()["page"] == 2


@pytest.mark.parametrize("params", [{"category": "nope"}, {"page": 0}, {"search": "a\0b"}])
def test_invalid_filters(client: TestClient, params: dict):
    assert client.get("/api/requests", params=params).status_code == 422


def test_details(client: TestClient, requests):
    detail = client.get(f"/api/requests/{requests['T-3'].id}").json()
    assert detail["filename"] == "own.csv"
    assert detail["analysis"]["summary"] == "Happy customer"
    pending = client.get(f"/api/requests/{requests['T-4'].id}").json()
    assert pending["analysis"] is None


def test_unknown_and_other_users_requests(client: TestClient, requests):
    for request_id in (2_000_000_000, requests["X-1"].id):
        assert client.get(f"/api/requests/{request_id}").status_code == 404
        response = client.patch(f"/api/requests/{request_id}", json={"status": "closed"})
        assert response.status_code == 404


def test_status_change_is_logged_once(client: TestClient, session: Session, requests):
    url = f"/api/requests/{requests['T-1'].id}"
    for _ in range(2):
        assert client.patch(url, json={"status": "in_progress"}).json()["status"] == "in_progress"
    (entry,) = session.scalars(select(AuditLog)).all()
    assert (entry.entity_type, entry.entity_id) == ("request", requests["T-1"].id)
    assert (entry.old_value, entry.new_value) == ({"status": "new"}, {"status": "in_progress"})
    assert client.get("/api/dashboard/summary").json()["open_requests"] == 3
    assert client.patch(url, json={"status": "nope"}).status_code == 422


def test_breakdown(client: TestClient, requests):
    breakdown = client.get("/api/dashboard/breakdown").json()
    categories = {item["value"]: item for item in breakdown["by_category"]}
    assert len(categories) == 8
    assert categories["delivery"] == {"value": "delivery", "count": 1, "percent": 33.3}
    # Belongs to another user.
    assert categories["other"]["count"] == 0
    assert [item["count"] for item in breakdown["by_priority"]] == [1, 0, 1, 1]
    assert [item["count"] for item in breakdown["by_sentiment"]] == [1, 0, 2]
    assert breakdown["uncategorized"] == 1


def test_breakdown_without_requests(client: TestClient):
    breakdown = client.get("/api/dashboard/breakdown").json()
    assert {item["percent"] for item in breakdown["by_category"]} == {0}


def test_languages(client: TestClient, session: Session):
    polish = {"language": "pl", "translation": "Where is my parcel?"}
    session.add(
        Import(
            user_id=get_current_user(session).id,
            filename="a.csv",
            requests=[
                make_request("L-1", "Gdzie jest paczka?", 3, analyses=[polish]),
                make_request("L-2", "Wo ist es?", 2, analyses=[{"language": "de"}]),
                make_request("L-3", "Gdzie to jest?", 1, analyses=[{"language": "pl"}]),
                # Analyzed before languages were added.
                make_request("L-4", "Old", analyses=[{"language": None}]),
            ],
        )
    )
    session.commit()
    assert ids(client, language="pl") == ["L-1", "L-3"]
    assert ids(client, language="fr") == []
    # English words find messages in other languages.
    assert ids(client, search="my parcel") == ["L-1"]
    assert client.get("/api/requests", params={"language": "Polish"}).status_code == 422
    assert client.get("/api/dashboard/breakdown").json()["by_language"] == [
        {"value": "pl", "count": 2, "percent": 66.7},
        {"value": "de", "count": 1, "percent": 33.3},
    ]
    first = client.get("/api/requests", params={"language": "pl"}).json()["items"][0]
    detail = client.get(f"/api/requests/{first['id']}").json()
    assert detail["analysis"]["translation"] == "Where is my parcel?"


def test_views(client: TestClient, requests):
    # T-2 is resolved already.
    client.patch(f"/api/requests/{requests['T-3'].id}", json={"status": "closed"})
    client.patch(f"/api/requests/{requests['T-1'].id}", json={"status": "in_progress"})
    assert ids(client, view="new") == ["T-4"]
    assert ids(client, view="in_progress") == ["T-1"]
    assert ids(client, view="resolved") == ["T-2", "T-3"]
    assert ids(client, view="new", status="resolved") == []

    def counts(**params) -> list[int]:
        found = client.get("/api/requests", params=params).json()["view_counts"]
        return [found[view] for view in ("new", "in_progress", "resolved", "all")]

    # The counts don't depend on the open tab or status, only on the other filters.
    assert counts() == counts(view="resolved") == counts(view="new", status="new") == [1, 1, 2, 4]
    assert counts(category="delivery") == [0, 1, 0, 1]

    client.patch(f"/api/requests/{requests['T-2'].id}", json={"status": "new"})
    assert counts() == [2, 1, 1, 4]
    assert client.get("/api/requests", params={"view": "nope"}).status_code == 422


def test_resolving_counts_as_agreeing_with_the_ai(client: TestClient, requests: dict):
    request_id = requests["T-1"].id

    def change(**values) -> str:
        response = client.patch(f"/api/requests/{request_id}", json=values)
        assert response.status_code == 200
        return response.json()["analysis"]["review_status"]

    assert change(status="in_progress") == "pending"
    assert change(status="resolved") == "accepted"
    assert change(status="closed") == "accepted"
    assert change(status="new") == "pending"
    assert client.get("/api/learning").json()["overall"]["reviewed"] == 0

    # A correction stays a correction.
    assert change(priority="low") == "modified"
    assert change(status="resolved") == "modified"
    assert change(status="new") == "modified"


def test_only_new_requests_need_review(client: TestClient, requests: dict):
    request_id = requests["T-2"].id

    def waiting(status: str) -> tuple[int, list[str]]:
        client.patch(f"/api/requests/{request_id}", json={"status": status})
        summary = client.get("/api/dashboard/summary").json()
        return summary["needs_review"], ids(client, needs_review=True)

    assert waiting("new") == (1, ["T-2"])
    assert waiting("in_progress") == (0, [])
