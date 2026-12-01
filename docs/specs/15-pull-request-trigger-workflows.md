# Auto-approve and Dependabot Workflows on pull_request

**Spec file:** `docs/specs/15-pull-request-trigger-workflows.md`  
**Spec slug:** pull-request-trigger-workflows  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-01  

## Problem statement
- From 2026-12-02, GitHub Actions blocks `pull_request_target` by default in public repositories.
  Source: <https://github.blog/changelog/2026-11-02-pull_request_target-blocked-by-default-december-2/>.
- `DTidey/aidev` is public. Two workflows still use `pull_request_target`:
  - `.github/workflows/auto-manage-dependabot-prs.yml` (approves eligible Dependabot PRs and
    enables squash auto-merge).
  - `.github/workflows/auto-approve-own-prs.yml` (approves owner PRs from `codex/` branches).
- Without a change, both workflows stop running from 2026-12-02.
- Packet 14 already moved `pr-title-check.yml` to `pull_request`.

## Scope
In scope:
- Change the trigger of the two workflows from `pull_request_target` to `pull_request`.
- Tests that pin the trigger, permissions, `if:` conditions and steps of the two workflows.
- A repository-wide test that no workflow uses `pull_request_target`.
- Docs, specs and tests that describe these two workflows as `pull_request_target`.

Out of scope / non-goals:
- Changes to `ci.yml`, `codeql.yml`, `pr-title-check.yml` and `.github/dependabot.yml`.
- Changes to the permissions, `if:` conditions or steps of the two workflows.
- A repository Actions event policy that allows `pull_request_target`.
- Job-level permission splits (for example a read-only `preflight` job).

## Assumptions
Verified on 2026-12-01 against GitHub documentation:
- Dependabot runs on `pull_request` get a read-only `GITHUB_TOKEN` by default. The workflow
  `permissions` key can raise it. Only Dependabot secrets are available, not Actions secrets.
  Sources:
  - <https://docs.github.com/en/code-security/dependabot/troubleshooting-dependabot/troubleshooting-dependabot-on-github-actions>
  - <https://docs.github.com/en/code-security/dependabot/working-with-dependabot/automating-dependabot-with-github-actions>
- GitHub's own Dependabot examples use `on: pull_request`. They use
  `permissions: contents: write, pull-requests: write`, `gh pr review --approve` and
  `gh pr merge --auto`.
- On `pull_request`, fork PRs get a read-only `GITHUB_TOKEN` and no secrets. Same-repository PRs
  get the token that the `permissions` key sets. Sources:
  - <https://docs.github.com/en/actions/writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows>
  - <https://docs.github.com/en/actions/security-for-github-actions/security-guides/automatic-token-authentication>
- The repository setting "Allow GitHub Actions to create and approve pull requests" controls if
  `GITHUB_TOKEN` can approve PRs. It is on already, because the current workflow approves.
  Source:
  <https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository>
- On `pull_request`, `GITHUB_SHA` is the PR merge commit. The workflow file therefore comes from
  the PR merge commit, not from `main`.

## Proposed behavior / API
### Public interface
- `.github/workflows/auto-manage-dependabot-prs.yml`: trigger `pull_request`, same `types` and
  `branches`.
- `.github/workflows/auto-approve-own-prs.yml`: trigger `pull_request`, same `branches`.
- CLI entry points: none.

### Inputs / outputs
- Inputs: the `pull_request` event payload (author login, head ref, PR URL, PR number).
- Outputs: the same as before. The workflows approve the PR, and the Dependabot workflow enables
  squash auto-merge.
- Error handling: no change. A failed `gh` call fails the job.

### Examples
```text
Dependabot PR, requirements-dev.txt only     -> approved, squash auto-merge enabled
Dependabot PR, requirements.txt and tests/   -> preflight warning, no approval
Owner PR from codex/fix-x into main          -> approved
Owner PR from feature/x into main            -> job skipped
Fork PR from codex/x                         -> job skipped (author is not the owner)
```

## Acceptance criteria
- AC1: Both workflows trigger on `pull_request` only. They keep these values from before:
  - The `branches: [main]` filter.
  - The Dependabot workflow event types: opened, reopened, synchronize, ready_for_review.
  - The top-level permissions, with no job-level permissions.
  - The `if:` conditions of every job.
  - The steps.
  - The changed-files filter of the Dependabot workflow. A PR is eligible only when it changes
    at least one file, and every changed file is one of these:
    - one of the five root dependency files (`pyproject.toml`, `requirements.in`,
      `requirements.txt`, `requirements-dev.in`, `requirements-dev.txt`),
    - a `.yml` or `.yaml` file under `.github/workflows/`.
  - No step checks out or fetches PR code.
