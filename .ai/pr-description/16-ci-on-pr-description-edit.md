# ci: re-run ci when a pr description is edited (packet 16)

## Summary

- `ci.yml` now triggers on `pull_request` with the types `opened`, `edited`, `synchronize` and
  `reopened`.
- Before this PR, an edit of the PR body did not start CI. Thus `CI / test` kept an old result
  after a user changed the checked acceptance criteria or the spec link.
- `edited` also fires on title edits and base-branch changes. Each of these starts one full
  `CI / test` run.
- The required check names `CI / test` and `CodeQL / analyze` do not change.
- New tests pin the CI triggers and the `CI / test` check name.

## Spec

- Spec: `docs/specs/16-ci-on-pr-description-edit.md`
- Test plan: `docs/test-plans/16-ci-on-pr-description-edit.md`
- PR draft path: `.ai/pr-description/16-ci-on-pr-description-edit.md`

## Acceptance Criteria

- [x] AC1: `ci.yml` triggers on `pull_request` with the types `[opened, edited, synchronize,
  reopened]`, and on `push` to `main` only.
- [x] AC2: The required check name `CI / test` does not change, and every event runs the full job.
- [x] AC3: Pytest tests load `ci.yml` with PyYAML, assert AC1 and AC2, and include adversarial
  cases.

## Security Review

- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- The trigger stays `pull_request`, and the token stays `contents: read`.
- No step puts the PR body or title in a shell command.
- Reviewer focus: a user who can edit the PR can now start a run. The run is read-only, as for
  a push.

## Validation

- `make lint`: pass
- `make test`: pass (13 new tests in `tests/test_ci_workflow_triggers.py`)
- Mutation check: three mutations of a copy of `ci.yml` each failed 11 of the 13 new tests. The
  real file passes all 13. The test plan lists the failing tests.
- `make security`: pass
- `validate_pr.py` with this draft as the PR body: pass. With AC1 unchecked: fail.

## GitHub Checks

- Required checks for `main`:
  - `CI / test`
  - `CodeQL / analyze`

## Changelog

- [x] Added to `CHANGELOG.md` under `## Unreleased`

## Open Risks

- Each title edit, body edit and base-branch change starts one full CI run. The repository is
  public, so GitHub-hosted runner minutes are free.
- Several quick edits start several runs. An older run can possibly finish last.
- The bootstrap template `.ai/bootstrap/spec-first-repo/.github/workflows/ci.yml` has the same
  gap. A later packet can fix it.
- The runtime behavior runs only on GitHub. Uncheck and check one AC in this PR body after the
  first CI run to confirm it.
