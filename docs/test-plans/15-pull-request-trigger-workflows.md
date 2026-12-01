# Test Plan: pull-request-trigger-workflows

Path: `docs/test-plans/15-pull-request-trigger-workflows.md`

## What changed
- `.github/workflows/auto-manage-dependabot-prs.yml` and `.github/workflows/auto-approve-own-prs.yml`
  trigger on `pull_request`, not `pull_request_target`.
- New tests in `tests/test_pull_request_workflows.py` (34 test cases).
- New tests in `tests/test_dependabot_filter.py` (40 test cases). They run the Dependabot
  changed-files filter on file lists.
- `tests/test_security_workflow_docs.py` asserts the `pull_request:` trigger for both workflows.
- Packets 04 and 05 name the new trigger in their acceptance and test text.

## Acceptance criteria coverage
- AC1, in `tests/test_pull_request_workflows.py`:
  - `test_dependabot_workflow_trigger` (trigger, types, branches)
  - `test_dependabot_workflow_permissions` (top-level permissions, no job-level permissions)
  - `test_dependabot_workflow_conditions` (both job `if:` conditions and `needs`)
  - `test_dependabot_workflow_steps` (github-script step, approve and merge commands)
  - `test_own_prs_workflow_trigger` (trigger, branches)
  - `test_own_prs_workflow_permissions_condition_and_steps`
  - `test_workflow_has_no_checkout` (both files)
- AC1, in `tests/test_dependabot_filter.py`:
  - `test_allowlist_is_exact`: the exact five root files. The set also equals
    `DEPENDABOT_ALLOWED_ROOT_FILES` in `validate_pr.py`.
  - `test_filter_reads_all_files_and_outputs_result`: paginated file list, one `setOutput` of the
    computed result.
  - `test_filter_eligible` (5 file lists) and `test_filter_not_eligible` (10 file lists).
  - `test_filter_matches_validate_pr`: the filter and `is_dependabot_dependency_only` agree on all
    15 file lists.
- AC2: `test_no_workflow_uses_pull_request_target` (every `*.yml` and `*.yaml` file in
  `.github/workflows/`).
- AC3: all tests above load the YAML with PyYAML. The adversarial tests below show that the
  checks detect each defect.
- AC4: `test_docs_do_not_describe_pull_request_target` (root docs and packets 04 and 05), and the
  updated `test_github_guardrails_files_exist_and_match_documented_checks`.

## How the filter tests work
- The tests read the `script` input of the `preflight` step from the YAML.
- They read the `allowedRootFiles` Set literal. The Set must hold string literals only.
- They translate the `const eligible = ...;` expression to Python with a fixed token map.
- They parse the result with `ast` and allow only a small set of syntax nodes, names and
  attributes. Unknown JavaScript fails to parse or fails the whitelist, so the test fails.
- No Node.js and no new dependency.

## Edge cases
- From spec:
  - Fork PR from a `codex/` branch: the owner condition is asserted exactly.
  - Empty changed-file list: not eligible (`test_filter_not_eligible[empty]`).
- File lists in `test_filter_not_eligible`:
  - empty
  - `src/app.py`, `Makefile` (one forbidden file)
  - `requirements.txt` plus `tests/test_smoke.py` (mixed)
  - `.github/workflows/ci.yml` plus `.github/scripts/validate_pr.py` (mixed)
  - `.github/workflows/README.md`, `.github/workflows/ci.yml.bak` (non-YAML in the workflow dir)
  - `.github/scripts/release.yml` (YAML outside the workflow dir)
  - `docs/requirements.txt` (allowed name, not at the root)
  - `requirements.txt.orig` (allowed name with an extra suffix)
- Additional adversarial cases:
  - `test_adversarial_pull_request_target_forms_detected`: `pull_request_target` as a string, in
    a list, as a mapping key, and under a quoted `'on'` key.
  - `test_adversarial_checkout_step_detected`: for each workflow, an added `actions/checkout`
    step, a checkout of `github.head_ref`, a `gh pr checkout` run step and a `git fetch` run step.
  - `test_adversarial_weakened_condition_detected`:
    - a deleted `preflight` condition,
    - a `preflight` condition that checks only `github.actor`,
    - a deleted `auto-manage` eligibility condition,
    - a deleted owner condition,
    - an owner condition without the `codex/` prefix check.
  - `test_adversarial_mixed_trigger_detected`: `pull_request` plus an added
    `pull_request_target`.
  - `test_adversarial_widened_filter_detected`: each mutation must fail at least one file-list
    case, and the real script must fail none:
    - `add_forbidden_path` (`Makefile` added to the Set),
    - `every_to_some`,
    - `drop_yaml_check` (the `.yml`/`.yaml` check removed),
    - `drop_empty_check` (`files.length > 0` removed),
    - `widen_workflow_dir` (`.github/workflows/` changed to `.github/`).
  - `test_adversarial_unknown_javascript_rejected`: a constant `true`, an unknown method
    (`files.filter`) and a `require` call fail to translate.

## Mutation check on the workflow file
We applied each filter mutation to a copy of the workflow file and ran both test files on the
copy. The unmutated copy passed all 74 tests. These behavior tests failed:
- `add_forbidden_path`: `test_allowlist_is_exact`, `test_filter_not_eligible[Makefile]`,
  `test_filter_matches_validate_pr[Makefile]`.
- `every_to_some`: `test_filter_not_eligible` and `test_filter_matches_validate_pr` for both
  mixed lists.
- `drop_yaml_check`: `test_filter_not_eligible` and `test_filter_matches_validate_pr` for
  `.github/workflows/README.md` and `.github/workflows/ci.yml.bak`.
- `drop_empty_check`: `test_filter_not_eligible[empty]`, `test_filter_matches_validate_pr[empty]`,
  `test_dependabot_workflow_steps`.
- `widen_workflow_dir`: `test_filter_not_eligible` and `test_filter_matches_validate_pr` for
  `.github/scripts/release.yml`.
- For every mutation, all five `test_adversarial_widened_filter_detected` cases also failed,
  because their baseline assertion runs on the mutated file.

## Notes
- Flaky risks: none. The tests read local files only.
- Determinism considerations: the tests pin the configuration. The runtime behavior (token
  permissions, approval) runs only on GitHub.
- The token map covers only the JavaScript that the filter uses now. A rewrite of the filter
  needs an update of the map. This is intentional, because the tests must not pass silently.
- PyYAML loads the bare key `on` as boolean `True`. The tests accept both keys.
- Manual check after merge: the next Dependabot PR gets an approval and auto-merge. The next
  owner `codex/` PR gets an approval.

## Commands
```bash
make lint
make test
make security
```
