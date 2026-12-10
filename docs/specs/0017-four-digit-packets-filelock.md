# Four-Digit Packet Prefixes and filelock CVE Re-Pin

**Spec file:** `docs/specs/0017-four-digit-packets-filelock.md`  
**Spec slug:** four-digit-packets-filelock  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-09  

## Problem statement
This packet does two things.

Part 1: filelock CVE re-pin.
- `make security` fails on `main`. pip-audit reports 30 CVEs in `filelock==4.2.1`:
  `CVE-2026-144333` to `CVE-2026-144405`.
- filelock 4.3.0 fixes all 30 CVEs.
- `requirements-dev.txt` pins filelock. `requirements.txt` does not contain filelock.
- The failed `make security` step blocks CI for every PR, including Dependabot PRs.
- pip-audit flags no other package on `main`.

Part 2: packet prefix from two digits to four digits.
- Packets use a two-digit prefix, for example `16-ci-on-pr-description-edit.md`.
- Two digits allow 100 packets only. The repository already uses 17 numbers.
- Decision AI-24 A (David):
  - Packets 00 to 16 keep their two-digit names. Nobody renames or renumbers them.
  - Every new packet uses a four-digit prefix. Numbering continues from the highest existing
    number. Thus this packet is `0017` and the next packet is `0018`.

## Scope
In scope:
- Re-pin `filelock` to `4.3.0` in `requirements-dev.txt` with `pip-compile --upgrade-package`.
- `.github/scripts/validate_pr.py`:
  - the four-digit rule for new packet files,
  - the legacy rule for existing two-digit packet files,
  - a rule that blocks the deletion, rename or renumbering of a legacy packet file,
  - verbatim paths from NUL-delimited git output.
- Tests in `tests/test_validate_pr.py`, `tests/test_bootstrap.py` and `tests/test_claude_md.py`.
- Docs and rules that describe the prefix:
  - `AGENTS.md`, `CLAUDE.md`, `README.md`,
  - `docs/specs/README.md`, `docs/test-plans/README.md`,
  - `.ai/roles/*`, `.ai/templates/*`, `.github/PULL_REQUEST_TEMPLATE.md`.
- The bootstrap copy `.ai/bootstrap/spec-first-repo/` and `.ai/bootstrap/GETTING_STARTED.md`.
  They move fully to four digits, without a legacy rule. A new repository starts at `0001`.

Out of scope / non-goals:
- Renames of packets 00 to 16. Both packets with prefix `05` stay as they are.
- Changes to other pins in the lock files.
- A pip-audit ignore, `--ignore-vuln` or a Makefile change.
- `.ai/skills/spec-first-workflow/SKILL.md`. It describes repositories in general, not this
  repository. It tells the agent to follow the repository's own workflow files.
- Changes in other repositories.

## Assumptions
- `pip-compile --upgrade-package filelock==4.3.0` changes only the filelock pin. We verified this
  with `git diff`.
- CI checks out the repository with `fetch-depth: 0`. Thus the base commit of the PR is
  available, and `git ls-tree <base> -- <path>` can test if a regular file exists on the base.
- By default, git quotes paths with non-ASCII or control characters (`core.quotePath`). With
  `-z`, git writes each path verbatim and ends it with a NUL byte.
- With `--no-renames`, `git diff` shows a rename as a deletion (`D`) and an addition (`A`).
- `git diff --name-only` uses the rename detection of the git configuration. A detected rename
  lists only its new path. With the default `core.quotePath`, git quotes paths with non-ASCII or
  control characters. Before this packet, all checks used this list in text mode.
- A git path is a byte string. It can contain a carriage return or bytes that are not UTF-8.
  Python text mode rewrites `\r` and raises `UnicodeDecodeError` on such bytes. The validators
  thus read git output as bytes and decode each path with `os.fsdecode`.

