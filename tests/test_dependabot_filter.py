"""Dependabot changed-files filter behavior -- packet 15-pull-request-trigger-workflows.

The filter is JavaScript inside an `actions/github-script` step. These tests translate its
`eligible` expression to Python with a fixed token map, allow only a small AST whitelist, and
run it on file lists. Any JavaScript the map does not know fails to parse, so drift fails loudly.
"""

from __future__ import annotations

import ast
import importlib.util
import re
from collections.abc import Callable
from pathlib import Path

import pytest
import yaml

DEPENDABOT = Path(".github/workflows/auto-manage-dependabot-prs.yml")
ALLOWED_ROOT_FILES = {
    "pyproject.toml",
    "requirements.in",
    "requirements.txt",
    "requirements-dev.in",
    "requirements-dev.txt",
}
SET_PATTERN = re.compile(r"const allowedRootFiles = new Set\(\[(.*?)\]\);", re.S)
STRING_LIST_PATTERN = re.compile(r'\s*(?:"[^"\\]*"\s*,\s*)*(?:"[^"\\]*"\s*,?\s*)?')
ELIGIBLE_PATTERN = re.compile(r"const eligible =(.*?);", re.S)
# Order matters: `files.length` must be replaced before the generic `&&`/`||` tokens.
JS_TO_PYTHON = [
    ("files.length", "len(files)"),
    ("files.every(({ filename }) =>", "all_(files, lambda filename:"),
    ("files.some(({ filename }) =>", "any_(files, lambda filename:"),
    ("allowedRootFiles.has(filename)", "(filename in allowed)"),
    (".startsWith(", ".startswith("),
    (".endsWith(", ".endswith("),
    ("&&", " and "),
    ("||", " or "),
]
ALLOWED_NODES = (
    *(ast.Expression, ast.BoolOp, ast.And, ast.Or, ast.Compare, ast.Gt, ast.In, ast.Call),
    *(ast.Name, ast.Attribute, ast.Constant, ast.Lambda, ast.arguments, ast.arg, ast.Load),
)
ALLOWED_NAMES = {"files", "filename", "len", "all_", "any_", "allowed"}
ALLOWED_ATTRS = {"startswith", "endswith"}

ELIGIBLE = [
    ["requirements.txt"],
    ["requirements-dev.in", "requirements-dev.txt"],
    ["pyproject.toml", ".github/workflows/ci.yml"],
    [".github/workflows/codeql.yaml"],
    sorted(ALLOWED_ROOT_FILES),
]
NOT_ELIGIBLE = [
    [],
    ["src/app.py"],
    ["Makefile"],
    ["requirements.txt", "tests/test_smoke.py"],
    [".github/workflows/ci.yml", ".github/scripts/validate_pr.py"],
    [".github/workflows/README.md"],
    [".github/workflows/ci.yml.bak"],
    [".github/scripts/release.yml"],
    ["docs/requirements.txt"],
    ["requirements.txt.orig"],
]


def _script(path: Path = DEPENDABOT) -> str:
    workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
    (step,) = workflow["jobs"]["preflight"]["steps"]
    return step["with"]["script"]


def allowed_root_files(script: str) -> set[str]:
    match = SET_PATTERN.search(script)
    assert match, "allowedRootFiles Set literal not found"
    body = match.group(1)
    assert STRING_LIST_PATTERN.fullmatch(body), f"Set must hold string literals only: {body!r}"
    return set(re.findall(r'"([^"\\]*)"', body))


def _check_ast(tree: ast.AST) -> None:
    for node in ast.walk(tree):
        assert isinstance(node, ALLOWED_NODES), f"unexpected syntax: {ast.dump(node)}"
        if isinstance(node, ast.Name):
            assert node.id in ALLOWED_NAMES, f"unexpected name: {node.id}"
        if isinstance(node, ast.Attribute):
            assert node.attr in ALLOWED_ATTRS, f"unexpected attribute: {node.attr}"


def eligibility(script: str) -> Callable[[list[str]], bool]:
    """Translate the `eligible` expression to a Python function of the file name list."""
    match = ELIGIBLE_PATTERN.search(script)
    assert match, "`const eligible = ...;` not found"
    expr = " ".join(match.group(1).split())
    for js, py in JS_TO_PYTHON:
        expr = expr.replace(js, py)
    tree = ast.parse(f"lambda files: {expr}", mode="eval")
    _check_ast(tree.body.body)
    env = {
        "__builtins__": {},
        "len": len,
        "all_": lambda xs, f: all(f(x) for x in xs),
        "any_": lambda xs, f: any(f(x) for x in xs),
        "allowed": allowed_root_files(script),
    }
    return eval(compile(tree, str(DEPENDABOT), "eval"), env)  # AST whitelist checked above


