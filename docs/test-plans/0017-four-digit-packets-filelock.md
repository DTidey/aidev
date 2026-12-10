# Test Plan: four-digit-packets-filelock

Path: `docs/test-plans/0017-four-digit-packets-filelock.md`

## What changed
- `requirements-dev.txt`: `filelock` from `4.2.1` to `4.3.0`. No other pin changes.
- `.github/scripts/validate_pr.py`:
  - four-digit rule for new packet files,
  - legacy rule for existing two-digit packet files (regular files on the base only),
  - a rule that blocks the deletion, rename or renumbering of legacy packet files,
  - NUL-delimited git output read as bytes, exact lowercase name grammar with `\Z`,
  - a delimited spec link, escaped paths and new error messages,
  - packet files as direct children of their packet directory.
- `.ai/bootstrap/spec-first-repo/.github/scripts/validate_pr.py`:
  - four digits only, in all three packet directories,
  - packet files as direct children of their packet directory,
  - deleted paths skipped,
  - NUL-delimited git output read as bytes,
  - exact lowercase grammar,
  - a delimited spec link and escaped paths.
- Docs, roles and templates: `<nnnn>` and "four-digit".
- New test helper module `tests/packet_repo.py`. It builds temporary git repositories for
  end-to-end runs of `main()` in both validators.
- New tests (159 in total, 318 tests in the suite):
  - `tests/test_validate_pr.py`: 106 new test cases. 57 of them run `main()` against a temporary
    git repository.
  - `tests/test_bootstrap.py`: 52 new test cases. 31 of them run the bootstrap `main()`.
  - `tests/test_claude_md.py`: 1 new test case and 1 updated test case.

## Acceptance criteria coverage
- AC1:
  - `git diff main -- requirements.txt requirements-dev.txt` shows one changed line: the filelock
    pin.
  - `make security` in a throwaway venv under `/tmp` that installs both lock files: pass.
  - The Makefile does not change.
- AC2:
  - `test_main_new_four_digit_packet_passes`
  - `test_main_new_two_digit_packet_fails`
  - `test_main_update_of_legacy_packet_passes`
  - `test_main_docs_only_pr_adding_two_digit_packet_fails`
  - `test_is_allowed_packet_name_uses_base_tree`
  - `test_is_file_on_base_rejects_trees_and_globs`
  - `test_diff_entries_keeps_paths_verbatim`
  - `test_changed_packet_files_covers_all_three_dirs_without_readme`
  - `test_has_numbered_packet_name_requires_four_digit_prefix`
  - `test_packet_name_patterns_end_at_string_end`: `\Z` anchors and `display_path`.
  - `test_adversarial_unusual_path_bytes_rejected` (3 cases, see below).
  - `test_adversarial_added_path_with_same_name_on_base_tip_fails`: synthetic history. The base
    tip adds `docs/specs/13-late.md` after the branch point. The PR adds the same name. Git
    reports status `A` for `<tip>...<head>`, and `is_file_on_base` is true for the tip. The
    name rule fails.
  - `test_main_legacy_edit_with_moved_base_tip_passes`: positive control. The base tip moves on
    with an unrelated file. The PR edits `docs/test-plans/12-legacy.md` (status `M`) and passes.
  - `test_is_allowed_packet_name_respects_git_status`: `A` is false for a legacy path. `M`, `T`
    and no status are true. A four-digit name is true for `A`.
  - `test_adversarial_non_ascii_digit_prefix_fails` (3 cases): test plan names with
    Arabic-Indic, Devanagari and fullwidth digits fail through `main()`.
  - `test_packet_name_patterns_reject_non_ascii_digits`: the four-digit, legacy and legacy
    prefix patterns reject the same names.
  - `test_adversarial_nested_packet_path_fails` (4 cases): valid file names under
    `docs/specs/drafts/`, `docs/test-plans/sub/dir/` and `.ai/pr-description/0018-new/`, and
    `docs/specs/archive/README.md`. Each case fails through `main()`.
  - `test_adversarial_nested_two_digit_file_on_base_gets_no_exemption`: the base has
    `docs/specs/old/12-legacy.md`. The PR edits it and fails. The AC9 message does not appear.
  - `test_main_nested_non_markdown_file_is_not_a_packet`: control. A PR adds
    `docs/specs/assets/diagram.png` and passes.
  - `test_packet_relative_path_and_direct_child_layout`: unit checks of the relative path and the
    `README.md` exclusion.
