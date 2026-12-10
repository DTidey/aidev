# Test Plans

Code-changing specs should have a matching test plan in this folder.

Convention:
- Spec: `docs/specs/<nnnn>-<slug>.md`
- Test plan: `docs/test-plans/<nnnn>-<slug>.md`
- PR draft: `.ai/pr-description/<nnnn>-<slug>.md`
- New packets use a four-digit prefix, for example `0017`. Packets 00 to 16 keep their two-digit names. Never rename them.

Test plans should:
- Use the same exact `<nnnn>-<slug>` packet name as the spec and PR draft.
- Map acceptance criteria to tests.
- Capture edge cases and adversarial cases.
