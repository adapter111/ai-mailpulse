"""Deleting, restoring, and emptying the bin after a day."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.models import (
    ActionItem,
    AIAnalysis,
    AuditLog,
    BusinessReport,
    CustomerRequest,
    Import,
    RequestNote,
    User,
)
from app.services.analysis import analyze_batch
from app.services.bin import purge
from tests.conftest import FakeClassifier
from tests.test_analysis import add_requests, start
from tests.test_requests_api import make_request

CSV = b"message,id\nWhere is it?,A-1\nBroken lamp,A-2\n"


def make_import(user: User, filename: str = "a.csv") -> Import:
    return Import(
        user_id=user.id,
        filename=filename,
        requests=[
            make_request(
                f"T-{number}",
                f"message {number}",
                number,
                category="delivery",
                priority="high",
                analyses=[{"requires_human_review": True}],
            )
            for number in (1, 2)
        ],
    )


@pytest.fixture
def ids(session: Session) -> dict[str, int]:
    """One import with two requests and a report that has one action, and one log entry."""
    user = get_current_user(session)
    import_ = make_import(user)
    session.add(import_)
    session.flush()
    report = BusinessReport(
        import_id=import_.id,
        title="Report",
        executive_summary="Summary",
        report_content={},
        statistics={},
        actions=[
            ActionItem(
                title="Act",
                description="d",
                priority="high",
                source_data={},
                suggested_next_step="s",
            )
        ],
    )
    log = AuditLog(user_id=user.id, entity_type="request", entity_id=1, action="note_added")
    session.add_all([report, log])
    session.add(RequestNote(request_id=import_.requests[0].id, user_id=user.id, content="note"))
    session.commit()
    return {
        "import": import_.id,
        "request": import_.requests[0].id,
        "report": report.id,
        "log": log.id,
        "action": report.actions[0].id,
    }


def delete(client: TestClient, ids: dict, kind: str) -> None:
    assert client.post(f"/api/bin/{kind}/{ids[kind]}").status_code == 204


def restore(client: TestClient, ids: dict, kind: str) -> int:
    return client.post(f"/api/bin/{kind}/{ids[kind]}/restore").status_code


def binned(client: TestClient) -> list[tuple[str, int]]:
    return [(item["kind"], item["id"]) for item in client.get("/api/bin").json()]


def snapshot(client: TestClient) -> dict:
    """Everything that deleting a request, report or import should change."""
    paths = ("dashboard/summary", "dashboard/breakdown", "dashboard/trends", "requests")
    paths += ("imports", "reports", "actions", "analysis")
    return {path: client.get(f"/api/{path}").json() for path in paths}


@pytest.mark.parametrize("kind", ["import", "request", "report", "log"])
def test_delete_and_restore(client: TestClient, ids: dict, kind: str):
    before = snapshot(client)
    delete(client, ids, kind)
    (item,) = client.get("/api/bin").json()
    assert (item["kind"], item["id"]) == (kind, ids[kind])
    kept = datetime.fromisoformat(item["expires_at"]) - datetime.fromisoformat(item["deleted_at"])
    assert kept == timedelta(days=1)
    assert (snapshot(client) == before) is (kind == "log")
    # Deleting twice isn't possible.
    assert client.post(f"/api/bin/{kind}/{ids[kind]}").status_code == 404

    assert restore(client, ids, kind) == 204
    assert snapshot(client) == before
    assert binned(client) == []
    assert restore(client, ids, kind) == 404


def test_deleted_request_is_gone_everywhere(
    client: TestClient, session: Session, ids: dict, classifier: FakeClassifier
):
    delete(client, ids, "request")
    url = f"/api/requests/{ids['request']}"
    assert client.get(url).status_code == 404
    assert client.patch(url, json={"status": "closed"}).status_code == 404
    assert client.post(f"{url}/notes", json={"content": "x"}).status_code == 404
    assert client.post(f"{url}/analysis").status_code == 404
    assert classifier.calls == []
    assert client.get("/api/requests").json()["total"] == 1
    summary = client.get("/api/dashboard/summary").json()
    assert (summary["total_requests"], summary["needs_review"]) == (1, 1)


def test_deleting_an_import_hides_what_it_holds(client: TestClient, ids: dict):
    delete(client, ids, "request")
    delete(client, ids, "import")
    assert client.get("/api/requests").json()["total"] == 0
    for path in ("imports", "reports", "actions"):
        assert client.get(f"/api/{path}").json() == []
    assert client.get(f"/api/reports/{ids['report']}").status_code == 404
    assert client.post("/api/reports", json={"import_id": ids["import"]}).status_code == 404
    url = f"/api/actions/{ids['action']}"
    assert client.patch(url, json={"approval_status": "approved"}).status_code == 404
    # The request comes back with its import only as far as it was there before.
    assert binned(client) == [("import", ids["import"])]
    assert restore(client, ids, "request") == 404
    assert restore(client, ids, "import") == 204
    assert client.get("/api/requests").json()["total"] == 1
    assert binned(client) == [("request", ids["request"])]


def test_deleted_requests_are_not_analyzed(
    client: TestClient, session: Session, classifier: FakeClassifier
):
    first, second = add_requests(session, "one", "two")
    client.post(f"/api/bin/request/{first.id}")
    assert client.get("/api/analysis").json()["pending"] == 1
    # It was deleted after the run had chosen it.
    assert analyze_batch(session, classifier, [first.id, second.id]) == (1, 0)
    assert classifier.calls == [["two"]]


def test_deleted_file_can_be_imported_again(client: TestClient):
    def upload():
        return client.post(
            "/api/imports",
            files={"file": ("a.csv", CSV)},
            data={"customer_message": "message", "external_id": "id"},
        )

    import_id = upload().json()["id"]
    assert upload().status_code == 422
    client.post(f"/api/bin/import/{import_id}")
    assert upload().json()["processed_records"] == 2


def test_log_entries(client: TestClient, ids: dict):
    delete(client, ids, "report")
    page = client.get("/api/audit").json()
    assert [entry["action"] for entry in page["items"]] == ["deleted", "note_added"]
    assert page["items"][0]["entity_name"] == "Report"
    assert page["items"][0]["entity_exists"] is False

    delete(client, ids, "log")
    # Deleting an entry isn't logged.
    assert client.get("/api/audit").json()["total"] == 1
    item = client.get("/api/bin").json()[0]
    assert (item["kind"], item["entry"]["action"]) == ("log", "note_added")


def test_human_choice_survives_deleting_the_log(
    client: TestClient, session: Session, classifier: FakeClassifier
):
    (request,) = add_requests(session, "late parcel")
    client.patch(f"/api/requests/{request.id}", json={"category": "refund"})
    for entry in client.get("/api/audit").json()["items"]:
        client.post(f"/api/bin/log/{entry['id']}")
    start(client)
    detail = client.post(f"/api/requests/{request.id}/analysis").json()
    assert detail["category"] == "refund"


def test_bin_is_emptied_after_a_day(client: TestClient, session: Session, ids: dict):
    for kind in ("log", "report", "request"):
        delete(client, ids, kind)
    assert purge(session) == 0

    def age(table: str, hours: int) -> None:
        moment = datetime.now(UTC) - timedelta(hours=hours)
        session.execute(
            text(f"UPDATE {table} SET deleted_at = :at WHERE deleted_at IS NOT NULL"),
            {"at": moment},
        )
        session.commit()

    age("requests", 25)
    age("business_reports", 23)
    # Its day is over, so it can't be restored even before it is really gone.
    assert restore(client, ids, "request") == 404
    assert ("request", ids["request"]) not in binned(client)
    assert purge(session) == 1
    assert session.scalar(select(func.count()).select_from(CustomerRequest)) == 1
    assert session.scalar(select(func.count()).select_from(RequestNote)) == 0
    assert restore(client, ids, "report") == 204

    delete(client, ids, "import")
    age("imports", 25)
    purge(session)
    for model in (Import, CustomerRequest, AIAnalysis, BusinessReport, ActionItem):
        assert session.scalar(select(func.count()).select_from(model)) == 0


@pytest.mark.parametrize("kind", ["import", "request", "report", "log"])
def test_delete_for_good(client: TestClient, session: Session, ids: dict, kind: str):
    url = f"/api/bin/{kind}/{ids[kind]}"
    # It has to be in the bin first.
    assert client.delete(url).status_code == 404
    delete(client, ids, kind)
    assert client.delete(url).status_code == 204
    assert binned(client) == []
    assert restore(client, ids, kind) == 404
    assert client.delete(url).status_code == 404

    left = {
        model: session.scalar(select(func.count()).select_from(model))
        for model in (Import, CustomerRequest, RequestNote, BusinessReport, ActionItem)
    }
    expected = {
        "import": (0, 0, 0, 0, 0),
        "request": (1, 1, 0, 1, 1),
        "report": (1, 2, 1, 0, 0),
        "log": (1, 2, 1, 1, 1),
    }
    assert tuple(left.values()) == expected[kind]
    latest = client.get("/api/audit").json()["items"]
    assert [entry["action"] for entry in latest] == (
        [] if kind == "log" else ["deleted_for_good", "deleted", "note_added"]
    )


def test_other_users_records(client: TestClient, session: Session):
    other = User(email="other@example.com")
    session.add(other)
    session.flush()
    import_ = make_import(other)
    log = AuditLog(user_id=other.id, entity_type="request", entity_id=1, action="x")
    session.add_all([import_, log])
    session.commit()
    targets = {"import": import_.id, "request": import_.requests[0].id, "log": log.id}
    for kind, record_id in targets.items():
        assert client.post(f"/api/bin/{kind}/{record_id}").status_code == 404
    import_.deleted_at = datetime.now(UTC)
    session.commit()
    assert binned(client) == []
    assert client.post(f"/api/bin/import/{import_.id}/restore").status_code == 404
    assert client.delete(f"/api/bin/import/{import_.id}").status_code == 404


def test_unknown_kind(client: TestClient):
    assert client.post("/api/bin/user/1").status_code == 422


def change(client: TestClient, action: str, *targets: tuple[str, int]) -> int:
    items = [{"kind": kind, "id": record_id} for kind, record_id in targets]
    response = client.post("/api/bin", json={"action": action, "items": items})
    assert response.status_code == 200
    return response.json()["changed"]


def test_change_many(client: TestClient, session: Session, ids: dict):
    before = snapshot(client)
    targets = [("request", record_id) for record_id in client.get("/api/requests/ids").json()]
    targets.append(("log", ids["log"]))
    assert len(targets) == 3
    # Records that don't exist or are listed twice don't get in the way.
    assert change(client, "delete", *targets, targets[0], ("request", 999_999)) == 3
    assert change(client, "delete", *targets) == 0
    assert client.get("/api/requests").json()["total"] == 0
    assert sorted(binned(client)) == sorted(targets)
    actions = [entry["action"] for entry in client.get("/api/audit").json()["items"]]
    assert actions == ["deleted", "deleted"]

    assert change(client, "restore", *targets) == 3
    assert snapshot(client) == before

    # Only what is in the bin can be deleted for good.
    assert change(client, "delete_for_good", *targets) == 0
    change(client, "delete", targets[0], targets[2])
    assert change(client, "delete_for_good", *targets) == 2
    assert binned(client) == []
    assert client.get("/api/requests/ids").json() == [targets[1][1]]


def test_select_all_follows_the_filters(client: TestClient, ids: dict):
    first, second = client.get("/api/requests/ids").json()
    client.patch(f"/api/requests/{first}", json={"status": "resolved"})
    assert client.get("/api/requests/ids?view=new").json() == [second]
    assert client.get("/api/requests/ids?view=resolved").json() == [first]
    assert client.get("/api/requests/ids?search=nothing").json() == []
    delete(client, ids, "report")
    # Deleting, the status change and agreeing with the AI by resolving, and the report.
    assert len(client.get("/api/audit/ids").json()) == 4
    assert len(client.get("/api/audit/ids?type=report").json()) == 1


def test_change_many_leaves_other_users_alone(client: TestClient, session: Session):
    other = User(email="other@example.com")
    session.add(other)
    session.flush()
    import_ = make_import(other)
    session.add(import_)
    session.commit()
    targets = ("import", import_.id), ("request", import_.requests[0].id)
    assert client.get("/api/requests/ids").json() == []
    assert change(client, "delete", *targets) == 0
    import_.deleted_at = datetime.now(UTC)
    session.commit()
    assert change(client, "restore", *targets) == 0
    assert change(client, "delete_for_good", *targets) == 0


@pytest.mark.parametrize(
    "body",
    [
        {"action": "delete", "items": []},
        {"action": "burn", "items": [{"kind": "request", "id": 1}]},
        {"action": "delete", "items": [{"kind": "user", "id": 1}]},
        {"action": "delete", "items": [{"kind": "request", "id": 2**31}]},
    ],
)
def test_change_many_refuses_bad_input(client: TestClient, body: dict):
    assert client.post("/api/bin", json=body).status_code == 422
