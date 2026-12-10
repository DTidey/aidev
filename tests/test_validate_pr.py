from __future__ import annotations

import importlib.util
import os
from pathlib import Path

import packet_repo
import pytest


def _load_validate_pr_module():
    script_path = Path(__file__).resolve().parents[1] / ".github/scripts/validate_pr.py"
    spec = importlib.util.spec_from_file_location("validate_pr", script_path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_is_docs_only_allows_markdown_and_known_root_files() -> None:
    mod = _load_validate_pr_module()
    files = [
        "docs/specs/09-new-feature.md",
        ".ai/roles/00_spec_writer.md",
        ".github/PULL_REQUEST_TEMPLATE.md",
        "README.md",
        "CHANGELOG.md",
    ]
    assert mod.is_docs_only(files) is True


def test_is_docs_only_rejects_code_like_changes_under_dot_github() -> None:
    mod = _load_validate_pr_module()
    files = [
        ".github/scripts/validate_pr.py",
        ".github/workflows/ci.yml",
    ]
    assert mod.is_docs_only(files) is False


def test_is_docs_only_rejects_non_markdown_under_docs_and_ai() -> None:
    mod = _load_validate_pr_module()
    files = [
        "docs/generator.py",
        ".ai/templates/spec_template.yaml",
    ]
    assert mod.is_docs_only(files) is False


def test_is_docs_only_rejects_dependency_and_tooling_changes() -> None:
    mod = _load_validate_pr_module()
    files = [
        "pyproject.toml",
        "requirements.in",
        "requirements-dev.txt",
        "Makefile",
        ".pre-commit-config.yaml",
    ]
    assert mod.is_docs_only(files) is False


def test_extract_spec_link_returns_first_match() -> None:
    mod = _load_validate_pr_module()
    body = """
## Spec
- Link to docs/specs/01-first-spec.md
- Backup link docs/specs/02-second-spec.md
"""
    assert mod.extract_spec_link(body) == "docs/specs/01-first-spec.md"


def test_checked_ac_ids_parses_only_checked_items() -> None:
    mod = _load_validate_pr_module()
    body = """
## Acceptance criteria
- [x] AC1 implemented
- [X] AC2 implemented
- [ ] AC3 pending
"""
    assert mod.checked_ac_ids(body) == {"AC1", "AC2"}


def test_spec_ac_ids_extracts_defined_acceptance_criteria(tmp_path: Path) -> None:
    mod = _load_validate_pr_module()
    spec_file = tmp_path / "spec.md"
    spec_file.write_text(
        "\n".join(
            [
                "# Feature",
                "",
                "## Acceptance criteria",
                "- AC1: first requirement",
                "- AC2: second requirement",
                "- AC10: tenth requirement",
            ]
        ),
        encoding="utf-8",
    )
    assert mod.spec_ac_ids(str(spec_file)) == {"AC1", "AC2", "AC10"}


def test_checked_acs_can_be_compared_against_spec_ids(tmp_path: Path) -> None:
    mod = _load_validate_pr_module()
    spec_file = tmp_path / "spec.md"
    spec_file.write_text(
        "\n".join(
            [
                "## Acceptance criteria",
                "- AC1: first requirement",
                "- AC2: second requirement",
            ]
        ),
        encoding="utf-8",
    )
    body = """
- [x] AC1 done
- [x] AC3 done
"""
    unknown = sorted(mod.checked_ac_ids(body) - mod.spec_ac_ids(str(spec_file)))
    assert unknown == ["AC3"]


def test_changed_specs_ignores_specs_readme() -> None:
    mod = _load_validate_pr_module()
    files = [
        "docs/specs/README.md",
        "docs/specs/01-feature-a.md",
        "docs/specs/02-feature-b.md",
    ]
    assert mod.changed_specs(files) == {
        "docs/specs/01-feature-a.md",
        "docs/specs/02-feature-b.md",
    }


def test_is_dependabot_dependency_only_allows_dependency_files() -> None:
    mod = _load_validate_pr_module()
    files = [
        "pyproject.toml",
        "requirements.in",
        "requirements.txt",
        "requirements-dev.in",
        "requirements-dev.txt",
        ".github/workflows/ci.yml",
    ]
    assert mod.is_dependabot_dependency_only(files) is True


def test_is_dependabot_dependency_only_rejects_regular_source_changes() -> None:
    mod = _load_validate_pr_module()
    files = [
        "pyproject.toml",
        "backend/app/main.py",
    ]
    assert mod.is_dependabot_dependency_only(files) is False


def test_linked_spec_must_be_in_changed_specs() -> None:
    files = {
        "docs/specs/01-other-spec.md",
        "docs/specs/02-second-spec.md",
    }
    assert "docs/specs/03-linked-spec.md" not in files


def test_missing_acs_can_be_compared_against_spec_ids(tmp_path: Path) -> None:
    mod = _load_validate_pr_module()
    spec_file = tmp_path / "spec.md"
    spec_file.write_text(
        "\n".join(
            [
                "## Acceptance criteria",
                "- AC1: first requirement",
                "- AC2: second requirement",
                "- AC10: tenth requirement",
            ]
        ),
        encoding="utf-8",
    )
    body = """
- [x] AC1 done
"""
    missing = sorted(mod.spec_ac_ids(str(spec_file)) - mod.checked_ac_ids(body))
    assert missing == ["AC10", "AC2"]


def test_test_plan_path_matches_spec_slug() -> None:
    mod = _load_validate_pr_module()
    assert (
        mod.test_plan_path_for_spec("docs/specs/03-linked-spec.md")
        == "docs/test-plans/03-linked-spec.md"
    )


def test_pr_draft_path_matches_spec_slug() -> None:
    mod = _load_validate_pr_module()
    assert (
        mod.pr_draft_path_for_spec("docs/specs/03-linked-spec.md")
        == ".ai/pr-description/03-linked-spec.md"
    )


def test_artifact_has_spec_link_detects_matching_spec(tmp_path: Path) -> None:
    mod = _load_validate_pr_module()
    draft_file = tmp_path / "03-linked-spec.md"
    draft_file.write_text(
        "\n".join(
            [
                "## Spec",
                "- Spec: docs/specs/03-linked-spec.md",
            ]
        ),
        encoding="utf-8",
    )
    assert mod.artifact_has_spec_link(str(draft_file), "docs/specs/03-linked-spec.md") is True


def test_artifact_checked_ac_ids_reads_from_file(tmp_path: Path) -> None:
    mod = _load_validate_pr_module()
    draft_file = tmp_path / "03-linked-spec.md"
    draft_file.write_text(
        "\n".join(
            [
                "## Acceptance Criteria",
                "- [x] AC1 done",
                "- [X] AC2 done",
                "- [ ] AC3 pending",
            ]
        ),
        encoding="utf-8",
    )
    assert mod.artifact_checked_ac_ids(str(draft_file)) == {"AC1", "AC2"}


def test_has_numbered_packet_name_requires_four_digit_prefix() -> None:
    mod = _load_validate_pr_module()
    assert mod.has_numbered_packet_name("docs/specs/0003-linked-spec.md") is True
    assert mod.has_numbered_packet_name("docs/specs/03-linked-spec.md") is False
    assert mod.has_numbered_packet_name("docs/specs/linked-spec.md") is False


# --- Packet 0017: four-digit prefixes for new packets, two digits for legacy packets ---

LEGACY = "12-legacy"
_git = packet_repo.git
_write_packet = packet_repo.write_packet


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A git repo whose base commit holds the legacy packet 12-legacy and docs READMEs."""
    packet_repo.init_repo(tmp_path, LEGACY)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _run_pr(repo: Path, body: str, monkeypatch, capsys, login: str = "octocat") -> tuple[int, str]:
    return packet_repo.run_pr(_load_validate_pr_module(), repo, body, monkeypatch, capsys, login)


def _code_change(repo: Path) -> None:
    (repo / "app.py").write_text("print('hi')\n", encoding="utf-8")


def _body(stem: str) -> str:
    return f"Spec: docs/specs/{stem}.md\n\n- [x] AC1 done\n"


def test_main_new_four_digit_packet_passes(repo: Path, monkeypatch, capsys) -> None:
    _write_packet(repo, "0017-new-thing")
    _code_change(repo)
    code, out = _run_pr(repo, _body("0017-new-thing"), monkeypatch, capsys)
    assert code == 0, out
    assert "PR validation passed." in out


def test_main_new_two_digit_packet_fails(repo: Path, monkeypatch, capsys) -> None:
    _write_packet(repo, "17-new-thing")
    _code_change(repo)
    code, out = _run_pr(repo, _body("17-new-thing"), monkeypatch, capsys)
    assert code == 1
    assert "four-digit prefix" in out
    for rel in ("docs/specs/", "docs/test-plans/", ".ai/pr-description/"):
        assert f"{rel}17-new-thing.md" in out


def test_main_update_of_legacy_packet_passes(repo: Path, monkeypatch, capsys) -> None:
    _write_packet(repo, LEGACY, acs="- AC1: first\n- AC2: second")
    (repo / f".ai/pr-description/{LEGACY}.md").write_text(
        f"docs/specs/{LEGACY}.md\n- [x] AC1 done\n- [x] AC2 done\n", encoding="utf-8"
    )
    (repo / f"docs/test-plans/{LEGACY}.md").write_text("# Test plan v2\n", encoding="utf-8")
    _code_change(repo)
    body = _body(LEGACY) + "- [x] AC2 done\n"
    code, out = _run_pr(repo, body, monkeypatch, capsys)
    assert code == 0, out


def test_main_dependabot_dependency_only_skips(repo: Path, monkeypatch, capsys) -> None:
    (repo / "requirements-dev.txt").write_text("filelock==4.3.0\n", encoding="utf-8")
    code, out = _run_pr(repo, "", monkeypatch, capsys, login="dependabot[bot]")
    assert code == 0
    assert "Dependabot dependency-only PR detected" in out


def test_main_docs_only_pr_adding_two_digit_packet_fails(repo: Path, monkeypatch, capsys) -> None:
    _write_packet(repo, "18-docs-only")
    code, out = _run_pr(repo, _body("18-docs-only"), monkeypatch, capsys)
    assert code == 1
    assert "docs/specs/18-docs-only.md" in out


@pytest.mark.parametrize("stem", ["017-three-digits", "00017-five-digits"])
def test_adversarial_wrong_prefix_length_fails(repo: Path, monkeypatch, capsys, stem) -> None:
    _write_packet(repo, stem)
    _code_change(repo)
    code, out = _run_pr(repo, _body(stem), monkeypatch, capsys)
    assert code == 1
    assert f"docs/specs/{stem}.md" in out
    assert "PR body must include a spec link" in out


def test_adversarial_mixed_prefixes_fail(repo: Path, monkeypatch, capsys) -> None:
    _write_packet(repo, "0017-x")
    (repo / "docs/test-plans/0017-x.md").rename(repo / "docs/test-plans/17-x.md")
    _code_change(repo)
    code, out = _run_pr(repo, _body("0017-x"), monkeypatch, capsys)
    assert code == 1
    assert "docs/test-plans/17-x.md" in out
    assert "Expected test plan file not found: docs/test-plans/0017-x.md" in out


def test_adversarial_renamed_legacy_file_counts_as_new(repo: Path, monkeypatch, capsys) -> None:
    for rel in ("docs/specs/", "docs/test-plans/", ".ai/pr-description/"):
        _git(repo, "mv", f"{rel}{LEGACY}.md", f"{rel}12-renamed.md")
    (repo / ".ai/pr-description/12-renamed.md").write_text(
        "docs/specs/12-renamed.md\n- [x] AC1 done\n", encoding="utf-8"
    )
    _code_change(repo)
    code, out = _run_pr(repo, _body("12-renamed"), monkeypatch, capsys)
    status = _git(
        repo, "diff", "--name-status", "--find-renames", "HEAD~1", "HEAD", "--", "docs/specs/"
    )
    assert status.startswith("R"), status
    assert code == 1
    assert "docs/specs/12-renamed.md" in out
    assert "four-digit prefix" in out
    assert f"must not be deleted, renamed or renumbered: .ai/pr-description/{LEGACY}.md" in out


def test_adversarial_link_to_missing_legacy_spec_fails(repo: Path, monkeypatch, capsys) -> None:
    _write_packet(repo, "0017-real")
    _code_change(repo)
    code, out = _run_pr(repo, _body("99-missing"), monkeypatch, capsys)
    assert code == 1
    assert "Linked spec file not found: docs/specs/99-missing.md" in out


def test_adversarial_new_two_digit_draft_beside_legacy_spec_fails(
    repo: Path, monkeypatch, capsys
) -> None:
    (repo / ".ai/pr-description/13-sneaky.md").write_text("draft\n", encoding="utf-8")
    (repo / f"docs/specs/{LEGACY}.md").write_text(
        "# Spec\n\n## Acceptance criteria\n- AC1: first\n\nupdated\n", encoding="utf-8"
    )
    _code_change(repo)
    code, out = _run_pr(repo, _body(LEGACY), monkeypatch, capsys)
    assert code == 1
    assert ".ai/pr-description/13-sneaky.md" in out


def test_is_allowed_packet_name_uses_base_tree(repo: Path) -> None:
    mod = _load_validate_pr_module()
    base = _git(repo, "rev-parse", "HEAD")
    assert mod.is_allowed_packet_name("docs/specs/0018-anything.md", base) is True
    assert mod.is_allowed_packet_name(f"docs/specs/{LEGACY}.md", base) is True
    assert mod.is_allowed_packet_name("docs/specs/13-not-on-base.md", base) is False
    assert mod.is_allowed_packet_name("docs/specs/012-legacy.md", base) is False


def test_changed_packet_files_covers_all_three_dirs_without_readme() -> None:
    mod = _load_validate_pr_module()
    files = [
        "docs/specs/README.md",
        "docs/test-plans/README.md",
        "docs/specs/0017-a.md",
        "docs/test-plans/0017-a.md",
        ".ai/pr-description/0017-a.md",
        ".ai/pr-description/.gitkeep",
        "docs/other/0017-a.md",
    ]
    assert mod.changed_packet_files(files) == {
        "docs/specs/0017-a.md",
        "docs/test-plans/0017-a.md",
        ".ai/pr-description/0017-a.md",
    }


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("see docs/specs/0017-four-digit.md", "docs/specs/0017-four-digit.md"),
        ("see docs/specs/16-legacy.md", "docs/specs/16-legacy.md"),
        ("see docs/specs/017-three.md", None),
        ("see docs/specs/00017-five.md", None),
        ("see docs/specs/1-one.md", None),
    ],
)
def test_spec_link_pattern_accepts_four_or_two_digits_only(text, expected) -> None:
    assert _load_validate_pr_module().extract_spec_link(text) == expected


def test_error_messages_name_four_digit_prefix() -> None:
    text = (Path(__file__).resolve().parents[1] / ".github/scripts/validate_pr.py").read_text(
        encoding="utf-8"
    )
    assert "0003-my-change.md" in text
    assert "/03-my-change.md" not in text
    assert "two-digit prefix" not in text


# --- Packet 0017 round 2: verbatim paths, regular files only, no legacy removal, exact grammar ---


def _valid_code_pr(repo: Path) -> str:
    """A valid four-digit packet plus a code change; returns the matching PR body."""
    _write_packet(repo, "0017-valid")
    _code_change(repo)
    return _body("0017-valid")


def test_adversarial_non_ascii_two_digit_name_fails(repo: Path, monkeypatch, capsys) -> None:
    body = _valid_code_pr(repo)
    (repo / "docs/specs/18-café.md").write_text("# x\n", encoding="utf-8")
    code, out = _run_pr(repo, body, monkeypatch, capsys)
    assert code == 1
    assert "docs/specs/18-café.md" in out


def test_adversarial_non_ascii_four_digit_name_fails(repo: Path, monkeypatch, capsys) -> None:
    body = _valid_code_pr(repo)
    (repo / "docs/test-plans/0018-café.md").write_text("# x\n", encoding="utf-8")
    code, out = _run_pr(repo, body, monkeypatch, capsys)
    assert code == 1
    assert "docs/test-plans/0018-café.md" in out


def test_adversarial_base_directory_replaced_by_file_fails(repo: Path, monkeypatch, capsys) -> None:
    (repo / "docs/specs/13-dir.md").mkdir()
    (repo / "docs/specs/13-dir.md/note.txt").write_text("x\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base with a directory named like a packet")
    body = _valid_code_pr(repo)
    _git(repo, "rm", "-q", "-r", "docs/specs/13-dir.md")
    (repo / "docs/specs/13-dir.md").write_text("# x\n", encoding="utf-8")
    code, out = _run_pr(repo, body, monkeypatch, capsys)
    assert code == 1
    assert "docs/specs/13-dir.md" in out
    assert "four-digit prefix" in out


def test_main_deleting_legacy_packet_file_fails(repo: Path, monkeypatch, capsys) -> None:
    body = _valid_code_pr(repo)
    (repo / f"docs/test-plans/{LEGACY}.md").unlink()
    code, out = _run_pr(repo, body, monkeypatch, capsys)
    assert code == 1
    assert f"must not be deleted, renamed or renumbered: docs/test-plans/{LEGACY}.md" in out


def test_adversarial_renumbering_legacy_packet_to_four_digits_fails(
    repo: Path, monkeypatch, capsys
) -> None:
    for rel in ("docs/specs/", "docs/test-plans/", ".ai/pr-description/"):
        _git(repo, "mv", f"{rel}{LEGACY}.md", f"{rel}0012-legacy.md")
    (repo / ".ai/pr-description/0012-legacy.md").write_text(
        "docs/specs/0012-legacy.md\n- [x] AC1 done\n", encoding="utf-8"
    )
    _code_change(repo)
    code, out = _run_pr(repo, _body("0012-legacy"), monkeypatch, capsys)
    assert code == 1
    assert f"docs/specs/{LEGACY}.md" in out
    assert "must not be deleted, renamed or renumbered" in out
    assert "four-digit prefix like" not in out


@pytest.mark.parametrize(
    "rel",
    ["docs/specs/0018-Upper-Slug.md", "docs/test-plans/0018-extra.MD", "docs/specs/0018-x.Md"],
)
def test_adversarial_case_variants_fail(repo: Path, monkeypatch, capsys, rel) -> None:
    body = _valid_code_pr(repo)
    (repo / rel).write_text("# x\n", encoding="utf-8")
    code, out = _run_pr(repo, body, monkeypatch, capsys)
    assert code == 1
    assert rel in out


def test_is_file_on_base_rejects_trees_and_globs(repo: Path) -> None:
    mod = _load_validate_pr_module()
    base = _git(repo, "rev-parse", "HEAD")
    assert mod.is_file_on_base(base, f"docs/specs/{LEGACY}.md") is True
    assert mod.is_file_on_base(base, "docs/specs") is False
    assert mod.is_file_on_base(base, "docs/specs/*.md") is False
    assert mod.is_file_on_base(base, "docs/specs/13-missing.md") is False


def test_diff_entries_keeps_paths_verbatim(repo: Path) -> None:
    mod = _load_validate_pr_module()
    base = _git(repo, "rev-parse", "HEAD")
    (repo / "docs/specs/18-café.md").write_text("x\n", encoding="utf-8")
    (repo / "docs/specs/tab\there.md").write_text("x\n", encoding="utf-8")
    (repo / f"docs/specs/{LEGACY}.md").unlink()
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "head")
    head = _git(repo, "rev-parse", "HEAD")
    assert sorted(mod.diff_entries(base, head)) == [
        ("A", "docs/specs/18-café.md"),
        ("A", "docs/specs/tab\there.md"),
        ("D", f"docs/specs/{LEGACY}.md"),
    ]


# --- Packet 0017 round 3: byte-safe paths, delimited spec links, symlinks ---

AC9_TEXT = "Legacy two-digit packet files must not be deleted, renamed or renumbered: "
NAME_TEXT = "New packet files must use a four-digit prefix like docs/specs/0003-my-change.md"


def _write_bytes_name(repo: Path, rel: bytes) -> None:
    """Create a file whose name is raw bytes; skip if the file system refuses the name."""
    try:
        with open(os.path.join(os.fsencode(repo), rel), "wb") as handle:
            handle.write(b"# x\n")
    except OSError as exc:  # pragma: no cover - depends on the file system
        pytest.skip(f"file system refuses the name {rel!r}: {exc}")


@pytest.mark.parametrize(
    ("rel", "shown"),
    [
        (b"docs/specs/18-a\rb.md", r"'docs/specs/18-a\rb.md'"),
        (b"docs/specs/18-\xff.md", r"'docs/specs/18-\udcff.md'"),
        (b".ai/pr-description/0018-x\ny.md", r"'.ai/pr-description/0018-x\ny.md'"),
    ],
    ids=["carriage-return", "non-utf8-bytes", "newline"],
)
def test_adversarial_unusual_path_bytes_rejected(repo, monkeypatch, capsys, rel, shown) -> None:
    body = _valid_code_pr(repo)
    _write_bytes_name(repo, rel)
    code, out = _run_pr(repo, body, monkeypatch, capsys)
    assert code == 1
    assert (
        f"{NAME_TEXT} (two-digit names are valid only for legacy packets on the base branch): "
        in out
    )
    assert shown in out
    assert "Traceback" not in out


def test_adversarial_link_to_longer_filename_fails(repo: Path, monkeypatch, capsys) -> None:
    _valid_code_pr(repo)
    body = "Spec: docs/specs/0017-valid.md.bak\n\n- [x] AC1 done\n"
    code, out = _run_pr(repo, body, monkeypatch, capsys)
    assert code == 1
    assert "PR body must include a spec link like docs/specs/0003-my-change.md." in out


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("docs/specs/0017-x.md.bak", None),
        ("docs/specs/0017-x.mdx", None),
        ("docs/specs/0017-x.md/extra", None),
        ("mydocs/specs/0017-x.md", None),
        ("docs/specs/0017-x.md.", "docs/specs/0017-x.md"),
        ("See docs/specs/0017-x.md, then", "docs/specs/0017-x.md"),
        ("[spec](docs/specs/0017-x.md)", "docs/specs/0017-x.md"),
        ("`docs/specs/16-legacy.md`", "docs/specs/16-legacy.md"),
        ("<docs/specs/0017-x.md>", "docs/specs/0017-x.md"),
        ("docs/specs/0017-x.md#ac1", "docs/specs/0017-x.md"),
        ("https://github.com/o/r/blob/main/docs/specs/0017-x.md", "docs/specs/0017-x.md"),
        ('"docs/specs/0017-x.md"', "docs/specs/0017-x.md"),
        ("docs/specs/017-x.md", None),
        ("docs/specs/00017-x.md", None),
    ],
)
def test_spec_link_pattern_needs_delimiters(text, expected) -> None:
    assert _load_validate_pr_module().extract_spec_link(text) == expected


@pytest.fixture
def repo_with_base_symlink(repo: Path) -> Path:
    """Base commit also holds a symlink at the two-digit packet path docs/specs/13-link.md."""
    os.symlink("README.md", repo / "docs/specs/13-link.md")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base symlink")
    return repo


@pytest.mark.parametrize("change", ["symlink-to-file", "symlink-retargeted"])
def test_adversarial_base_symlink_gets_no_legacy_exemption(
    repo_with_base_symlink: Path, monkeypatch, capsys, change
) -> None:
    repo = repo_with_base_symlink
    body = _valid_code_pr(repo)
    link = repo / "docs/specs/13-link.md"
    link.unlink()
    if change == "symlink-to-file":
        link.write_text("# now a file\n", encoding="utf-8")
    else:
        os.symlink(f"../test-plans/{LEGACY}.md", link)
    code, out = _run_pr(repo, body, monkeypatch, capsys)
    assert code == 1
    assert f"{NAME_TEXT} " in out
    assert "docs/specs/13-link.md" in out
    assert AC9_TEXT not in out


def test_adversarial_legacy_file_replaced_by_symlink_fails(repo: Path, monkeypatch, capsys) -> None:
    body = _valid_code_pr(repo)
    spec = repo / f"docs/specs/{LEGACY}.md"
    spec.unlink()
    os.symlink("README.md", spec)
    code, out = _run_pr(repo, body, monkeypatch, capsys)
    status = _git(repo, "diff", "--name-status", "HEAD~1", "HEAD", "--", f"docs/specs/{LEGACY}.md")
    assert status.startswith("T"), status
    assert code == 1
    assert f"{AC9_TEXT}docs/specs/{LEGACY}.md" in out
    assert NAME_TEXT not in out


def test_deleting_base_symlink_at_legacy_path_is_not_ac9(
    repo_with_base_symlink: Path, monkeypatch, capsys
) -> None:
    repo = repo_with_base_symlink
    body = _valid_code_pr(repo)
    (repo / "docs/specs/13-link.md").unlink()
    code, out = _run_pr(repo, body, monkeypatch, capsys)
    assert code == 0, out


def test_packet_name_patterns_end_at_string_end() -> None:
    mod = _load_validate_pr_module()
    assert mod.has_numbered_packet_name("docs/specs/0018-x.md") is True
    assert mod.has_numbered_packet_name("docs/specs/0018-x.md\n") is False
    assert mod.LEGACY_PACKET_PATTERN.match("12-legacy.md\n") is None
    assert mod.display_path("docs/specs/0018-x.md\n") == "'docs/specs/0018-x.md\\n'"
    assert mod.display_path("docs/specs/18-café.md") == "docs/specs/18-café.md"


# --- Packet 0017 round 4: git classification, ASCII digits, Unicode-aware link boundary ---


def _diverged_pr(repo: Path, tip_files: dict[str, str]) -> tuple[str, str]:
    """Commit the working tree as the PR head, then move the base tip past the branch point.

    Returns (base tip, head). The working tree ends at the head commit.
    """
    branch_point = _git(repo, "rev-parse", "HEAD")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "pr head")
    head = _git(repo, "rev-parse", "HEAD")
    _git(repo, "checkout", "-q", "--detach", branch_point)
    for rel, text in tip_files.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base tip moves on")
    tip = _git(repo, "rev-parse", "HEAD")
    _git(repo, "checkout", "-q", "--detach", head)
    return tip, head


def test_adversarial_added_path_with_same_name_on_base_tip_fails(
    repo: Path, monkeypatch, capsys
) -> None:
    body = _valid_code_pr(repo)
    late = "docs/specs/13-late.md"
    (repo / late).write_text("# added by the PR\n", encoding="utf-8")
    tip, head = _diverged_pr(repo, {late: "# added on the base after the branch point\n"})
    status = _git(repo, "diff", "--name-status", "--no-renames", f"{tip}...{head}", "--", late)
    assert status.startswith("A"), status
    assert _load_validate_pr_module().is_file_on_base(tip, late) is True
    mod = _load_validate_pr_module()
    code, out = packet_repo.run_event(mod, repo, tip, head, body, monkeypatch, capsys, "octocat")
    assert code == 1
    assert f"{NAME_TEXT} (two-digit names are valid only for legacy packets" in out
    assert late in out


def test_main_legacy_edit_with_moved_base_tip_passes(repo: Path, monkeypatch, capsys) -> None:
    body = _valid_code_pr(repo)
    (repo / f"docs/test-plans/{LEGACY}.md").write_text("# Test plan v2\n", encoding="utf-8")
    tip, head = _diverged_pr(repo, {"docs/other.md": "unrelated base change\n"})
    status = _git(
        repo,
        "diff",
        "--name-status",
        "--no-renames",
        f"{tip}...{head}",
        "--",
        f"docs/test-plans/{LEGACY}.md",
    )
    assert status.startswith("M"), status
    mod = _load_validate_pr_module()
    code, out = packet_repo.run_event(mod, repo, tip, head, body, monkeypatch, capsys, "octocat")
    assert code == 0, out


def test_is_allowed_packet_name_respects_git_status(repo: Path) -> None:
    mod = _load_validate_pr_module()
    base = _git(repo, "rev-parse", "HEAD")
    legacy = f"docs/specs/{LEGACY}.md"
    assert mod.is_allowed_packet_name(legacy, base, "A") is False
    assert mod.is_allowed_packet_name(legacy, base, "M") is True
    assert mod.is_allowed_packet_name(legacy, base, "T") is True
    assert mod.is_allowed_packet_name(legacy, base, None) is True
    assert mod.is_allowed_packet_name("docs/specs/0018-new.md", base, "A") is True


# Arabic-Indic, Devanagari and fullwidth digits are decimal digits for \d in str patterns.
NON_ASCII_DIGIT_NAMES = [
    "\u0661\u0662-x.md",
    "\u0966\u0966\u0967\u096e-x.md",
    "\uff10\uff10\uff11\uff18-x.md",
]


@pytest.mark.parametrize(
    "name", NON_ASCII_DIGIT_NAMES, ids=["arabic-2", "devanagari-4", "fullwidth-4"]
)
def test_adversarial_non_ascii_digit_prefix_fails(repo: Path, monkeypatch, capsys, name) -> None:
    body = _valid_code_pr(repo)
    rel = f"docs/test-plans/{name}"
    (repo / rel).write_text("# x\n", encoding="utf-8")
    code, out = _run_pr(repo, body, monkeypatch, capsys)
    assert code == 1
    assert rel in out
    assert "Traceback" not in out


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("docs/specs/\u0660\u0660\u0661\u0667-x.md", None),
        ("docs/specs/\u0661\u0666-legacy.md", None),
        ("docs/specs/\uff10\uff10\uff11\uff17-x.md", None),
        ("\u00e9docs/specs/0017-x.md", None),
        ("\u00dfdocs/specs/0017-x.md", None),
        ("\u65e5docs/specs/0017-x.md", None),
        ("_docs/specs/0017-x.md", None),
        ("caf\u00e9 docs/specs/0017-x.md", "docs/specs/0017-x.md"),
        ("[spec](docs/specs/0017-x.md)", "docs/specs/0017-x.md"),
        ("https://github.com/o/r/blob/main/docs/specs/0017-x.md", "docs/specs/0017-x.md"),
    ],
)
def test_spec_link_pattern_ascii_digits_and_unicode_boundary(text, expected) -> None:
    assert _load_validate_pr_module().extract_spec_link(text) == expected


def test_packet_name_patterns_reject_non_ascii_digits() -> None:
    mod = _load_validate_pr_module()
    for name in NON_ASCII_DIGIT_NAMES:
        assert mod.has_numbered_packet_name(f"docs/specs/{name}") is False, name
        assert mod.LEGACY_PACKET_PATTERN.match(name) is None, name
        assert mod.LEGACY_PREFIX_PATTERN.match(name) is None, name


# --- Packet 0017 round 5: direct-child packet layout, missing-spec diagnostic ---

NESTED_PACKET_PATHS = [
    "docs/specs/drafts/0018-new.md",
    "docs/test-plans/sub/dir/0018-new.md",
    ".ai/pr-description/0018-new/0018-new.md",
    "docs/specs/archive/README.md",
]


@pytest.mark.parametrize("rel", NESTED_PACKET_PATHS)
def test_adversarial_nested_packet_path_fails(repo: Path, monkeypatch, capsys, rel) -> None:
    body = _valid_code_pr(repo)
    (repo / rel).parent.mkdir(parents=True, exist_ok=True)
    (repo / rel).write_text("# x\n", encoding="utf-8")
    code, out = _run_pr(repo, body, monkeypatch, capsys)
    assert code == 1
    assert f"{NAME_TEXT} (two-digit names are valid only for legacy packets" in out
    assert rel in out


def test_adversarial_nested_two_digit_file_on_base_gets_no_exemption(
    repo: Path, monkeypatch, capsys
) -> None:
    nested = "docs/specs/old/12-legacy.md"
    (repo / nested).parent.mkdir(parents=True)
    (repo / nested).write_text("# nested on the base\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base with a nested two-digit file")
    body = _valid_code_pr(repo)
    (repo / nested).write_text("# edited\n", encoding="utf-8")
    code, out = _run_pr(repo, body, monkeypatch, capsys)
    assert code == 1
    assert nested in out
    assert AC9_TEXT not in out


def test_main_nested_non_markdown_file_is_not_a_packet(repo: Path, monkeypatch, capsys) -> None:
    body = _valid_code_pr(repo)
    (repo / "docs/specs/assets").mkdir()
    (repo / "docs/specs/assets/diagram.png").write_bytes(b"\x89PNG")
    code, out = _run_pr(repo, body, monkeypatch, capsys)
    assert code == 0, out


def test_packet_relative_path_and_direct_child_layout() -> None:
    mod = _load_validate_pr_module()
    assert mod.packet_relative_path("docs/specs/0018-x.md") == "0018-x.md"
    assert mod.packet_relative_path("docs/specs/a/0018-x.md") == "a/0018-x.md"
    assert mod.has_numbered_packet_name("docs/specs/a/0018-x.md") is False
    assert mod.is_packet_markdown("docs/specs/README.md") is False
    assert mod.is_packet_markdown("docs/specs/a/README.md") is True
    assert mod.is_packet_markdown("docs/specs/a/diagram.png") is False


def test_main_missing_spec_diagnostic_names_four_digit_example(
    repo: Path, monkeypatch, capsys
) -> None:
    _code_change(repo)
    code, out = _run_pr(repo, "Code change without a spec.", monkeypatch, capsys)
    assert code == 1
    assert (
        "- Code changes detected without a spec update/addition under docs/specs/, "
        "for example docs/specs/0003-topic.md.\n"
    ) in out


# --- Packet 0017 round 6: Dependabot eligibility keeps rename-aware paths, lowercase links ---

DEPENDABOT = "dependabot[bot]"
SKIP_TEXT = "Dependabot dependency-only PR detected; skipping spec validation."


@pytest.mark.parametrize(
    ("src", "dst"),
    [
        ("requirements/dev.txt", "requirements-dev.txt"),
        (".github/workflows/old.yml", ".github/workflows/new.yml"),
    ],
    ids=["into-allowlist", "within-allowlist"],
)
def test_main_dependabot_dependency_rename_skips(repo, monkeypatch, capsys, src, dst) -> None:
    packet_repo.commit_base_files(repo, {src: packet_repo.DEPENDENCY_TEXT})
    packet_repo.enable_rename_detection(monkeypatch)
    _git(repo, "mv", src, dst)
    code, out = _run_pr(repo, "", monkeypatch, capsys, login=DEPENDABOT)
    assert packet_repo.rename_status(repo, src) == "R"
    assert code == 0, out
    assert SKIP_TEXT in out


@pytest.mark.parametrize("case", ["extra-code-file", "rename-out-of-allowlist"])
def test_main_dependabot_unrelated_path_does_not_qualify(repo, monkeypatch, capsys, case) -> None:
    packet_repo.commit_base_files(repo, {"requirements-dev.txt": packet_repo.DEPENDENCY_TEXT})
    packet_repo.enable_rename_detection(monkeypatch)
    if case == "extra-code-file":
        (repo / "requirements-dev.txt").write_text("filelock==4.3.0\n", encoding="utf-8")
        _code_change(repo)
    else:
        (repo / "scripts").mkdir()
        _git(repo, "mv", "requirements-dev.txt", "scripts/deps.txt")
    code, out = _run_pr(repo, "", monkeypatch, capsys, login=DEPENDABOT)
    assert code == 1
    assert SKIP_TEXT not in out
    assert "PR body is empty. Fill in the PR template." in out


LOOKALIKE_LINKS = [
    "docs/specs/0017-Kelvin.md",  # Kelvin sign, folds to k under IGNORECASE
    "docs/specs/0017-ſpec.md",  # long s, folds to s under IGNORECASE
    "docs/specs/0017-Valid.md",
    "DOCS/SPECS/0017-valid.md",
]


@pytest.mark.parametrize("bad", LOOKALIKE_LINKS, ids=["kelvin", "long-s", "upper-slug", "upper"])
def test_spec_link_skips_lookalike_before_valid_link(repo, monkeypatch, capsys, bad) -> None:
    mod = _load_validate_pr_module()
    body = f"Not this: {bad}\nSpec: docs/specs/0017-valid.md\n\n- [x] AC1 done\n"
    assert mod.extract_spec_link(body) == "docs/specs/0017-valid.md"
    assert mod.extract_spec_link(f"{bad} docs/specs/16-legacy.md") == "docs/specs/16-legacy.md"
    _write_packet(repo, "0017-valid")
    _code_change(repo)
    code, out = _run_pr(repo, body, monkeypatch, capsys)
    assert code == 0, out


# --- Packet 0017 round 7: original list for the original checks, direct-child legacy guard ---

LIST_CASES = ["ordinary", "renamed-dependency", "quoted"]


@pytest.mark.parametrize("case", LIST_CASES)
def test_changed_files_matches_original_validator(repo: Path, monkeypatch, case) -> None:
    packet_repo.explicit_git_settings(monkeypatch)
    base, head = packet_repo.make_list_fixture(repo, case, "requirements-dev.txt")
    mod = _load_validate_pr_module()
    new = mod.changed_files(base, head)
    old = packet_repo.original_changed_files(repo, base, head)
    assert new == old
    expected = {
        "ordinary": ["requirements-dev.txt"],
        "renamed-dependency": ["requirements-dev.txt"],
        "quoted": ['".github/workflows/caf\\303\\251.yml"'],
    }[case]
    assert new == expected
    assert mod.is_dependabot_dependency_only(new) is (case != "quoted")


def test_main_dependabot_quoted_path_does_not_qualify(repo: Path, monkeypatch, capsys) -> None:
    packet_repo.explicit_git_settings(monkeypatch)
    workflow = repo / ".github/workflows/café.yml"
    workflow.parent.mkdir(parents=True)
    workflow.write_text("name: x\n", encoding="utf-8")
    code, out = _run_pr(repo, "", monkeypatch, capsys, login=DEPENDABOT)
    assert code == 1
    assert SKIP_TEXT not in out


def test_main_docs_only_rename_from_root_into_docs_passes(repo: Path, monkeypatch, capsys) -> None:
    packet_repo.commit_base_files(repo, {"GUIDE.md": packet_repo.DOC_TEXT})
    packet_repo.explicit_git_settings(monkeypatch)
    _git(repo, "mv", "GUIDE.md", "docs/guide.md")
    code, out = _run_pr(repo, "Move the guide into docs.", monkeypatch, capsys)
    assert packet_repo.rename_status(repo, "GUIDE.md") == "R"
    assert code == 0, out


@pytest.mark.parametrize(
    ("src", "dst", "expected"),
    [
        ("tools/gen.py", "docs/gen.py", "Code changes detected without a spec update/addition"),
        ("NOTES.md", "docs/specs/18-notes.md", f"{NAME_TEXT} "),
        (f"docs/specs/{LEGACY}.md", f"docs/archive/{LEGACY}.md", f"{AC9_TEXT}docs/specs/"),
    ],
    ids=["code-file-into-docs", "doc-into-two-digit-packet", "legacy-packet-out"],
)
def test_main_docs_rename_keeps_code_and_packet_rules(
    repo: Path, monkeypatch, capsys, src, dst, expected
) -> None:
    if not (repo / src).exists():
        packet_repo.commit_base_files(repo, {src: packet_repo.DOC_TEXT})
    packet_repo.explicit_git_settings(monkeypatch)
    (repo / dst).parent.mkdir(parents=True, exist_ok=True)
    _git(repo, "mv", src, dst)
    code, out = _run_pr(repo, "Docs move.", monkeypatch, capsys)
    assert code == 1
    assert expected in out


def test_main_deleting_nested_markdown_in_two_digit_directory_passes(
    repo: Path, monkeypatch, capsys
) -> None:
    nested = "docs/specs/12-archive/notes.md"
    packet_repo.commit_base_files(repo, {nested: "# old notes\n"})
    body = _valid_code_pr(repo)
    (repo / nested).unlink()
    code, out = _run_pr(repo, body, monkeypatch, capsys)
    assert code == 0, out
    assert AC9_TEXT not in out


def test_main_deleting_direct_child_legacy_packet_still_fails(
    repo: Path, monkeypatch, capsys
) -> None:
    body = _valid_code_pr(repo)
    (repo / f"docs/specs/{LEGACY}.md").unlink()
    code, out = _run_pr(repo, body, monkeypatch, capsys)
    assert code == 1
    assert f"{AC9_TEXT}docs/specs/{LEGACY}.md" in out


def test_is_legacy_packet_path_direct_children_only() -> None:
    mod = _load_validate_pr_module()
    assert mod.is_legacy_packet_path("docs/specs/12-legacy.md") is True
    assert mod.is_legacy_packet_path(".ai/pr-description/05-x.md") is True
    assert mod.is_legacy_packet_path("docs/specs/12-archive/notes.md") is False
    assert mod.is_legacy_packet_path("docs/test-plans/12-a/12-b.md") is False
    assert mod.is_legacy_packet_path("docs/specs/0012-x.md") is False


# --- Packet 0017 round 8: exact update checks, clean decoding of git text output ---


def test_updated_paths_uses_exact_present_paths() -> None:
    mod = _load_validate_pr_module()
    entries = [
        ("M", "docs/specs/0017-x.md"),
        ("A", "docs/test-plans/0017-x.md "),  # trailing space: a different file
        ("D", ".ai/pr-description/0017-x.md"),
        ("T", "docs/specs/0017-y.md\t"),
    ]
    updated = mod.updated_paths(entries)
    assert "docs/specs/0017-x.md" in updated
    assert "docs/test-plans/0017-x.md " in updated
    assert "docs/test-plans/0017-x.md" not in updated
    assert ".ai/pr-description/0017-x.md" not in updated
    assert mod.changed_specs(sorted(updated)) == {"docs/specs/0017-x.md"}


def test_parse_name_only_keeps_paths_exact() -> None:
    mod = _load_validate_pr_module()
    ordinary = "requirements.txt\n.github/workflows/ci.yml\ndocs/guide.md\n"
    original = [line.strip() for line in ordinary.strip().splitlines() if line.strip()]
    assert mod.parse_name_only(ordinary) == original
    assert mod.parse_name_only("") == []
    weird = " requirements.txt\nrequirements.txt requirements-dev.txt\nREADME.md \n"
    assert mod.parse_name_only(weird) == [
        " requirements.txt",
        "requirements.txt requirements-dev.txt",
        "README.md ",
    ]


@pytest.mark.parametrize(
    ("text", "eligible"),
    [
        ("requirements.txt\n.github/workflows/ci.yml\n", True),
        (" requirements.txt\n", False),
        ("requirements.txt requirements-dev.txt\n", False),
        ('".github/workflows/caf\\303\\251.yml"\n', False),
    ],
    ids=["ordinary", "leading-space", "unicode-line-separator", "quoted"],
)
def test_dependabot_eligibility_on_exact_paths(text, eligible) -> None:
    mod = _load_validate_pr_module()
    assert mod.is_dependabot_dependency_only(mod.parse_name_only(text)) is eligible


def test_decode_git_text_clean_error(monkeypatch) -> None:
    mod = _load_validate_pr_module()
    monkeypatch.setattr(mod.locale, "getpreferredencoding", lambda do_setlocale=True: "utf-8")
    assert mod.decode_git_text(b"docs/guide.md\n") == "docs/guide.md\n"
    assert mod.decode_git_text("docs/café.md\n".encode()) == "docs/café.md\n"
    with pytest.raises(mod.GitTextDecodeError) as info:
        mod.decode_git_text(b"docs/specs/0018-caf\xff.md\n")
    message = str(info.value)
    assert "\\xff" in message
    assert message.isascii() and message.isprintable()


def _inject_decode_error(monkeypatch, mod) -> None:
    error = packet_repo.synthetic_decode_error(mod)

    def fail(base: str, head: str) -> list[str]:
        raise error

    monkeypatch.setattr(mod, "changed_files", fail)


UNREADABLE_TEXT = "The changed-path list is unreadable, so the Dependabot skip and docs-only"


def test_main_decode_error_fails_closed_for_dependabot(repo: Path, monkeypatch, capsys) -> None:
    (repo / "requirements-dev.txt").write_text("filelock==4.3.0\n", encoding="utf-8")
    mod = _load_validate_pr_module()
    _inject_decode_error(monkeypatch, mod)
    code, out = packet_repo.run_pr(mod, repo, "", monkeypatch, capsys, DEPENDABOT)
    assert code == 1
    assert SKIP_TEXT not in out
    assert UNREADABLE_TEXT in out
    assert "\\xff" in out
    assert "Traceback" not in out


def test_main_decode_error_keeps_packet_checks(repo: Path, monkeypatch, capsys) -> None:
    (repo / "docs/guide.md").write_text("# guide\n", encoding="utf-8")
    (repo / "docs/specs/18-new.md").write_text("# x\n", encoding="utf-8")
    mod = _load_validate_pr_module()
    _inject_decode_error(monkeypatch, mod)
    code, out = packet_repo.run_pr(mod, repo, "Docs.", monkeypatch, capsys, "octocat")
    assert code == 1
    assert UNREADABLE_TEXT in out
    # A docs-only PR needs no spec link; this one does, so the docs-only exemption is off.
    assert "PR body must include a spec link like docs/specs/0003-my-change.md." in out
    assert f"{NAME_TEXT} " in out
    assert "docs/specs/18-new.md" in out


def test_main_untouched_test_plan_fails_update_check(repo: Path, monkeypatch, capsys) -> None:
    (repo / f"docs/specs/{LEGACY}.md").write_text(
        "# Spec\n\n## Acceptance criteria\n- AC1: first\n\nv2\n", encoding="utf-8"
    )
    (repo / f".ai/pr-description/{LEGACY}.md").write_text(
        f"docs/specs/{LEGACY}.md\n- [x] AC1 done\n\nv2\n", encoding="utf-8"
    )
    _code_change(repo)
    code, out = _run_pr(repo, _body(LEGACY), monkeypatch, capsys)
    assert code == 1
    assert (
        f"Code-changing PRs must add or update the matching test plan file: "
        f"docs/test-plans/{LEGACY}.md"
    ) in out
    assert "matching PR draft file" not in out
