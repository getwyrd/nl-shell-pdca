## Summary
**User impact:** On a system that lets one program type into another's terminal, nl-shell's shell session could run input that someone else pushed into it, with no confirmation, before nl-shell noticed the system was unsafe. The command-line tool as shipped today does not start a shell yet, so this closes the gap before command execution is switched on.

This change makes nl-shell check that system setting first, and start no shell at all if the setting is unsafe or cannot be read.

Reported in [#172](https://github.com/getwyrd/nl-shell/issues/172).

## What to look at
The crux is ordering: check, then start the shell, both on first start and on every restart. A restart ends the old shell before it checks.

A refused session stays open but has no shell. It reports why, refuses every command, and can be restarted once the setting is fixed. After it is closed, it says it is closed like any other session.

Two behaviour points:
- On an affected system, a session that also has another start-up problem now reports only this one.
- Showing the reason and offering a restart in the interactive prompt is not part of this change (#121). That should land before command execution is enabled.

To try it without changing your kernel, write `1` to a temporary file and start a session with `Session.start(tiocsti_path=<that file>)`. It comes back degraded, with no process.

## Root cause
Session start-up spawned bash and waited for its baseline and prompt, and only then read `/proc/sys/dev/tty/legacy_tiocsti`. A waiting bash could already read pushed input during that window.

## Fix
- `_spawn` runs the TIOCSTI check first, before the rcfile folder, the control pipe or bash exist. Both `start()` and `restart()` go through it.
- A refused session is flagged, so `run()` raises `SessionDegraded` (code `tiocsti`) and `interrupt()` returns `False`, instead of both saying the session is closed. `close()` clears the flag.
- PTY protocol v1 (conventions, §1, §4.2 and §4.4), the "Degraded mode" glossary entry, the threat model and the docstrings describe the new order.

The setting is still read only once per start or restart: a change that root makes while bash runs is not seen until the next restart.

## Verification
Line numbers are from `main` with the change for #165 applied.

- **Claim:** no bash is started while the setting is `1` or the file is missing, at first start or at restart.
  - **Checked:** `src/nl_shell/session.py:725-731` returns before anything is created; `:688-694` closes the old session before starting again.
  - **Test:** `tests/test_session.py`, `test_tiocsti_not_off_never_starts_bash` (both cases) and `test_restart_checks_tiocsti_before_starting_bash`. All three fail without the fix, because bash is started, and pass with it.
- **Claim:** a refused session refuses commands, has no pid, baseline or snapshot, and recovers on restart once the file holds `0`.
  - **Checked:** `src/nl_shell/session.py:996-998` and the same two tests, which also check that the old bash has exited.
- **Claim:** closing a refused session twice is harmless, leaves no pipe or temporary folder, and later calls report "the session is closed".
  - **Checked:** `src/nl_shell/session.py:705` and the same two tests.
- **Regressions:** the existing `test_tiocsti_not_off_starts_degraded` passes unchanged, and the full test suite passes (7800 passed, 2 skipped).

The tests use a stand-in file for the kernel setting; none pushes real input with TIOCSTI.

Fixes #172
