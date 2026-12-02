# ci: run auto-approve and dependabot jobs on pull_request (packet 15)

## Summary

- Moves `auto-manage-dependabot-prs.yml` and `auto-approve-own-prs.yml` from
  `pull_request_target` to `pull_request`.
- From 2026-12-02, GitHub blocks `pull_request_target` by default in public repositories.
  Without this change, both workflows stop running.
- Permissions, `if:` conditions and steps do not change. Neither job checks out PR code.
- After this PR, no workflow in `.github/workflows/` uses `pull_request_target`.
- New tests run the Dependabot changed-files filter on file lists. They translate the filter
  JavaScript to Python, so the test run needs no Node.js and no new dependency.

## Spec

- Spec: `docs/specs/15-pull-request-trigger-workflows.md`
- Test plan: `docs/test-plans/15-pull-request-trigger-workflows.md`
- PR draft path: `.ai/pr-description/15-pull-request-trigger-workflows.md`

## Acceptance Criteria

- [x] AC1: Both workflows trigger on `pull_request` with the same branches, types, permissions,
  `if:` conditions, steps and changed-files filter, and no checkout.
- [x] AC2: No workflow file in `.github/workflows/` uses `pull_request_target`.
- [x] AC3: Pytest tests pin both workflows, run the filter on file lists, check all workflow
  files, and include adversarial cases.
- [x] AC4: Docs, specs and tests for packets 04 and 05 name the `pull_request` trigger.

## Security Review

- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Fork PRs get a read-only token on `pull_request`. Before, `pull_request_target` gave every
  PR the base repository token.
- [x] Dependabot runs start read-only. The `permissions` key raises them to the same level as
  before, as GitHub documents.
- [x] No checkout and no run of PR code.
- Reviewer focus: the workflow file now comes from the PR merge commit. A PR that edits these two
  files runs its own version.

## Validation

- `make lint`: pass
- `make test`: 146 passed (34 in `tests/test_pull_request_workflows.py`, 40 in
  `tests/test_dependabot_filter.py`)
- Mutation check: we applied five filter mutations to a copy of the workflow file. Each
  mutation failed its file-list tests. The real file passes all tests. The test plan lists
  the failing tests per mutation.
- `make security`: pass
- `validate_pr.py` against this draft as the PR body: pass

## Open Risks

- A Dependabot PR that bumps `actions/github-script` in `auto-manage-dependabot-prs.yml` runs the
  new version with the write token before review.
- The repository setting "Allow GitHub Actions to create and approve pull requests" must stay on.
- PRs with a merge conflict do not trigger `pull_request` workflows until they are rebased.
- The filter tests know only the JavaScript that the filter uses now. A rewrite of the filter
  fails the tests until the token map in `tests/test_dependabot_filter.py` is updated.
- The runtime behavior runs only on GitHub. Check the next Dependabot PR and the next `codex/` PR
  after merge.
