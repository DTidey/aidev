"""Tests for the PR title check and commit convention -- packet 14-conventional-commits."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

WORKFLOW = Path(".github/workflows/pr-title-check.yml")
AGENTS = Path("AGENTS.md")
SECTION = "## Commit and PR Title Convention"
TYPES = [
    *("feat", "fix", "docs", "style", "refactor", "perf"),
    *("test", "build", "ci", "chore", "revert"),
]
ACTION = "amannn/action-semantic-pull-request@v6"
# The action's header format: type, optional scope, optional "!", then ": " and the subject.
HEADER_PATTERN = re.compile(r"^(\w*)(?:\((.*)\))?!?: (.*)$")


def _workflow() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def _trigger(workflow: dict) -> dict:
    # PyYAML (YAML 1.1) loads the bare key `on` as boolean True.
    return workflow.get("on", workflow.get(True))


def _job() -> dict:
    jobs = _workflow()["jobs"]
    assert list(jobs) == ["main"], "workflow must define exactly one job, 'main'"
    return jobs["main"]


def _action_step() -> dict:
    steps = [s for s in _job()["steps"] if "uses" in s]
    assert len(steps) == 1, "job must use exactly one action"
    return steps[0]


def title_is_valid(title: str) -> bool:
    """Mirror the workflow config: header format, type list and subjectPattern."""
    match = HEADER_PATTERN.match(title)
    if not match:
        return False
    subject_pattern = _action_step()["with"]["subjectPattern"]
    return match.group(1) in TYPES and re.match(subject_pattern, match.group(3)) is not None


# AC2/AC3: name and trigger
def test_workflow_name_and_trigger() -> None:
    workflow = _workflow()
    assert workflow["name"] == "PR Title Check"
    trigger = _trigger(workflow)
    assert list(trigger) == ["pull_request_target"]
    types = trigger["pull_request_target"]["types"]
    assert sorted(types) == sorted(["opened", "edited", "synchronize", "reopened"])


# AC2/AC3: least-privilege token
def test_workflow_permissions_read_only() -> None:
    assert _workflow()["permissions"] == {"pull-requests": "read"}
    assert "permissions" not in _job(), "job must not widen the top-level permissions"


# AC2/AC3: job identity and Dependabot skip
def test_workflow_job_skips_dependabot() -> None:
    job = _job()
    assert job["name"] == "Validate PR title"
    assert job["runs-on"] == "ubuntu-latest"
    assert job["if"] == "github.event.pull_request.user.login != 'dependabot[bot]'"


# AC2/AC3: never check out or run PR code under pull_request_target
def test_workflow_has_no_checkout_or_run_step() -> None:
    for step in _job()["steps"]:
        assert "checkout" not in str(step.get("uses", "")), "checkout is forbidden here"
        assert "run" not in step, "run steps are forbidden under pull_request_target"
    assert "checkout" not in WORKFLOW.read_text(encoding="utf-8").replace("never check out", ""), (
        "no checkout reference may appear outside the warning comment"
    )


# AC2/AC3: action, token, types, scope and subject rule
def test_workflow_action_inputs() -> None:
    step = _action_step()
    assert step["uses"] == ACTION
    assert step["env"] == {"GITHUB_TOKEN": "${{ secrets.GITHUB_TOKEN }}"}
    inputs = step["with"]
    assert inputs["types"].split() == TYPES
    assert inputs["requireScope"] is False
    assert inputs["subjectPattern"] == "^(?![A-Z]).+$"
    assert "uppercase" in inputs["subjectPatternError"]


# AC4: examples from the spec
@pytest.mark.parametrize(
    ("title", "valid"),
    [
        ("feat: add x", True),
        ("fix(api): read Yahoo's data", True),
        ("feat!: drop py3.11", True),
        ("Feat: add x", False),
        ("feat: Add x", False),
        ("update readme", False),
        ("feature: add x", False),
        ("feat:add x", False),
    ],
)
def test_title_rule_spec_examples(title: str, valid: bool) -> None:
    assert title_is_valid(title) is valid


# AC4: adversarial cases beyond the spec examples
@pytest.mark.parametrize(
    ("title", "valid"),
    [
        ("ci(workflows)!: require title check", True),  # scope plus breaking marker
        ("revert: feat: add x", True),  # subject may itself contain a colon
        ("Bump ruff from 0.17.5 to 0.17.6", False),  # Dependabot title: job skip is required
        ("Merge pull request #54 from x/y", False),  # GitHub default merge title
        ("feat: ", False),  # empty subject
        ("feat : add x", False),  # space before the colon
        (" feat: add x", False),  # leading space
        ("feat!(api): add x", False),  # "!" must follow the scope, not precede it
        ("FIX: add x", False),  # types are case-sensitive
    ],
)
def test_title_rule_adversarial(title: str, valid: bool) -> None:
    assert title_is_valid(title) is valid


def _agents_section() -> str:
    text = AGENTS.read_text(encoding="utf-8")
    assert SECTION in text, f"AGENTS.md must have '{SECTION}'"
    return text.split(SECTION, 1)[1].split("\n## ", 1)[0]


# AC1/AC5: section exists, sits before PR Requirements, lists the 11 types
def test_agents_md_has_title_convention_section() -> None:
    text = AGENTS.read_text(encoding="utf-8")
    assert text.index(SECTION) < text.index("## PR Requirements")
    section = _agents_section()
    for type_name in TYPES:
        assert f"`{type_name}`" in section, f"section must list type '{type_name}'"
    for phrase in ("Conventional Commits 1.0.0", "BREAKING CHANGE:", "72 characters", "Bump"):
        assert phrase in section, f"section must mention '{phrase}'"


# AC1: PR Requirements references the check
def test_agents_md_pr_requirements_line() -> None:
    text = AGENTS.read_text(encoding="utf-8")
    requirements = text.split("## PR Requirements", 1)[1].split("\n## ", 1)[0]
    line = "- PR title follows the Commit and PR Title Convention (checked by `PR Title Check`)."
    assert line in requirements.splitlines()


# Constraint: the check is not made a required status in GitHub Enforcement
def test_agents_md_does_not_require_title_check() -> None:
    text = AGENTS.read_text(encoding="utf-8")
    enforcement = text.split("## GitHub Enforcement", 1)[1].split("\n## ", 1)[0]
    assert "PR Title Check" not in enforcement
