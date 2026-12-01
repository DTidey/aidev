# Test Plan: conventional-commits

Path: `docs/test-plans/14-conventional-commits.md`

## What changed
- `AGENTS.md`: new section "## Commit and PR Title Convention" and one new line in
  "## PR Requirements".
- New workflow `.github/workflows/pr-title-check.yml` (`PR Title Check`).
- New tests in `tests/test_conventional_commits.py`.
- `tests/test_bootstrap.py`: the root and bootstrap `AGENTS.md` sync test skips the new
  root-only section and the new PR Requirements line.

## Acceptance criteria coverage
- AC1: `test_agents_md_has_title_convention_section` (position before "## PR Requirements", key
  phrases), `test_agents_md_pr_requirements_line`.
- AC2: `test_workflow_name_and_trigger`, `test_workflow_permissions_read_only`,
  `test_workflow_job_skips_dependabot`, `test_workflow_has_no_checkout_or_run_step`,
  `test_workflow_action_inputs`.
- AC3: the same five `test_workflow_*` tests. They load the YAML with PyYAML.
- AC4: `test_title_rule_spec_examples` (the eight spec examples). The rule reads
  `subjectPattern` from the workflow file, so the tests break if the workflow and the rule drift
  apart.
- AC5: `test_agents_md_has_title_convention_section` (all 11 types, each in backticks).

## Edge cases
- From spec:
  - Scope with an apostrophe: `fix(api): read Yahoo's data` passes
  - Breaking marker with a scope: `ci(workflows)!: require title check` passes
  - Dependabot exemption: the job `if` is asserted exactly
- Additional adversarial cases (`test_title_rule_adversarial` and others):
  - `Bump ruff from 0.17.5 to 0.17.6` fails the rule, so the Dependabot job skip is necessary
  - `Merge pull request #54 from x/y` (GitHub default merge title) fails
  - `feat: ` (empty subject) fails
  - `feat : add x` (space before the colon) and ` feat: add x` (leading space) fail
  - `feat!(api): add x` (`!` before the scope) fails
  - `FIX: add x` fails, because types are case-sensitive
  - `revert: feat: add x` passes, because the subject can contain a colon
  - The job must not widen the top-level permissions (`test_workflow_permissions_read_only`)
  - No `run:` step and no checkout reference anywhere in the workflow file
  - `test_agents_md_does_not_require_title_check`: the check is not listed in
    "## GitHub Enforcement"

## Notes
- Flaky risks: none. The tests read local files only.
- Determinism considerations: the Python rule is a model of the action. The action itself runs
  only on GitHub. The 72-character header limit is a documented rule only. Neither the action
  configuration nor the tests enforce it.
- PyYAML loads the bare key `on` as boolean `True`. The tests accept both keys.

## Commands
```bash
make lint
make test
make security
```
