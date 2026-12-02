# 2026-12-02: CI runs again when a PR description is edited (packet 16)

- **Full `CI / test` run on `edited`, not a validate-only job.**
  - A new job has a new check name, for example `CI / validate`. The ruleset requires only
    `CI / test` and `CodeQL / analyze`, so a new job does not block merge without a ruleset
    change.
  - A `test` job that skips lint, security and tests on `edited` reports under the same check
    name. A green validate-only run can thus hide a failed test run for the same commit.
  - The extra cost is acceptable. The repository is public, so GitHub-hosted runner minutes are
    free, and PR descriptions change rarely. We did not measure the run duration.
- **`edited` covers more than the body.** GitHub fires it for title edits and base-branch
  changes too. A base-branch change needs a new run anyway, because `validate_pr.py` compares the
  files against the base.
- **No `ready_for_review`.** `validate_pr.py` and the CI steps do not read the draft state.
  Packet 15 uses `ready_for_review` in the Dependabot workflow for a different reason.
- **No `concurrency` group.** It is a possible follow-up if quick edits start too many runs.
- **Bootstrap `ci.yml` unchanged.** `.ai/bootstrap/spec-first-repo/.github/workflows/ci.yml` has
  the same gap. The task limited the change to the files the packet needs.
