"""Tests for Sentinel's alert ingestion and deduplication."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from sentinel.core.fingerprint import compute_fingerprint, culprit
from sentinel.core.models import AlertIn


def make_alert(**overrides: Any) -> dict[str, Any]:
    """A realistic alert body; pass keyword arguments to change any field."""
    alert: dict[str, Any] = {
        "service": "demo-shop",
        "error_type": "AttributeError",
        "message": "'NoneType' object has no attribute 'stock'",
        "traceback": "Traceback (most recent call last): ...",
        "frames": [
            {
                "filename": "apps/demo_shop/main.py",
                "lineno": 56,
                "function": "create_order",
                "in_app": True,
            },
            {
                "filename": "apps/demo_shop/services.py",
                "lineno": 51,
                "function": "place_order",
                "in_app": True,
            },
        ],
        "request": {"method": "POST", "path": "/orders"},
        "occurred_at": "2026-12-06T21:00:00Z",
    }
    alert.update(overrides)
    return alert


# ---------- Unit tests: fingerprinting ----------


def test_culprit_is_the_innermost_app_frame() -> None:
    alert = AlertIn.model_validate(make_alert())
    assert culprit(alert) == "apps/demo_shop/services.py:place_order"


def test_library_frames_are_skipped_when_finding_the_culprit() -> None:
    body = make_alert()
    body["frames"].append(
        {
            "filename": "site-packages/pydantic/main.py",
            "lineno": 9,
            "function": "__init__",
            "in_app": False,
        }
    )
    alert = AlertIn.model_validate(body)
    assert culprit(alert) == "apps/demo_shop/services.py:place_order"


def test_fingerprint_ignores_line_numbers_and_message() -> None:
    first = AlertIn.model_validate(make_alert())
    moved = make_alert(message="'NoneType' object has no attribute 'price'")
    moved["frames"][-1]["lineno"] = 99  # someone edited the file; the line moved
    second = AlertIn.model_validate(moved)

    assert compute_fingerprint(first) == compute_fingerprint(second)


def test_different_error_types_get_different_fingerprints() -> None:
    first = AlertIn.model_validate(make_alert())
    second = AlertIn.model_validate(make_alert(error_type="KeyError"))

    assert compute_fingerprint(first) != compute_fingerprint(second)


# ---------- Integration tests: the webhook ----------


def test_first_alert_creates_an_incident(sentinel_client: TestClient) -> None:
    response = sentinel_client.post("/webhooks/alerts", json=make_alert())

    assert response.status_code == 202
    assert response.json() == {"incident_id": 1, "created": True, "occurrences": 1}


def test_duplicate_alerts_are_grouped_into_one_incident(sentinel_client: TestClient) -> None:
    for _ in range(3):
        response = sentinel_client.post("/webhooks/alerts", json=make_alert())

    assert response.json() == {"incident_id": 1, "created": False, "occurrences": 3}
    assert len(sentinel_client.get("/incidents").json()) == 1


def test_different_errors_become_separate_incidents(sentinel_client: TestClient) -> None:
    sentinel_client.post("/webhooks/alerts", json=make_alert())
    sentinel_client.post("/webhooks/alerts", json=make_alert(error_type="KeyError"))

    assert len(sentinel_client.get("/incidents").json()) == 2


def test_incident_can_be_read_back(sentinel_client: TestClient) -> None:
    sentinel_client.post("/webhooks/alerts", json=make_alert())

    incident = sentinel_client.get("/incidents/1").json()

    assert incident["culprit"] == "apps/demo_shop/services.py:place_order"
    assert incident["status"] == "open"


def test_missing_incident_returns_404(sentinel_client: TestClient) -> None:
    assert sentinel_client.get("/incidents/999").status_code == 404


@pytest.mark.parametrize(
    "body",
    [make_alert(frames=[]), make_alert(service=""), {"service": "demo-shop"}],
    ids=["no-frames", "empty-service", "missing-fields"],
)
def test_malformed_alerts_are_rejected(sentinel_client: TestClient, body: dict[str, Any]) -> None:
    assert sentinel_client.post("/webhooks/alerts", json=body).status_code == 422
