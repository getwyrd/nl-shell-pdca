# Adversarial review: issue 172

**Result: attempted to refute the evidence, the fix and the verdict; could not.** No NEEDS-HUMAN findings.

**Limit of this review:** I did not re-run any test. My one attempt, `pytest tests/test_session.py -k tiocsti`, was denied by this session's permission rules, and I did not work around that. The statements about red and green below rest on the frozen gate logs; the rest comes from reading the source.

## Evidence

- `tests/test_session.py:1384` and `:1408`: tried to show that the red is accidental. `gate-logs/C4-verify.log` shows exactly the 3 new test cases failing without the fix, at `assert spawns == []` and `assert len(spawns) == 1`. That is the reported defect (bash was started), not an import or setup error. With the fix, 188 of 188 pass. The spy wraps the real `ptyprocess.PtyProcess.spawn`, which production calls at `src/nl_shell/session.py:747`, so this is the production path.
- `tests/test_session.py:1384`: the red leg stops at the first failing assertion, so the log does not show the later ones (`SessionDegraded` rather than `SessionError`, `interrupt()` returning False, the plain "closed" error, the leak checks) going red. By reading, they are not vacuous: without `_refused`, `run()` would raise plain `SessionError` and fail `_refused_with_code`; if `close()` did not reset it, the exact type check in `_assert_closed` would fail. No change needed.

## Fix

- `src/nl_shell/session.py:728`: looked for a way to reach the spawn without the check. `start()` and `restart()` both go through `_spawn`, and the check is its first statement, before the rcfile folder, the pipe and the spawn. `restart()` installs a new tracker first, so an old degrade reason cannot mask the result. A missing or non-ASCII file and an empty value all refuse.
- `src/nl_shell/session.py:997`: looked for a `_refused` flag left stale. `close()` resets it, and `restart()` calls `close()` first. If a refused session is restarted, passes the check and the spawn then raises, it ends closed, not refused.
- `src/nl_shell/session.py:929`: looked for a use of `_proc` while it is None on a refused session. `interrupt()` returns before the write because the phase is DEGRADED, not RUNNING. `run()` raises before it touches the PTY or restarts the reader thread.
- `src/nl_shell/repl.py:249` and `:424`: looked for callers that break on `pid`, `baseline` or `snapshot` being None. Both guard against it, and `src/nl_shell/cli.py:105` only starts and closes the session.

## Verdict and docs

- `docs/design/specs/pty-protocol/v1.md:419`: looked for a contradiction with §3 (the first snapshot is the baseline) or §4.4 (recovery). The new text says a refused session sends no records and has no baseline, and makes recovery depend on the check passing. It matches the code.
- `.oss-scanner/threat_model.md`: T2 is `unverifiable` because this file was not changed. It does not mention TIOCSTI, so the patch leaves no false statement there. The patch adds no input and narrows exposure. I see no required edit; T2 already leaves that decision to sign-off.

<!-- pdca:leaf-complete -->
