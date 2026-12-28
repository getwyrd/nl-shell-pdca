# Adversarial review: issue 173, refuse-blind-hook-baseline

**Result:** the red→green evidence holds, and I could not break any of the brief's five success criteria. I did find one `~/.bashrc` that still starts healthy with a blind `trap` reading. It relies on a trap set by `~/.bashrc`, which the brief puts out of scope (#150), so a human has to decide.

## Findings

- NEEDS-HUMAN [human] — **A reader can be disabled when `H` reads it and enabled again before `B` is taken, so the session starts healthy on a failed reading.** `src/nl_shell/session.py:1496` (`_blind_builtins`) judges every reader except `compgen` only by `B`, the list of disabled builtins, which the hook takes after `H`. It never checks the readings in `H`.
  - **Failing case (run on the patched tree):** `~/.bashrc` holds `PROMPT_COMMAND='enable -n trap'` and `trap 'enable trap' CHLD`. The session starts healthy with an empty `B`, while the baseline `H` begins `traps but EXIT:` / `bash: builtin: trap: not a shell builtin`.
  - **Harm:** the confirmed command `trap ': >> MARK' DEBUG` leaves the session healthy. After `rm -f MARK` and `true`, `MARK` exists again and the session is still healthy. `trap ': >> MARK' USR1` is hidden too; the same command in a session with an empty `~/.bashrc` degrades at once.
  - **Why a human:** this contradicts the brief's invariant ("a reading that fails … starts the session degraded, whichever builtin `~/.bashrc` disabled") and the reasoning at `docs/design/specs/pty-protocol/v1.md:80`. But the brief also excludes traps that `~/.bashrc` sets (#150), and the setup is contrived.
  - **Options:** accept it and record this variant under #150, or have the builder also check the reading itself (the text after `traps but EXIT:` must be empty or start with `trap -- `).

## Notes, no action needed

- `src/nl_shell/session.py:1507`: the reason can name the wrong cause. `BASH_XTRACEFD=1; set -x` in `~/.bashrc` puts bash's trace into `B`, so the session degrades blaming `'enable'`, which is not disabled. This is not a lost working setup: without the patch that session starts healthy, then degrades at its first command. The message hedges with "disabled with enable -n?".
- `tests/test_session.py:1927`: the `return` case can pass without testing the fix. It accepts `SessionTimeout`, and with `VTE_VERSION` set `Session.start` times out with or without the patch. The fixture removes that variable (`tests/test_session.py:63`), so here the case is red before the fix and green after. `declare`, `printf`, `set` and `builtin` pass on both sides, as the brief allows.

## What I tried and could not refute

- **Red→green, re-run.** I ran the 31 related tests, including the unchanged `PS4`/`eval` test: 31 passed with the patch; 18 failed and 13 passed with the patched test file on the pre-fix source. The 18 failures are the same ones as in `gate-logs/C4-verify.log`. The tests start a real bash through `Session.start`, and all four attacks create `MARK` before the fix.
- **Faking the `compgen` and `enable` checks.** Functions named `compgen` or `enable`, a `command_not_found_handle` that prints `__nls_snap`, and a `__nls_snap` defined by `~/.bashrc` all still degrade.
- **Several builtins disabled at once.** `shopt compgen enable` and `alias trap` degrade. `enable -n shopt; set -T`, which hides functrace from its own check, also degrades; it started healthy before.
- **New false alarms.** Plain `set -x`, `set -xv`, `set -v`, `set -o posix`, an `ERR` trap with `set -E`, a `DEBUG` trap, xtrace to another fd and `enable -n [` all still start healthy.

## Limits of this check

- I did not re-run the full suite. For that I rely on `gate-logs/T3-suite.log` and `gate-logs/C4-verify.log`.
- The TIOCSTI setting was replaced by a fixture file holding `0` in the test re-run and in the patched-tree probes reported above. **My first probe runs, including the only pre-fix probe runs, did not apply that fixture:** nl-shell itself read the live `/proc/sys/dev/tty/legacy_tiocsti`, a file my session's rules deny reading directly. The "before the patch" statements for `BASH_XTRACEFD=1`, `enable -n shopt; set -T` and the `return` timeout come from those runs. The patch does not touch the TIOCSTI check.

<!-- pdca:leaf-complete -->
