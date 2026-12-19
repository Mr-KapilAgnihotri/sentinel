"""Validate the benchmark itself: every answer key must match what really happens.

If a scenario's trigger no longer crashes, or crashes somewhere else, the benchmark is
wrong, and grading Sentinel against it would be meaningless. These tests prevent that.
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from demo_shop import bugs
from demo_shop.config import settings
from demo_shop.main import app
from sentinel.core.fingerprint import culprit_frame
from sentinel.core.models import AlertIn
from sentinel.evals.scenarios import BENCHMARK_DIR, Scenario, load_scenarios

SCENARIOS = load_scenarios()


def send(scenario: Scenario) -> int:
    """Send the scenario's trigger request like a browser would; return the status code."""
    browser = TestClient(app, raise_server_exceptions=False)
    trigger = scenario.trigger
    response = browser.request(trigger.method, trigger.path, json=trigger.body)
    status_code: int = response.status_code
    return status_code


def test_every_planted_bug_has_a_scenario_and_vice_versa() -> None:
    assert {scenario.id for scenario in SCENARIOS} == bugs.KNOWN_BUGS


def test_scenario_files_are_named_after_their_id() -> None:
    for path in BENCHMARK_DIR.glob("*.yaml"):
        assert path.stem in {scenario.id for scenario in SCENARIOS}, path.name


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda scenario: scenario.id)
def test_bug_on_produces_the_documented_symptom(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    sent_alerts: list[dict[str, Any]],
    scenario: Scenario,
) -> None:
    monkeypatch.setattr(settings, "active_bugs", scenario.id)

    status = send(scenario)

    assert status == scenario.symptom.status_code
    assert len(sent_alerts) == 1, "exactly one alert should reach Sentinel"
    alert = AlertIn.model_validate(sent_alerts[0])
    assert alert.error_type == scenario.symptom.error_type
    frame = culprit_frame(alert.frames)
    assert frame.filename == scenario.symptom.crash_site.file
    assert frame.function == scenario.symptom.crash_site.function


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda scenario: scenario.id)
def test_bug_off_request_is_healthy(
    client: TestClient, sent_alerts: list[dict[str, Any]], scenario: Scenario
) -> None:
    status = send(scenario)

    assert status == scenario.symptom.healthy_status_code
    assert sent_alerts == []  # no crash, so nothing reported
