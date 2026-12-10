"""Tests for the spec-first-repo bootstrap directory completeness and content."""

import os
import re
from pathlib import Path

import packet_repo
import pytest

BOOTSTRAP = Path(".ai/bootstrap/spec-first-repo")
GETTING_STARTED = Path(".ai/bootstrap/GETTING_STARTED.md")


EXPECTED_FILES = [
    "AGENTS.md",
    "CLAUDE.md",
    "CHANGELOG.md",
    "README.md",
    "validator-expectations.md",
    ".ai/templates/spec_template.md",
    ".ai/templates/test_plan_template.md",
    ".ai/templates/pr_draft_template.md",
    ".ai/templates/pr_description_template.md",
    ".ai/templates/review_checklist.md",
    ".ai/roles/00_spec_writer.md",
    ".ai/roles/01_orchestrator.md",
    ".ai/roles/02_implementer.md",
    ".ai/roles/03_tester.md",
    ".ai/roles/04_reviewer.md",
    ".ai/pr-description/.gitkeep",
    "docs/specs/README.md",
    "docs/test-plans/README.md",
    "log/.gitkeep",
    ".github/CODEOWNERS",
    ".github/PULL_REQUEST_TEMPLATE.md",
    ".github/dependabot.yml",
    ".github/scripts/validate_pr.py",
    ".github/workflows/ci.yml",
]


def test_bootstrap_files_present() -> None:
    for rel in EXPECTED_FILES:
        assert (BOOTSTRAP / rel).exists(), f"Missing bootstrap file: {rel}"


def test_getting_started_exists() -> None:
    assert GETTING_STARTED.exists()
    text = GETTING_STARTED.read_text(encoding="utf-8")
    for heading in ("Step 1", "Step 2", "Step 3", "Step 5", "Step 9"):
        assert heading in text, f"GETTING_STARTED.md missing section: {heading}"


def test_bootstrap_agents_has_placeholders() -> None:
    text = (BOOTSTRAP / "AGENTS.md").read_text(encoding="utf-8")
    assert "<lint command>" in text
    assert "<test command>" in text
    assert "<security command>" in text
    assert "make lint" not in text
    assert "make test" not in text


def test_bootstrap_role_files_present() -> None:
    roles_dir = BOOTSTRAP / ".ai/roles"
    for i in range(5):
        files = list(roles_dir.glob(f"0{i}_*.md"))
        assert files, f"Missing role file for index {i}"
        assert files[0].stat().st_size > 0, f"Role file is empty: {files[0].name}"


def test_bootstrap_templates_have_security_sections() -> None:
    spec = (BOOTSTRAP / ".ai/templates/spec_template.md").read_text(encoding="utf-8")
    assert "Security considerations" in spec

    for tmpl in ("pr_draft_template.md", "pr_description_template.md"):
        text = (BOOTSTRAP / ".ai/templates" / tmpl).read_text(encoding="utf-8")
        assert "ecurity review" in text or "ecurity Review" in text, (
            f"{tmpl} missing security review section"
        )

    checklist = (BOOTSTRAP / ".ai/templates/review_checklist.md").read_text(encoding="utf-8")
    assert "path traversal" in checklist


def test_bootstrap_validate_pr_functions_present() -> None:
    text = (BOOTSTRAP / ".github/scripts/validate_pr.py").read_text(encoding="utf-8")
    for fn in ("def main", "def changed_files", "def spec_ac_ids", "def checked_ac_ids"):
        assert fn in text, f"validate_pr.py missing function: {fn}"
    assert "if __name__" in text


def test_bootstrap_spec_template_no_python_fence() -> None:
    text = (BOOTSTRAP / ".ai/templates/spec_template.md").read_text(encoding="utf-8")
    assert "```python" not in text, "spec_template should use language-agnostic code fence"


ROOT_AGENTS = Path("AGENTS.md")
MERGED_RULE_PHRASES = (
    "If the request is risky, say so.",
    "For domain-specific code, do not guess.",
    "Keep changes surgical",
    "reproduce with a failing test first",
    "Verify before claiming done",
    "Protect the system",
    "Cohesion beats line count.",
    "each step includes its own check",
    "explain a jargon term the first time it appears",
    "Between unrelated tasks, clear context.",
)
# Rules that are deliberately repo-specific in the root file and placeholders in the bootstrap.
_PLACEHOLDER_RULES = (
    "make lint",
    "make test",
    "make security",
    "CI / test",
    "CodeQL / analyze",
    "Require these exact status checks",
    "Keep Dependabot enabled for `pip`",
    "PR Title Check",
    # Root-only legacy note: a new repository from the bootstrap has no two-digit packets.
    "Packets 00 to 16 keep their two-digit names.",
)
# Root-only sections: this repository's own conventions, not part of the bootstrap template.
_ROOT_ONLY_SECTIONS = ("## Commit and PR Title Convention",)


