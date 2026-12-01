# 2026-12-01: Conventional Commits and PR title check (packet 14)

- **Action major `v6`, not `v5`.** `amannn/action-semantic-pull-request` v6.1.4 (2026-11-24)
  is the latest release. Its README example uses `@v6`. The inputs `types`, `requireScope`,
  `subjectPattern` and `subjectPatternError` keep the same names as in v5.
- **`pull_request_target` kept, with an open risk.** The request asked for this trigger. The
  action README states that GitHub blocks `pull_request_target` by default in public
  repositories from 2026-12-02, unless an Actions policy allows it. The README itself recommends
  `pull_request`. The check needs only a read token and the PR title from the event payload, so
  `pull_request` also works. The owner decides this.
- **No checkout, no `run:` step.** `pull_request_target` runs with base-branch secrets. The
  workflow only calls the action, which reads the title from the payload. This prevents the
  execution of PR code and shell injection through the title.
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