def failing_cases(script: str) -> list[tuple[list[str], bool]]:
    check = eligibility(script)
    cases = [(files, True) for files in ELIGIBLE] + [(files, False) for files in NOT_ELIGIBLE]
    return [(files, expected) for files, expected in cases if check(files) is not expected]


def _validate_pr():
    spec = importlib.util.spec_from_file_location("validate_pr", ".github/scripts/validate_pr.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# AC1: the allowlist is exactly the five root dependency files, the same set as validate_pr.py
def test_allowlist_is_exact() -> None:
    assert allowed_root_files(_script()) == ALLOWED_ROOT_FILES
    assert _validate_pr().DEPENDABOT_ALLOWED_ROOT_FILES == ALLOWED_ROOT_FILES


# AC1: the script reads every PR file and writes the computed result, not a constant
def test_filter_reads_all_files_and_outputs_result() -> None:
    script = _script()
    assert "github.paginate(github.rest.pulls.listFiles" in script
    assert "pull_number: context.payload.pull_request.number" in script
    assert 'core.setOutput("eligible", eligible ? "true" : "false");' in script
    assert script.count("core.setOutput(") == 1


# AC1: dependency-only and workflow-YAML-only file lists are eligible
@pytest.mark.parametrize("files", ELIGIBLE, ids=lambda f: "+".join(f))
def test_filter_eligible(files: list[str]) -> None:
    assert eligibility(_script())(files) is True


# AC1: empty, forbidden, mixed and non-YAML workflow-dir file lists are not eligible
@pytest.mark.parametrize("files", NOT_ELIGIBLE, ids=lambda f: "+".join(f) or "empty")
def test_filter_not_eligible(files: list[str]) -> None:
    assert eligibility(_script())(files) is False


# AC1: the workflow filter and the validate_pr.py bypass agree on every case
@pytest.mark.parametrize("files", ELIGIBLE + NOT_ELIGIBLE, ids=lambda f: "+".join(f) or "empty")
def test_filter_matches_validate_pr(files: list[str]) -> None:
    expected = _validate_pr().is_dependabot_dependency_only(files)
    assert eligibility(_script())(files) is expected


def _add_forbidden_path(script: str) -> str:
    return script.replace('"pyproject.toml",', '"pyproject.toml",\n  "Makefile",', 1)


def _every_to_some(script: str) -> str:
    return script.replace("files.every(", "files.some(", 1)


def _drop_yaml_check(script: str) -> str:
    yaml_check = (
        r'\s*&&\s*\(filename\.endsWith\("\.yml"\)\s*\|\|\s*filename\.endsWith\("\.yaml"\)\)'
    )
    return re.sub(yaml_check, "", script, count=1)


def _drop_empty_check(script: str) -> str:
    return re.sub(r"files\.length > 0\s*&&\s*", "", script, count=1)


def _widen_workflow_dir(script: str) -> str:
    return script.replace('startsWith(".github/workflows/")', 'startsWith(".github/")', 1)


MUTATIONS = [_add_forbidden_path, _every_to_some, _drop_yaml_check, _drop_empty_check]
MUTATIONS.append(_widen_workflow_dir)


# AC3 adversarial: each widened filter fails at least one file-list case; the real one fails none
@pytest.mark.parametrize("mutate", MUTATIONS, ids=lambda m: m.__name__.lstrip("_"))
def test_adversarial_widened_filter_detected(mutate: Callable[[str], str]) -> None:
    script = _script()
    assert failing_cases(script) == []
    mutated = mutate(script)
    assert mutated != script, "mutation did not apply; update the mutation"
    assert failing_cases(mutated) != []


# AC3 adversarial: JavaScript outside the token map fails to translate instead of passing
@pytest.mark.parametrize(
    "expr",
    [
        "const eligible = true;",
        "const eligible = files.filter(Boolean).length >= 0;",
        "const eligible = require('child_process');",
    ],
    ids=["constant", "unknown-method", "require"],
)
def test_adversarial_unknown_javascript_rejected(expr: str) -> None:
    script = ELIGIBLE_PATTERN.sub(expr, _script(), count=1)
    with pytest.raises((AssertionError, SyntaxError)):
        failing_cases(script)