def _without_root_only_sections(text: str) -> str:
    for heading in _ROOT_ONLY_SECTIONS:
        text = re.sub(rf"^{re.escape(heading)}\n.*?(?=^## )", "", text, flags=re.M | re.S)
    return text


def _rule_bullets(text: str) -> list[str]:
    """Return list items with wrapped continuation lines joined into one line each."""
    items: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if line.startswith(("- ", "1. ", "2. ", "3. ", "4. ", "5. ", "6. ")):
            items.append(stripped)
        elif items and line.startswith("  ") and not stripped.startswith("- "):
            items[-1] += " " + stripped
    return items


def test_10rules_removed_everywhere() -> None:
    assert not Path("10Rules.md").exists()
    assert not (BOOTSTRAP / "10Rules.md").exists()


def test_agents_contains_merged_10rules_principles() -> None:
    for path in (ROOT_AGENTS, BOOTSTRAP / "AGENTS.md"):
        flat = " ".join(path.read_text(encoding="utf-8").split())
        for phrase in MERGED_RULE_PHRASES:
            assert phrase in flat, f"{path} missing merged rule: {phrase}"


def test_root_and_bootstrap_agents_rules_in_sync() -> None:
    root = _rule_bullets(_without_root_only_sections(ROOT_AGENTS.read_text(encoding="utf-8")))
    boot = set(_rule_bullets((BOOTSTRAP / "AGENTS.md").read_text(encoding="utf-8")))
    shared = [r for r in root if not any(p in r for p in _PLACEHOLDER_RULES)]
    missing = [r for r in shared if r not in boot]
    assert not missing, f"bootstrap AGENTS.md out of sync with root: {missing[:3]}"


def test_claude_md_imports_agents() -> None:
    for path in (Path("CLAUDE.md"), BOOTSTRAP / "CLAUDE.md"):
        lines = path.read_text(encoding="utf-8").splitlines()
        assert "@AGENTS.md" in lines, f"{path} does not import AGENTS.md"


def test_docs_do_not_reference_10rules() -> None:
    for path in (GETTING_STARTED, BOOTSTRAP / "README.md", BOOTSTRAP / "CLAUDE.md"):
        assert "10Rules" not in path.read_text(encoding="utf-8"), f"{path} still mentions 10Rules"


def test_agents_uses_ascii_operators() -> None:
    for path in (ROOT_AGENTS, BOOTSTRAP / "AGENTS.md"):
        text = path.read_text(encoding="utf-8")
        assert "≤" not in text and "→" not in text, f"{path} uses typographic operators"


