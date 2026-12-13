from datetime import UTC, date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.models import AIAnalysis, CustomerRequest, Import
from app.services.trends import compare
from tests.test_gemini import VALID

LAST = datetime(2026, 11, 29, 12, tzinfo=UTC)


def add(session: Session, *groups: tuple[int, int, str | None]) -> Import:
    """Add requests, given as (days before the last one, how many, category)."""
    import_ = Import(user_id=get_current_user(session).id, filename="a.csv")
    import_.requests = [
        CustomerRequest(
            customer_message="Hi",
            content_hash="0" * 64,
            submitted_at=LAST - timedelta(days=days),
            category=category,
            priority="medium" if category else None,
            analyses=[AIAnalysis(model_name="t", raw_response={}, **VALID)]
            if category
            else [],
        )
        for days, count, category in groups
        for _ in range(count)
    ]  # fmt: skip
    session.add(import_)
    session.commit()
    return import_


def get(client: TestClient) -> dict:
    return client.get("/api/dashboard/trends").json()


@pytest.mark.parametrize(
    ("previous", "recent", "direction", "percent"),
    [
        (20, 64, "rising", 220),
        (64, 20, "falling", -69),
        (0, 8, "rising", None),
        # Small numbers vary a lot by chance, even when the percentage looks dramatic.
        (1, 3, None, None),
        (100, 110, None, None),
        (0, 0, None, None),
    ],
)
def test_only_clear_changes_are_trends(previous, recent, direction, percent):
    trend = compare("total", None, previous, recent)
    if direction is None:
        assert trend is None
    else:
        assert (trend.direction, trend.change_percent) == (direction, percent)


def test_rising_category_is_found(client: TestClient, session: Session):
    add(session, (27, 5, "delivery"), (20, 5, "delivery"), (13, 15, "delivery"),
        (0, 15, "delivery"), (27, 10, "refund"), (0, 10, "refund"))  # fmt: skip
    overview = get(client)
    assert len(overview["weeks"]) == 4
    assert overview["weeks"][-1]["end"] == "2026-11-29"
    assert overview["weeks"][-1]["start"] == "2026-11-23"
    assert overview["period_weeks"] == 2
    assert overview["analysis_complete"] is True
    found = {trend["value"]: trend for trend in overview["trends"]}
    assert found["delivery"]["previous"] == 10
    assert found["delivery"]["recent"] == 30
    assert "refund" not in found


def test_partial_first_week_is_dropped(client: TestClient, session: Session):
    add(session, (16, 1, "other"), (10, 1, "other"), (0, 1, "other"))
    weeks = get(client)["weeks"]
    assert [week["total"] for week in weeks] == [1, 1]
    assert date.fromisoformat(weeks[0]["start"]) == date(2026, 11, 16)


def test_categories_are_not_compared_when_half_is_unanalyzed(client: TestClient, session: Session):
    # Only the older requests are analyzed, so "delivery" would falsely appear to fall.
    add(session, (13, 20, "delivery"), (0, 20, None))
    overview = get(client)
    assert overview["analysis_complete"] is False
    assert overview["trends"] == []
    assert [week["total"] for week in overview["weeks"]] == [20, 20]


def test_undated_and_future_requests_are_ignored(client: TestClient, session: Session):
    assert get(client)["weeks"] == []
    import_ = add(session, (0, 1, "other"), (-40_000, 1, "other"))
    import_.requests.append(CustomerRequest(customer_message="Hi", content_hash="1" * 64))
    session.commit()
    assert [week["total"] for week in get(client)["weeks"]] == [1]