## Proposed behavior / API
### Public interface
- `validate_pr.py` keeps its CLI: no arguments, input from `GITHUB_EVENT_PATH`.
- New helper functions:
  - `is_file_on_base(base, path)`: true only if `path` is a regular file (mode `100644` or
    `100755`, type `blob`) in the tree of the base commit. A directory or symlink is false.
  - `diff_entries(base, head)`: `(status, path)` pairs from
    `git diff --name-status -z --no-renames`.
  - `is_allowed_packet_name(path, base)`: true for a four-digit name, or for a two-digit name of
    a regular file on the base.
  - `packet_relative_path(path)`: the path below its packet directory. The name rules check this
    full relative path, not only the file name.
  - `is_packet_markdown(path)` and `changed_packet_files(files)`: Markdown files (`.md` in any
    case) at any depth under `docs/specs/`, `docs/test-plans/` and `.ai/pr-description/`. Only
    `README.md` directly in a packet directory is excluded.
  - `packet_name_errors(entries, base)`: the name rule and the legacy-removal rule.
  - `display_path(path)`: a printable path as it is, any other path as an escaped Python literal
    (`repr`). Error messages use it for every path from git.

### Inputs / outputs
- Inputs: the PR event payload and the git history, as before.
- Outputs: the same pass or fail result and error list, with new rules and messages.
- Error handling: each rule adds one error line. The script exits with code 1 on any error.

### Examples
```text
PR adds docs/specs/0017-x.md (+ test plan + PR draft)    -> pass
PR adds docs/specs/17-x.md                                -> fail: four-digit prefix required
PR updates docs/specs/12-old.md (exists on the base)     -> pass
PR adds docs/specs/017-x.md or docs/specs/00017-x.md     -> fail
PR renames docs/specs/12-old.md to docs/specs/12-new.md  -> fail: 12-new.md is a new name
PR renames docs/specs/12-old.md to docs/specs/0012-old.md -> fail: legacy packet renumbered
PR deletes docs/test-plans/12-old.md                     -> fail: legacy packet deleted
PR adds docs/specs/18-café.md                            -> fail: four-digit prefix required
PR replaces base directory docs/specs/13-d.md/ by a file -> fail: not a legacy file
PR adds docs/specs/0018-Upper.md or 0018-x.MD            -> fail: lowercase grammar
PR body links docs/specs/99-missing.md                   -> fail: spec not found
PR body links docs/specs/0017-x.md.bak                   -> fail: no spec link
PR adds docs/specs/18-a<CR>b.md                          -> fail: 'docs/specs/18-a\rb.md'
PR adds docs/specs/18-<byte 0xFF>.md                     -> fail: 'docs/specs/18-\udcff.md'
PR replaces base symlink docs/specs/13-l.md by a file    -> fail: not a legacy file
PR replaces legacy file docs/specs/12-old.md by symlink  -> fail: AC9
PR adds docs/specs/13-x.md, base tip also added it       -> fail: status A, not a legacy edit
PR adds docs/specs/<4 Arabic-Indic digits>-x.md          -> fail: prefix must be ASCII [0-9]
PR body links édocs/specs/0017-x.md                      -> fail: no spec link
PR adds docs/specs/drafts/0018-x.md                      -> fail: not a direct child
PR adds docs/specs/assets/diagram.png                    -> no name check: not Markdown
Dependabot PR that changes only requirements-dev.txt     -> skip, as before
```

## Acceptance criteria
- AC1: `requirements-dev.txt` pins `filelock==4.3.0`. No other pin in `requirements.txt` or
  `requirements-dev.txt` changes. `make security` passes in a fresh virtual environment that
  installs both lock files. The Makefile has no pip-audit ignore.
