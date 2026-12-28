# Brief — issue 165 / escape-fd-target-in-degrade-reason

> The Plan artifact (docs 02 §PLAN). Do reads ONLY this file. Line numbers are from `main` @ `91ff99f`.

- **Slug:** escape-fd-target-in-degrade-reason
- **Defect:** When a command redirects one of the shell's own fds, `Session._fds_match` puts the target's file name into the degrade reason unescaped (`src/nl_shell/session.py:1352-1361`, `f" (now {target})"`). A hostile file name carries terminal escapes into `Session.degraded_reason`, `SessionDegraded.reason` and `str(SessionDegraded)`, and from there to whatever prints them. [Issue #165](https://github.com/getwyrd/nl-shell/issues/165).
- **Success criterion:** In `tests/test_session.py`, a real session runs `exec 2>` onto a file whose name holds, in turn: `ESC ]52;c;QUFB BEL`; a newline; a TAB; U+202E; U+2800; and the raw byte `0xff`. Each run degrades with code `outside-check`, and for each of `session.degraded_reason`, the exception's `reason` and `str(exception)`: no character is a control character (C0 including LF and TAB, DEL, C1), a lone surrogate, or one `nl_shell.render.is_hidden` reports. Nothing is silently dropped: each of these characters shows as a visible escape in its place, so the reason for a name with a newline or TAB differs from the reason for the same name without it. The reason still names fd 2 and shows the ordinary part of the file name, and a plain name such as `plain.log` still reads as `plain.log`.
- **Falsifiability:** Red on `main` in the ordinary `.venv` pytest that `C4-verify` runs, with a real bash on a PTY and no VM. Confirmed at Plan: `exec 2>$'x\e]52;c;QUFB\a'` gives a `degraded_reason` holding a raw `\x1b]52;c;QUFB\x07`; a newline, a TAB and U+2800 come through raw too. The test uses existing public API only.
- **Invariant to restore:** The target of a changed shell fd never reaches a degrade reason in a form a terminal acts on, that hides characters, or that breaks the reason onto another line. Sources: threat model, untrusted input 2 "file names" (`.oss-scanner/threat_model.md:68`) and "Output rendering is filtered everywhere" (`:170`); the character policy in `src/nl_shell/render.py`.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Conflicts with:** 172, 173, 176
- **Ordering note:** All four edit `src/nl_shell/session.py`, in different places. There is no dependency. This is the smallest, so it goes first.
- **Surfaces:** data
- **Difficulty:** low
- **Scope:** The file name in the degrade reason for a changed shell fd. / out of scope: showing degrade reasons in the REPL (it prints none today); other reasons, including the paths the caller of `Session` passes in (`tiocsti_path`, `proc_root`), which go into reasons unescaped (`src/nl_shell/session.py:1392-1405`); `CommandResult.output`.
- **Repro instruction:** `Session.start()`, then `session.run("exec 2>$'x\\e]52;c;QUFB\\a'")`; read the raised `SessionDegraded.reason`.
- **External dependencies:** `ptyprocess`, `proc-syscall`, `tiocsti-off`, `ptrace-scope`
- **Test file:** `tests/test_session.py` (extend it; C4 keeps modified `tests/test_*.py` files and reverts only production hunks)
- **Citations expected:** Do must cite path:line on the target branch for every change.
- **Prior-art check (triage cycles):** By path `src/nl_shell/session.py`: the line came with #141 and no later commit changed it. No open PR and no closed unmerged PR touches the file. At Plan the other degrade reasons were read too: those that quote outside text already use `!r` (`src/nl_shell/session.py:1238`, `:1406`; `src/nl_shell/pty_protocol.py:98`, `:112-120`). This is the only raw one whose text comes from outside nl-shell. `tiocsti_path` and paths under `proc_root` are raw as well, but they are set by the code that creates the `Session`, and the shipped CLI uses the defaults.
- **Disposition hint:** likely-fix

**Milestone:** M0 — REPL prototype (assigned by the maintainer, 2026-12-09). **ADRs:** ADR-0014.

## Why the test list is wider than the issue's

The issue suggests `!r` or the render escape function. Alone, each lets something through: Python's `repr` leaves U+2800 as it is, and `render.escape` leaves LF and TAB (`render.VISIBLE`), so a file name could still add a line of its own to the reason. The criterion covers both. The issue said this must land before #78 shows reasons to the user; #78 is closed, and the REPL still prints no reason (`src/nl_shell/repl.py:362`), so nothing is exposed yet.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a draft PR
MAY happen during the cycle. The PR MUST NOT be marked ready before sign-off accepts.

## Plan-review response

Plan-review response: findings 1 and 2 accepted (visible escapes instead of dropped characters, a TAB case, the invariant limited to the changed fd target, the raw caller-supplied paths named).
- Milestone: the brief stands. The triage comment is from 2026-10-22; the maintainer (`eduralph`) put the issue on "M0 — REPL prototype", which is open, on 2026-12-09 (GitHub issue timeline). `notes.json` does not carry the milestone field.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — T2 Shape — Decide whether to document the single-line rule in the threat model — file names and filtered output are already covered, but LF and TAB ordinarily remain visible (`gate-logs/T2-threat-model.log:10`, `.oss-scanner/threat_model.md:69-71`, `.oss-scanner/threat_model.md:160-172`).; T5 Judgment — Add the PTY session’s responsibility for escaping untrusted file names to `docs/design/architecture/05-building-block-view.md:57` — the new requirement at `docs/design/specs/pty-protocol/v1.md:429-431` lacks the same-PR architecture update required by `AGENTS.md:69-71`.. Deferred, not addressed here: 4 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