def _load_bootstrap_validator():
    import importlib.util

    path = Path(__file__).resolve().parents[1] / BOOTSTRAP / ".github/scripts/validate_pr.py"
    spec = importlib.util.spec_from_file_location("bootstrap_validate_pr", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_bootstrap_validate_pr_four_digit_only() -> None:
    mod = _load_bootstrap_validator()
    assert mod.has_numbered_packet_name("docs/specs/0001-first.md") is True
    for name in ("01-first.md", "001-first.md", "00001-first.md", "first.md"):
        assert mod.has_numbered_packet_name(f"docs/specs/{name}") is False, name
    assert mod.extract_spec_link("docs/specs/0001-first.md") == "docs/specs/0001-first.md"
    for name in ("01-first.md", "001-first.md", "00001-first.md"):
        assert mod.extract_spec_link(f"docs/specs/{name}") is None, name
    text = (BOOTSTRAP / ".github/scripts/validate_pr.py").read_text(encoding="utf-8")
    assert "two-digit" not in text
    assert "legacy" not in text.lower()


def test_bootstrap_validate_pr_keeps_extra_dependabot_files() -> None:
    mod = _load_bootstrap_validator()
    for name in ("package.json", "package-lock.json", "yarn.lock", "Cargo.toml", "Cargo.lock"):
        assert name in mod.DEPENDABOT_ALLOWED_ROOT_FILES
    assert {"go.mod", "go.sum"} <= mod.DEPENDABOT_ALLOWED_ROOT_FILES
    assert mod.is_dependabot_dependency_only(["package.json", "go.sum"]) is True


# A two-digit packet example: <nn>, NN-slug, 01-<slug>, 03-my-change. Four-digit names and dates
# such as 2026-12-09 do not match.
TWO_DIGIT_EXAMPLE = re.compile(r"<nn>|(?<![0-9A-Za-z_])(?:[0-9]{2}|NN|nn)-(?:<|[a-z])")


def test_two_digit_example_pattern() -> None:
    for text in ("`docs/specs/01-<slug>.md`", "NN-my-change", "<nn>-<slug>", "03-my-change"):
        assert TWO_DIGIT_EXAMPLE.search(text), text
    for text in ("`docs/specs/0001-<slug>.md`", "2026-12-09", "<nnnn>-<slug>", "00_spec_writer"):
        assert not TWO_DIGIT_EXAMPLE.search(text), text


def test_bootstrap_docs_use_four_digit_placeholder() -> None:
    files = [p for p in BOOTSTRAP.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    for path in [*files, GETTING_STARTED]:
        text = path.read_text(encoding="utf-8")
        assert "two-digit" not in text, f"{path} still describes a two-digit prefix"
        match = TWO_DIGIT_EXAMPLE.search(text)
        assert not match, f"{path} still has a two-digit packet example: {match.group(0)!r}"


# --- Bootstrap validate_pr.py main() end to end (packet 0017) ---


@pytest.fixture
def boot_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    packet_repo.init_repo(tmp_path, legacy_stem=None)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _run_boot(repo: Path, body: str, monkeypatch, capsys) -> tuple[int, str]:
    mod = _load_bootstrap_validator()
    return packet_repo.run_pr(mod, repo, body, monkeypatch, capsys, login="octocat")


def test_bootstrap_main_new_four_digit_packet_passes(boot_repo, monkeypatch, capsys) -> None:
    packet_repo.write_packet(boot_repo, "0001-first")
    (boot_repo / "app.py").write_text("x = 1\n", encoding="utf-8")
    body = "docs/specs/0001-first.md\n- [x] AC1 done\n"
    code, out = _run_boot(boot_repo, body, monkeypatch, capsys)
    assert code == 0, out


@pytest.mark.parametrize(
    "rel",
    [
        "docs/test-plans/01-docs-only.md",
        ".ai/pr-description/01-docs-only.md",
        "docs/specs/01-docs-only.md",
        "docs/test-plans/0001-Upper.md",
        ".ai/pr-description/0001-x.MD",
        "docs/specs/01-café.md",
    ],
)
def test_bootstrap_main_docs_only_bad_packet_name_fails(
    boot_repo, monkeypatch, capsys, rel
) -> None:
    (boot_repo / rel).parent.mkdir(parents=True, exist_ok=True)
    (boot_repo / rel).write_text("# x\n", encoding="utf-8")
    code, out = _run_boot(boot_repo, "Docs only.", monkeypatch, capsys)
    assert code == 1
    assert f"four-digit prefix like docs/specs/0003-my-change.md: {rel}" in out


def test_bootstrap_main_readme_is_not_a_packet(boot_repo, monkeypatch, capsys) -> None:
    (boot_repo / "docs/test-plans/README.md").write_text("changed\n", encoding="utf-8")
    code, out = _run_boot(boot_repo, "Docs only.", monkeypatch, capsys)
    assert code == 0, out


# --- Bootstrap round 3: deletions skip the naming rule, byte-safe paths, delimited links ---


def test_bootstrap_main_deleting_off_format_packet_file_passes(
    boot_repo, monkeypatch, capsys
) -> None:
    for rel in ("docs/test-plans/01-old.md", ".ai/pr-description/1-old.md"):
        (boot_repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (boot_repo / rel).write_text("# old\n", encoding="utf-8")
    packet_repo.git(boot_repo, "add", "-A")
    packet_repo.git(boot_repo, "commit", "-q", "-m", "off-format files on the base")
    (boot_repo / "docs/test-plans/01-old.md").unlink()
    (boot_repo / ".ai/pr-description/1-old.md").unlink()
    code, out = _run_boot(boot_repo, "Cleanup.", monkeypatch, capsys)
    assert code == 0, out


@pytest.mark.parametrize(
    ("rel", "shown"),
    [
        (b"docs/specs/01-a\rb.md", r"'docs/specs/01-a\rb.md'"),
        (b"docs/test-plans/01-\xff.md", r"'docs/test-plans/01-\udcff.md'"),
    ],
    ids=["carriage-return", "non-utf8-bytes"],
)
def test_bootstrap_main_unusual_path_bytes_rejected(
    boot_repo, monkeypatch, capsys, rel, shown
) -> None:
    try:
        with open(os.path.join(os.fsencode(boot_repo), rel), "wb") as handle:
            handle.write(b"# x\n")
    except OSError as exc:  # pragma: no cover - depends on the file system
        pytest.skip(f"file system refuses the name {rel!r}: {exc}")
    code, out = _run_boot(boot_repo, "Docs only.", monkeypatch, capsys)
    assert code == 1
    assert f"four-digit prefix like docs/specs/0003-my-change.md: {shown}" in out
    assert "Traceback" not in out


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("docs/specs/0001-x.md.bak", None),
        ("mydocs/specs/0001-x.md", None),
        ("docs/specs/01-x.md", None),
        ("docs/specs/0001-x.md.", "docs/specs/0001-x.md"),
        ("[spec](docs/specs/0001-x.md)", "docs/specs/0001-x.md"),
    ],
)
def test_bootstrap_spec_link_pattern_needs_delimiters(text, expected) -> None:
    assert _load_bootstrap_validator().extract_spec_link(text) == expected


def test_bootstrap_main_link_to_longer_filename_fails(boot_repo, monkeypatch, capsys) -> None:
    packet_repo.write_packet(boot_repo, "0001-first")
    (boot_repo / "app.py").write_text("x = 1\n", encoding="utf-8")
    body = "docs/specs/0001-first.md.bak\n- [x] AC1 done\n"
    code, out = _run_boot(boot_repo, body, monkeypatch, capsys)
    assert code == 1
    assert "PR body must include a spec link like docs/specs/0003-my-change.md." in out


# --- Bootstrap round 4: ASCII digits and a Unicode-aware link boundary ---

BOOT_NON_ASCII_DIGIT_NAMES = [
    "٠٠٠١-x.md",
    "०००१-x.md",
    "０００１-x.md",
]


@pytest.mark.parametrize(
    "name", BOOT_NON_ASCII_DIGIT_NAMES, ids=["arabic-4", "devanagari-4", "fullwidth-4"]
)
def test_bootstrap_main_non_ascii_digit_prefix_fails(boot_repo, monkeypatch, capsys, name) -> None:
    rel = f"docs/specs/{name}"
    (boot_repo / rel).write_text("# x\n", encoding="utf-8")
    code, out = _run_boot(boot_repo, "Docs only.", monkeypatch, capsys)
    assert code == 1
    assert f"four-digit prefix like docs/specs/0003-my-change.md: {rel}" in out
    assert _load_bootstrap_validator().has_numbered_packet_name(rel) is False


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("docs/specs/٠٠٠١-x.md", None),
        ("docs/specs/０００１-x.md", None),
        ("édocs/specs/0001-x.md", None),
        ("日docs/specs/0001-x.md", None),
        ("café docs/specs/0001-x.md", "docs/specs/0001-x.md"),
        ("https://github.com/o/r/blob/main/docs/specs/0001-x.md", "docs/specs/0001-x.md"),
    ],
)
def test_bootstrap_spec_link_ascii_digits_and_unicode_boundary(text, expected) -> None:
    assert _load_bootstrap_validator().extract_spec_link(text) == expected


