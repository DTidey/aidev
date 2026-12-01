# Conventional Commits and PR Title Check

**Spec file:** `docs/specs/14-conventional-commits.md`  
**Spec slug:** conventional-commits  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-01  

## Problem statement
- Commit messages and PR titles in this repository use no fixed format. Recent subjects on
  `main` mix `chore: ...`, `Bump ...` and `Merge pull request ...`.
- Squash merges use the PR title as the commit subject on `main`. A free-form PR title therefore
  becomes a free-form commit on `main`.
- A fixed format makes history easier to scan. It also lets tools derive changelogs and version
  bumps from commits in the future.

## Scope
In scope:
- A new `AGENTS.md` section that adopts Conventional Commits 1.0.0 for commit messages and PR
  titles.
- A new GitHub Actions workflow that checks the PR title.
- Tests for the workflow configuration, the title rule and the `AGENTS.md` section.

Out of scope / non-goals:
- Checks on individual commit messages (only the PR title is checked in CI).
- Changes to the existing CI, CodeQL, auto-approve and Dependabot workflows, and to
  `.github/dependabot.yml`.
- Making `PR Title Check` a required status check. The repository owner decides this in the
  GitHub ruleset. `AGENTS.md` "## GitHub Enforcement" does not change.
- The bootstrap copy of `AGENTS.md` under `.ai/bootstrap/`. The new rule and workflow apply to
  this repository only.
- Release automation from commit types.

## Assumptions
- Conventional Commits 1.0.0: <https://www.conventionalcommits.org/en/v1.0.0/>.
- `amannn/action-semantic-pull-request` latest release on 2026-12-01: v6.1.4. Major tag: `v6`.
- Dependabot PR titles start with "Bump" (upper case). They do not match the rule, so the job
  skips Dependabot PRs.
- PyYAML is available in the dev lock (`requirements-dev.txt`, via bandit and pre-commit). The
  tests use it without a new dependency.

## Proposed behavior / API
### Public interface
- `AGENTS.md`: new section "## Commit and PR Title Convention", one new line in
  "## PR Requirements".
- `.github/workflows/pr-title-check.yml`: new workflow `PR Title Check`, job `main`
  (`Validate PR title`).
- CLI entry points: none.

### Inputs / outputs
- Inputs: the PR title from the `pull_request` event payload.
- Outputs: a pass or fail status for `PR Title Check / Validate PR title`.
- Error handling: on a bad title the action fails the job. The message names the problem, for
  example an unknown type or a subject that starts with an uppercase letter.

### Examples
```text
feat: add x                    -> pass
fix(api): read Yahoo's data    -> pass
feat!: drop py3.11             -> pass
Feat: add x                    -> fail (type is not in the list)
feat: Add x                    -> fail (subject starts with an uppercase letter)
update readme                  -> fail (no type)
feature: add x                 -> fail (type is not in the list)
feat:add x                     -> fail (no space after the colon)
```

## Acceptance criteria
- AC1: `AGENTS.md` has a section "## Commit and PR Title Convention" before
  "## PR Requirements". The section states these rules:
  - Every commit message and every PR title follows Conventional Commits 1.0.0:
    `<type>(<optional scope>): <subject>`.
  - Allowed types: feat, fix, docs, style, refactor, perf, test, build, ci, chore, revert.
  - Subject: imperative mood, starts with a lowercase letter, no trailing period. The whole
    header is 72 characters or fewer.
  - Breaking changes: `!` after the type or scope, plus a `BREAKING CHANGE:` footer.
  - An optional body follows one blank line and explains what changed and why.
  - Squash merges use the PR title as the commit subject on `main`, so the PR title follows the
    same format.
  - Dependabot PRs are exempt from the title check. Their titles start with "Bump".
  "## PR Requirements" has the new line "PR title follows the Commit and PR Title Convention
  (checked by `PR Title Check`)."
