from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CustomerRequest

CSV = b"""ticket_id,created_at,message
T-1,2026-11-01,Where is my order?
T-2,2026-11-02,Where is my order?
T-1,2026-11-01,where is my  ORDER?
T-3,03/04/2026,I want a refund
T-4,2026-11-05,
"""
MAPPING = {
    "customer_message": "message",
    "external_id": "ticket_id",
    "submitted_at": "created_at",
}


def upload(client: TestClient, path: str = "", content: bytes = CSV, data: dict | None = None):
    return client.post(
        f"/api/imports{path}", files={"file": ("requests.csv", content)}, data=data or {}
    )


def test_preview_suggests_mapping_and_saves_nothing(client: TestClient):
    response = upload(client, "/preview")
    assert response.status_code == 200
    preview = response.json()
    assert preview["columns"] == ["ticket_id", "created_at", "message"]
    assert preview["total_rows"] == 5
    assert preview["sample_rows"][0] == ["T-1", "2026-11-01", "Where is my order?"]
    assert preview["missing_values"] == {"ticket_id": 0, "created_at": 0, "message": 1}
    assert preview["mapping"] == MAPPING
    check = preview["check"]
    assert (check["ready"], check["duplicates"], check["failed"]) == (3, 1, 1)
    assert check["unreadable_dates"] == 1
    assert [issue["line"] for issue in check["issues"]] == [4, 5, 6]
    assert client.get("/api/imports").json() == []


def test_preview_without_recognized_columns(client: TestClient):
    preview = upload(client, "/preview", b"foo,bar\n1,Hello\n").json()
    assert preview["mapping"]["customer_message"] is None
    assert preview["check"] is None


def test_preview_uses_chosen_mapping(client: TestClient):
    preview = upload(client, "/preview", data={"customer_message": "ticket_id"}).json()
    assert preview["mapping"] == {
        "customer_message": "ticket_id",
        "external_id": None,
        "submitted_at": None,
    }


def test_import_saves_rows_and_statistics(client: TestClient, session: Session):
    response = upload(client, data=MAPPING)
    assert response.status_code == 201
    result = response.json()
    assert result["filename"] == "requests.csv"
    assert result["status"] == "completed"
    assert result["total_records"] == 5
    assert result["processed_records"] == 3
    assert result["duplicate_records"] == 1
    assert result["failed_records"] == 1

    saved = session.scalars(select(CustomerRequest).order_by(CustomerRequest.external_id)).all()
    assert [request.external_id for request in saved] == ["T-1", "T-2", "T-3"]
    assert [request.submitted_at is None for request in saved] == [False, False, True]
    assert [item["id"] for item in client.get("/api/imports").json()] == [result["id"]]
    assert client.get("/api/dashboard/summary").json()["total_requests"] == 3


def test_same_file_cannot_be_imported_twice(client: TestClient):
    assert upload(client, data=MAPPING).status_code == 201
    assert upload(client, "/preview", data=MAPPING).json()["check"]["ready"] == 0
    response = upload(client, data=MAPPING)
    assert response.status_code == 422
    assert "no new requests" in response.json()["detail"]
    assert len(client.get("/api/imports").json()) == 1


def test_duplicates_without_ids_need_the_same_date(client: TestClient):
    content = b"date,message\n2026-01-01,Hi\n2026-01-02,Hi\n2026-01-01,Hi\n"
    data = {"customer_message": "message", "submitted_at": "date"}
    result = upload(client, content=content, data=data).json()
    assert (result["processed_records"], result["duplicate_records"]) == (2, 1)
    assert upload(client, content=content, data=data).status_code == 422


def test_unusable_file_is_explained(client: TestClient):
    for path in ("", "/preview"):
        response = upload(client, path, b"id,message\n", MAPPING)
        assert response.status_code == 422
        assert response.json() == {"detail": "The file has column names but no rows."}
