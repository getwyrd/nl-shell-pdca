# Build notes: issue 198, read-only allowlist assessment (iteration 2)

Built on `2ea4d5e` (`main`). "Base" lines are from that commit, all others from the patched tree. I
started from the iteration 1 patch and fixed its findings. The brief names bashwalker 0.2.1, but
this base pins **0.3.0** (#337). I built and tested on 0.3.0 and changed no pin.

## The findings from iteration 1

| Finding | Fix |
|---|---|
| Any `commands.toml` row dropped the here-input reason (`env -0 <<<x`, `git apply <<<x`) | Only a full match is exempt now, and `has_row` is gone. One other case gets no reason: a script on the clean launcher's stdin that the gate itself classed as commands. `rules.py` marks that as `stdin_classed` (`:87`, set at `:1457` and `:1476`), and `allowlist.assess` (`allowlist.py:181`) reads it. |
| `ls -a; ls -a >out` cost the first command its match | A redirect, a process substitution or a device path counts only for the command it stands on (`gate/__init__.py:286-300`, `:331-338`, `_redirects` `:399`). |
| Here-input on a loop or group was missed (`while read l; do foo; done <<<x`) | `allowlist.group_feeds` (`:162`) and `_takes_here_input` (`:167`) report it for each command whose stdin the walker leaves unknown. |
| Tests tied candidacy to the §7 stub text | `candidates()` in the test records what the gate hands to `live.resolve`, which still runs. Only `test_a_candidate_still_needs_confirmation` uses the stub's reason. |

While fixing the second one I found that `exec >out; ls -a` must stay line-wide, because `exec`
leaves the redirect on the shell. `_redirects` handles that, and a test pins it.

## The rest of the change

- `gate/__init__.py` (base `:150`, `:169`, `:298`): optional `target` keyword beside `target_id`. §6
  runs between the command layer and §7.
- `gate/allowlist.py` (new): `load` (`:91`) validates the file. `assess` (`:181`) gives candidacy
  and the reasons.
- `gate/rules.py` (base `:1601` `scan`): the existing scan can also report which option does not
  fit. `read_shape` (`:1783`) runs that same scan on an entry, so there is no second argv parser.
- `gate/parse.py` (base `:639`): `shows_every_argument` is split in two, and `on_groups` (`:425`) is
  factored out of `_off_stdin`.
- Vectors 19 and 20, spec §6, the threat model and architecture 05.

No allowlist entry was added, and no CLI, REPL or confirm code changed.

## Please decide at sign-off

1. **`bash <<<x` gets the here-input reason.** The adversary suggested exempting it. I did not:
   `bash` is not a full match, and the gate does not read that script. No class changes.
2. **A redirect on a loop or group counts for every command of the line**, so in
   `{ ls -a one; } >out; ls -a two` neither is a candidate. The walker does not say which commands
   a group holds. This only withholds candidacy, and the line is `mutating` either way. The spec
   and a test state it. Finding out would take a second, marked walk like
   `piped_without_unproven` (`parse.py:466`, 60 lines). It would also spend the shared walk budget,
   so some long lines that are classed today would become "could not class".
3. **Existing expectations changed.** About 45 existing commands with here-input gained that one
   reason in their exact expected lists. The brief's `foo <<<x` anchor requires this for callers
   that pass only `target_id`. The assertions are still exact.
4. **Any argument that is not literal is no match**, including `~` and globs. Spec rows 2 and 41
   expect read-only there, so #190, #192 or #12 must loosen this with session evidence.
5. **#12 ownership**, as the brief asks: installed-policy ownership checks, the narrower shipped
   shapes, and whether to amend §2 for `cat f -`.

## Known limits

- File types of operands and redirects are not checked (#190), so `cat /dev/tty` can match today.
  #192 must not return `read-only` before #190 lands.
- `{ cat; } <f` is no candidate, because the walker reports that stdin as unknown.
- `foo &` beside a loop with here-input also gets the here-input reason, for the same cause.

## Test evidence

- `engine/scripts/run-verify.sh` on this patch: **PASS**. 3019 of 3019 pass with the fix, and 317
  fail with it reverted. There was no import or collection error.
- `engine/scripts/run-suite.sh`: 8711 passed, 2 skipped, **5 failed** (`test_teacher_client.py` ×3,
  `test_teacher_endpoint.py` ×2). All five are `PermissionError: Operation not permitted` on a
  socket, which my sandbox blocks. The patch touches no teacher, backend or config file. I did not
  rerun them on the base. Check's T3 run should show them green.
- Base against patch on 13,254 results (every string in the gate tests, also joined in pairs, both
  origins), with no target, the fixture and the shipped target: no class or rejection changed, no
  reason was lost except `not allowlisted`, and nothing was `read-only`. This was a one-off script
  and is not in the patch.
- The repo configures no formatter. gitleaks finds nothing in the patch, and `git diff --check` and
  the docs link check are clean. I did not run the hooks through a real commit.
- I also ran pytest directly once, with a timeout, to count the affected expectations. All results
  above come from the project's runners.

### Refuting the test

- **(a) Genuine red?** Yes. With the production hunks reverted, `ls -la`, `cat` and `foo <<<x` each
  return `mutating` without the new reason, and the assertions fail on those verdicts. 22 of the
  317 failures are `TypeError` for the missing `target` keyword. They are not behaviour evidence,
  and no anchor relies on them. I also put each iteration 1 defect back by itself:

  | Defect put back | Failures in `test_gate_allowlist.py` |
  |---|---|
  | redirects count for the whole line | 8 |
  | a command row exempts here-input | 45 |
  | here-input on groups is ignored | 15 |
  | an `exec` redirect counts only for `exec` | 2 |
  | a classed launcher script is not exempt | 3 |

- **(b) Production path?** Yes. Every assertion goes through `gate.classify` with the real parser,
  the shipped `commands.toml` and `targets.load`. The listener on `live.resolve` passes each call on
  to the real function.
- **(c) Fixture includes the fault?** Yes. The fixture lists the wrappers `nice`, `xargs` and `bash`,
  which must still not match. The here-input cases include commands that have a row. The policy
  tests use real malformed files, an escaping symlink, a FIFO, another target's folder, and a cwd
  and environment that point at a valid policy.

No external dependency was missing.
