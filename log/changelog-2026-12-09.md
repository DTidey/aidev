# 2026-12-09: Four-digit packet prefixes and filelock re-pin (packet 0017)

- **Base-tree check, not `--diff-filter=A`.**
  - `validate_pr.py` runs `git ls-tree` on the base commit to decide if a two-digit file is a
    legacy packet.
  - A rename has status `R`. `--diff-filter=A` thus misses the new name of a renamed file.
  - The base-tree check treats every name that is not on the base as new.
- **Regular file only, not `git cat-file -e`** (review round 2).
  - `git cat-file -e <base>:<path>` also succeeds for a directory. A PR could replace a base
    directory with a two-digit Markdown file at the same path and get the legacy exemption.
  - `git ls-tree` gives the mode and the type. Only mode `100644` or `100755` with type `blob`
    counts. A symlink has mode `120000`, so it does not count.
  - `--literal-pathspecs` and an exact name match stop a path with `*` from matching other files.
- **NUL-delimited git output** (review round 2). By default, git quotes a path with non-ASCII or
  control characters (`core.quotePath`). The quoted path starts with `"`, so the packet filter
  skipped it. Both validators now use `-z` and keep each path verbatim, without `strip()`.
- **No delete, rename or renumber of legacy packets** (review round 2).
  - Decision AI-24 A says that legacy packets are never renumbered. Before round 2, a rename of
    `05-x.md` to `0005-x.md` passed.
  - The root validator reads `git diff --name-status -z --no-renames`. A rename then shows as
    `D` (old path) and `A` (new path), whatever the rename detection settings are.
  - Status `D` or `T` on a packet file with a two-digit prefix fails. `T` is a type change, for
    example a file replaced by a symlink.
  - We found no strong reason against the rule. To retire a legacy packet, a maintainer can edit
    its status, not delete the file.
  - The name rule skips deleted files. A deleted file is not a new name.
- **Exact lowercase grammar, case-insensitive discovery** (review round 2). The packet filter
  finds `.md`, `.MD` and `.Md` files, as the docs classifier does. The name patterns have no
  `IGNORECASE`, so `0018-Upper-Slug.md` and `0018-x.MD` fail. The spec link regex keeps
  `IGNORECASE`. An uppercase link can only pass if it names a changed spec, and every changed
  spec must have a lowercase name.
- **History rewrite without `git rebase -i`** (review round 2). The harness does not support
  interactive git. We used `git reset --soft main` and three new commits in spec-first order.
  The branch was not pushed.
- **The name rule checks all changed packet files.** Before this packet, it checked changed
  specs only. A PR could then add a two-digit test plan or PR draft next to a valid spec.
- **The link regex accepts two or four digits only.** A two-digit link needs no separate legacy
  check. The linked spec must be a changed spec, and the name rule checks every changed spec.
- **The root rule and the legacy note are two bullets.** The bootstrap `AGENTS.md` must contain
  every shared root rule. The legacy note is root-only, so `tests/test_bootstrap.py` excludes it.
- **Adoption templates move to four digits without a legacy note.** They are for repositories
  that adopt the workflow, as the bootstrap copy is.
- **`SKILL.md` unchanged.** `.ai/skills/spec-first-workflow/SKILL.md` describes repositories in
  general, not this repository.
- **Bootstrap validator checks all three packet directories** (review round 2). Before, it
  checked changed specs only, so a docs-only PR could add a two-digit test plan or PR draft.
- **Bytes, not text, for git output** (review round 3).
  - Python text mode turns `\r` into `\n` (universal newlines). A round-2 test showed that the
    validator then reported `18-a\nb.md` for the file `18-a\rb.md`.
  - Text mode also raises `UnicodeDecodeError` on file names that are not UTF-8.
  - Both validators now call `subprocess.check_output` without `text=True`, split on `b"\0"`
    and decode each path with `os.fsdecode`. Bytes that are not UTF-8 become surrogate escapes.
    `subprocess` encodes them back to the same bytes for `git ls-tree`.
  - `display_path` prints a path that is not printable with `repr`. This also stops a file
    name with a newline from writing a fake GitHub Actions `::` command into the CI log.
- **`\Z`, not `$`** (review round 3). `$` also matches before a trailing newline. The packet
  name patterns now use `\A...\Z`. A name that ends with a newline after `.md` does not end in
  `.md`. It thus counts as a code file, not as a packet file.
- **Delimited spec link** (review round 3).
  - End: whitespace, the end of the body, `)`, `]`, `>`, `#`, `?`, a quote or a backtick, as the
    review asked.
  - We also accept `.`, `,`, `;`, `:` and `!` before whitespace or the end. Without this, a
    body such as "See docs/specs/0017-x.md." fails. The old validator accepted it, and
    `.md.bak` still fails, because a letter follows the dot.
  - Start: not after a letter, digit, `_`, `.` or `-`. A `/` is allowed, so a GitHub blob URL
    still matches. `mydocs/specs/0017-x.md` does not match.