- AC2: `validate_pr.py` accepts a packet file (spec, test plan or PR draft) that the PR adds only
  if its name matches `\A[0-9]{4}-[a-z0-9][a-z0-9-]*\.md\Z`. A two-digit name
  (`\A[0-9]{2}-[a-z0-9][a-z0-9-]*\.md\Z`) is accepted only for a file that exists on the base
  commit. The patterns use `\Z`, because `$` also matches before a trailing newline.
  The rule checks all changed packet files, not only the linked spec. A renamed file counts as
  a new file. In detail:
  - The prefixes use ASCII `[0-9]`, not `\d`. In Python `str` patterns, `\d` also matches
    non-ASCII decimal digits, for example Arabic-Indic or fullwidth digits.
  - The validator keeps the git status of each path. A path with status `A` (added) never gets
    the legacy exemption.
  - This rule also applies if the base tip has a file with the same name. For example, the base
    branch can add that file after the branch point.
  - The legacy exemption applies to a two-digit path with status `M` or `T`, and to an
    unchanged companion file. The path must also be a regular file on the base.
  - "Exists on the base" means a regular file. A directory or a symlink at that path does not
    count.
  - The validator reads changed paths NUL-delimited as bytes and decodes each path with
    `os.fsdecode`. A path with non-ASCII bytes, bytes that are not UTF-8 or control characters
    is thus checked like any other path. The validator rejects it normally, without a traceback.
  - Error messages show a path that is not printable as an escaped literal, for example
    `'docs/specs/18-a\rb.md'`.
  - A packet file must be a direct child of its packet directory. The name rules check the full
    path below the packet directory.
  - Thus a Markdown file in a nested directory fails, for example `docs/specs/drafts/0018-x.md`.
    A nested `README.md` also fails.
  - A nested file that is not Markdown, for example an image, is not a packet file.
  - The packet rules use the status-aware list from `diff_entries`. They apply to every PR,
    also to a docs-only PR.
  - Packet files are found case-insensitively (`.md`, `.MD`), but names must match the exact
    lowercase grammar.
- AC3: The PR-body spec link matches `docs/specs/[0-9]{4}-...` or `docs/specs/[0-9]{2}-...` only. A
  three-digit or five-digit prefix never matches. A two-digit link passes only for a legacy spec
  that exists and that the PR updates. The link must start and end at a delimiter:
  - Start: the start of the body or a character that is not a word character (`\w`), `.` or
    `-`. `\w` is Unicode-aware, so a non-ASCII letter such as `é` directly before the path
    blocks the match. A `/` is a valid start, so a GitHub URL to the spec matches.
  - The prefix digits are ASCII `[0-9]`. A link with non-ASCII digits does not match.
  - The whole path grammar is lowercase ASCII. The regex has no `IGNORECASE` flag. Thus
    uppercase paths and lookalikes such as the Kelvin sign (`\u212a`) do not match.
  - The validator uses the first valid link. A malformed path before it does not hide it.
  - End: the end of the body, whitespace, `)`, `]`, `>`, `#`, `?`, a quote or a backtick.
    Sentence punctuation (`.`, `,`, `;`, `:`, `!`) also ends the link if whitespace or the end of
    the body follows it.
  - Thus a link to `docs/specs/0017-x.md.bak` is not a link to `docs/specs/0017-x.md`.
- AC4: Every error message and example in `validate_pr.py` names the four-digit prefix, in the
  style `docs/specs/0003-my-change.md`. No message says "two-digit" without the legacy rule.
  The missing-spec message gives the example `docs/specs/0003-topic.md`.
- AC5: The Dependabot exception path does not change: a `dependabot[bot]` PR that changes only
  dependency files skips the spec validation.
  - The eligibility check uses the original changed-path list from `changed_files`. This is
    the original `git diff --name-only` call with git's quoting.
  - A detected rename lists only its new path. A quoted path starts with `"`, so it never
    matches the allowlist.
  - Docs-only detection also uses this list. Thus a move of a doc from the root into `docs/` is
    docs-only, as before.
  - The parser splits the text on newlines only. It does not strip spaces and does not split on
    other line separators. Thus it does not change a file name. Ordinary paths parse as before.
  - The validator decodes the text strictly with the locale encoding, as `text=True` did. If
    the text cannot be decoded, the validator fails closed:
    - It adds an error with the escaped bytes, without a traceback.
    - The Dependabot skip and the docs-only exemption do not apply.
    - The packet checks still run on the byte-safe list.
  - This can happen with `core.quotePath=false` and file names that are not valid in the locale
    encoding.
  - The allowlists, the actor check and the Dependabot workflow do not change.
