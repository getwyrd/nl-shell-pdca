# Brief — issue 176 / mirror-until-done-record

> The Plan artifact (docs 02 §PLAN). Do reads ONLY this file, plus the one patch named under "Starting point". Line numbers are from `main` @ `2ea4d5e`.

- **Slug:** mirror-until-done-record
- **Defect:** While a command runs, its output is copied to the real terminal only until the end-of-output marker is seen (`src/nl_shell/session.py:498-500`, `:522-528`, `:533-536`). A command can read that marker from the shell's own `__nls_done` function and print it early. Everything it prints afterwards, prompts included, never reaches the user's terminal, while their keystrokes still go to the command. The same loop also stops reading as soon as the run ends, so output still unread at that moment is lost when bash exits or is stopped, without any printed marker. [Issue #176](https://github.com/getwyrd/nl-shell/issues/176).
- **Success criterion:** In `tests/test_session_terminal.py`, with a real bash and the stand-in terminal: (1) A command reads the marker with `declare -f __nls_done`, prints it once or twice, and goes on: the text it prints after that reaches the terminal, both text read while it still runs and text printed right before it ends. (2) If it then asks a question with `read -p` and waits, the question is on the terminal before any answer is typed. (3) With the reads controlled so that the forged marker is consumed and `E` is handled while the rest of the PTY is unread, the rest appears exactly once, without text from the prompt hook. (4) A command that prints more than one PTY read holds (`seq 1 3000`) and then runs `exit` or `kill -STOP $$` has all of it on the terminal, with the reads held back until the run is ending. (5) With a `PROMPT_COMMAND` that prints a line, and nothing but the command and `__nls_done` printing the marker (limit 2), neither that line nor the shell prompt reaches the terminal, with and without a forged marker, also when PTY reads are late, when the command closes fd 3 or writes junk to it, and when the hook itself exits bash after the command closed fd 3. (6) For a command that does not print the marker, `CommandResult.output` is byte for byte what it is on `main`, and the last read adds nothing to it, also on a degraded run: with the PTY reads held back until `E` is handled, `printf 'TEXT\n'; PS0=` raises `SessionDegraded` with `result.output == b''`, as on `main`, while `TEXT` is on the terminal. (7) `mirror_dropped` is False in (1) to (3), and for `cd /` with `PROMPT_COMMAND='echo in $PWD'`. (8) After (1) to (3) the session is healthy and the next command's output is complete. (9) The last read keeps to its bounds, as "The last read" says.
- **Falsifiability:** Red on `main` in the pytest that `C4-verify` runs (`.venv-bashwalker-0.3.0`), with a real bash on a PTY and no VM. Checked at Plan on `2ea4d5e`: (1), (2) and (3) fail with the iteration 3 tests; for (4), with reads held until the tracker degrades, `exit` shows none of the 3000 lines and `kill -STOP $$` stops at line 841. (5) to (8) hold on `main` and guard against overreach, except that `TEXT` in (6) is missing from the terminal there; iteration 3 broke three of them (the hook that exits, the `$PWD` hook, and the degraded run in (6), where it returned `TEXT` in `result.output`). (9) tests new code.
- **Invariant to restore:** Text on the PTY does not decide when the terminal stops belonging to the command; only the control channel does. A marker the command prints never ends the copy. What nl-shell reads while the command is running reaches the terminal through the §6.2 filter; for what it reads later, "Which bytes are the command's" is the rule, with its listed limits. This is deliberately not a promise that every byte arrives: `D` has no position in the PTY stream, so that promise can't be kept. Sources: ADR-0014 Decision 4 (`docs/design/adr/0014-pty-session-protocol.md:64`); pty-protocol v1 §6.2 (`docs/design/specs/pty-protocol/v1.md:510`); the module's own rule, "Status and completion come only from control-channel records, never from text on the PTY" (`src/nl_shell/session.py:7-8`).
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Conflicts with:** none
- **Ordering note:** No dependency. #163, #164, #165, #172 and #173, which share these files, are merged and in the base.
- **Surfaces:** cli
- **Difficulty:** medium
- **Scope:** Which part of a command's PTY output is copied to the real terminal, up to and including the end of the run. Docs in the same patch, as `AGENTS.md` "Docs currency" requires, are listed under "Docs". / out of scope: any change to the records or the rcfile; any new meaning of `mirror_dropped`; detecting or reporting text lost to the listed limits (#343); making the marker unreadable or unforgeable; what the capture keeps after a forged marker; the filter (#163); forged fd-3 records (#135); runs without a terminal, which must not change or get slower.
- **Repro instruction:** With a `Terminal` on an `os.openpty()` pair, run `t=$(declare -f __nls_done | grep -o '7700;[0-9a-f]*'); printf 'before\n'; printf '\033]%s\007' "$t"; printf 'AFTER\n'`. The terminal shows `before` and never `AFTER`.
- **External dependencies:** `ptyprocess`, `proc-syscall`, `tiocsti-off`, `ptrace-scope`
- **Test file:** `tests/test_session_terminal.py` (extend it; C4 keeps modified `tests/test_*.py` files and reverts only production hunks)
- **Citations expected:** Do must cite path:line on the target branch for every change.
- **Prior-art check (triage cycles):** By paths `src/nl_shell/session.py` and `src/nl_shell/session_terminal.py`, on GitHub on 2026-12-29: no open PR, and no PR closed unmerged touches a session file. The coupling came with #102; the Codex review of the merged PR #157 raised it and it was deferred there as a design change. #163, #164, #165, #172 and #173 changed these files since; none changes when the copy ends.
- **Disposition hint:** likely-fix

**Milestone:** M0 — REPL prototype. **ADRs:** ADR-0014. **Threat-model input:** 1 (command output).

## Starting point

Three attempts are archived in this bundle. Start from `iteration-v3/patch.diff`, which applies to the base, and change it as follows.

**Keep:** the copy that goes on past a marker, the check of the control channel after each PTY read, the held text, the last read at the end of the run, and their tests.

**Remove, with their tests and docs:**
- `_is_prompt`, `_first_prompt`, `_PROMPT_START` and `_Ownership.shown` (the comparison with the first prompt). They reported losses that did not happen and still missed real ones.
- `_exited` and `no_hook`. See rule 3.
- Every place where `_Output` sets `mirror_dropped`. It keeps the meaning it has on `main`: the terminal did not take the copy.

**Change:** the last read (below), which must not feed the capture as iteration 3's `finish` does, and the end of a run without `D` (rule 4).

## Which bytes are the command's

Bash writes the command's output, the real marker, `D`, the prompt hook's output, then the snapshot, `E` and the prompt. The PTY and the control channel are separate, so after each PTY read nl-shell checks the control channel. The command counts as **over** for that read if `D` is there, or if the channel broke (closed, or a malformed or out-of-order record).

1. Text before the first marker is the command's and is shown at once.
2. Text after a marker, read while the command is not over, is shown at once. Holding it would fail criterion (2).
3. Text after a marker, read when the command is over, is held. At the end of the run, what lies before the **last** marker is shown and the rest is dropped as the hook's. This also holds when bash has exited. At Plan, `marker AFTER` from a command that runs `exit` and `marker HOOK-TEXT` from a hook that runs `exit` after `exec 3>&-` gave the same evidence: the same PTY bytes apart from the text, and a closed channel without `D`. No check can tell them apart, so do not add one.
4. The last read happens at the end of every run with a terminal that returns a result or raises `SessionDegraded`, also when bash is stopped. (A timeout needs none.) Its bytes follow rules 1 to 3, with the control channel checked once more after it. One exception: if `D` was read and no marker came at all, its bytes are dropped, because the command moved fd 1 and they are the prompt.

At most 256 KiB is held; beyond that the newest text is dropped. The command's own bytes come first and fit, since a PTY nobody reads takes about 22 KB.

## The last read

- First take everything that is already waiting, without waiting for more and without a time limit, up to 256 KiB in total. This can't be cut short by the clock: with a cutoff before the first read, an 80 ms pause of nl-shell lost the command's last text (tried at Plan).
- Then wait for more until nothing comes for 10 ms, for at most 50 ms. Check the clock after each such wait and before the read, so that no read starts after the 50 ms.
- The size limit also holds for the last chunk.
- It is for the copy only and never adds to `CommandResult.output`. On a healthy run the capture is complete by then (`_await_output_end`). On a degraded run the capture stays what was read before the session degraded, as on `main`, which skips that wait (`src/nl_shell/session.py:1050-1051`), so the terminal can show more than the result holds.

Tests: a pause between readiness and the first read loses nothing; a pause past the 50 ms in the second phase leaves the late bytes unread; the size limit holds exactly.

It costs each command with a terminal about 10 ms (median for `true` at Plan: 65 ms on `main`, 76 ms with the iteration 3 patch). Do not skip it when a marker was already read: a forged marker looks like the real one, so nl-shell can't know that the real one has been consumed. A background job's bytes that it takes after the last marker are dropped, as `_await_output_end` already does on `main`; those before it are shown (limit 2).

## Limits to document

These are accepted. Limit 4 is narrower than the issue's "Done when" (the extra output reaches the terminal, or `mirror_dropped` is set). For fd 1 moved and `stty olcuc` the iteration 3 sign-off decided that: list it as a limit, keep the `main` meaning of `mirror_dropped`, and leave reliable detection to a separate issue, now [#343](https://github.com/getwyrd/nl-shell/issues/343) (`iteration-v3/SUMMARY.md` §9). A closed fd 3 and `exit` after a forged marker are added by this brief, for the reason in rule 3; the sign-off had asked for a fix of the `exit` case. List them in §6.2 and in the threat model's Known gaps, and do not add code to detect or report them. Do not pin them in tests.

1. Text the PTY delivers after the last read is not shown.
2. If anything prints the marker after the real one and nl-shell reads it before the run ends, everything between the two is shown: the prompt hook's text and a background job's. The hook need not print the marker itself; a job the command left behind can (reproduced at Plan with the iteration 3 patch, which has the same rule). The bytes are the same as when the command forged a marker and its last text is read late, so no rule can tell the two apart. This is extra text, not hidden text, it passes the filter, and it is shown before `run` returns, so never during a confirm.
3. A command can keep `D` from arriving while the channel stays open (fd 3 redirected while a job holds the channel). It then counts as still running, so the hook's text and the prompt are shown until the session degrades, about 1 s later. Extra text again. This follows from the issue: the copy runs until `D`.
4. A command that prints the marker can still hide its own last text if the real marker never follows, because it moved fd 1, set `stty olcuc`, closed fd 3 or ran `exit`. Text read after the command is over is then dropped, and `mirror_dropped` stays False. With `exec >/dev/null` the run still ends in `SessionDegraded`, because fd 1 changed (checked at Plan). Input is no longer forwarded at that point, so no question is hidden from a user who can still answer it.
5. If the command breaks the channel and also moves fd 1, no marker comes at all, and the hook's error output and the prompt can be shown.
6. A printed marker still ends the capture early, with `output_truncated` False, so the result and the state block can lack output the user saw. This exists on `main`; the threat model does not name it yet.

## Docs

- pty-protocol v1 §1.3 (`docs/design/specs/pty-protocol/v1.md:231-234`): the marker bounds the capture, not the copy.
- §6.2 (from `:510`): the rules, the last read and the limits. The sentence about `mirror_dropped` (`:530`) stays as it is.
- §6.6 (`:618-628`): the command's own last bytes, read between `D` and the end of the run, may reach the screen; a background byte taken by the last read is dropped, unless a marker follows it (limit 2). The "MUST NOT reach the screen directly" sentence needs both exceptions.
- Test list (`:676`).
- Architecture §8.4 (`docs/design/architecture/08-crosscutting-concepts.md:151-161`): how far the copy goes, in a sentence or two.
- Threat model (`.oss-scanner/threat_model.md`): the must-hold entry at `:182` says that a printed marker does not end the copy, within the limits; the limits go beside the §6 mirror entries (`:567-588`). "The §6 mirror filter does not stop spoofing" (`:567`) stays true, so do not write that printed text can no longer hide output.

## Facts Do needs

- `main` loses output at `exit` in ordinary use too: under load (64 busy loops), 10 of 30 runs of `x=$(seq 1 3000); echo "$x"; exit` ended early, and 13 of 30 with `kill -STOP $$`. A throwaway prototype of the rules above lost none in 60 runs each.
- That prototype passed the iteration 3 tests, except those for the removed parts and those that call `_Output` or `_read_tail` with the old signatures.
- One PTY read returns about 4 KB, so a test for (4) needs more output than that. For a stopped shell `main` still does one read after it notices.
- Every byte for the terminal goes through `_Ownership.mirror` (`src/nl_shell/session_terminal.py:618-625`). `settle` ends the filter when the result is built (`:667-691`, called at `src/nl_shell/session.py:1146`), so held text must be handed to `mirror` before that.
- The capture's own rules stay: nothing from the alternate screen, and nothing after a forwarded byte.
- Tests must force their timing, as the iteration 3 helpers do, and not depend on load.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a draft PR
MAY happen during the cycle. The PR MUST NOT be marked ready before sign-off accepts.

## Plan-review responses

- Plan-review response: (finding 1, fd 1 moved after a forged marker) The outcome stands. The human accepted it at the iteration 3 sign-off. "Limits to document" now says that it is narrower than the issue, where that was decided, and which cases of limit 4 the sign-off did not cover.
- Plan-review response: (finding 4, `exit` and a stopped shell) Criterion (4) stays. It is a separate way to lose output, but the iteration 3 sign-off kept the last read and asked this brief either to cover the stopped shell with it or to list a limit. Covering it adds no mechanism: the same last read also runs when there is no `D`. The wait on every run comes from the forged marker, not from (4), so splitting (4) out would not remove it.

## Iteration 4 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 3): rebuilding for the implementation-level findings — T5 Judgment — Make criterion 3 deterministic. Delaying the first PTY read by 550 ms let the test pass with `FORGED` and `AFTER` in one read and an empty final read. The 300 ms sleep can therefore mask loss after `E` (tests/test_session_terminal.py:1751–1756, tests/test_session_terminal.py:1779, brief.md:87).; `docs/design/specs/pty-protocol/v1.md:578` and `.oss-scanner/threat_model.md:592` say the hook's error output and the prompt can be shown when the command breaks the channel *and* moves fd 1. An intact channel is enough, and moving fd 1 is not the only trigger. I reproduced both cases on the patched tree with `PROMPT_COMMAND='echo HOOKOUT; echo HOOKERR >&2; sleep 0.1'` and no forged marker:. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v4/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