# --- Bootstrap round 5: direct-child packet layout ---


@pytest.mark.parametrize(
    "rel",
    [
        "docs/specs/drafts/0001-first.md",
        "docs/test-plans/sub/0001-first.md",
        ".ai/pr-description/0001-first/0001-first.md",
        "docs/test-plans/archive/README.md",
    ],
)
def test_bootstrap_main_nested_packet_path_fails(boot_repo, monkeypatch, capsys, rel) -> None:
    (boot_repo / rel).parent.mkdir(parents=True, exist_ok=True)
    (boot_repo / rel).write_text("# x\n", encoding="utf-8")
    code, out = _run_boot(boot_repo, "Docs only.", monkeypatch, capsys)
    assert code == 1
    assert f"four-digit prefix like docs/specs/0003-my-change.md: {rel}" in out


def test_bootstrap_changed_packet_files_direct_child_layout() -> None:
    mod = _load_bootstrap_validator()
    files = [
        "docs/specs/README.md",
        "docs/specs/0001-x.md",
        "docs/specs/a/README.md",
        "docs/specs/a/diagram.png",
    ]
    assert mod.changed_packet_files(files) == {"docs/specs/0001-x.md", "docs/specs/a/README.md"}
    assert mod.has_numbered_packet_name("docs/specs/a/0001-x.md") is False


