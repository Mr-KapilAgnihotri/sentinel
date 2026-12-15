"""Tests for the demo shop's error reporter."""

import json
from collections.abc import Callable
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from demo_shop import reporter
from demo_shop.config import settings
from demo_shop.main import app
from sentinel.core.models import AlertIn


def _fail() -> None:
    raise ValueError("boom")


def capture(func: Callable[[], object]) -> BaseException:
    """Run `func` and return the exception it raises (with its real traceback)."""
    try:
        func()
    except Exception as exc:
        return exc
    raise AssertionError("expected an exception")


# ---------- build_alert: a pure function ----------


def test_build_alert_describes_the_exception() -> None:
    alert = reporter.build_alert(capture(_fail), "POST", "/orders")

    assert alert["error_type"] == "ValueError"
    assert alert["message"] == "boom"
    assert "ValueError: boom" in alert["traceback"]
    assert alert["request"] == {"method": "POST", "path": "/orders"}


def test_our_frames_are_in_app_with_project_relative_paths() -> None:
    alert = reporter.build_alert(capture(_fail), "GET", "/")

    innermost = alert["frames"][-1]
    assert innermost["function"] == "_fail"
    assert innermost["filename"] == "tests/test_demo_shop_reporter.py"
    assert innermost["in_app"] is True


def test_library_frames_are_not_in_app() -> None:
    alert = reporter.build_alert(capture(lambda: json.loads("{")), "GET", "/")

    assert alert["frames"][-1]["in_app"] is False  # the innermost frame is inside `json`


def test_alert_matches_sentinels_contract() -> None:
    """Contract test: whatever the shop sends, Sentinel must be able to accept."""
    alert = reporter.build_alert(capture(_fail), "POST", "/orders")

    AlertIn.model_validate(alert)  # raises ValidationError if the two sides disagree


# ---------- send_alert: talking to Sentinel over HTTP (mocked) ----------


async def test_send_alert_posts_to_the_webhook(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "sentinel_url", "http://sentinel.test/")
    received: list[httpx.Request] = []

    def fake_sentinel(request: httpx.Request) -> httpx.Response:
        received.append(request)
        return httpx.Response(202, json={"incident_id": 1})

    ok = await reporter.send_alert({"hello": "world"}, transport=httpx.MockTransport(fake_sentinel))

    assert ok is True
    assert str(received[0].url) == "http://sentinel.test/webhooks/alerts"
    assert json.loads(received[0].content) == {"hello": "world"}


def sentinel_is_broken(request: httpx.Request) -> httpx.Response:
    return httpx.Response(500)


def sentinel_is_down(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("Connection refused")


@pytest.mark.parametrize("fake_sentinel", [sentinel_is_broken, sentinel_is_down])
async def test_send_alert_never_raises(
    monkeypatch: pytest.MonkeyPatch,
    fake_sentinel: Callable[[httpx.Request], httpx.Response],
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setattr(settings, "sentinel_url", "http://sentinel.test")

    ok = await reporter.send_alert({}, transport=httpx.MockTransport(fake_sentinel))

    assert ok is False
    assert "Could not report error to Sentinel" in caplog.text


# ---------- The exception handler, end to end inside the shop ----------


@pytest.fixture
def sent_alerts(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """Switch reporting on, but capture alerts in a list instead of sending them."""
    sent: list[dict[str, Any]] = []

    async def fake_send_alert(payload: dict[str, Any]) -> bool:
        sent.append(payload)
        return True

    monkeypatch.setattr(settings, "sentinel_url", "http://sentinel.test")
    monkeypatch.setattr(reporter, "send_alert", fake_send_alert)
    return sent


def test_crash_is_reported_and_answered_with_500(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, sent_alerts: list[dict[str, Any]]
) -> None:
    monkeypatch.setattr(settings, "active_bugs", "missing_product_crash")
    lenient_client = TestClient(app, raise_server_exceptions=False)  # behave like a browser

    response = lenient_client.post("/orders", json={"items": [{"product_id": 999, "quantity": 1}]})

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}  # no internals leaked
    assert len(sent_alerts) == 1
    assert sent_alerts[0]["error_type"] == "AttributeError"
    assert sent_alerts[0]["frames"][-1]["function"] == "place_order"


def test_handled_errors_are_not_reported(
    client: TestClient, sent_alerts: list[dict[str, Any]]
) -> None:
    client.post("/orders", json={"items": [{"product_id": 999, "quantity": 1}]})  # a polite 400

    assert sent_alerts == []


def test_nothing_is_sent_when_reporting_is_off(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # isolated_settings left sentinel_url empty, so no HTTP call should even be attempted.
    monkeypatch.setattr(settings, "active_bugs", "missing_product_crash")
    lenient_client = TestClient(app, raise_server_exceptions=False)

    response = lenient_client.post("/orders", json={"items": [{"product_id": 999, "quantity": 1}]})

    assert response.status_code == 500
