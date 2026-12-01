# 2026-12-01: Conventional Commits and PR title check (packet 14)

- **Action major `v6`, not `v5`.** `amannn/action-semantic-pull-request` v6.1.4 (2026-11-24)
  is the latest release. Its README example uses `@v6`. The inputs `types`, `requireScope`,
  `subjectPattern` and `subjectPatternError` keep the same names as in v5.
- **Trigger `pull_request`, not `pull_request_target`.** The first commit used
  `pull_request_target`. The action README states that GitHub blocks it by default in public
  repositories from 2026-12-02. David approved the change to `pull_request`. Reasons:
  - The check only reads the PR title from the event payload.
  - `pull_request` gives PRs from forks a read-only token and no secrets, so it is safer.
  - The check also runs on the PR that adds it.
- **Trade-off of `pull_request`.** The workflow file runs from the PR head, so a PR can change
  its own check. Reviewers must check changes to `.github/workflows/pr-title-check.yml`.
- **No checkout, no `run:` step.** The workflow only calls the action, which reads the title
  from the payload. This prevents shell injection through the title.
- **PyYAML without a new dependency.** PyYAML 6.0.3 is already in `requirements-dev.txt` as a
  transitive dependency of bandit and pre-commit. The tests import it. If a future bump drops it,
  the simplest fix is to add `pyyaml` to `requirements-dev.in`.
- **Bootstrap `AGENTS.md` unchanged.** The new rule names a workflow that exists only in this
  repository. `tests/test_bootstrap.py` now skips the root-only section and the PR Requirements
  line in the sync check. A later packet can port the rule to the bootstrap template.
- **Title rule tests read `subjectPattern` from the workflow file.** The Python model and the
  workflow cannot drift apart without a test failure.
- **72-character limit not enforced.** The action has no header-length input. The limit is a
  documented rule only.

# 2026-12-01: Auto-approve and Dependabot workflows on pull_request (packet 15)

- **`pull_request`, not an event policy.** GitHub blocks `pull_request_target` by default in
  public repositories from 2026-12-02. The other option is a repository Actions event policy that
  allows it for these two files. We chose `pull_request`, because:
  - GitHub's own Dependabot auto-merge examples use `on: pull_request`.
  - The `permissions` key raises the read-only Dependabot token to `contents: write` and
    `pull-requests: write`.
  - Fork PRs get a read-only token, so they cannot approve or merge.
- **Trade-off.** The workflow file now comes from the PR merge commit. A Dependabot PR that bumps
  `actions/github-script` in `auto-manage-dependabot-prs.yml` runs the new version with the write
  token before review. Before, the version on `main` ran.
- **No permission split.** The `preflight` job only needs read access, but it inherits the
  top-level write permissions. We kept this to keep the change to the trigger only. A job-level
  `permissions: {}` split is a possible follow-up.
- **Historical packets 04 and 05 edited in place.** Their acceptance and test text named the old
  trigger, and the request asked to update every such description. Their specs got a
  decision-log line that names packet 15.
- **Comments in the workflow files name `pull_request_target`.** The repository-wide test parses
  the trigger, so comments do not fail it.
- **Filter tests translate JavaScript to Python (review follow-up).** Codex found that the filter
  tests only checked for text, so a widened filter still passed. The tests now translate the
  `eligible` expression with a fixed token map and an `ast` whitelist, and run it on file lists.
  - We did not use Node.js, because the repository test run has no Node.js.
  - Unknown JavaScript fails the tests, so a filter rewrite cannot pass silently.
  - The tests also compare the filter with `validate_pr.is_dependabot_dependency_only`, because
    both must accept the same Dependabot PRs.