# --- Bootstrap round 6: Dependabot eligibility keeps rename-aware paths, lowercase links ---

DEPENDABOT = "dependabot[bot]"
SKIP_TEXT = "Dependabot dependency-only PR detected; skipping spec validation."


@pytest.mark.parametrize(
    ("src", "dst"),
    [
        ("npm/package.json", "package.json"),
        (".github/workflows/old.yml", ".github/workflows/new.yml"),
    ],
    ids=["into-allowlist", "within-allowlist"],
)
def test_bootstrap_main_dependabot_dependency_rename_skips(
    boot_repo, monkeypatch, capsys, src, dst
) -> None:
    packet_repo.commit_base_files(boot_repo, {src: packet_repo.DEPENDENCY_TEXT})
    packet_repo.enable_rename_detection(monkeypatch)
    packet_repo.git(boot_repo, "mv", src, dst)
    mod = _load_bootstrap_validator()
    code, out = packet_repo.run_pr(mod, boot_repo, "", monkeypatch, capsys, DEPENDABOT)
    assert packet_repo.rename_status(boot_repo, src) == "R"
    assert code == 0, out
    assert SKIP_TEXT in out


@pytest.mark.parametrize("case", ["extra-code-file", "rename-out-of-allowlist"])
def test_bootstrap_main_dependabot_unrelated_path_does_not_qualify(
    boot_repo, monkeypatch, capsys, case
) -> None:
    packet_repo.commit_base_files(boot_repo, {"package.json": packet_repo.DEPENDENCY_TEXT})
    packet_repo.enable_rename_detection(monkeypatch)
    if case == "extra-code-file":
        (boot_repo / "package.json").write_text("{}\n", encoding="utf-8")
        (boot_repo / "app.py").write_text("x = 1\n", encoding="utf-8")
    else:
        (boot_repo / "scripts").mkdir()
        packet_repo.git(boot_repo, "mv", "package.json", "scripts/package.json")
    mod = _load_bootstrap_validator()
    code, out = packet_repo.run_pr(mod, boot_repo, "", monkeypatch, capsys, DEPENDABOT)
    assert code == 1
    assert SKIP_TEXT not in out
    assert "PR body is empty. Fill in the PR template." in out


@pytest.mark.parametrize(
    "bad",
    ["docs/specs/0001-Kelvin.md", "docs/specs/0001-ſpec.md", "DOCS/SPECS/0001-first.md"],
    ids=["kelvin", "long-s", "upper"],
)
def test_bootstrap_spec_link_skips_lookalike_before_valid_link(
    boot_repo, monkeypatch, capsys, bad
) -> None:
    mod = _load_bootstrap_validator()
    body = f"Not this: {bad}\nSpec: docs/specs/0001-first.md\n- [x] AC1 done\n"
    assert mod.extract_spec_link(body) == "docs/specs/0001-first.md"
    packet_repo.write_packet(boot_repo, "0001-first")
    (boot_repo / "app.py").write_text("x = 1\n", encoding="utf-8")
    code, out = _run_boot(boot_repo, body, monkeypatch, capsys)
    assert code == 0, out


# --- Bootstrap round 7: original list for the original checks ---


@pytest.mark.parametrize("case", ["ordinary", "renamed-dependency", "quoted"])
def test_bootstrap_changed_files_matches_original_validator(boot_repo, monkeypatch, case) -> None:
    packet_repo.explicit_git_settings(monkeypatch)
    base, head = packet_repo.make_list_fixture(boot_repo, case, "package.json")
    mod = _load_bootstrap_validator()
    new = mod.changed_files(base, head)
    assert new == packet_repo.original_changed_files(boot_repo, base, head)
    expected = {
        "ordinary": ["package.json"],
        "renamed-dependency": ["package.json"],
        "quoted": ['".github/workflows/caf\\303\\251.yml"'],
    }[case]
    assert new == expected
    assert mod.is_dependabot_dependency_only(new) is (case != "quoted")