- AC3:
  - `test_spec_link_pattern_accepts_four_or_two_digits_only` (two, three, four, five digits and
    one digit).
  - `test_adversarial_link_to_missing_legacy_spec_fails`
  - `test_spec_link_pattern_needs_delimiters` (14 cases): `.md.bak`, `.mdx`, `.md/extra` and
    `mydocs/` fail. Sentence punctuation, Markdown links, backticks, angle brackets, anchors,
    quotes and GitHub URLs pass. Three and five digits fail.
  - `test_adversarial_link_to_longer_filename_fails`: through `main()`.
  - `test_spec_link_pattern_ascii_digits_and_unicode_boundary` (10 cases): links with
    non-ASCII digits fail. `é`, `ß`, `日` or `_` directly before the path block the match. A
    space before the path, a Markdown link and a GitHub URL still match.
  - `test_spec_link_skips_lookalike_before_valid_link` (4 cases): a Kelvin sign, a long s, an
    uppercase slug or an uppercase path comes before the valid link. The validator selects the
    valid link, and `main()` passes. A legacy link after the lookalike also matches.
- AC4:
  - `test_error_messages_name_four_digit_prefix`
  - `test_main_missing_spec_diagnostic_names_four_digit_example`: a code change without a spec.
    The test checks the emitted message, which gives the example `docs/specs/0003-topic.md`.
- AC5:
  - `test_parse_name_only_keeps_paths_exact`: ordinary paths parse as the original parser does.
    Spaces at the ends and a Unicode line separator stay in the file name.
  - `test_dependabot_eligibility_on_exact_paths` (4 cases): an ordinary list is eligible. A
    leading space, a Unicode line separator and a quoted path are not eligible.
  - `test_decode_git_text_clean_error`: valid text decodes. The byte `0xFF` raises
    `GitTextDecodeError` with an escaped, printable ASCII message.
  - `test_main_decode_error_fails_closed_for_dependabot`: a synthetic decode error in a
    Dependabot PR. The PR does not skip, the message shows `\xff` and no traceback appears.
  - `test_main_decode_error_keeps_packet_checks`: a synthetic decode error in a docs-only PR.
    The docs-only exemption is off, and the name rule still reports `docs/specs/18-new.md`.
  - `test_changed_files_matches_original_validator` (3 cases): ordinary dependency change,
    renamed dependency file and a quoted non-ASCII workflow path. The tests pin `diff.renames`
    and `core.quotePath`. `changed_files` equals a reference copy of the original function.
    The quoted path is not eligible.
  - `test_main_dependabot_quoted_path_does_not_qualify`: a Dependabot PR adds
    `.github/workflows/café.yml`. It does not skip.
  - `test_main_docs_only_rename_from_root_into_docs_passes`: `GUIDE.md` moves to
    `docs/guide.md`. Git reports status `R`. The PR is docs-only and passes.
  - `test_main_docs_rename_keeps_code_and_packet_rules` (3 cases): a code file moved into
    `docs/` still needs a spec. A doc moved to `docs/specs/18-notes.md` fails the name rule. The
    legacy packet moved to `docs/archive/` fails AC9.
  - `test_main_dependabot_dependency_only_skips`. The existing
    `test_is_dependabot_dependency_only_*` tests also pass without change.
  - `test_main_dependabot_dependency_rename_skips` (2 cases): with rename detection on, git
    reports status `R`. A move from `requirements/dev.txt` to `requirements-dev.txt` skips. A
    rename inside `.github/workflows/` skips.
  - `test_main_dependabot_unrelated_path_does_not_qualify` (2 cases): an extra code file, and a
    rename from `requirements-dev.txt` to `scripts/deps.txt`. Neither PR skips. Both fail on the
    empty PR body.
  - The tests switch rename detection on with `GIT_CONFIG_*` variables.
- AC6: all `test_main_*` and `test_adversarial_*` tests in `tests/test_validate_pr.py`.
- AC7:
  - `tests/test_claude_md.py::test_claude_md_describes_packet_system`: four-digit example and
    legacy note in `CLAUDE.md`.
  - `tests/test_claude_md.py::test_docs_use_four_digit_placeholder`: no `<nn>`, no two-digit
    example, and "two-digit" only in the legacy note, in all root docs, roles and templates.
  - `tests/test_bootstrap.py::test_root_and_bootstrap_agents_rules_in_sync`: the new root rule
    matches the bootstrap rule. The root-only legacy note is excluded.
