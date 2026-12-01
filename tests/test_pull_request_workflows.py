"""Tests for the pull_request trigger migration -- packet 15-pull-request-trigger-workflows."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest
import yaml

WORKFLOWS_DIR = Path(".github/workflows")
DEPENDABOT = WORKFLOWS_DIR / "auto-manage-dependabot-prs.yml"
OWN_PRS = WORKFLOWS_DIR / "auto-approve-own-prs.yml"
APPROVE_RUN = 'gh pr review "${{ github.event.pull_request.html_url }}" --approve'
MERGE_RUN = 'gh pr merge "${{ github.event.pull_request.html_url }}" --auto --squash'
TOKEN_ENV = {"GH_TOKEN": "${{ github.token }}"}
DEPENDABOT_IF = (
    "github.event.pull_request.user.login == 'dependabot[bot]' && "
    "startsWith(github.event.pull_request.head.ref, 'dependabot/')"
)
OWN_PRS_IF = (
    "github.event.pull_request.user.login == github.repository_owner && "
    "startsWith(github.event.pull_request.head.ref, 'codex/')"
)
CHECKOUT_MARKERS = ("checkout", "git clone", "git fetch", "git pull")
OWNER_ONLY_IF = "github.event.pull_request.user.login == github.repository_owner"


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def trigger(workflow: dict) -> dict | list | str:
    # PyYAML (YAML 1.1) loads the bare key `on` as boolean True.
    return workflow.get("on", workflow.get(True))


def trigger_events(workflow: dict) -> list[str]:
    """Event names in any of the three `on:` forms: string, list or mapping."""
    events = trigger(workflow)
    if isinstance(events, str):
        return [events]
    return list(events)


def checks_out_code(step: dict) -> bool:
    text = f"{step.get('uses', '')}\n{step.get('run', '')}"
    return any(marker in text for marker in CHECKOUT_MARKERS)


def workflow_checks_out_code(workflow: dict) -> bool:
    return any(checks_out_code(step) for job in workflow["jobs"].values() for step in job["steps"])


def job_conditions(workflow: dict) -> dict[str, str | None]:
    return {name: job.get("if") for name, job in workflow["jobs"].items()}


def _all_workflow_files() -> list[Path]:
    return sorted([*WORKFLOWS_DIR.glob("*.yml"), *WORKFLOWS_DIR.glob("*.yaml")])


# AC1: Dependabot workflow trigger, types and branches
def test_dependabot_workflow_trigger() -> None:
    workflow = _load(DEPENDABOT)
    assert workflow["name"] == "Auto-manage Dependabot PRs"
    assert trigger_events(workflow) == ["pull_request"]
    assert trigger(workflow)["pull_request"] == {
        "types": ["opened", "reopened", "synchronize", "ready_for_review"],
        "branches": ["main"],
    }


# AC1: Dependabot workflow permissions stay at the level the steps need
def test_dependabot_workflow_permissions() -> None:
    workflow = _load(DEPENDABOT)
    assert workflow["permissions"] == {"contents": "write", "pull-requests": "write"}
    for job in workflow["jobs"].values():
        assert "permissions" not in job, "jobs must not change the top-level permissions"


# AC1: Dependabot workflow job conditions
def test_dependabot_workflow_conditions() -> None:
    assert job_conditions(_load(DEPENDABOT)) == {
        "preflight": DEPENDABOT_IF,
        "auto-manage": "needs.preflight.outputs.eligible == 'true'",
    }
    assert _load(DEPENDABOT)["jobs"]["auto-manage"]["needs"] == "preflight"


# AC1: Dependabot workflow steps are unchanged
def test_dependabot_workflow_steps() -> None:
    jobs = _load(DEPENDABOT)["jobs"]
    (filter_step,) = jobs["preflight"]["steps"]
    assert filter_step["uses"] == "actions/github-script@v9"
    script = filter_step["with"]["script"]
    for allowed in ("pyproject.toml", "requirements.txt", "requirements-dev.txt", ".github/"):
        assert allowed in script
    assert "files.length > 0" in script, "an empty file list must not be eligible"
    approve, merge = jobs["auto-manage"]["steps"]
    assert (approve["run"], approve["env"]) == (APPROVE_RUN, TOKEN_ENV)
    assert (merge["run"], merge["env"]) == (MERGE_RUN, TOKEN_ENV)


# AC1: owner PR workflow trigger and branches
def test_own_prs_workflow_trigger() -> None:
    workflow = _load(OWN_PRS)
    assert workflow["name"] == "Auto-approve maintenance PRs"
    assert trigger_events(workflow) == ["pull_request"]
    assert trigger(workflow)["pull_request"] == {"branches": ["main"]}


# AC1: owner PR workflow permissions, condition and steps
def test_own_prs_workflow_permissions_condition_and_steps() -> None:
    workflow = _load(OWN_PRS)
    assert workflow["permissions"] == {"pull-requests": "write"}
    assert job_conditions(workflow) == {"auto-approve": OWN_PRS_IF}
    job = workflow["jobs"]["auto-approve"]
    assert "permissions" not in job
    (approve,) = job["steps"]
    assert (approve["run"], approve["env"]) == (APPROVE_RUN, TOKEN_ENV)


# AC1: neither workflow checks out or fetches PR code
@pytest.mark.parametrize("path", [DEPENDABOT, OWN_PRS], ids=lambda p: p.name)
def test_workflow_has_no_checkout(path: Path) -> None:
    assert not workflow_checks_out_code(_load(path))


# AC2: no workflow in the repository uses pull_request_target
def test_no_workflow_uses_pull_request_target() -> None:
    files = _all_workflow_files()
    assert DEPENDABOT in files and OWN_PRS in files
    for path in files:
        assert "pull_request_target" not in trigger_events(_load(path)), path


# AC4: docs no longer describe these workflows as pull_request_target, except packet-15 notes
@pytest.mark.parametrize(
    "path",
    [
        "AGENTS.md",
        "CLAUDE.md",
        "README.md",
        "docs/specs/04-dependabot-pr-validation-exception.md",
        "docs/specs/05-dependabot-auto-management.md",
        "docs/test-plans/05-dependabot-auto-management.md",
        ".ai/pr-description/05-dependabot-auto-management.md",
    ],
)
def test_docs_do_not_describe_pull_request_target(path: str) -> None:
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if "pull_request_target" in line:
            assert "Packet 15" in line, f"{path}: {line}"


# AC3 adversarial: every `on:` form with pull_request_target is detected
@pytest.mark.parametrize(
    "text",
    [
        "on: pull_request_target\njobs: {}\n",
        "on: [push, pull_request_target]\njobs: {}\n",
        "on:\n  pull_request_target:\n    branches: [main]\njobs: {}\n",
        "'on':\n  pull_request_target: {}\njobs: {}\n",
    ],
    ids=["string", "list", "mapping", "quoted-on"],
)
def test_adversarial_pull_request_target_forms_detected(text: str) -> None:
    assert "pull_request_target" in trigger_events(yaml.safe_load(text))


# AC3 adversarial: an added checkout step or a run step that fetches PR code is detected
@pytest.mark.parametrize(
    "step",
    [
        {"uses": "actions/checkout@v6"},
        {"uses": "actions/checkout@v6", "with": {"ref": "${{ github.head_ref }}"}},
        {"run": 'gh pr checkout "${{ github.event.pull_request.html_url }}"'},
        {"run": "git fetch origin pull/1/head && make test"},
    ],
    ids=["checkout", "checkout-head-ref", "gh-pr-checkout", "git-fetch"],
)
@pytest.mark.parametrize("path", [DEPENDABOT, OWN_PRS], ids=lambda p: p.name)
def test_adversarial_checkout_step_detected(path: Path, step: dict) -> None:
    workflow = _load(path)
    first_job = next(iter(workflow["jobs"].values()))
    first_job["steps"].insert(0, step)
    assert workflow_checks_out_code(workflow)


# AC3 adversarial: a lost or weakened `if:` changes the job conditions
@pytest.mark.parametrize(
    ("path", "job", "new_if"),
    [
        (DEPENDABOT, "preflight", None),
        (DEPENDABOT, "preflight", "github.actor == 'dependabot[bot]'"),
        (DEPENDABOT, "auto-manage", None),
        (OWN_PRS, "auto-approve", None),
        (OWN_PRS, "auto-approve", OWNER_ONLY_IF),
    ],
    ids=["dependabot-lost", "dependabot-actor-only", "eligible-lost", "owner-lost", "no-codex"],
)
def test_adversarial_weakened_condition_detected(path: Path, job: str, new_if: str | None) -> None:
    original = _load(path)
    mutated = copy.deepcopy(original)
    if new_if is None:
        del mutated["jobs"][job]["if"]
    else:
        mutated["jobs"][job]["if"] = new_if
    assert job_conditions(mutated) != job_conditions(original)
    assert job_conditions(mutated)[job] != job_conditions(original)[job]


# AC3 adversarial: a mixed trigger that keeps pull_request but adds pull_request_target fails
def test_adversarial_mixed_trigger_detected() -> None:
    workflow = _load(OWN_PRS)
    trigger(workflow)["pull_request_target"] = {"branches": ["main"]}
    assert trigger_events(workflow) != ["pull_request"]
    assert "pull_request_target" in trigger_events(workflow)