def test_bootstrap_main_dependabot_quoted_path_does_not_qualify(
    boot_repo, monkeypatch, capsys
) -> None:
    packet_repo.explicit_git_settings(monkeypatch)
    workflow = boot_repo / ".github/workflows/café.yml"
    workflow.parent.mkdir(parents=True)
    workflow.write_text("name: x\n", encoding="utf-8")
    mod = _load_bootstrap_validator()
    code, out = packet_repo.run_pr(mod, boot_repo, "", monkeypatch, capsys, DEPENDABOT)
    assert code == 1
    assert SKIP_TEXT not in out


def test_bootstrap_main_docs_only_rename_from_root_into_docs_passes(
    boot_repo, monkeypatch, capsys
) -> None:
    packet_repo.commit_base_files(boot_repo, {"GUIDE.md": packet_repo.DOC_TEXT})
    packet_repo.explicit_git_settings(monkeypatch)
    packet_repo.git(boot_repo, "mv", "GUIDE.md", "docs/guide.md")
    code, out = _run_boot(boot_repo, "Move the guide into docs.", monkeypatch, capsys)
    assert packet_repo.rename_status(boot_repo, "GUIDE.md") == "R"
    assert code == 0, out


@pytest.mark.parametrize(
    ("src", "dst", "expected"),
    [
        ("tools/gen.py", "docs/gen.py", "Code changes detected without a spec update/addition"),
        (
            "NOTES.md",
            "docs/specs/01-notes.md",
            "four-digit prefix like docs/specs/0003-my-change.md",
        ),
    ],
    ids=["code-file-into-docs", "doc-into-two-digit-packet"],
)
def test_bootstrap_main_docs_rename_keeps_code_and_packet_rules(
    boot_repo, monkeypatch, capsys, src, dst, expected
) -> None:
    packet_repo.commit_base_files(boot_repo, {src: packet_repo.DOC_TEXT})
    packet_repo.explicit_git_settings(monkeypatch)
    (boot_repo / dst).parent.mkdir(parents=True, exist_ok=True)
    packet_repo.git(boot_repo, "mv", src, dst)
    code, out = _run_boot(boot_repo, "Docs move.", monkeypatch, capsys)
    assert code == 1
    assert expected in out


# --- Bootstrap round 8: exact update checks, clean decoding of git text output ---


def test_bootstrap_updated_paths_and_parse_are_exact() -> None:
    mod = _load_bootstrap_validator()
    updated = mod.updated_paths(
        [("M", "docs/specs/0001-x.md"), ("A", "docs/test-plans/0001-x.md "), ("D", "a.md")]
    )
    assert updated == {"docs/specs/0001-x.md", "docs/test-plans/0001-x.md "}
    assert "docs/test-plans/0001-x.md" not in updated
    assert mod.parse_name_only("package.json\n go.mod\n") == ["package.json", " go.mod"]
    assert mod.is_dependabot_dependency_only(mod.parse_name_only("package.json\ngo.sum\n"))
    assert not mod.is_dependabot_dependency_only(mod.parse_name_only(" package.json\n"))


def test_bootstrap_decode_git_text_clean_error(monkeypatch) -> None:
    mod = _load_bootstrap_validator()
    monkeypatch.setattr(mod.locale, "getpreferredencoding", lambda do_setlocale=True: "utf-8")
    assert mod.decode_git_text(b"package.json\n") == "package.json\n"
    with pytest.raises(mod.GitTextDecodeError) as info:
        mod.decode_git_text(b"docs/specs/0001-caf\xff.md\n")
    assert "\\xff" in str(info.value)
    assert str(info.value).isascii()


def test_bootstrap_main_decode_error_fails_closed(boot_repo, monkeypatch, capsys) -> None:
    (boot_repo / "package.json").write_text("{}\n", encoding="utf-8")
    (boot_repo / "docs/specs/01-new.md").write_text("# x\n", encoding="utf-8")
    mod = _load_bootstrap_validator()
    error = packet_repo.synthetic_decode_error(mod)

    def fail(base: str, head: str) -> list[str]:
        raise error

    monkeypatch.setattr(mod, "changed_files", fail)
    code, out = packet_repo.run_pr(mod, boot_repo, "", monkeypatch, capsys, DEPENDABOT)
    assert code == 1
    assert SKIP_TEXT not in out
    assert "The changed-path list is unreadable" in out
    assert "four-digit prefix like docs/specs/0003-my-change.md: docs/specs/01-new.md" in out
    assert "Traceback" not in out
