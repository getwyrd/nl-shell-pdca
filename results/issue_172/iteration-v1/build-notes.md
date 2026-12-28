# Build notes: issue 172, check TIOCSTI before bash

Old-side line numbers are from the worktree base `692c23b` (`main` @ `91ff99f` plus the
stacked issue_165). `patch.diff` is made against that base.

## What changed

`src/nl_shell/session.py`
- `:715` `_spawn` now calls `_check_tiocsti()` first, before the rcfile folder, the pipe
  and bash exist. If it degrades the session, `_spawn` sets `_refused` and returns.
  `start()` and `restart()` both go through `_spawn`, so one place covers both;
  `restart()` already ends the old bash first (`close()`).
- `:763` the late call is removed.
- `:649`, `:695` new flag `_refused`: open, but no bash was started. `close()` clears it.
- `:914`, `:935` `interrupt()` and `run()` use a shared `_raise_if_closed()`, which raises
  "the session is closed" only if there is no process and the session was not refused.
  A refused session then takes the existing degraded path (`run`) or the
  not-`RUNNING` path (`interrupt` returns False).
- `:1391` the "already degraded, skip" guard in `_check_tiocsti` is removed: the tracker
  is always fresh at that point, so it was dead code.
- `:9`, `:634`, `:670`, `:681`, `:1391` docstrings.

`docs/design/specs/pty-protocol/v1.md` `:33`, `:42-43`, `:258`, `:416`, `:435-438`: the
check comes first, and what a refused session has and does not have. §4.2 says "sends no
records, so it has no baseline and no snapshot", which fits §3 (the first snapshot is the
baseline).

`docs/design/architecture/10-quality-risks-glossary.md:71`: "Degraded mode". The old
wording listed only two causes, so I also added "or another session check fails".

`tests/test_session.py` (before `:1317`): three new test cases, using only existing API.
`test_tiocsti_not_off_starts_degraded` is unchanged and passes.

## Ruled out

- **Testing for degraded before closed in `run()`**: a closed session keeps its degraded
  tracker, so it would raise `SessionDegraded` after `close()`. The brief excludes this.
- **Resetting the tracker in `close()`** instead of a flag: `degraded_reason` and
  `degraded_code` would no longer be readable after a close, a behaviour change nobody
  asked for.
- **Raising from `start()`**: the criterion wants a degraded session that is returned, and
  spec §4.3 needs the reason and a restart.

## Test runs

- C4 (`engine/scripts/run-verify.sh`, with `PDCA_BUNDLE` pointing at my output folder):
  PASS. Green with the fix; without it, 3 of 188 failed, exactly the new cases. After that
  run I only re-wrapped a module docstring and a spec paragraph.
- T3 (`engine/scripts/run-suite.sh`): **red in my sandbox**, 5 failed, 7795 passed, 2
  skipped. All five are in `tests/test_teacher_client.py` and
  `tests/test_teacher_endpoint.py`. With the patch reverted, those two files give the same
  five failures, `PermissionError: [Errno 1] Operation not permitted`: my sandbox appears
  to block Unix sockets. I could not show a fully green suite; the Check gate's T3 run,
  outside this sandbox, has to.
- `docs_links.py` and `adr_index.py`: 0 problems. `gitleaks` on the diff: no leaks. The
  repo has no formatter or linter hook. I did not run the pre-commit hook itself (it acts
  on staged files; I staged nothing).

## Refuting my own test

- **(a) Genuine red? Yes.** With the production hunks reverted, all three cases fail, on
  the spawn count: `spawns == []` found one bash, and after `restart()` the count was 2,
  not 1. The later assertions (closed errors, leaks) are not reached on that red run, so
  the red does not prove each of them separately.
- **(b) Production path? Yes.** The tests drive the real `Session.start`, `restart`, `run`,
  `interrupt` and `close`. The spies on `PtyProcess.spawn` and `_write_all` record and then
  call the real function; the restart test uses a real bash and checks that its pid is gone.
- **(c) Fixture includes the fault? Yes.** The setting file holds `1` or is missing, which
  is the failing condition, and it changes `0` -> `1` -> `0` -> `1` across restarts. The
  file is a stand-in for the kernel setting through the existing `tiocsti_path` parameter;
  no test pushes real input with TIOCSTI. The claim is that no bash exists to receive it.

## For sign-off

- On a kernel that allows TIOCSTI, a session with another start problem now reports only
  `tiocsti` (named in the brief).
- The setting is read once per start. If root changes it later, that is not seen (out of
  scope in the brief).
- `.oss-scanner/threat_model.md` is unchanged: it does not mention TIOCSTI, and no trust
  boundary moves.
