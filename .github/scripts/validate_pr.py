#!/usr/bin/env python3
"""Validate PR process requirements for the multi-agent workflow."""

from __future__ import annotations

import json
import locale
import os
import re
import subprocess  # nosec B404
import sys
from pathlib import Path

NON_CODE_ROOT_FILES = {
    "README.md",
    "CHANGELOG.md",
}
NON_CODE_TEXT_EXTENSIONS = {".md", ".rst", ".txt"}
DEPENDABOT_ALLOWED_ROOT_FILES = {
    "pyproject.toml",
    "requirements.in",
    "requirements.txt",
    "requirements-dev.in",
    "requirements-dev.txt",
}
# Four-digit prefixes for new packets; two digits only for legacy packets 00 to 16.
# The link must start and end at a delimiter, so `docs/specs/0017-x.md.bak` is not a link to
# `docs/specs/0017-x.md`. Sentence punctuation counts as an end only before whitespace or the end.
# No IGNORECASE: the path grammar is lowercase ASCII, and IGNORECASE lets [a-z] match lookalikes
# such as the Kelvin sign. \w in the start boundary stays Unicode-aware.
SPEC_LINK_PATTERN = re.compile(
    r"(?<![\w.-])docs/specs/(?:[0-9]{4}|[0-9]{2})-[a-z0-9][a-z0-9-]*\.md"
    r"(?=[\s)\]>#?\"'`]|[.,;:!](?:\s|\Z)|\Z)"
)
CHECKED_AC_PATTERN = re.compile(r"^- \[[xX]\]\s+(AC\d+)\b", flags=re.MULTILINE)
SPEC_AC_PATTERN = re.compile(r"^\s*-\s*(AC\d+):", flags=re.MULTILINE)
# Packet names follow the exact lowercase grammar; Markdown files are found case-insensitively.
# \Z, not $: `$` also matches before a trailing newline in the file name.
# [0-9], not \d: in str patterns \d also matches non-ASCII decimal digits.
NUMBERED_PACKET_PATTERN = re.compile(r"\A[0-9]{4}-[a-z0-9][a-z0-9-]*\.md\Z")
LEGACY_PACKET_PATTERN = re.compile(r"\A[0-9]{2}-[a-z0-9][a-z0-9-]*\.md\Z")
LEGACY_PREFIX_PATTERN = re.compile(r"\A[0-9]{2}-")
PACKET_DIRS = ("docs/specs/", "docs/test-plans/", ".ai/pr-description/")
REGULAR_FILE_MODES = {"100644", "100755"}
# Statuses that remove a legacy packet file from its path; --no-renames shows a rename as D.
LEGACY_REMOVAL_STATUSES = {"D", "T"}


def run(cmd: list[str]) -> bytes:
    # Bytes, not text: text mode rewrites \r and fails on file names that are not UTF-8.
    return subprocess.check_output(cmd)  # nosec B603


def display_path(path: str) -> str:
    """A path for diagnostics: printable paths verbatim, others as an escaped literal."""
    return path if path.isprintable() else repr(path)


def is_file_on_base(base: str, path: str) -> bool:
    """True only if `path` is a regular file (not a tree or symlink) in the base commit."""
    out = run(["git", "--literal-pathspecs", "ls-tree", "--full-tree", "-z", base, "--", path])
    for entry in out.split(b"\0"):
        meta, _, name = entry.partition(b"\t")
        fields = meta.decode("ascii").split()
        if os.fsdecode(name) == path and len(fields) == 3:
            return fields[0] in REGULAR_FILE_MODES and fields[1] == "blob"
    return False


def diff_entries(base: str, head: str) -> list[tuple[str, str]]:
    """(status, path) pairs; -z keeps paths unquoted, --no-renames splits a rename into D and A."""
    out = run(["git", "diff", "--name-status", "-z", "--no-renames", f"{base}...{head}"])
    fields = out.split(b"\0")
    return [
        (fields[i][:1].decode("ascii"), os.fsdecode(fields[i + 1]))
        for i in range(0, len(fields) - 1, 2)
        if fields[i]
    ]