- AC6: Tests in `tests/test_validate_pr.py` run `main()` against temporary git repositories and
  cover:
  - a new four-digit packet passes,
  - a new two-digit packet fails,
  - an update of an existing two-digit packet passes,
  - at least these adversarial cases:
    - a three-digit prefix and a five-digit prefix,
    - mixed prefixes (`0017-x` spec with a `17-x` test plan),
    - a renamed legacy file,
    - a link to a non-existent legacy spec.
- AC7: The docs and rules listed in the scope use `<nnnn>` and "four-digit". The root docs
  (`AGENTS.md`, `CLAUDE.md`, `README.md`, `docs/specs/README.md`, `docs/test-plans/README.md`)
  and the Spec Writer role add one line: packets 00 to 16 keep their two-digit names.
- AC8: The bootstrap copy uses four digits only:
  - Its `validate_pr.py` accepts four-digit names and links only, and has no legacy rule.
  - Its `validate_pr.py` keeps the extra Dependabot files (`package.json`, Cargo, Go).
  - Its docs use `<nnnn>`, "four-digit" and examples that start at `0001`.
  - Its `validate_pr.py` checks every Markdown file in the three packet directories that the PR
    adds or changes. This also applies to docs-only PRs.
  - Only `README.md` directly in a packet directory is not a packet file. A packet file must be
    a direct child of its packet directory.
  - It skips deleted paths, as the root validator does.
  - It reads paths NUL-delimited as bytes and escapes paths in messages.
  - Its name patterns use the exact lowercase grammar with `\Z` and ASCII `[0-9]`.
  - Its spec link uses the delimiters of AC3, the Unicode-aware start boundary and the lowercase
    ASCII path grammar.
  - Its Dependabot eligibility check and its docs-only detection use the original changed-path
    list, as in AC5. Its update checks use exact paths, as in AC10.
  - No file under `.ai/bootstrap/spec-first-repo/` contains a two-digit packet example
    (`<nn>`, `NN-`, `01-<slug>`, `03-my-change`).
  - `tests/test_bootstrap.py` checks the bootstrap prefix rule through `main()`.
- AC9: The root `validate_pr.py` fails a PR that deletes, renames or renumbers a legacy packet
  file.
  - A legacy packet file is a regular file on the base with a two-digit prefix.
  - It is a direct child of `docs/specs/`, `docs/test-plans/` or `.ai/pr-description/`. The
    path below the packet directory has no `/`.
  - Thus the deletion of `docs/specs/12-archive/notes.md` does not fail AC9.
  - A type change (for example file to symlink) also fails.
  - A symlink or directory on the base is not a legacy packet file.
  - The Dependabot exception does not change.
- AC10: The checks that the linked spec, the test plan and the PR draft are added or updated use
  exact paths.
  - The paths come from the byte-safe, status-aware list from `diff_entries`, without
    normalization.
  - Only paths that the PR adds or changes count. A deletion does not count as an update.
  - Thus a file named `docs/test-plans/0017-x.md` plus a space does not count as an update of
    `docs/test-plans/0017-x.md`.
  - The same rule applies to the changed specs in the "code changes without a spec" check.
  - Both validators use this rule.

## Security considerations
- Auth/authz impact: None. The CI token permissions do not change.
- Input handling or injection risk:
  - The PR body comes from the PR author. The spec link regex is stricter than before for
    lengths: it accepts two or four digits only.
  - `is_file_on_base` passes the base SHA and a changed file path to `git ls-tree` as list
    arguments, without a shell. The path comes from `git diff` output, not from the PR body.
  - `--literal-pathspecs` and an exact name match stop glob characters in a path from matching
    other files.
  - NUL-delimited git output stops quoted paths from skipping the packet checks.
  - The update checks compare exact paths. A lookalike file name with extra spaces does not
    satisfy them.
  - Text that git writes and that the locale encoding cannot decode fails closed, with an
    escaped diagnostic.
  - A file name from the PR can contain a newline. Printed raw, it can start a new log line,
    for example a GitHub Actions `::` workflow command. `display_path` escapes such names.
- Secrets or credential handling: None.
- Data exposure or privacy impact: None.
- File system access impact: None. The script reads the same files as before. It also reads
  the git object database through `git ls-tree`.
