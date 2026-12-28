# Adversarial review: issue 173

**Result: attempted to refute the evidence, the fix and the verdict; could not.** One compatibility decision is left for the human. There are no `[impl]` findings.

## Needs a decision

- NEEDS-HUMAN [human] — Decide whether disabling `eval`, `read`, `shift` or `:` in `~/.bashrc` should make the session unusable. `src/nl_shell/session.py:1501` checks all of `HOOK_BUILTINS`, not only the builtins that take readings, so `enable -n :` alone gives a session that refuses every command. The brief found no harm for `:` and leaves this to sign-off ("Two parts", part 2). It is a scope choice, not a bug.

## Attempts that failed to refute

- **Red to green, re-run independently.** I ran the patched `tests/test_session.py` (selected tests only, 35 of 214) against the base commit's `src` and against the patched `src`, with real bash 5.3.9. Base: 18 failed, 17 passed, the same failure count as the C4 row. Patched: 35 passed. In the run on base, the shown attack failure is `assert not marker.exists()` (`tests/test_session.py:1976`), so it fails on the actual harm. The tests start a real `Session`, not a copy of the logic.
- **The two builtins that list the others.** The `compgen-enable` test requires both names in the reason, so it exercises the `F` check as well as the non-matching `B` line (`src/nl_shell/session.py:1501`). With `enable -n unset compgen` the session is still degraded, with the earlier MAILCHECK reason.
- **False positives.** These `~/.bashrc` contents still start healthy and run `echo hi`: `set -x`, `BASH_XTRACEFD=2` with `set -x`, `set -v`, `set -e`, `set -u`, `set -o posix`, `IFS=e`, `shopt -s nocasematch extglob failglob nullglob`, `shopt -s compat44`, a function named `enable`, `enable -n echo test`, and 3000 functions.
- **Readings blinded without `enable -n`.** Making any of `__nls_c`, `__nls_v`, `__nls_n`, `__nls_pre`, `__nls_st` or `__nls_ps` readonly in `~/.bashrc` ends in `SessionTimeout`, never a healthy session.
- **The exception contract.** `declare` raised `SessionDegraded`; `printf` raised `SessionTimeout`. `return` timed out with this host's default prompt hook, and gave a degraded session naming `'return'` once `~/.bashrc` replaced `PROMPT_COMMAND`. That matches the spec text (`docs/design/specs/pty-protocol/v1.md:80`).

## Minor, no action needed

- `src/nl_shell/session.py:834`: with `set -x; BASH_XTRACEFD=1` in `~/.bashrc`, trace text lands in `B`, so the reason names `'enable'` although it is not disabled. The outcome is safe, and the base version is no more usable there: it starts healthy but degrades at the first command. The reason already hedges with "(disabled with enable -n?)".

## Not checked

- I did not read the frozen logs in `gate-logs/`: the command that included them was blocked by the session's permission rules. The C4 result above rests on my own re-run. I did not re-run the full suite, so T3 rests on its row in `check-gates.json`.
- I did not confirm the "Known gaps" entry that the spec cites for a function named `builtin`; the same blocked command covered it. I also did not test that case.
- Only bash 5.3.9 was tested, not 5.1 or 5.2.

<!-- pdca:leaf-complete -->