class GitTextDecodeError(Exception):
    """git text output that cannot be decoded, for example with core.quotePath=false."""

    def __init__(self, raw: bytes, error: UnicodeDecodeError) -> None:
        context = raw[max(error.start - 40, 0) : error.end + 40]
        # bytes repr escapes every non-ASCII and control byte, so the message is safe to print.
        super().__init__(f"cannot decode git output as {error.encoding}: {context!r}")


def decode_git_text(raw: bytes) -> str:
    """Decode as `text=True` did (locale encoding, strict), but raise a clean error, not a crash."""
    try:
        return raw.decode(locale.getpreferredencoding(False))
    except UnicodeDecodeError as exc:
        raise GitTextDecodeError(raw, exc) from exc


def run_text(cmd: list[str]) -> str:
    # The original text call: git quotes unusual paths here (core.quotePath), as before 0017.
    return decode_git_text(subprocess.check_output(cmd))  # nosec B603


def parse_name_only(text: str) -> list[str]:
    """One path per line, exactly as git wrote it: split on newline only, no strip."""
    return [line for line in text.split("\n") if line]


def changed_files(base: str, head: str) -> list[str]:
    """The original changed-path list: `git diff --name-only` with git's quoting.

    Dependabot eligibility and docs-only detection use it, as before packet 0017. A detected
    rename lists only its new path. Raises GitTextDecodeError if the text cannot be decoded.
    The packet rules and the update checks use the exact paths from `diff_entries` instead.
    """
    return parse_name_only(run_text(["git", "diff", "--name-only", f"{base}...{head}"]))


def updated_paths(entries: list[tuple[str, str]]) -> set[str]:
    """Exact paths that the PR adds or changes (not deletions), from the byte-safe list."""
    return {path for status, path in entries if status != "D"}


def is_non_code_path(path: str) -> bool:
    if path in NON_CODE_ROOT_FILES:
        return True

    suffix = Path(path).suffix.lower()
    if suffix in NON_CODE_TEXT_EXTENSIONS and path.startswith(("docs/", ".ai/", ".github/")):
        return True

    return False


def is_docs_only(files: list[str]) -> bool:
    if not files:
        return True
    for path in files:
        if is_non_code_path(path):
            continue
        return False
    return True


def has_spec_link(body: str) -> bool:
    return bool(SPEC_LINK_PATTERN.search(body))


def extract_spec_link(body: str) -> str | None:
    match = SPEC_LINK_PATTERN.search(body)
    if not match:
        return None
    return match.group(0)


def has_checked_ac(body: str) -> bool:
    return bool(CHECKED_AC_PATTERN.search(body))


def is_dependabot_allowed_path(path: str) -> bool:
    if path in DEPENDABOT_ALLOWED_ROOT_FILES:
        return True

    if path.startswith(".github/workflows/") and path.endswith((".yml", ".yaml")):
        return True

    return False


def is_dependabot_dependency_only(files: list[str]) -> bool:
    if not files:
        return False
    for path in files:
        if is_dependabot_allowed_path(path):
            continue
        return False
    return True


def checked_ac_ids(body: str) -> set[str]:
    return {ac_id.upper() for ac_id in CHECKED_AC_PATTERN.findall(body)}


def spec_ac_ids(spec_path: str) -> set[str]:
    content = Path(spec_path).read_text(encoding="utf-8")
    return {ac_id.upper() for ac_id in SPEC_AC_PATTERN.findall(content)}


def changed_specs(files: list[str]) -> set[str]:
    return {
        path
        for path in files
        if path.startswith("docs/specs/")
        and path.endswith(".md")
        and path != "docs/specs/README.md"
    }


def packet_relative_path(path: str) -> str:
    """The path below its packet directory. Packet files are direct children, so it has no `/`."""
    for directory in PACKET_DIRS:
        if path.startswith(directory):
            return path[len(directory) :]
    return path


def is_packet_markdown(path: str) -> bool:
    # Only README.md directly in a packet directory is exempt; nested Markdown must match too.
    return (
        path.startswith(PACKET_DIRS)
        and path.lower().endswith(".md")
        and packet_relative_path(path) != "README.md"
    )