- AC2: `.github/workflows/pr-title-check.yml` exists with these properties:
  - `name: "PR Title Check"`.
  - Trigger `pull_request` with types opened, edited, synchronize, reopened.
  - Top-level `permissions` is exactly `pull-requests: read`.
  - No step checks out or runs PR code.
  - One job `main`, named `Validate PR title`, `runs-on: ubuntu-latest`, with
    `if: github.event.pull_request.user.login != 'dependabot[bot]'`.
  - One step `uses: amannn/action-semantic-pull-request@v6` with env
    `GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}`.
  - Inputs: `types` lists the 11 types from AC1, `requireScope: false`,
    `subjectPattern: ^(?![A-Z]).+$`, and a `subjectPatternError` that says the subject must not
    start with an uppercase letter.
- AC3: Pytest tests load the workflow YAML. They assert the trigger types, the permissions and
  the Dependabot `if`. They also assert no checkout step, the action, the 11 types and
  `requireScope: false`.
- AC4: Pytest tests check the title rule with Python `re`. The rule is the header format
  `^(\w*)(?:\((.*)\))?!?: (.*)$`, plus the `subjectPattern` on the subject, plus the type list.
  The tests cover at minimum the eight examples in "Examples" with the stated results.
- AC5: A pytest test asserts the `AGENTS.md` section exists and lists the 11 types.

## Security considerations
- Auth/authz impact: The workflow token has only `pull-requests: read`. It cannot write to the
  repository, PRs or statuses.
- Input handling or injection risk: The PR title is untrusted. The action reads it from the event
  payload and parses it in JavaScript. The workflow never puts the title into a shell `run:` step,
  so no script injection is possible.
- Secrets or credential handling: Only the built-in `GITHUB_TOKEN` is used. No new secrets.
- Data exposure or privacy impact: None. The action reads only the PR title.
- File system access impact: None. The job does not check out the repository.
- Network or external service impact: The job calls the GitHub API with the read-only token.
- Dependency or supply-chain impact: New third-party action `amannn/action-semantic-pull-request`
  on the mutable major tag `v6`. Dependabot (`github-actions` ecosystem) proposes updates to the
  tag. The `pull_request` trigger gives PRs from forks a read-only token and no secrets. The
  workflow file runs from the PR head, so a PR can change its own check. Reviewers must check
  changes to `.github/workflows/pr-title-check.yml`.
- Security notes for reviewers/testers: Confirm that the workflow has no `actions/checkout` step
  and no `run:` step. Confirm the top-level permissions.

## Edge cases
- Scope with punctuation, for example `fix(api): read Yahoo's data`: passes.
- Breaking change marker `!` with and without a scope: passes.
- Empty scope `feat(): add x`: the header regex in AC4 accepts it. We did not verify the
  behavior of the action for this case.
- PR title edited after the PR opens: the `edited` trigger runs the check again.
- Dependabot PRs: the job is skipped, so the check reports "skipped", not "failed".

## Test guidance
- AC1 -> `tests/test_conventional_commits.py::test_agents_md_has_title_convention_section`,
  `test_agents_md_pr_requirements_line`
- AC2 -> `tests/test_conventional_commits.py::test_workflow_*`
- AC3 -> `tests/test_conventional_commits.py::test_workflow_*`
- AC4 -> `tests/test_conventional_commits.py::test_title_rule_spec_examples`,
  `test_title_rule_adversarial`
- AC5 -> `tests/test_conventional_commits.py::test_agents_md_has_title_convention_section`

## Decision log
- 2026-12-01: Used `amannn/action-semantic-pull-request@v6` (latest major, v6.1.4), not `v5`.
- 2026-12-01: Changed the trigger from `pull_request_target` to `pull_request`. GitHub blocks
  `pull_request_target` by default in public repositories from 2026-12-02. The check only reads
  the PR title, so `pull_request` is sufficient and safer. It also runs on this PR.
- 2026-12-01: Excluded the new section from the root and bootstrap `AGENTS.md` sync test,
  because the rule is specific to this repository.
