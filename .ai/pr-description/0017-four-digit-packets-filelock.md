# build: re-pin filelock and require four-digit packets (packet 0017)

## Summary

- Part 1: `requirements-dev.txt` pins `filelock==4.3.0`. filelock 4.2.1 has 30 CVEs
  (`CVE-2026-144333` to `CVE-2026-144405`). They blocked `make security` and Dependabot CI.
  No other pin changes.
- Part 2: new packets use a four-digit prefix, for example `0017-my-change.md`.
  - Packets 00 to 16 keep their two-digit names.
  - `validate_pr.py` accepts a two-digit packet file only if it is a regular file on the base
    branch. Git must also not classify the file as added. Prefix digits must be ASCII `0` to `9`.
  - The name rule now checks all changed specs, test plans and PR drafts. Names must use the
    lowercase grammar.
  - Packet files must be direct children of their packet directory.
  - A PR must not delete, rename or renumber a legacy two-digit packet file.
  - The validator reads git paths NUL-delimited as bytes. Paths with non-ASCII bytes, bytes
    that are not UTF-8 or control characters get a normal rejection, not a traceback. Error
    messages escape such paths.
  - The PR-body spec link accepts two or four ASCII digits only. It must start and end at a
    delimiter. A link to a longer file name, for example a spec path plus `.bak`, does not
    count. A letter directly before the path, also a non-ASCII letter, blocks the match.
  - The spec link path grammar is lowercase ASCII. Uppercase paths and lookalike letters do
    not match.
  - The checks from before this packet use the original changed-path list again. These are
    the Dependabot eligibility check, docs-only detection, changed specs and companion updates.
  - The legacy-removal guard matches direct children of the packet directories only.
  - The update checks for the spec, test plan and PR draft compare exact paths. A deletion does
    not count as an update.
  - If git text output cannot be decoded, the validator fails closed with an escaped message.
    The Dependabot skip and the docs-only exemption then do not apply.
- The docs, roles and templates use `<nnnn>` and "four-digit".
- The bootstrap copy moves fully to four digits. A new repository starts at `0001`. Its
  validator checks all three packet directories and skips deleted paths.

## Spec

- Spec: `docs/specs/0017-four-digit-packets-filelock.md`
- Test plan: `docs/test-plans/0017-four-digit-packets-filelock.md`
- PR draft path: `.ai/pr-description/0017-four-digit-packets-filelock.md`

## Acceptance Criteria

- [x] AC1: `filelock==4.3.0` in `requirements-dev.txt`, no other pin change, `make security`
  passes.
- [x] AC2: New packet files need a four-digit ASCII prefix. Two digits pass only for regular
  files on the base that the PR does not add.
- [x] AC3: The spec link accepts four digits, or two digits for a legacy spec. Three and five
  digits never match. The link must start and end at a delimiter.
- [x] AC4: Every error message names the four-digit prefix (`0003-my-change.md`).
- [x] AC5: The Dependabot exception path does not change. Its eligibility check uses the
  original rename-aware changed-path list.
- [x] AC6: End-to-end tests cover the new rule and the adversarial cases.
- [x] AC7: Root docs, roles and templates use `<nnnn>` and "four-digit", with the legacy note.
- [x] AC8: The bootstrap copy uses four digits only in all three packet directories and keeps
  its extra Dependabot files.
- [x] AC9: A PR that deletes, renames or renumbers a legacy two-digit packet file fails. A
  symlink on the base is not a legacy packet file.
- [x] AC10: The update checks for the linked spec, test plan and PR draft use exact paths
  from the byte-safe change list.

## Security Review

- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- filelock 4.3.0 fixes 30 CVEs in a dev dependency.
- `is_file_on_base` calls `git ls-tree` with list arguments, `--literal-pathspecs` and no shell.
  The path comes from `git diff`, not from the PR body.
- NUL-delimited git output stops quoted paths from skipping the packet checks.
- Error messages escape file names with control characters. Thus a file name with a newline
  cannot write a fake GitHub Actions `::` command into the CI log.
- Reviewer focus: the lock-file diff must show one changed line.

## Validation

- `make lint`: pass
- `make test`: pass, 318 tests (159 new)
- `make security`: pass in a throwaway venv with the re-pinned lock files
- `validate_pr.py` against this branch, with this draft as the PR body: pass

## GitHub Checks

- Required checks for `main`:
  - `CI / test`
  - `CodeQL / analyze`

## Changelog

- [x] Added to `CHANGELOG.md` under `## Unreleased`

## Open Risks

- `.ai/skills/spec-first-workflow/SKILL.md` still describes two-digit prefixes. It describes
  repositories in general and tells the agent to follow the repository's own workflow files.
  This packet does not change it.
- To retire a legacy packet, a maintainer must edit it, not delete it. AC9 fails a deletion.
- The bootstrap validator has no legacy rule. A repository that adopts it with existing
  two-digit packets fails on each change to one of these packets.