- AC8:
  - `test_bootstrap_updated_paths_and_parse_are_exact`,
    `test_bootstrap_decode_git_text_clean_error` and
    `test_bootstrap_main_decode_error_fails_closed`.
  - `test_bootstrap_changed_files_matches_original_validator` (3 cases),
    `test_bootstrap_main_dependabot_quoted_path_does_not_qualify`,
    `test_bootstrap_main_docs_only_rename_from_root_into_docs_passes` and
    `test_bootstrap_main_docs_rename_keeps_code_and_packet_rules` (2 cases).
  - `test_bootstrap_main_dependabot_dependency_rename_skips` (2 cases): `npm/package.json` to
    `package.json`, and a rename inside `.github/workflows/`.
  - `test_bootstrap_main_dependabot_unrelated_path_does_not_qualify` (2 cases).
  - `test_bootstrap_spec_link_skips_lookalike_before_valid_link` (3 cases): Kelvin sign, long s
    and uppercase path before the valid link.
  - `test_bootstrap_main_nested_packet_path_fails` (4 cases): valid file names in nested
    directories of all three packet directories, and a nested `README.md`, fail through `main()`.
  - `test_bootstrap_changed_packet_files_direct_child_layout`: a direct-child `README.md` and a
    nested image are not packet files. A nested `README.md` is a packet file.
  - `test_bootstrap_validate_pr_four_digit_only`
  - `test_bootstrap_validate_pr_keeps_extra_dependabot_files`
  - `test_bootstrap_docs_use_four_digit_placeholder`: every file under
    `.ai/bootstrap/spec-first-repo/` and `GETTING_STARTED.md`.
  - `test_two_digit_example_pattern`: the scan pattern finds `01-<slug>`, `NN-`, `<nn>` and
    `03-my-change`, and ignores `0001-<slug>`, dates and role file names.
  - `test_bootstrap_main_new_four_digit_packet_passes`
  - `test_bootstrap_main_docs_only_bad_packet_name_fails` (6 cases)
  - `test_bootstrap_main_readme_is_not_a_packet`
  - `test_bootstrap_main_non_ascii_digit_prefix_fails` (3 cases): Arabic-Indic, Devanagari and
    fullwidth digits.
  - `test_bootstrap_spec_link_ascii_digits_and_unicode_boundary` (6 cases).
  - `test_bootstrap_main_deleting_off_format_packet_file_passes`: a cleanup PR deletes
    `docs/test-plans/01-old.md` and `.ai/pr-description/1-old.md`.
  - `test_bootstrap_main_unusual_path_bytes_rejected` (carriage return, bytes that are not
    UTF-8).
  - `test_bootstrap_spec_link_pattern_needs_delimiters` (5 cases) and
    `test_bootstrap_main_link_to_longer_filename_fails`.
- AC9:
  - `test_main_deleting_nested_markdown_in_two_digit_directory_passes`: the PR deletes
    `docs/specs/12-archive/notes.md`. AC9 does not apply.
  - `test_main_deleting_direct_child_legacy_packet_still_fails`: the PR deletes
    `docs/specs/12-legacy.md`. AC9 fails the PR.
  - `test_is_legacy_packet_path_direct_children_only`: unit checks.
  - `test_main_deleting_legacy_packet_file_fails`
  - `test_adversarial_legacy_file_replaced_by_symlink_fails`
  - `test_adversarial_base_symlink_gets_no_legacy_exemption` (2 cases)
  - `test_deleting_base_symlink_at_legacy_path_is_not_ac9`
  - `test_adversarial_renumbering_legacy_packet_to_four_digits_fails`
  - `test_adversarial_renamed_legacy_file_counts_as_new`

- AC10:
  - `test_updated_paths_uses_exact_present_paths`: synthetic change records. A test plan name
    with a trailing space does not match the real name. A deleted PR draft does not count.
  - `test_main_untouched_test_plan_fails_update_check`: control with ordinary names. The PR
    updates the spec and the PR draft, but not the test plan. The update check fails for the
    test plan only.
  - All earlier `test_main_*` tests pass. They update the packet files with exact names.

## Edge cases
- From spec:
  - Update of a legacy packet: `test_main_update_of_legacy_packet_passes`.
  - Docs-only PR that adds a two-digit packet: `test_main_docs_only_pr_adding_two_digit_packet_fails`.
  - `README.md` and `.gitkeep` are not packet files:
    `test_changed_packet_files_covers_all_three_dirs_without_readme`,
    `test_bootstrap_main_readme_is_not_a_packet`.
  - Deleted legacy packet file: `test_main_deleting_legacy_packet_file_fails`.
