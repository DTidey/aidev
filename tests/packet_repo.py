"""Temporary git repositories for end-to-end tests of validate_pr.py main() (packet 0017)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]


def git(repo: Path, *args: str) -> str:
    return subprocess.check_output([*GIT, *args], cwd=repo, text=True).strip()


def write_packet(repo: Path, stem: str, acs: str = "- AC1: first") -> None:
    files = {
        f"docs/specs/{stem}.md": f"# Spec\n\n## Acceptance criteria\n{acs}\n",
        f"docs/test-plans/{stem}.md": "# Test plan\n",
        f".ai/pr-description/{stem}.md": f"docs/specs/{stem}.md\n- [x] AC1 done\n",
    }
    for rel, text in files.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")


def init_repo(repo: Path, legacy_stem: str | None) -> None:
    """Base commit: docs READMEs and, optionally, one legacy packet."""
    git(repo, "init", "-q")
    if legacy_stem:
        write_packet(repo, legacy_stem)
    for rel in ("docs/specs/README.md", "docs/test-plans/README.md"):
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text("readme\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")


def run_pr(module, repo: Path, body: str, monkeypatch, capsys, login: str) -> tuple[int, str]:
    """Commit the working tree as the PR head, then run main() against base...head."""
    base = git(repo, "rev-parse", "HEAD")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--allow-empty", "-m", "head")
    head = git(repo, "rev-parse", "HEAD")
    return run_event(module, repo, base, head, body, monkeypatch, capsys, login)


def run_event(
    module, repo: Path, base: str, head: str, body: str, monkeypatch, capsys, login: str
) -> tuple[int, str]:
    """Run main() for a PR event with explicit base and head commits."""
    event = repo.parent / f"{repo.name}-event.json"
    pr = {"body": body, "base": {"sha": base}, "head": {"sha": head}, "user": {"login": login}}
    event.write_text(json.dumps({"pull_request": pr}), encoding="utf-8")
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event))
    code = module.main()
    return code, capsys.readouterr().out


def enable_rename_detection(monkeypatch) -> None:
    """Turn on git rename detection for every git call, whatever the local configuration says."""
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "diff.renames")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "true")


DEPENDENCY_TEXT = "".join(f"package-{i}==1.{i}.0\n" for i in range(30))


def commit_base_files(repo: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "more base files")


def rename_status(repo: Path, src: str) -> str:
    """git's status letter for `src` in the last commit, with rename detection forced on."""
    out = git(repo, "diff", "--name-status", "--find-renames", "HEAD~1", "HEAD")
    return next(line[:1] for line in out.splitlines() if src in line)


def explicit_git_settings(monkeypatch, renames: str = "true", quote_path: str = "true") -> None:
    """Pin the git options that change `git diff --name-only` output for every git call."""
    settings = {"diff.renames": renames, "core.quotePath": quote_path}
    monkeypatch.setenv("GIT_CONFIG_COUNT", str(len(settings)))
    for index, (key, value) in enumerate(settings.items()):
        monkeypatch.setenv(f"GIT_CONFIG_KEY_{index}", key)
        monkeypatch.setenv(f"GIT_CONFIG_VALUE_{index}", value)


def original_changed_files(repo: Path, base: str, head: str) -> list[str]:
    """Reference copy of `changed_files` from the validator before packet 0017 (commit dce9f56)."""
    out = subprocess.check_output(
        ["git", "diff", "--name-only", f"{base}...{head}"], cwd=repo, text=True
    ).strip()
    if not out:
        return []
    return [line.strip() for line in out.splitlines() if line.strip()]


DOC_TEXT = "".join(f"Guide line {i}: how to use the workflow.\n" for i in range(30))


def commit_head(repo: Path) -> tuple[str, str]:
    """Commit the working tree as the PR head; return (base, head)."""
    base = git(repo, "rev-parse", "HEAD")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--allow-empty", "-m", "head")
    return base, git(repo, "rev-parse", "HEAD")


def make_list_fixture(repo: Path, case: str, dependency_file: str) -> tuple[str, str]:
    """Synthetic PR for the old/new changed-path comparison; returns (base, head)."""
    if case == "ordinary":
        commit_base_files(repo, {dependency_file: DEPENDENCY_TEXT})
        (repo / dependency_file).write_text(DEPENDENCY_TEXT + "extra==1.0\n", encoding="utf-8")
    elif case == "renamed-dependency":
        commit_base_files(repo, {f"deps/{dependency_file}": DEPENDENCY_TEXT})
        git(repo, "mv", f"deps/{dependency_file}", dependency_file)
    else:  # quoted: git quotes the non-ASCII path under default settings
        workflow = repo / ".github/workflows/café.yml"
        workflow.parent.mkdir(parents=True, exist_ok=True)
        workflow.write_text("name: x\n", encoding="utf-8")
    return commit_head(repo)


def synthetic_decode_error(module):
    """A GitTextDecodeError for the byte 0xFF, built from synthetic data only."""
    raw = b"docs/specs/0018-caf\xff.md\n"
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return module.GitTextDecodeError(raw, exc)
    raise AssertionError("0xFF must not decode as UTF-8")
