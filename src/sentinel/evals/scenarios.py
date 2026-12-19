"""Benchmark scenarios: the answer key Sentinel's AI will be graded against.

Each YAML file in benchmarks/incidents/ describes one planted bug: how to trigger it,
what the crash looks like, and the true root cause and fix.
"""

from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

# scenarios.py -> evals -> sentinel -> src -> project root
BENCHMARK_DIR = Path(__file__).resolve().parents[3] / "benchmarks" / "incidents"


class StrictModel(BaseModel):
    """Base for every scenario model: unknown keys are errors, so YAML typos can't hide."""

    model_config = ConfigDict(extra="forbid")


class Location(StrictModel):
    """A place in the code: which file, which function."""

    file: str
    function: str


class Trigger(StrictModel):
    """The HTTP request that makes the bug fire."""

    method: Literal["GET", "POST"]
    path: str
    body: dict[str, Any] | None = None


class Symptom(StrictModel):
    """What the failure looks like from the outside."""

    status_code: int  # what the client receives while the bug is ON
    healthy_status_code: int  # what the same request returns while the bug is OFF
    error_type: str  # the exception class name, e.g. "AttributeError"
    crash_site: Location  # where the exception surfaces (innermost frame in our code)


class GroundTruth(StrictModel):
    """The correct diagnosis: what Sentinel should conclude."""

    root_cause_location: Location  # where the faulty code really is (may differ from crash_site)
    root_cause: str
    fix: str
    keywords: list[str] = Field(min_length=1)  # terms a good diagnosis should mention


class Scenario(StrictModel):
    """One benchmark incident."""

    id: str  # must equal the planted bug id and the file name
    title: str
    difficulty: Literal["easy", "medium", "hard"]
    trigger: Trigger
    symptom: Symptom
    ground_truth: GroundTruth


def load_scenario(path: Path) -> Scenario:
    """Read and validate one scenario file."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return Scenario.model_validate(data)


def load_scenarios(directory: Path = BENCHMARK_DIR) -> list[Scenario]:
    """Read every scenario in the directory, sorted by file name for a stable order."""
    return [load_scenario(path) for path in sorted(directory.glob("*.yaml"))]