- Additional adversarial cases. Each root case runs `main()` against a temporary git repository
  with the legacy packet `12-legacy` on the base commit:
  - `test_adversarial_wrong_prefix_length_fails[017-three-digits]` and
    `[00017-five-digits]`: the name rule and the link rule both fail.
  - `test_adversarial_mixed_prefixes_fail`: `0017-x` spec with a `17-x` test plan.
  - `test_adversarial_renamed_legacy_file_counts_as_new`: `git mv` of the legacy packet to
    `12-renamed`. Git reports status `R` with `--find-renames`, so the assertion does not
    depend on the local `diff.renames` setting. The new name fails, and the old name fails AC9.
  - `test_adversarial_renumbering_legacy_packet_to_four_digits_fails`: `12-legacy` to
    `0012-legacy`. The new names are valid, but AC9 fails the PR.
  - `test_adversarial_link_to_missing_legacy_spec_fails`: the PR body links
    `docs/specs/99-missing.md`.
  - `test_adversarial_new_two_digit_draft_beside_legacy_spec_fails`: a PR updates the legacy
    spec and adds an unrelated `13-sneaky.md` PR draft.
  - `test_adversarial_non_ascii_two_digit_name_fails`: `docs/specs/18-café.md`. Git quotes this
    path without `-z`.
  - `test_adversarial_non_ascii_four_digit_name_fails`: `docs/test-plans/0018-café.md`.
  - `test_adversarial_base_directory_replaced_by_file_fails`: the base has a directory
    `docs/specs/13-dir.md/`. The PR replaces it with a file at the same path.
  - `test_adversarial_case_variants_fail`: `0018-Upper-Slug.md`, `0018-extra.MD` and
    `0018-x.Md`.
  - `test_diff_entries_keeps_paths_verbatim`: a non-ASCII path and a path with a tab character.
  - `test_adversarial_unusual_path_bytes_rejected[carriage-return]`: `docs/specs/18-a\rb.md`.
    The message shows `'docs/specs/18-a\rb.md'`.
  - `test_adversarial_unusual_path_bytes_rejected[non-utf8-bytes]`: `docs/specs/18-` plus the
    byte `0xFF` plus `.md`. The message shows `'docs/specs/18-\udcff.md'`. The test skips only
    if the file system refuses the name. It did not skip on this host.
  - `test_adversarial_unusual_path_bytes_rejected[newline]`: `.ai/pr-description/0018-x\ny.md`.
  - All three cases assert a normal rejection and no `Traceback` in the output.
  - `test_adversarial_base_symlink_gets_no_legacy_exemption[symlink-to-file]`: the base has a
    symlink at `docs/specs/13-link.md`. The PR replaces it with a regular file. The name rule
    fails with the four-digit message. The AC9 message does not appear.
  - `test_adversarial_base_symlink_gets_no_legacy_exemption[symlink-retargeted]`: the PR points
    the same symlink to a new target. The name rule fails.
  - `test_adversarial_legacy_file_replaced_by_symlink_fails`: the PR replaces
    `docs/specs/12-legacy.md` with a symlink. Git reports status `T`. The AC9 message names the
    path. The name rule message does not appear.
  - `test_deleting_base_symlink_at_legacy_path_is_not_ac9`: the PR deletes the base symlink.
    It passes, because the symlink is not a legacy packet file.

## Regression check against the round-1 code (commit 68f2a77)
We ran the new tests against the round-1 validators and the round-1 bootstrap README:
- Root: 11 tests failed. Examples: `test_adversarial_non_ascii_two_digit_name_fails`,
  `test_adversarial_base_directory_replaced_by_file_fails`,
  `test_main_deleting_legacy_packet_file_fails`, all 3 `test_adversarial_case_variants_fail`.
- Bootstrap: 6 tests failed. Examples: `test_bootstrap_docs_use_four_digit_placeholder` and 5 of
  the 6 `test_bootstrap_main_docs_only_bad_packet_name_fails` cases. The two-digit spec case
  already failed in round 1, because round 1 checked specs.

## Regression check against the round-2 code (commit ed26081)
We ran the round-3 tests against the round-2 validators. 17 tests failed:
- Root (11): the 3 `test_adversarial_unusual_path_bytes_rejected` cases,
  `test_adversarial_link_to_longer_filename_fails`, 4 `test_spec_link_pattern_needs_delimiters`
  cases, `test_adversarial_base_symlink_gets_no_legacy_exemption[symlink-to-file]`,
  `test_deleting_base_symlink_at_legacy_path_is_not_ac9` and
  `test_packet_name_patterns_end_at_string_end`.