def changed_packet_files(files: list[str]) -> set[str]:
    return {path for path in files if is_packet_markdown(path)}


def has_numbered_packet_name(path: str) -> bool:
    return bool(NUMBERED_PACKET_PATTERN.match(packet_relative_path(path)))


def is_legacy_packet_path(path: str) -> bool:
    """A direct child of a packet directory whose name starts with two digits; never nested."""
    relative = packet_relative_path(path)
    return "/" not in relative and bool(LEGACY_PREFIX_PATTERN.match(relative))


def is_allowed_packet_name(path: str, base: str, status: str | None = None) -> bool:
    """`status` is the git diff status of `path` in the PR, or None if the PR does not change it."""
    if has_numbered_packet_name(path):
        return True
    # Git classifies an added path as new, even if the base tip has a file with the same name.
    if status == "A":
        return False
    # A two-digit name is valid only for a legacy packet file that already exists on the base.
    return bool(LEGACY_PACKET_PATTERN.match(packet_relative_path(path))) and is_file_on_base(
        base, path
    )


def packet_name_errors(entries: list[tuple[str, str]], base: str) -> list[str]:
    errors: list[str] = []
    invalid = sorted(
        path
        for status, path in entries
        if status != "D"
        and is_packet_markdown(path)
        and not is_allowed_packet_name(path, base, status)
    )
    if invalid:
        errors.append(
            "New packet files must use a four-digit prefix like docs/specs/0003-my-change.md "
            "(two-digit names are valid only for legacy packets on the base branch): "
            + ", ".join(display_path(path) for path in invalid)
        )
    # Only a regular file on the base is a legacy packet; a base symlink or tree is not.
    removed = sorted(
        path
        for status, path in entries
        if status in LEGACY_REMOVAL_STATUSES
        and is_packet_markdown(path)
        and is_legacy_packet_path(path)
        and is_file_on_base(base, path)
    )
    if removed:
        errors.append(
            "Legacy two-digit packet files must not be deleted, renamed or renumbered: "
            + ", ".join(display_path(path) for path in removed)
        )
    return errors


def test_plan_path_for_spec(spec_path: str) -> str:
    return spec_path.replace("docs/specs/", "docs/test-plans/", 1)


def pr_draft_path_for_spec(spec_path: str) -> str:
    return spec_path.replace("docs/specs/", ".ai/pr-description/", 1)


def artifact_has_spec_link(path: str, spec_path: str) -> bool:
    content = Path(path).read_text(encoding="utf-8")
    return spec_path in content


def artifact_checked_ac_ids(path: str) -> set[str]:
    content = Path(path).read_text(encoding="utf-8")
    return checked_ac_ids(content)


