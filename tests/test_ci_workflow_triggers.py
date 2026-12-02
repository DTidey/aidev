"""Tests for the CI workflow triggers -- packet 16-ci-on-pr-description-edit."""

from __future__ import annotations

import copy
from collections.abc import Callable
from pathlib import Path

import pytest
import yaml

CI = Path(".github/workflows/ci.yml")
PR_TYPES = ["opened", "edited", "synchronize", "reopened"]
VALIDATE_STEP = "Validate PR template and spec linkage"


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def trigger(workflow: dict) -> dict | list | str:
    # PyYAML (YAML 1.1) loads the bare key `on` as boolean True.
    return workflow.get("on", workflow.get(True))


def trigger_errors(workflow: dict) -> list[str]:
    """Differences from the required CI triggers and the `CI / test` check name."""
    errors: list[str] = []
    events = trigger(workflow)
    if not isinstance(events, dict):
        return [f"`on` must be a mapping, got {events!r}"]
    if sorted(events) != ["pull_request", "push"]:
        errors.append(f"events must be pull_request and push, got {sorted(events)}")
    pull_request = events.get("pull_request") or {}
    if pull_request != {"types": PR_TYPES}:
        errors.append(f"pull_request must be {{'types': {PR_TYPES}}}, got {pull_request!r}")
    if events.get("push") != {"branches": ["main"]}:
        errors.append(f"push must be {{'branches': ['main']}}, got {events.get('push')!r}")
    if workflow.get("name") != "CI" or list(workflow.get("jobs", {})) != ["test"]:
        errors.append("required check `CI / test` needs workflow name CI and one job `test`")
    elif "name" in workflow["jobs"]["test"]:
        errors.append("job `test` must not set `name`, it changes the check name")
    return errors


def _validate_step(workflow: dict) -> dict:
    (step,) = [s for s in workflow["jobs"]["test"]["steps"] if s.get("name") == VALIDATE_STEP]
    return step


# AC1: exact pull_request types and push branches
def test_ci_trigger_types_and_branches() -> None:
    events = trigger(_load(CI))
    assert events == {"pull_request": {"types": PR_TYPES}, "push": {"branches": ["main"]}}


# AC1, AC2: the real workflow has no trigger or check-name error
def test_ci_trigger_errors_empty_for_real_workflow() -> None:
    assert trigger_errors(_load(CI)) == []


# AC2: one job `test` in workflow `CI` keeps the required check name `CI / test`
def test_ci_required_check_name_unchanged() -> None:
    workflow = _load(CI)
    assert workflow["name"] == "CI"
    assert list(workflow["jobs"]) == ["test"]
    assert "name" not in workflow["jobs"]["test"]


# AC2: every event runs the full job, and the validator runs on every pull_request type
def test_ci_job_runs_all_steps_on_every_event() -> None:
    job = _load(CI)["jobs"]["test"]
    assert "if" not in job
    assert _validate_step(_load(CI))["if"] == "github.event_name == 'pull_request'"
    conditional = [s["name"] for s in job["steps"] if "if" in s]
    assert conditional == [VALIDATE_STEP]


def _drop_edited(wf: dict) -> None:
    trigger(wf)["pull_request"]["types"].remove("edited")


def _drop_types(wf: dict) -> None:
    trigger(wf)["pull_request"] = None


def _to_target(wf: dict) -> None:
    events = trigger(wf)
    events["pull_request_target"] = events.pop("pull_request")


def _extra_type(wf: dict) -> None:
    trigger(wf)["pull_request"]["types"].append("labeled")


def _push_all_branches(wf: dict) -> None:
    trigger(wf)["push"] = None


def _string_trigger(wf: dict) -> None:
    key = "on" if "on" in wf else True
    wf[key] = "pull_request"


def _rename_job(wf: dict) -> None:
    wf["jobs"]["validate"] = wf["jobs"].pop("test")


def _add_validate_job(wf: dict) -> None:
    wf["jobs"]["validate"] = {"runs-on": "ubuntu-latest", "steps": [_validate_step(wf)]}


MUTATIONS: dict[str, Callable[[dict], None]] = {
    "edited-missing": _drop_edited,
    "types-removed-defaults-apply": _drop_types,
    "pull-request-target": _to_target,
    "extra-type": _extra_type,
    "push-all-branches": _push_all_branches,
    "string-trigger": _string_trigger,
    "job-renamed": _rename_job,
    "extra-validate-job": _add_validate_job,
}


# AC3 adversarial: each mutation of the real workflow is detected
@pytest.mark.parametrize("mutate", MUTATIONS.values(), ids=MUTATIONS.keys())
def test_adversarial_mutated_trigger_detected(mutate: Callable[[dict], None]) -> None:
    original = _load(CI)
    mutated = copy.deepcopy(original)
    mutate(mutated)
    assert trigger_errors(original) == []
    assert trigger_errors(mutated) != []


# AC3 adversarial: `types` removed in YAML text falls back to the defaults and is detected
def test_adversarial_yaml_without_types_detected() -> None:
    text = CI.read_text(encoding="utf-8")
    block = "  pull_request:\n    types: [opened, edited, synchronize, reopened]\n"
    assert block in text
    mutated = yaml.safe_load(text.replace(block, "  pull_request:\n"))
    assert trigger(mutated)["pull_request"] is None
    assert trigger_errors(mutated) != []