- Network or external service impact: None.
- Dependency or supply-chain impact:
  - filelock 4.2.1 to 4.3.0 fixes 30 CVEs. filelock is a dev dependency only, through
    cachecontrol, python-discovery and virtualenv.
  - No other package changes.
- Security notes for reviewers/testers:
  - Check the lock-file diff. It must show one changed line.

## Edge cases
- Packets 00 to 16, including both `05` packets: updates pass, because the files exist on the
  base.
- A deleted packet file is not a new name, so the name rule skips it. A deleted legacy packet
  file fails AC9.
- `README.md` directly in `docs/specs/` and `docs/test-plans/` is not a packet file.
- A file name that ends after `.md`, for example `0018-x.md` plus a newline, is not a Markdown
  file. It counts as a code file, as any other unknown file type does.
- A PR that deletes a symlink at a two-digit packet path passes. The symlink is not a legacy
  packet file.
- A docs-only PR that adds a two-digit packet file fails. The name rule applies to all PRs.
- A legacy spec link with a new four-digit test plan: the test plan path comes from the spec
  path. The validator thus expects a two-digit test plan and reports it as not found.

## Test guidance
- AC1 -> `make security` in a throwaway venv under `/tmp`, and `git diff requirements*.txt`.
- AC2 -> `test_main_new_four_digit_packet_passes`, `test_main_new_two_digit_packet_fails`,
  `test_adversarial_nested_packet_path_fails`,
  `test_adversarial_nested_two_digit_file_on_base_gets_no_exemption`,
  `test_main_nested_non_markdown_file_is_not_a_packet`,
  `test_packet_relative_path_and_direct_child_layout`,
  `test_main_update_of_legacy_packet_passes`, `test_is_allowed_packet_name_*`,
  `test_changed_packet_files_*`, `test_is_file_on_base_rejects_trees_and_globs`,
  `test_diff_entries_keeps_paths_verbatim`, `test_packet_name_patterns_end_at_string_end`,
  `test_main_legacy_edit_with_moved_base_tip_passes`,
  `test_is_allowed_packet_name_respects_git_status`,
  `test_packet_name_patterns_reject_non_ascii_digits`, `test_adversarial_*`
- AC3 -> `test_spec_link_pattern_*`, `test_adversarial_link_to_missing_legacy_spec_fails`,
  `test_spec_link_skips_lookalike_before_valid_link`,
  `test_adversarial_link_to_longer_filename_fails`,
  `test_spec_link_pattern_ascii_digits_and_unicode_boundary`
- AC4 -> `test_error_messages_name_four_digit_prefix`,
  `test_main_missing_spec_diagnostic_names_four_digit_example`
- AC5 -> `test_main_dependabot_dependency_only_skips`,
  `test_main_dependabot_dependency_rename_skips`,
  `test_main_dependabot_unrelated_path_does_not_qualify`,
  `test_changed_files_matches_original_validator`,
  `test_main_dependabot_quoted_path_does_not_qualify`,
  `test_main_docs_only_rename_from_root_into_docs_passes`,
  `test_main_docs_rename_keeps_code_and_packet_rules`,
  `test_parse_name_only_keeps_paths_exact`, `test_dependabot_eligibility_on_exact_paths`,
  `test_decode_git_text_clean_error`, `test_main_decode_error_fails_closed_for_dependabot`,
  `test_main_decode_error_keeps_packet_checks`
- AC6 -> all `test_main_*` and `test_adversarial_*` tests in `tests/test_validate_pr.py`
- AC7 -> `tests/test_claude_md.py::test_claude_md_describes_packet_system`,
  `tests/test_claude_md.py::test_docs_use_four_digit_placeholder`,
  `tests/test_bootstrap.py::test_root_and_bootstrap_agents_rules_in_sync`