- AC2: No workflow file in `.github/workflows/` uses `pull_request_target` in its trigger.
- AC3: Pytest tests in `tests/test_pull_request_workflows.py` load the workflow YAML with PyYAML.
  - For each of the two files, they assert the trigger, the types and branches, the permissions,
    the `if:` conditions, the steps and that no step checks out code.
  - One repository-wide test asserts that no workflow file uses `pull_request_target`.
  - Pytest tests in `tests/test_dependabot_filter.py` translate the filter JavaScript to Python
    with a fixed token map and a whitelist of Python syntax. No Node.js and no new dependency.
    - They assert the exact allowlist. It must also equal `DEPENDABOT_ALLOWED_ROOT_FILES` in
      `.github/scripts/validate_pr.py`.
    - They run the filter on file lists: all allowed (eligible), empty, one forbidden file, mixed
      allowed and forbidden, and a non-YAML file under `.github/workflows/` (all not eligible).
    - They assert that the filter and `validate_pr.is_dependabot_dependency_only` agree on every
      file list.
  - At least 3 adversarial cases show that the checks detect each of these:
    - a `pull_request_target` trigger,
    - an added checkout step,
    - a lost or weakened `if:`,
    - a widened filter: an added forbidden path, `every` changed to `some`, a removed YAML
      extension check, a removed empty-list check, or a widened `.github/` directory prefix,
    - filter JavaScript that the token map does not know.
- AC4: Docs, specs and tests that described these two workflows as `pull_request_target` now
  describe them as `pull_request`.

## Security considerations
- Auth/authz impact:
  - The token permissions do not change. `pull_request` cannot give a write token to fork PRs.
    `pull_request_target` gave the base repository token to every PR.
  - Dependabot runs start read-only. The `permissions` key raises them to the same level as before.
  - The repository setting "Allow GitHub Actions to create and approve pull requests" must stay
    on.
- Input handling or injection risk:
  - The `run:` steps use only `github.event.pull_request.html_url`. GitHub sets this value, and
    the PR author cannot change it. No change from before.
  - The jobs do not check out or run PR code.
- Secrets or credential handling:
  - Only the built-in `GITHUB_TOKEN` is used.
  - Dependabot runs see only Dependabot secrets. The workflows use no secrets.
- Data exposure or privacy impact: None. The jobs read PR metadata and the changed-file list only.
- File system access impact: None. The jobs do not check out the repository.
- Network or external service impact: The jobs call the GitHub API with `gh` and
  `actions/github-script`. No change from before.
- Dependency or supply-chain impact:
  - The workflow file now comes from the PR merge commit, not from `main`. A PR that edits one
    of these workflow files runs its own edited version.
  - Fork PRs: the edited version gets a read-only token, so it cannot approve or merge.
  - Same-repository PRs: only users with write access can push branches. They can already change
    workflows, so the edit gives them no new access.
  - Dependabot PRs: the changed-file allowlist accepts `.github/workflows/` files. A Dependabot
    PR that bumps an action in one of these two files runs the new action version with the write
    token before review. Before, the version on `main` ran. The two actions involved are
    `actions/github-script` and the preinstalled `gh` CLI.
  - The `if:` conditions still protect each run. They check the PR author login and head ref,
    and GitHub sets these values.
- Security notes for reviewers/testers:
  - Confirm that no step checks out or fetches PR code.
  - Review every PR that edits these two workflow files, because the PR runs its own version.

## Edge cases
- Dependabot PR that a maintainer later pushes to: the `synchronize` run uses the maintainer as
  actor. The author is still `dependabot[bot]`, so the jobs run and the file allowlist applies.
- PR with a merge conflict: GitHub creates no merge commit, so `pull_request` workflows do not
  run. The workflows run again after Dependabot or the owner rebases.
- Fork PR from a branch named `codex/...`: the author is not the repository owner, so the job
  skips. The token is read-only in any case.
- Dependabot PR that edits one of these two workflow files: the edited version runs (see
  Security considerations).

## Test guidance
- AC1 -> `tests/test_pull_request_workflows.py::test_dependabot_workflow_*`,
  `test_own_prs_workflow_*`, `test_workflow_has_no_checkout`, and
  `tests/test_dependabot_filter.py::test_allowlist_is_exact`,
  `test_filter_reads_all_files_and_outputs_result`, `test_filter_eligible`,
  `test_filter_not_eligible`, `test_filter_matches_validate_pr`
- AC2 -> `tests/test_pull_request_workflows.py::test_no_workflow_uses_pull_request_target`
- AC3 -> all tests in `tests/test_pull_request_workflows.py` and
  `tests/test_dependabot_filter.py`, including `test_adversarial_*`
- AC4 -> `tests/test_security_workflow_docs.py::test_github_guardrails_files_exist_and_match_documented_checks`,
  plus a text check that no spec, test plan or PR draft for packets 04 and 05 describes these
  workflows as `pull_request_target` in its acceptance criteria or test guidance

## Decision log
- 2026-12-01: Chose `pull_request` over an Actions event policy that allows
  `pull_request_target`. GitHub documents `pull_request` for Dependabot automation, and it keeps
  write tokens away from fork PRs.
- 2026-12-01: Kept the permissions, `if:` conditions and steps unchanged to keep the PR small.
  A read-only `preflight` job is a possible follow-up.
- 2026-12-01: Review follow-up. The filter tests run the filter logic on file lists, not only
  check for text. A fixed JavaScript-to-Python token map with a syntax whitelist keeps Node.js out
  of the test run. Unknown JavaScript fails the tests.
- 2026-12-01: Updated the historical packets 04 and 05 in place and added a decision-log line to
  their specs, because their acceptance text named the old trigger.
