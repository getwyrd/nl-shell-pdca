# Brief — issue 172 / check-tiocsti-before-bash

> The Plan artifact (docs 02 §PLAN). Do reads ONLY this file. Line numbers are from `main` @ `91ff99f`.

- **Slug:** check-tiocsti-before-bash
- **Defect:** `Session._spawn` starts bash, waits for its baseline and its prompt, and only then reads `/proc/sys/dev/tty/legacy_tiocsti` (`src/nl_shell/session.py:730` spawns, `:762` checks). On a kernel that allows TIOCSTI, another process can push input into the waiting shell and have it run before the session is marked degraded. [Issue #172](https://github.com/getwyrd/nl-shell/issues/172).
- **Success criterion:** In `tests/test_session.py`, with `tiocsti_path` pointing at a file holding `1`, and again at a missing file: `Session.start()` returns a degraded session with code `tiocsti` and a reason naming the path; `ptyprocess.PtyProcess.spawn` was never called; `session.pid` is None; `run("echo hello")` raises `SessionDegraded` with code `tiocsti` and writes nothing to a PTY; `interrupt()` returns False, as on any idle session. `restart()` first ends the old bash and then makes the same check before starting a new one: from a healthy session, after the file changes to `1`, the old bash process has exited, nothing is spawned, `pid`, `baseline` and `snapshot` are all None, and `run()` raises `SessionDegraded` with code `tiocsti`; after the file changes back to `0`, the next `restart()` gives a healthy session that runs a command. `close()` on the refused session, called twice, raises nothing, and no pipe or temporary rcfile folder is left behind. After that close, `run()` and `interrupt()` raise plain `SessionError` with "the session is closed", not its subclass `SessionDegraded`.
- **Falsifiability:** Red on `main` in the ordinary `.venv` pytest that `C4-verify` runs. The setting is a fake file, so the host's real value does not matter to the red. Confirmed at Plan: with the file at `1`, `spawn` is called once and the degraded session has a live bash pid and a baseline. The test counts calls on the existing `ptyprocess.PtyProcess.spawn`, so it needs no new API.
- **Invariant to restore:** Nothing that a system setting makes unsafe is reachable before the setting has been checked: a session that must not run commands because of the kernel never has a bash that could read input, at the first start or at any restart. Sources: `AGENTS.md`, "Check before exposure" ("an unsafe terminal setting is refused before bash starts"); pty-protocol v1 §4.2 (`docs/design/specs/pty-protocol/v1.md:415-416`).
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Conflicts with:** 165, 173, 176
- **Ordering note:** All four edit `src/nl_shell/session.py`. There is no dependency. #163 may share this wave: it stays out of `session.py` and edits other paragraphs of the threat model.
- **Surfaces:** data
- **Difficulty:** medium
- **Scope:** The order of session start and restart, and what a session refused this way answers to its callers. In the same patch, state in pty-protocol v1 §4.2 (and `:257-258`) that this check comes before bash is started and that such a session has no process, baseline or snapshot. Make starting bash, "one bash process" and the fresh baseline on restart depend on passing this check where v1 states them without condition (`:33`, `:42-43`, `:431-435`). Add refusal before bash starts to "Degraded mode" in the glossary (`docs/design/architecture/10-quality-risks-glossary.md:71`), which `AGENTS.md` "Docs currency" requires. Update the docstrings that say otherwise (`Session.start` at `src/nl_shell/session.py:667`, `restart` at `:679-681`, `tiocsti_path` in `__init__`). / out of scope: the other start checks, which need a running bash; a setting that root changes after start; `ptrace_scope` (#137); showing the reason or offering a restart in the REPL (#121).
- **Repro instruction:** Write `1` to a temporary file, wrap `ptyprocess.PtyProcess.spawn` with a counter, call `Session.start(tiocsti_path=…)`.
- **External dependencies:** `ptyprocess`, `proc-syscall`, `tiocsti-off`, `ptrace-scope`
- **Test file:** `tests/test_session.py` (extend it; C4 keeps modified `tests/test_*.py` files and reverts only production hunks)
- **Citations expected:** Do must cite path:line on the target branch for every change.
- **Prior-art check (triage cycles):** By path `src/nl_shell/session.py`: the check came with #141 and has always been last. The Codex review of the old PR #154 raised this and it was deferred on purpose. No open PR and no closed unmerged PR touches the file.
- **Disposition hint:** likely-fix

**Milestone:** M0 — REPL prototype. **ADRs:** ADR-0014, ADR-0024. **Threat model:** Critical row "a non-read-only command runs with no confirm".

## Facts Do needs

- A session without a process is new for a degraded session. `Session.run` tests `self._proc is None` before it tests for degraded (`src/nl_shell/session.py:934-936`), so today it would raise `SessionError("the session is closed")`. The criterion wants `SessionDegraded`. A session that was really closed keeps its current error, also when it was degraded before the close: `close()` keeps the degraded tracker (`:690-706`), so testing for degraded first is not enough to tell the two apart.
- `Session.interrupt` has the same `self._proc is None` test (`:913-914`) and would raise "the session is closed" on an open refused session. On `main` a session degraded by TIOCSTI returns False there.
- `baseline` and `snapshot` are None on the refused session. The callers were checked at Plan and already cope: `Repl._assess` gives no execution authority without a snapshot (`src/nl_shell/repl.py:243-246`), `Decision.current` needs one, and the agent loop needs a `pid`.
- `test_tiocsti_not_off_starts_degraded` (`tests/test_session.py:1277`) must still pass unchanged.
- pty-protocol v1 §3 says the first snapshot becomes the baseline, and policy-gate v1 §7.6 says a missing snapshot means degraded, with no command sent. A refused session fits both; word the §4.2 change so that it does not contradict §3.
- pty-protocol v1 §4.3 says the user must be told why and offered a restart. The reason and code must therefore be readable on the refused session as on any other degraded one.
- On a kernel that allows TIOCSTI, a session with another start problem now reports only `tiocsti`.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a draft PR
MAY happen during the cycle. The PR MUST NOT be marked ready before sign-off accepts.

## Plan-review response

Plan-review response: all five findings accepted. Confirmed on `main`: `interrupt()` on a session degraded by TIOCSTI returns False, and `run()` after `close()` raises plain `SessionError`, also when the session was degraded.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — T2 Shape — Require the threat model to describe refusal before Bash starts. Its “one persistent bash” description omits sessions refused without a process, and the repository requires a same-PR security update (`.oss-scanner/threat_model.md:31`, `docs/design/architecture/02-constraints.md:36`, `gate-logs/T2-threat-model.log:10`).. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
