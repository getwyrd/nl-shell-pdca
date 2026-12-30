# Build notes: issue 198, read-only allowlist assessment (iteration 3)

Built on `2ea4d5e` (`main`). "Base" lines are from that commit, all others from the patched tree. I
started from the iteration 2 patch and fixed its five findings. The brief names bashwalker 0.2.1,
but this base pins **0.3.0** (#337). I built and tested on 0.3.0 and changed no pin.

## The findings from iteration 2

| Finding | Fix |
|---|---|
| `cat README.md - -A` lost the stdin warning | One unlisted option made the whole operand list count as unsure. Now only the word right after such an option does (`gate/allowlist.py:144`, `:156`). `rules.scan` reports where the option stands, not only its text (`gate/rules.py:1606`). |
| `target.toml` was read again, without a limit, for each command | The gate no longer reads it. `targets.load` validated it when the target was selected, and the brief asks to load only `allowlist.toml`. The folder must still be `<root>/<id>` with all links resolved (`gate/allowlist.py:91`). |
| `foo 2>&1 <<<x` lost the here-input reason | The grammar cannot read `<<<` after another redirect and leaves the operator loose. A loose here-input operator now counts for every command of the line (`loose_here_input`, `gate/allowlist.py:184`). `<<E foo` is recognised too (`:179`). |
| The mismatched-target test passed for the wrong reason | The test now builds a real second target, `debian-13`, whose allowlist does list `ls` (`tests/test_gate_allowlist.py:638`). |
| Nothing tested that `fed` is passed on | `tests/test_gate_allowlist.py:401` does, with `cat` in a script on the launcher's stdin. |

While fixing the first one I found the same loss with an argument that is not literal
(`cat f - $x`) and fixed it the same way.

## The rest of the change (as in iteration 2)

- `gate/__init__.py` (base `:150`, `:169`, `:298`): optional `target` keyword beside `target_id`. §6
  runs between the command layer and §7, for each command by itself.
- `gate/allowlist.py` (new): `load` validates the file. `assess` (`:208`) gives candidacy and the
  reasons.
- `gate/rules.py` (base `:1601` `scan`): the existing scan also reports what does not fit.
  `read_shape` (`:1784`) runs that same scan on an entry, so there is no second argv parser.
- `gate/parse.py` (base `:639`): `shows_every_argument` is split in two, and `on_groups` (`:425`) is
  factored out of `_off_stdin`.
- Vectors 19 and 20, spec §6, the threat model and architecture 05.

No allowlist entry was added, and no CLI, REPL or confirm code changed.

## Please decide at sign-off

1. **New wording, "possible explicit stdin operand at the terminal".** In `cat f -A -` the `-` may be
   stdin or the value of the unlisted `-A`. In `sort -o - f` it is a file name. The gate cannot tell
   without a reviewed entry, so it says "possible". Saying nothing would hide the first case, and
   the plain wording would be wrong for the second. The class is the same either way.
2. **A `target.toml` that changes after selection is not noticed here.** The alternative was a byte
   cap in `targets.load` (about 6 lines at `targets.py:157`), which also changes start-up. It would
   have kept a read this step does not need.
3. **`bash <<<x` gets the here-input reason.** `bash` is not a full match, and the gate does not
   read that script. No class changes.
4. **A redirect on a loop or group counts for every command of the line**, so in
   `{ ls -a one; } >out; ls -a two` neither is a candidate. The walker does not say which commands a
   group holds. Finding out would take a second, marked walk like `piped_without_unproven`
   (`parse.py:466`, about 60 lines) and spend the shared walk budget, so some long lines would
   become "could not class".
5. **About 45 existing test expectations gained the here-input reason.** The brief's `foo <<<x`
   anchor requires it for callers that pass only `target_id`. The assertions are still exact.
6. **Any argument that is not literal is no match**, including `~` and globs. Spec rows 2 and 41
   expect read-only there, so #190, #192 or #12 must loosen this with session evidence.
7. **#12 ownership**, as the brief asks: installed-policy ownership checks, the narrower shipped
   shapes, and whether to amend §2 for `cat f -`.

## Known limits

- File types of operands and redirects are not checked (#190), so `cat /dev/tty` can match today.
  #192 must not return `read-only` before #190 lands.
- `{ cat; } <f` is no candidate, because the walker reports that stdin as unknown. `foo &` beside a
  loop with here-input also gets the here-input reason, for the same cause.
- **Already on the base, not changed:** `rules.load` (`rules.py:351-361` on the base) reads the
  shipped `target.toml` and `commands.toml` without a size limit for each command. This needs its
  own issue if you want it bounded.

## Test evidence

- `engine/scripts/run-verify.sh` on this patch: **PASS**. All 3114 tests pass with the fix, and 408
  fail with it reverted, with no import or collection error.
- `engine/scripts/run-suite.sh`: 8806 passed, 2 skipped, **5 failed**, so this gate is red in my
  sandbox. The five are in `test_teacher_client.py` (3) and `test_teacher_endpoint.py` (2). My
  sandbox refuses the sockets they need (`PermissionError`), and the same five fail on the
  unpatched base. Check's T3 run should show them green.
- Base against patch on 10,104 inputs (every string in the gate tests, also joined in pairs, both
  origins), with no target, the shipped target and the fixture: no class or rejection changed, no
  reason was lost except `not allowlisted`, and nothing was `read-only`. This was a one-off script
  and is not in the patch.
- Real bash 5 feeds the command in all nine disputed here-input forms I tried (`cat 2>&1 <<<x`,
  `<<E cat`, `cat <<A <<B` and others).
- The repo configures no formatter. gitleaks finds nothing in the patch. `git diff --check`, the
  docs link check and the ADR index check are clean. I did not run the hooks through a real commit.
- Besides the project's runners I ran pytest directly, with a timeout, for the single test file, for
  the table below and for the five socket tests on the base.

### Refuting the test

- **(a) Genuine red?** Yes. With the production hunks reverted, `ls -la`, `cat` and `foo <<<x` each
  return `mutating` without the new reason, and the assertions fail on those verdicts. 22 of the
  408 failures are a `TypeError` or `AttributeError` for the missing API. They are not behaviour
  evidence, and no anchor relies on them. I also put 20 single defects into the fixed code, and each
  one makes `test_gate_allowlist.py` fail. The ones that belong to the iteration 2 findings:

  | Defect put back | Failures |
  |---|---|
  | an unlisted option drops the stdin reason | 12 |
  | an argument that is not literal drops it | 3 |
  | `target.toml` is read again | 4 |
  | a loose `<<<` counts only for an unknown stdin | 42 |
  | a split `<<` is not recognised | 12 |
  | the allowlist of another target than the named one is used | 1 |
  | `fed` is not passed on | 3 |

- **(b) Production path?** Yes. Every assertion goes through `gate.classify` with the real parser,
  the shipped `commands.toml` and `targets.load`. The listener on `live.resolve` passes each call on
  to the real function.
- **(c) Fixture includes the fault?** Yes. The policy tests use real malformed files, an escaping
  symlink, a FIFO, a real second target, a target folder that became a link out of its root, and a
  cwd and environment that point at a valid policy. The fixture lists the wrappers `nice`, `xargs`
  and `bash`, which must still not match.

No external dependency was missing.

I left three scratch files in the sandbox's temporary folder `/tmp/claude-1000`, which my role says
not to use: `probe.py`, `idx-198-i9bneqfi` and `verify-198.log`. Nothing depends on them.