- AC8 -> `tests/test_bootstrap.py::test_bootstrap_validate_pr_four_digit_only`,
  `test_bootstrap_decode_git_text_clean_error`, `test_bootstrap_main_decode_error_fails_closed`,
  `test_bootstrap_main_nested_packet_path_fails`,
  `test_bootstrap_changed_packet_files_direct_child_layout`,
  `test_bootstrap_validate_pr_keeps_extra_dependabot_files`,
  `test_bootstrap_docs_use_four_digit_placeholder`, `test_two_digit_example_pattern`,
  `test_bootstrap_main_*`, `test_bootstrap_spec_link_pattern_needs_delimiters`,
  `test_bootstrap_spec_link_ascii_digits_and_unicode_boundary`,
  `test_bootstrap_spec_link_skips_lookalike_before_valid_link`,
  `test_bootstrap_main_dependabot_dependency_rename_skips`,
  `test_bootstrap_main_dependabot_unrelated_path_does_not_qualify`,
  `test_bootstrap_changed_files_matches_original_validator`,
  `test_bootstrap_main_dependabot_quoted_path_does_not_qualify`,
  `test_bootstrap_main_docs_only_rename_from_root_into_docs_passes`,
  `test_bootstrap_main_docs_rename_keeps_code_and_packet_rules`
- AC9 -> `test_main_deleting_legacy_packet_file_fails`,
  `test_adversarial_legacy_file_replaced_by_symlink_fails`,
  `test_adversarial_base_symlink_gets_no_legacy_exemption`,
  `test_deleting_base_symlink_at_legacy_path_is_not_ac9`,
  `test_adversarial_renumbering_legacy_packet_to_four_digits_fails`,
  `test_adversarial_renamed_legacy_file_counts_as_new`,
  `test_main_deleting_nested_markdown_in_two_digit_directory_passes`,
  `test_main_deleting_direct_child_legacy_packet_still_fails`,
  `test_is_legacy_packet_path_direct_children_only`
- AC10 -> `test_updated_paths_uses_exact_present_paths`,
  `test_main_untouched_test_plan_fails_update_check`, all `test_main_*` packet tests,
  `tests/test_bootstrap.py::test_bootstrap_updated_paths_and_parse_are_exact`

## Decision log
- 2026-12-09: Base-tree check (`git ls-tree`), not `git diff --diff-filter=A`. A rename has
  status `R`, so `--diff-filter=A` misses the new name. The base-tree check treats a renamed
  file as new.
- 2026-12-09: The name rule checks all changed packet files. Before this packet, it checked
  changed specs only. Without this change, a PR can add a two-digit test plan next to a
  four-digit spec.
- 2026-12-09: The bootstrap copy has no legacy rule. A new repository has no old packets.
- 2026-12-09 (review round 2): regular-file check, NUL-delimited paths, exact lowercase
  grammar, all three packet directories in the bootstrap validator, and AC9. The reasons are in
  `log/changelog-2026-12-09.md`.
- 2026-12-09 (review round 3): the reasons are in `log/changelog-2026-12-09.md`. The round
  added these changes:
  - byte-safe git output and escaped paths in messages,
  - `\Z` anchors and delimited spec links,
  - bootstrap deletions skipped by the name rule,
  - AC9 for regular files only.
- 2026-12-09 (review round 4): the legacy exemption keeps the git status (`A` never
  qualifies), ASCII `[0-9]` prefixes, and a Unicode-aware link start boundary. The reasons are in
  `log/changelog-2026-12-09.md`.
- 2026-12-09 (review round 5): the name rules check the full path below the packet
  directory. Packet files must be direct children. The missing-spec message gives a four-digit
  example. The reasons are in `log/changelog-2026-12-09.md`.
- 2026-12-09 (review round 6): the Dependabot eligibility check uses the original
  rename-aware path list again. The spec link regex has no `IGNORECASE` flag. The reasons are in
  `log/changelog-2026-12-09.md`.
- 2026-12-09 (review round 7): all checks from before this packet use the original
  `changed_files` list again. The legacy-removal guard matches direct children only. The reasons
  are in `log/changelog-2026-12-09.md`.
- 2026-12-10 (review round 8): exact paths for the update checks (AC10), strict decoding that
  fails closed, and a newline-only parser. The reasons are in `log/changelog-2026-12-10.md`.