- Bootstrap (6): `test_bootstrap_main_deleting_off_format_packet_file_passes`, both
  `test_bootstrap_main_unusual_path_bytes_rejected` cases, 2
  `test_bootstrap_spec_link_pattern_needs_delimiters` cases and
  `test_bootstrap_main_link_to_longer_filename_fails`.
- In the carriage-return case, the round-2 validator reported `docs/specs/18-a\nb.md`, not the
  real path.

## Regression check against the round-3 code (commit 024b71c)
We ran the round-4 tests against the round-3 validators. 18 tests failed:
- Root (11): `test_adversarial_added_path_with_same_name_on_base_tip_fails`,
  `test_is_allowed_packet_name_respects_git_status`,
  `test_packet_name_patterns_reject_non_ascii_digits`, 2 of the 3
  `test_adversarial_non_ascii_digit_prefix_fails` cases and 6 of the 10
  `test_spec_link_pattern_ascii_digits_and_unicode_boundary` cases.
- Bootstrap (7): all 3 `test_bootstrap_main_non_ascii_digit_prefix_fails` cases and 4 of the 6
  `test_bootstrap_spec_link_ascii_digits_and_unicode_boundary` cases.
- The root Arabic-Indic two-digit case already failed in round 3. The name is not on the base,
  so the legacy exemption did not apply.
- The positive control `test_main_legacy_edit_with_moved_base_tip_passes` passes in both rounds.

## Regression check against the round-4 code (commit d256a0f)
We ran the round-5 tests against the round-4 validators. 12 tests failed:
- Root (7): all 4 `test_adversarial_nested_packet_path_fails` cases,
  `test_adversarial_nested_two_digit_file_on_base_gets_no_exemption`,
  `test_packet_relative_path_and_direct_child_layout` and
  `test_main_missing_spec_diagnostic_names_four_digit_example`.
- Bootstrap (5): all 4 `test_bootstrap_main_nested_packet_path_fails` cases and
  `test_bootstrap_changed_packet_files_direct_child_layout`.
- The control `test_main_nested_non_markdown_file_is_not_a_packet` passes in both rounds.

## Regression check against the round-5 code (commit b0ca5a6)
We ran the round-6 tests against the round-5 validators. 9 tests failed:
- Root (5): `test_main_dependabot_dependency_rename_skips[into-allowlist]` and all 4
  `test_spec_link_skips_lookalike_before_valid_link` cases.
- Bootstrap (4): `test_bootstrap_main_dependabot_dependency_rename_skips[into-allowlist]` and
  all 3 `test_bootstrap_spec_link_skips_lookalike_before_valid_link` cases.

We also ran the 7 root Dependabot tests against the validator from `main` (commit dce9f56). All
7 passed. Thus the eligibility check matches the original behavior again.

## Regression check against the round-6 code (commit fa6269b)
We ran the round-7 tests against the round-6 validators. 8 tests failed:
- Root (5): `test_changed_files_matches_original_validator[quoted]`,
  `test_main_dependabot_quoted_path_does_not_qualify`,
  `test_main_docs_only_rename_from_root_into_docs_passes`,
  `test_main_deleting_nested_markdown_in_two_digit_directory_passes` and
  `test_is_legacy_packet_path_direct_children_only`.
- Bootstrap (3): `test_bootstrap_changed_files_matches_original_validator[quoted]`,
  `test_bootstrap_main_dependabot_quoted_path_does_not_qualify` and
  `test_bootstrap_main_docs_only_rename_from_root_into_docs_passes`.

We also ran 22 Dependabot, list and docs-rename tests against the validators from `main`
(commit dce9f56). All 22 passed.

## Regression check against the round-7 code (commit 76d93ac)
We ran the round-8 tests against the round-7 validators. 12 tests failed:
- Root (9): the helper tests for `updated_paths`, `parse_name_only`, Dependabot eligibility
  (4 cases) and `decode_git_text`, and both decode-error tests through `main()`.
- Bootstrap (3): `test_bootstrap_updated_paths_and_parse_are_exact`,
  `test_bootstrap_decode_git_text_clean_error` and `test_bootstrap_main_decode_error_fails_closed`.
- Most failures come from helpers that did not exist in round 7.
- The control `test_main_untouched_test_plan_fails_update_check` passes in both rounds.

All 318 tests pass with the current code.

## Notes
- Flaky risks: none. The tests create local git repositories under the pytest `tmp_path`.
- Determinism considerations: the tests call git with a fixed user and `commit.gpgsign=false`.
  Thus the global git configuration does not change the result.
- Self-check: `validate_pr.py` passes against this branch with the PR draft as the PR body.

## Commands
```bash
make lint
make test
make security
```
