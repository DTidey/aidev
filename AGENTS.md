# AGENTS.md

## Purpose
This repository uses a spec-first, multi-agent workflow. The spec in `docs/specs/<nnnn>-<slug>.md` is the source of truth.

## Workflow Order
1. Spec Writer: create or update a spec from `.ai/templates/spec_template.md`.
2. Orchestrator: break spec into tasks and a small commit plan.
3. Implementer: ship minimal code changes strictly against acceptance criteria.
4. Tester: add/update tests mapped to acceptance criteria; add at least 3 adversarial cases beyond the spec edge cases.
5. Reviewer: validate spec alignment, correctness, maintainability, and security.
6. Orchestrator: approve merge only when CI is green and behavior matches spec.

## Non-Negotiable Rules
- No implementation before spec.
- No behavior beyond spec without first updating the spec.
- Every new spec/test-plan/PR-draft change packet must use the same four-digit prefix, such as `0003-my-change.md`.
- Packets 00 to 16 keep their two-digit names. Never rename them.
- Assign the next available prefix and never renumber old packets after they land.
- Release versions use `MAJOR.MINOR.PATCH` formatting in `CHANGELOG.md`.
- Do not create a new release unless the user explicitly asks for one.
- Acceptance criteria must be labeled `AC1`, `AC2`, `AC3`, ...
- Acceptance criteria must be testable and mapped to tests.
- Understand first: restate the problem, goal, affected area, and expected outcome before writing code or a spec. Do not assume silently.
- Surface uncertainty with options: if requirements are unclear, ask; present two or three reasonable approaches and recommend the simplest sustainable one. If the request is risky, say so.
- Ambiguities must be surfaced explicitly, not guessed silently.
- Fix root causes: never hide errors, silence failures, add fake success paths, or patch symptoms. Find why the problem happens and fix that.
- For domain-specific code, do not guess. Verify business/domain context from current code, data, and behavior, then make the smallest accurate fix.
- Keep changes surgical: touch only what the task requires, match existing style, and do not refactor, rename, reformat, or clean unrelated code.
- Test before trusting: for bugs, reproduce with a failing test first; for features, define expected behavior with tests. Follow: test fails -> minimal fix -> test passes.
- Verify before claiming done: run relevant tests, lint, type checks, build, and integration checks. Report exactly what was verified; do not claim success without evidence.
- Code-changing specs must document security considerations or explicitly state no meaningful security impact.
- Protect the system: consider side effects on data, APIs, permissions, migrations, caching, concurrency, security, and backward compatibility.
- Never hardcode secrets. Confirm with the user before running any destructive deletion command.
- Never use emojis.
- Use current documentation for external libraries and APIs; do not guess syntax or behavior.
- Record the reasoning behind non-obvious decisions in `log/changelog-YYYY-MM-DD.md`.

## Coding Standards
- One file = one purpose; one function = one job.
- Functions <= 50 lines, nesting <= 4 levels. Split by feature/domain, not by type, when a file mixes concerns or grows unwieldy. Cohesion beats line count.
- Read the relevant code before proposing or making changes. Break work into verifiable steps; each step includes its own check.
- Search for existing utilities and patterns before writing new code.
- Write the minimum code that correctly solves the problem; avoid speculative features, generic or unnecessary abstractions, and unnecessary configurability.

## Style & Communication
- Lead with the decision or answer; state the reason briefly after, in one short clause.
- Keep prose tight: prefer keywords over sentences, and cut anything obvious from context.
- Use terms a junior engineer can follow; explain a jargon term the first time it appears.
- The *what* belongs in code; the *why* belongs in responses, commit messages, or comments.
- Comments: write only when the reasoning is not obvious from the code; one line is usually enough.
- Delegate independent work to fresh-context subagents; batch parallel reads in one turn.
- Between unrelated tasks, clear context. Accumulated failed attempts poison the next attempt.

## Required Commands
- `make lint`
- `make test`
- `make security`

## Commit and PR Title Convention
- Every commit message and every PR title follows Conventional Commits 1.0.0 (https://www.conventionalcommits.org/en/v1.0.0/): `<type>(<optional scope>): <subject>`.
- Allowed types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`.
- Subject: imperative mood, starts with a lowercase letter, no trailing period. The whole header is 72 characters or fewer.
- Breaking changes: add `!` after the type or scope, and add a `BREAKING CHANGE:` footer.
- Optional body: after one blank line, explain what changed and why.
- Squash merges use the PR title as the commit subject on `main`, so the PR title must follow the same format.
- Dependabot PRs are exempt from the title check. Their titles start with "Bump" (upper case).

## PR Requirements
- PR title follows the Commit and PR Title Convention (checked by `PR Title Check`).
- If code changes are present, include/update a spec in `docs/specs/*.md`.
- PR body must link the spec path (`docs/specs/<nnnn>-<slug>.md`).
- The linked spec must be the spec updated in the PR.
- PR body must check every acceptance criterion defined in the linked spec.
- For code changes, the spec and PR materials must document the security review disposition.
- If code changes are present, include/update a PR draft in `.ai/pr-description/<nnnn>-<slug>.md`.
- The PR draft must link the spec path (`docs/specs/<nnnn>-<slug>.md`).
- The PR draft must check every acceptance criterion defined in the linked spec.
- The PR draft should summarize the behavior change, validation run, and any open risks.
- If code changes are present, include/update `docs/test-plans/<nnnn>-<slug>.md`.
- Keep PRs small and reviewable.
- Exception: Dependabot PRs that only touch dependency files skip spec validation.

## GitHub Enforcement
- Protect `main` with branch protection or a repository ruleset.
- Require pull requests before merge.
- Require these exact status checks before merge:
  - `CI / test`
  - `CodeQL / analyze`
- Dismiss stale approvals when new commits are pushed.
- Block force pushes and branch deletion on `main`.
- Keep `.github/CODEOWNERS` current so review ownership is explicit.
- Keep Dependabot enabled for `pip` and GitHub Actions updates.

## Role Handoff Format
When blocked or unclear, use:
- `Blocked on: <question>`
- `Affected AC: <AC id(s) or "missing">`
- `Proposed default: <optional>`

Reviewer blockers must include:
- `File: <path:line>`
- `AC: <AC id or "N/A">`
- `Why this blocks merge: <one sentence>`

## Definition of Done
- All acceptance criteria satisfied.
- Tests added/updated for new behavior.
- Security considerations reviewed for code-changing work.
- `make security` passes for code-changing work.
- `make lint` and `make test` pass.
- CI is green.
- Shipped behavior matches the current spec.

## Release Notes
- `CHANGELOG.md` tracks intentional release history separately from numbered spec packets.
- Keep unreleased work under `## Unreleased` until an explicit release request is made.
