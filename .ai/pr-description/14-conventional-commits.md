## Summary

- Adopts Conventional Commits 1.0.0 for commit messages and PR titles. A new `AGENTS.md`
  section "## Commit and PR Title Convention" states the rule.
- Adds the workflow `PR Title Check` (`.github/workflows/pr-title-check.yml`). It validates the
  PR title with `amannn/action-semantic-pull-request@v6`.
- The workflow skips Dependabot PRs. It is not a required status check. The repository owner
  decides that in the GitHub ruleset.

## Spec

- Spec: `docs/specs/14-conventional-commits.md`
- Test plan: `docs/test-plans/14-conventional-commits.md`
- PR draft path: `.ai/pr-description/14-conventional-commits.md`

## Acceptance Criteria

- [x] AC1: `AGENTS.md` has "## Commit and PR Title Convention" before "## PR Requirements", and
  "## PR Requirements" references `PR Title Check`.
- [x] AC2: `.github/workflows/pr-title-check.yml` uses `pull_request`, read-only
  permissions, no checkout, the Dependabot skip and the action inputs from the spec.
- [x] AC3: Pytest tests assert the workflow configuration from the YAML.
- [x] AC4: Pytest tests check the title rule with Python `re` on the spec examples.
- [x] AC5: A pytest test asserts the `AGENTS.md` section and its 11 types.

## Security Review

- [x] Security considerations reviewed in `docs/specs/14-conventional-commits.md`
- [x] New third-party action on a major tag. The token is `pull-requests: read` only.
- [x] No checkout and no `run:` step. The job only reads the PR title from the event payload.
- [x] The `pull_request` trigger gives PRs from forks a read-only token and no secrets.

## Validation

- `make lint`: pass (ruff check, ruff format check: 102 files)
- `make test`: 72 passed
- `make security`: bandit clean, pip-audit "No known vulnerabilities found"

## Open Risks

- The workflow file runs from the PR head, so a PR can change its own check. Reviewers must
  check changes to `.github/workflows/pr-title-check.yml`.
- The 72-character header limit is a documented rule only. CI does not enforce it.
- The tests use PyYAML. It is a transitive dev dependency (via bandit and pre-commit), not a
  direct one in `requirements-dev.in`.
