# 2026-12-10: Packet 0017 review round 8 (decision AI-41 B)

- **Exact paths for the update checks (AC10).**
  - Before round 8, the checks for an updated spec, test plan and PR draft used the original
    `--name-only` list. Its parser stripped spaces from each line.
  - Thus a new file named `docs/test-plans/0017-x.md` plus a space counted as an update of
    `docs/test-plans/0017-x.md`.
  - Both validators now compare exact paths from `diff_entries`. These are byte-safe and keep
    the git status.
  - `updated_paths` keeps only added or changed paths. A deletion does not count as an update.
  - The "code changes without a spec" check uses the same exact list.
- **Newline-only parser for the original list.**
  - `strip()` removed spaces at the ends of a file name. `splitlines()` also split on Unicode
    line separators, for example ` `.
  - With `core.quotePath=false`, git writes such characters raw. One file name could then look
    like two allowlisted names.
  - `parse_name_only` splits on `\n` only and keeps each line as it is. git writes `\n` after
    each path, and it always quotes control characters.
  - Ordinary paths parse as before. A test compares the result with the original parser.
- **Strict decoding that fails closed.**
  - `text=True` raised `UnicodeDecodeError` on bytes that the locale encoding cannot decode.
    This can happen with `core.quotePath=false`.
  - `decode_git_text` decodes with the same locale encoding, strictly. It raises
    `GitTextDecodeError`, with the bytes near the error as an escaped `repr`.
  - `main()` catches it. It adds one error, turns off the Dependabot skip and the docs-only
    exemption, and still runs the packet checks on the byte-safe list.
  - We did not pin `core.quotePath=true` in the git call. The original call did not pin it,
    and round 7 restored the original call.
- **Tests use synthetic data for the edge cases.** The decode tests inject a synthetic
  `GitTextDecodeError` into `main()`. The exact-path tests call the helpers with synthetic change
  records. No test builds a CI bypass.
