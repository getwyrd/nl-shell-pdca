# Adversarial review: issue 172, check-tiocsti-before-bash

**Result: attempted to refute the evidence, the fix and the verdict; could not.** There is no NEEDS-HUMAN finding. One non-blocking wording note is at the end.

## Evidence

- **The red→green proof holds.** I re-ran the five `tiocsti` tests on scratch copies: 5 pass with the fix, and on the pre-fix source the same 3 fail as in `gate-logs/C4-verify.log`. They fail on the spawn count (`tests/test_session.py:1384`, `:1408`), which is the reported defect, not an import or fixture error. The spy wraps the real `ptyprocess.PtyProcess.spawn`, so the tests run the production path.
- **The tests can fail for the new state too.** Three mutations of `src/nl_shell/session.py` each made the new tests fail: not clearing `_refused` in `close()` (`:705`), dropping `_refused` from the closed test (`:997`), and replacing `_refused` there with `_tracker.degraded`.
- **Not re-run:** the full suite and the rest of `tests/test_session.py`. Reading the live `/proc/sys/dev/tty/legacy_tiocsti` was denied here, so I ran only tests that use a fake file. For the rest I rely on `gate-logs/C4-verify.log` (188 passed) and `gate-logs/T3-suite.log` (7800 passed, 2 skipped).

## Fix

- **Setting values** (`src/nl_shell/session.py:1407`): `1`, an empty file, a non-ASCII byte, `0 1` and `00` all give a degraded session with code `tiocsti` and no pid or baseline. `0\n` starts bash.
- **State changes** (`src/nl_shell/session.py:688`, `:725`): I tried refused → restart refused → restart healthy → close → restart refused → close twice. Each step gave the expected answer: `SessionDegraded` while refused, plain `SessionError` once closed, and a working command after the healthy restart. No reader thread was left.
- **Calls on a session without a process:** `run()` stops at `_raise_if_degraded` before it touches `_proc` (`src/nl_shell/session.py:950`). `interrupt()` returns False because the phase is not RUNNING (`:930`). `take_background_output()` returns `b""`.
- **Callers:** a refused session has no snapshot, so the REPL gives it no execution authority (`src/nl_shell/repl.py:248`) and the agent loop's `live()` is false (`src/nl_shell/repl.py:424`). `src/nl_shell/cli.py:105` closes the session in a `finally`, which is safe here.

## Verdict

- **The round 1 finding is addressed.** `.oss-scanner/threat_model.md:35` and `:173` now describe the refusal before bash starts, a session without a process, and the limit that a later change by root is not seen until a restart. The T2 gate checks only that the file was touched, so I compared the text with the code; they agree.
- **Note, wording only (P3, no rebuild needed):** `docs/design/specs/pty-protocol/v1.md:444` says that after a failed check "nothing below applies until a later restart passes it". Read literally, this also switches off item 5 (`:450`), the `session_restart` log record, for a refused restart. The intent seems to be only the cwd restore and the "not restored" line in item 4. No code is affected today, because that record lands with #121; the wording can be settled there.

<!-- pdca:leaf-complete -->
