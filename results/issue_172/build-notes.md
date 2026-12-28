# Build notes: issue 172, check TIOCSTI before bash (iteration 2)

Old-side line numbers are from the worktree base `692c23b` (`main` @ `91ff99f` plus the
stacked issue_165). `patch.diff` is made against that base.

## What this iteration changes

Iteration 1 was sent back for one build item: the threat model did not describe refusal
before bash starts. `.oss-scanner/threat_model.md` now does, in two places:

- after `:34`, the "PTY session" description: when the check is made, and that a refused
  session has no bash and refuses every command;
- before `:169`, a new "What must hold" property: no bash is started while the kernel
  allows TIOCSTI. It also states the limit: the file is read once per start or restart, so
  a setting that root changes while bash runs is not seen until the next restart.

My first notes said the file needed no change because it did not mention TIOCSTI. That was
wrong: `docs/design/architecture/02-constraints.md:36` requires the update for a
security-relevant change.

The code, tests, spec and glossary are the same as in iteration 1; no finding was raised
against them for this rebuild. I did not open `deferred-findings.json`: those findings are
held for you.

## The fix (unchanged)

`src/nl_shell/session.py`
- `:715` `_spawn` calls `_check_tiocsti()` first, before the rcfile folder, the pipe and
  bash exist. If it degrades the session, `_spawn` sets `_refused` and returns. `start()`
  (`:674`) and `restart()` (`:686`) both go through `_spawn`, so one place covers both;
  `restart()` already ends the old bash first (`close()`).
- `:763` the late call is removed.
- `:649`, `:695` new flag `_refused`: open, but no bash was started. `close()` clears it.
- `:914`, `:935` `interrupt()` and `run()` use a shared `_raise_if_closed()`, which raises
  "the session is closed" only if there is no process and the session was not refused.
- `:1393` the "already degraded, skip" guard in `_check_tiocsti` is removed: the tracker is
  always fresh at that point, so it was dead code.
- `:9`, `:634`, `:670`, `:681`, `:1391` docstrings.

`docs/design/specs/pty-protocol/v1.md` `:33`, `:42-43`, `:258`, `:416`, `:435-438`: the
check comes first, and what a refused session has and does not have.

`docs/design/architecture/10-quality-risks-glossary.md:71`: "Degraded mode". The old wording
listed only two causes, so I also added "or another session check fails".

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
- **Also editing `docs/design/architecture/05-building-block-view.md:57`** ("One persistent
  bash …"): it is outside the brief's scope list. It is a one-clause edit if you want it.

## Test runs

- C4 (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` pointing at my output folder), on the
  final patch: PASS. 188 of 188 with the fix; without it 3 failed, exactly the new cases.
- T3 (`engine/scripts/run-suite.sh`), on the final patch: **red in my sandbox**, 5 failed,
  7795 passed, 2 skipped. The five are in `tests/test_teacher_client.py` and
  `tests/test_teacher_endpoint.py`, which this patch does not touch; the log shows
  `PermissionError: [Errno 1] Operation not permitted` (my sandbox appears to block Unix
  sockets). They are the same
  count and files as in iteration 1, where they also failed with the patch reverted, and
  where the Check gate's own T3 run passed. I did not repeat the reverted run this time. I
  could not show a green suite myself; the Check gate's T3 run has to.
- The host docs checks (immutability, links, ADR index, their unit tests): 0 problems.
  `gitleaks` on the diff: no leaks. The repo has no formatter or linter hook. I did not run
  the pre-commit hook itself (it acts on staged files; I staged nothing).

## Refuting my own test

- **(a) Genuine red? Yes.** With the production change reverted, all three cases fail on
  the spawn count: bash was started once where none was expected, and after `restart()` the
  count was 2, not 1. That red stops at the first failing assertion, so I also broke the fix
  on purpose, twice, through the same gate script:
  - `_raise_if_closed` ignoring `_refused`: 5 tests fail, `run()` says "the session is
    closed" on the open refused session;
  - `close()` not clearing `_refused`: the 3 new tests fail, `run()` says "degraded" after
    the close.

  Not shown red separately: the leak checks (descriptors, rcfile folder) and
  `interrupt()` returning False.
- **(b) Production path? Yes.** The tests drive the real `Session.start`, `restart`, `run`,
  `interrupt` and `close`. The spies on `PtyProcess.spawn` and `_write_all` record and then
  call the real function; the restart test uses a real bash and checks that its pid is gone.
- **(c) Fixture includes the fault? Yes.** The setting file holds `1` or is missing, which is
  the failing condition, and it changes `0` -> `1` -> `0` -> `1` across restarts. The file
  stands in for the kernel setting through the existing `tiocsti_path` parameter; no test
  pushes real input with TIOCSTI. The claim is that no bash exists to receive it.

## For sign-off

- On a kernel that allows TIOCSTI, a session with another start problem now reports only
  `tiocsti` (named in the brief).