- **AC9 needs a regular file on the base** (review round 3). A symlink at a two-digit path is
  not a legacy packet. Its deletion passes, and its replacement by a file fails the name rule,
  not AC9. This keeps the AC9 message correct.
- **Root and bootstrap differences** (review round 3). Both validators read
  `--name-status -z --no-renames` as bytes and skip deleted paths in the name rule. Only the
  root validator has the legacy exemption and AC9, because a new repository has no legacy
  packets.
- **Git status decides the legacy exemption** (review round 4).
  - `git diff <base>...<head>` compares the head with the merge base. The base tip can be newer.
  - Before round 4, an added path (`A`) got the legacy exemption if the base tip had a file with
    the same name. Example: the base branch adds `docs/specs/13-x.md` after the branch point,
    and the PR adds the same name.
  - `is_allowed_packet_name` now takes the git status. Status `A` never qualifies. Status `M`,
    status `T` and unchanged companion files keep the exemption if the base has a regular file.
  - The removal rule (AC9) does not change.
  - The tests build the moved base tip with synthetic commits in a temporary repository.
- **ASCII `[0-9]`, not `\d`** (review round 4). In Python `str` patterns, `\d` matches every
  Unicode decimal digit, for example Arabic-Indic, Devanagari and fullwidth digits. All packet
  prefix patterns in both validators now use `[0-9]`. The `AC\d+` patterns are not packet path
  patterns, so this round does not change them.
- **Unicode-aware link start** (review round 4). The start boundary is now `(?<![\w.-])`. `\w`
  is Unicode-aware in `str` patterns, so `édocs/specs/0017-x.md` does not match. A space, `(`,
  `/` or a backtick before the path still allows the match.
- **Full path below the packet directory** (review round 5).
  - Before round 5, the name rules checked only the file name. Thus
    `docs/specs/drafts/0018-x.md` passed.
  - The documented layout is `docs/specs/<nnnn>-<slug>.md`. Packet files are direct children.
  - Both validators now check the path below the packet directory. The name patterns have no
    `/`, so a nested path fails.
  - A nested `README.md` also fails. Only `README.md` directly in a packet directory keeps its
    exemption, as the docs state.
  - Nested files that are not Markdown, for example images, are still not packet files.
  - A nested two-digit file on the base gets no legacy exemption. Legacy packets are direct
    children only.
- **Missing-spec message** (review round 5). The root message now gives the example
  `docs/specs/0003-topic.md`. A test checks the emitted text. The bootstrap message does not
  change in this round.
- **Original path list for Dependabot eligibility** (review round 6).
  - Round 2 switched the whole validator to `--name-status --no-renames`. A rename then lists
    its old path too.
  - Example: Dependabot moves `requirements/dev.txt` to `requirements-dev.txt`. The old path is
    not on the allowlist. Round 2 to round 5 thus did not skip the PR. The original validator did.
  - Both validators now use `git diff --name-only -z` again for this check only. It keeps the
    git rename detection, as before packet 0017. It decodes the paths byte-safe.
  - The packet checks keep the status-aware list. The allowlists and the actor check do not
    change.
  - The tests switch rename detection on with `GIT_CONFIG_*` variables. Thus the result does not
    depend on the local git configuration.
- **No `IGNORECASE` on the spec link** (review round 6). This replaces the round-2 note above.
  - With `IGNORECASE`, `[a-z]` also matches the Kelvin sign (`\u212a`) and the long s
    (`\u017f`). Uppercase ASCII paths matched too.
  - Such a lookalike before the real link hid the real link, because the validator uses the
    first match.
  - The `\w` start boundary stays Unicode-aware. The root legacy prefix `[0-9]{2}` stays.
- **Original list for all original checks** (review round 7). This replaces the round-6 note.
  - Round 6 read `--name-only -z` as bytes. With `-z`, git does not quote paths.
  - Thus a non-ASCII path such as `.github/workflows/café.yml` matched the allowlist. The
    original validator saw the quoted path `".github/workflows/caf\303\251.yml"`, which does
    not match.
  - `changed_files` is now the original code: `git diff --name-only` in text mode, `strip()` and
    `splitlines()`. A new helper `run_text` keeps the original text call.
  - Docs-only detection, changed specs and the companion-file updates use this list again.
    Round 2 to round 6 used the rename-split list there. A move of `GUIDE.md` into `docs/` then
    counted as a code change.
  - The packet rules keep the byte-safe, status-aware list. They run for every PR. Thus a
    docs-only rename cannot bypass the naming rule or AC9.
  - The tests pin `diff.renames` and `core.quotePath` with `GIT_CONFIG_*` variables. They compare
    `changed_files` with a reference copy of the original function.
  - With `core.quotePath=false`, the original text call can fail on file names that are not
    UTF-8. This is the behavior from before this packet. CI uses the git default.
- **AC9 for direct children only** (review round 7). `is_legacy_packet_path` requires a path
  below the packet directory without `/`. A nested file in a directory such as `12-archive/` is
  not a legacy packet.
- **filelock only.** `pip-compile --upgrade-package filelock==4.3.0` changed one line.
  pip-audit flagged no other package.
