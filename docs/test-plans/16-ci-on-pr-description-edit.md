# Test Plan: ci-on-pr-description-edit

Path: `docs/test-plans/16-ci-on-pr-description-edit.md`

## What changed
- `.github/workflows/ci.yml`: `pull_request` has `types: [opened, edited, synchronize, reopened]`.
- New tests in `tests/test_ci_workflow_triggers.py` (13 test cases).

## Acceptance criteria coverage
- AC1:
  - `test_ci_trigger_types_and_branches`: the exact `on:` mapping, with the `pull_request` types
    and the `push` branches.
  - `test_ci_trigger_errors_empty_for_real_workflow`: the helper `trigger_errors` finds no error
    in the real workflow.
- AC2:
  - `test_ci_required_check_name_unchanged`: workflow name `CI`, one job `test`, no job `name`.
  - `test_ci_job_runs_all_steps_on_every_event`: no job `if:`. Only the validation step has an
    `if:`, and it is `github.event_name == 'pull_request'`.
- AC3: all tests load `ci.yml` with PyYAML (`yaml.safe_load`), as
  `tests/test_pull_request_workflows.py` does. The adversarial tests are below.

## Edge cases
- From spec:
  - Title-only edit and base-branch change: covered by the `edited` type in AC1. The runtime
    behavior runs only on GitHub.
  - Draft PR: no test. No step reads the draft state, so the spec adds no `ready_for_review`.
- Additional adversarial cases. Each test mutates a deep copy of the loaded real workflow. It
  asserts that `trigger_errors` is empty for the real workflow and not empty for the copy:
  - `test_adversarial_mutated_trigger_detected[edited-missing]`: `edited` removed from `types`.
  - `test_adversarial_mutated_trigger_detected[types-removed-defaults-apply]`: `pull_request`
    without `types`, so the default types apply.
  - `test_adversarial_mutated_trigger_detected[pull-request-target]`: `pull_request` replaced by
    `pull_request_target`.
  - `test_adversarial_mutated_trigger_detected[extra-type]`: `labeled` added to `types`.
  - `test_adversarial_mutated_trigger_detected[push-all-branches]`: `push` without `branches`.
  - `test_adversarial_mutated_trigger_detected[string-trigger]`: `on: pull_request` as a string.
  - `test_adversarial_mutated_trigger_detected[job-renamed]`: job `test` renamed to `validate`.
    This changes the required check name.
  - `test_adversarial_mutated_trigger_detected[extra-validate-job]`: a second job `validate`.
  - `test_adversarial_yaml_without_types_detected`: the `types` line removed from the YAML text.
    PyYAML then loads `pull_request` as `None`.

## Mutation check on the workflow file
We applied three mutations to a copy of `ci.yml` under `/dev/shm` and ran the new test file on
each copy. The real copy passed all 13 tests. Each mutated copy failed 11 tests:
- `edited-missing` (`edited` removed from the `types` line).
- `types-removed` (the `types` line deleted).
- `pull-request-target` (`pull_request:` renamed to `pull_request_target:`).

For each mutation, these tests failed:
- `test_ci_trigger_types_and_branches` and `test_ci_trigger_errors_empty_for_real_workflow`.
- All 9 adversarial tests. Their baseline assertion runs on the mutated file.

The 2 check-name tests passed, because the mutations do not change the check name.

## Notes
- Flaky risks: none. The tests read local files only.
- Determinism considerations: the tests pin the configuration. The runtime trigger behavior runs
  only on GitHub.
- PyYAML loads the bare key `on` as boolean `True`. The tests accept both keys.
- Manual check after merge: uncheck one AC in an open PR body. `CI / test` must run again and
  fail. Check it again. `CI / test` must run again and pass.

## Commands
```bash
make lint
make test
make security
```
