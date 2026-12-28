# Adversarial review: issue 173 / refuse-blind-hook-baseline

**Verdict: attempted to refute the evidence, the fix and the verdict; could not.** No implementation defect found. One decision, which the brief reserves for sign-off, is below.

- NEEDS-HUMAN [human] — `src/nl_shell/session.py:1510` intersects with all of `HOOK_BUILTINS`, so a `~/.bashrc` that disables `:`, `eval`, `read` or `shift` now also gets a degraded session, where it started healthy before. The baseline is readable in those cases; the brief ("Two parts", part 2) leaves this compatibility choice to sign-off. `return` belongs in the same decision: the brief says it ends in `SessionTimeout` on `main`, but with `VTE_VERSION` unset `enable -n return` started **healthy** on the pre-fix source and ran `echo hello` (my probe; `gate-logs/C4-verify.log:425` shows the same red). The patch degrades it, which satisfies criterion (2), and `docs/design/specs/pty-protocol/v1.md:87-90` describes it correctly.

## Attempts that did not refute the patch

- **Evidence.** `gate-logs/C4-verify.log:414-432` has 18 red tests, exactly the new ones expected to fail (11 names, `return`, 2 combinations, 4 attacks), and 214 passes with the fix. I re-ran the `disabl or blind or not_touching` selection of `tests/test_session.py` on the patched target: 34 passed. I did not re-run the red leg with pytest, but separate probes on the pre-fix source started healthy for `enable -n` of `return`, `enable`, `compgen` and `trap`. The tests use a real bash through `Session.start`, with no mocked check (the PTY-write spy still writes).
- **Forging the two self-checks** (`src/nl_shell/session.py:1504-1509`). With `compgen` disabled, a `command_not_found_handle` or a `compgen` function that prints `__nls_snap` still degrades naming `'compgen'`. With `enable` disabled, a handler that prints `enable -n echo`, or an `enable` function, still degrades naming `'enable'`.
- **False degrades from noise in `B` or `F`**, since any unrecognised `B` line counts as `enable` disabled. These all stay healthy: `set -x` (also with `BASH_XTRACEFD=2` or `9`), `set -v`, `-e`, `-u`, `-f`, `set -o posix`, `set -o vi`, `IFS=e`, `compat44`, ERR/DEBUG/CHLD/EXIT traps that write to stderr, 3000 functions, disabled non-hook builtins (`[`, `cd`, `echo`, `pwd`, `test`), and functions or aliases named like hook builtins.
- **Masking by the `elif` order** (`src/nl_shell/session.py:829`). An earlier branch only changes the reason, never the outcome: `enable -n compgen` with `set -T` degrades for functrace.
- **Timing.** A `PROMPT_COMMAND` that disables `trap` before the baseline snapshot degrades. One that re-enables it first starts healthy, correctly, because the readings then work.
- **Limits.** Probes ran on bash 5.3.9 only; other bash versions are untested here.

<!-- pdca:leaf-complete -->