def main() -> int:
    event_path = os.environ.get("GITHUB_EVENT_PATH")
    if not event_path:
        print("GITHUB_EVENT_PATH is not set.")
        return 1

    payload = json.loads(Path(event_path).read_text(encoding="utf-8"))
    pull_request = payload.get("pull_request")
    if not pull_request:
        print("No pull_request payload found; skipping PR validation.")
        return 0

    body = pull_request.get("body") or ""
    base_sha = pull_request["base"]["sha"]
    head_sha = pull_request["head"]["sha"]
    user = pull_request.get("user") or {}

    # An undecodable list fails closed: no Dependabot skip, no docs-only exemption.
    files: list[str] | None
    decode_error: GitTextDecodeError | None = None
    try:
        files = changed_files(base_sha, head_sha)
    except GitTextDecodeError as exc:
        files, decode_error = None, exc
    if (
        files is not None
        and user.get("login") == "dependabot[bot]"
        and is_dependabot_dependency_only(files)
    ):
        print("Dependabot dependency-only PR detected; skipping spec validation.")
        return 0

    # Packet rules and update checks use the byte-safe, status-aware list with exact paths.
    entries = diff_entries(base_sha, head_sha)
    statuses = {path: status for status, path in entries}
    updated = updated_paths(entries)

    require_spec = files is None or not is_docs_only(files)
    touched_specs = changed_specs(sorted(updated))

    errors: list[str] = []
    if decode_error is not None:
        errors.append(
            "The changed-path list is unreadable, so the Dependabot skip and docs-only "
            f"detection are off for this PR ({display_path(str(decode_error))})."
        )
    if not body.strip():
        errors.append("PR body is empty. Fill in the PR template.")
    if require_spec and not touched_specs:
        errors.append(
            "Code changes detected without a spec update/addition under docs/specs/, "
            "for example docs/specs/0003-topic.md."
        )
    errors.extend(packet_name_errors(entries, base_sha))
    if require_spec and not has_spec_link(body):
        errors.append("PR body must include a spec link like docs/specs/0003-my-change.md.")
    if require_spec and has_spec_link(body):
        linked_spec = extract_spec_link(body)
        if linked_spec is None:
            errors.append(
                "PR body must include a valid spec link like docs/specs/0003-my-change.md."
            )
            linked_spec = ""
        if not Path(linked_spec).is_file():
            errors.append(f"Linked spec file not found: {linked_spec}")
        else:
            if linked_spec not in touched_specs:
                errors.append(
                    "Linked spec must be added or updated in the PR when code changes are present: "
                    f"{linked_spec}"
                )
            valid_acs = spec_ac_ids(linked_spec)
            selected_acs = checked_ac_ids(body)
            missing_acs = sorted(valid_acs - selected_acs)
            unknown_acs = sorted(selected_acs - valid_acs)
            if missing_acs:
                missing_acs_text = ", ".join(missing_acs)
                errors.append(
                    f"PR body must check every acceptance criterion from {linked_spec}: "
                    f"{missing_acs_text}"
                )
            if unknown_acs:
                unknown_acs_text = ", ".join(unknown_acs)
                errors.append(
                    f"Checked acceptance criteria not found in {linked_spec}: {unknown_acs_text}"
                )
            test_plan_path = test_plan_path_for_spec(linked_spec)
            if not Path(test_plan_path).is_file():
                errors.append(f"Expected test plan file not found: {test_plan_path}")
            elif not is_allowed_packet_name(test_plan_path, base_sha, statuses.get(test_plan_path)):
                errors.append(
                    "Matching test plans must use a four-digit prefix like "
                    "docs/test-plans/0003-my-change.md: "
                    f"{test_plan_path}"
                )
            elif test_plan_path not in updated:
                errors.append(
                    "Code-changing PRs must add or update the matching test plan file: "
                    f"{test_plan_path}"
                )
            pr_draft_path = pr_draft_path_for_spec(linked_spec)
            if not Path(pr_draft_path).is_file():
                errors.append(f"Expected PR draft file not found: {pr_draft_path}")
            elif not is_allowed_packet_name(pr_draft_path, base_sha, statuses.get(pr_draft_path)):
                errors.append(
                    "Matching PR drafts must use a four-digit prefix like "
                    ".ai/pr-description/0003-my-change.md: "
                    f"{pr_draft_path}"
                )
            else:
                if pr_draft_path not in updated:
                    errors.append(
                        "Code-changing PRs must add or update the matching PR draft file: "
                        f"{pr_draft_path}"
                    )
                if not artifact_has_spec_link(pr_draft_path, linked_spec):
                    errors.append(
                        f"PR draft must link the same spec as the PR body: {pr_draft_path}"
                    )
                draft_selected_acs = artifact_checked_ac_ids(pr_draft_path)
                draft_missing_acs = sorted(valid_acs - draft_selected_acs)
                draft_unknown_acs = sorted(draft_selected_acs - valid_acs)
                if draft_missing_acs:
                    draft_missing_acs_text = ", ".join(draft_missing_acs)
                    errors.append(
                        f"PR draft must check every acceptance criterion from {linked_spec}: "
                        f"{draft_missing_acs_text}"
                    )
                if draft_unknown_acs:
                    draft_unknown_acs_text = ", ".join(draft_unknown_acs)
                    errors.append(
                        f"Checked acceptance criteria not found in {linked_spec} "
                        f"within PR draft {pr_draft_path}: {draft_unknown_acs_text}"
                    )

    if errors:
        print("PR validation failed:")
        for err in errors:
            print(f"- {err}")
        return 1

    print("PR validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
