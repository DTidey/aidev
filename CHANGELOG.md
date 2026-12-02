# Changelog

This file records intentionally published project milestones.

Release policy:
- Development packet numbers like `09-release-changelog-policy` are not release numbers.
- Release versions use `MAJOR.MINOR.PATCH` formatting such as `0.1.0`.
- A new release section is created only when explicitly requested.
- Changes can accumulate under `Unreleased` until a release is intentionally cut.

## Unreleased

### Security
- Raised virtualenv to a fixed version, unblocking Dependabot CI (packet `13-virtualenv-security-bump`).
- Raised filelock and virtualenv to fixed versions, unblocking Dependabot CI (packet `12-filelock-virtualenv-security-bump`).
- Raised certifi and virtualenv to fixed versions, unblocking Dependabot CI (packet `11-certifi-virtualenv-security-bump`).
- Raised msgpack, pygments, urllib3 and virtualenv to fixed versions and removed the temporary `CVE-2026-4539` pip-audit ignore; `make sync` now upgrades pip-tools alongside pip (packet `10-dependency-security-bumps`).

### Changed
- CI now runs again when a user edits the title, body or base branch of a PR. Thus the `validate_pr.py` result follows the current PR body (packet `16-ci-on-pr-description-edit`).
- The auto-approve and Dependabot auto-management workflows now run on `pull_request`, because GitHub blocks `pull_request_target` by default in public repositories from 2026-12-02 (packet `15-pull-request-trigger-workflows`).
- `10Rules.md` merged into `AGENTS.md` (root and bootstrap) and deleted; `AGENTS.md` is now the single source of agent rules, and the root and bootstrap `CLAUDE.md` import it (packet `09-merge-10rules-into-agents`).

### Added
- Conventional Commits 1.0.0 for commit messages and PR titles: a new `AGENTS.md` section and a `PR Title Check` workflow that validates PR titles (packet `14-conventional-commits`).
- `CLAUDE.md`: repository-root guidance file auto-loaded by Claude Code, documenting commands, numbered packet system, five-role workflow, and CI enforcement rules (packet `07-add-claude-documentation`).

