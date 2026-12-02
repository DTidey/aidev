# CI Runs Again When a PR Description Is Edited

**Spec file:** `docs/specs/16-ci-on-pr-description-edit.md`  
**Spec slug:** ci-on-pr-description-edit  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-02  

## Problem statement
- `.github/workflows/ci.yml` triggers on `pull_request` without `types`.
- Without `types`, the workflow runs only on the default activity types: `opened`, `synchronize`
  and `reopened`.
- The `CI / test` job runs `.github/scripts/validate_pr.py`. The script checks the PR body:
  - the spec link,
  - the checked acceptance criteria.
- An edit of the PR body does not start CI. This causes two problems:
  - A green `CI / test` result stays green after a user unchecks an acceptance criterion or
    breaks the spec link.
  - A red result stays red after a user fixes the PR body. Only the next push clears it.
- Codex found the same problem in a sister repository.

## Scope
In scope:
- Add the `edited` activity type to the `pull_request` trigger of `ci.yml`.
- Tests that pin the CI triggers and the required check name `CI / test`.

Out of scope / non-goals:
- Changes to other workflows, `.github/dependabot.yml` and the repository ruleset.
- Changes to `.github/scripts/validate_pr.py`.
- The bootstrap template `.ai/bootstrap/spec-first-repo/.github/workflows/ci.yml`. It has the
  same gap. A later packet can fix it.
- A `concurrency` group that cancels older runs.
- A separate validate-only job.

## Assumptions
Verified on 2026-12-02 against GitHub documentation:
- "By default, a workflow only runs when a `pull_request` event's activity type is `opened`,
  `synchronize`, or `reopened`." Source:
  <https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request>
- The `edited` activity fires when "the title or body of a pull request was edited, or the base
  branch of a pull request was changed". Source:
  <https://docs.github.com/en/webhooks/webhook-events-and-payloads#pull_request>
- On `pull_request`, `GITHUB_SHA` is the last merge commit of `refs/pull/<number>/merge`.
- Workflows do not run on `pull_request` activity when the PR has a merge conflict.
- Verified in the repository:
  - `validate_pr.py` does not read the draft state of the PR.
  - The `ci.yml` job and steps do not read the draft state of the PR.
  - Thus `ready_for_review` is not necessary.

## Proposed behavior / API
### Public interface
- `.github/workflows/ci.yml`: `pull_request` gets
  `types: [opened, edited, synchronize, reopened]`.
- `push: branches: [main]`, the permissions, the job and the steps do not change.
- CLI entry points: none.

### Inputs / outputs
- Inputs: the `pull_request` event payload. The `edited` payload has the same `pull_request`
  object as the other activity types.
- Outputs: a new `CI / test` run on each title edit, body edit and base-branch change.
- Error handling: no change. A failed step fails the job.

### Examples
```text
PR opened                               -> CI / test runs (no change)
New commit pushed to the PR branch      -> CI / test runs (no change)
PR body edited, one AC unchecked        -> CI / test runs and fails in validate_pr.py
PR body edited, missing AC now checked  -> CI / test runs and passes
PR title edited                         -> CI / test runs (extra run, same result)
PR base branch changed                  -> CI / test runs with the new base
Push to main                            -> CI / test runs (no change)
```

## Acceptance criteria
- AC1: `ci.yml` triggers on two events only:
  - `pull_request` with `types` equal to `[opened, edited, synchronize, reopened]`, in this order,
    and no other key.
  - `push` with `branches: [main]` and no other key.
- AC2: The required check name `CI / test` does not change:
  - The workflow name stays `CI`.
  - The workflow has one job, `test`, without a `name` key.
  - The job has no `if:`. Only the validation step has an `if:`, and it stays
    `github.event_name == 'pull_request'`.
- AC3: Pytest tests in `tests/test_ci_workflow_triggers.py` load `ci.yml` with PyYAML.
  - They assert AC1 and AC2.
  - At least 3 adversarial cases mutate the loaded workflow. The checks must detect each
    mutation, and must pass on the real workflow. The mutations include:
    - `edited` removed from `types`,
    - `types` removed, so the default types apply,
    - `pull_request` replaced by `pull_request_target`.

## Security considerations
- Auth/authz impact: None. The trigger stays `pull_request`. The token permission stays
  `contents: read`. Fork PRs still get a read-only token and no secrets.
- Input handling or injection risk:
  - The PR body and title come from the PR author.
  - `validate_pr.py` reads the body from the event file as data. No `run:` step puts the body or
    title in a shell command.
  - This packet changes neither of these facts.
- Secrets or credential handling: None. The job uses no secrets.
- Data exposure or privacy impact: None.
- File system access impact: None. The job checks out the PR merge commit, as before.
- Network or external service impact: More CI runs. Each title edit, body edit or base-branch
  change starts one full run.
- Dependency or supply-chain impact: None. No new action and no new package.
- Security notes for reviewers/testers:
  - An edit by any user who can edit the PR now starts a run. This includes the PR author of a
    fork PR. The run is read-only, as for a push.

## Edge cases
- Title-only edit: a full run starts. The result does not change, because the commit does not
  change.
- Base-branch change: a full run starts. `validate_pr.py` then compares the files against the new
  base. Before this packet, the result stayed from the old base.
- Several quick edits: each edit starts a run. Each run reads the body from its own event
  payload. An older run can possibly finish after a newer run. We did not verify which of the
  two runs GitHub then shows as the `CI / test` result. One more edit or push starts a new run.
- PR with a merge conflict: no run starts, as for the other activity types.
- Draft PR: CI runs on draft PRs as before. No `ready_for_review` type is necessary, because no
  step reads the draft state.

## Test guidance
- AC1 -> `tests/test_ci_workflow_triggers.py::test_ci_trigger_types_and_branches`,
  `test_ci_trigger_errors_empty_for_real_workflow`
- AC2 -> `tests/test_ci_workflow_triggers.py::test_ci_required_check_name_unchanged`,
  `test_ci_job_runs_all_steps_on_every_event`, `test_ci_trigger_errors_empty_for_real_workflow`
- AC3 -> all tests in `tests/test_ci_workflow_triggers.py`, including
  `test_adversarial_mutated_trigger_detected` and `test_adversarial_yaml_without_types_detected`

## Decision log
- 2026-12-02: Full `CI / test` run on `edited`, not a separate validate-only job. Reasons:
  - A new job has a new check name, for example `CI / validate`. The ruleset requires
    `CI / test` only, so a new job does not block merge without a ruleset change.
  - A `test` job that skips lint, security and tests on `edited` is not safe. All runs of
    `CI / test` for one commit report under the same check name. A green validate-only run can
    thus hide a failed test run for the same commit.
  - The cost is acceptable. The repository is public, so GitHub-hosted runner minutes are free.
    PR descriptions change rarely.
- 2026-12-02: No `ready_for_review` type, because no step reads the draft state.
