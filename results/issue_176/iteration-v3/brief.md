# Brief — issue 176 / mirror-until-done-record

> The Plan artifact (docs 02 §PLAN). Do reads ONLY this file. Line numbers are from `main` @ `1e4b52d`.

- **Slug:** mirror-until-done-record
- **Defect:** While a command runs, its output is copied to the real terminal only until the end-of-output marker is seen (`src/nl_shell/session.py:498-500`, `:522-528`, `:533-536`). A command can read that marker from the shell's own `__nls_done` function and print it early. Everything it prints afterwards, prompts included, never reaches the user's terminal, while their keystrokes still go to the command. `mirror_dropped` stays False. [Issue #176](https://github.com/getwyrd/nl-shell/issues/176).
- **Success criterion:** In `tests/test_session_terminal.py`, with a real bash and the stand-in terminal, a command reads the marker with `declare -f __nls_done`, prints it, and goes on: (1) text printed after it reaches the stand-in terminal. (2) If the command then asks a question with `read -p` and waits, the question is on the terminal while the command is still waiting, before any answer is typed. (3) The same holds when the marker is printed twice, and when the extra text is read last: the test controls the reads so that the forged marker is consumed, then `D` and `E` are handled while the rest of the PTY is still unread. The extra text then appears on the terminal exactly once, without any text from the prompt hook. (4) For a command that does not print the marker, `CommandResult.output` is byte for byte what it is on `main`. (5) With a user `PROMPT_COMMAND` in `~/.bashrc` that prints a line but not the marker, neither that line nor the shell prompt reaches the terminal, for a command that prints the marker and for one that does not. (6) The session stays healthy and the next command's output is complete. In (1) to (3) `mirror_dropped` is False, since the terminal takes everything.
- **Falsifiability:** Red on `main` in the ordinary `.venv` pytest that `C4-verify` runs, with a real bash on a PTY and no VM. Confirmed at Plan, and again on `1e4b52d` with #163 in, with drafts of (1) and (2): the terminal shows `before` and never `AFTER`; the `read -p` question is not on the screen while the command waits, and the typed answer is still forwarded. The controlled order in (3) is red too: with `Session._read_pty` wrapped to return nothing until `on_record` has seen `E`, the extra text never appears and the session stays healthy. Parts (4) and (5) hold on `main` and guard against overreach.
- **Invariant to restore:** What the user sees of a running command does not depend on what the command prints. All text it writes before its `D` record reaches the real terminal through the §6.2 output filter, or `mirror_dropped` says it did not; a marker alone never ends the window in which the terminal belongs to the command. The guarantee has the two limits listed under "Which bytes are the command's". Sources: ADR-0014 Decision 4 (from sending the command to the done record, nl-shell "mirrors PTY output to the screen"); pty-protocol v1 §6.1 and §6.2 (`docs/design/specs/pty-protocol/v1.md:510`, `:530`); the module's own rule, "Status and completion come only from control-channel records, never from text on the PTY" (`src/nl_shell/session.py:7-8`); threat model, "Completion and exit codes can't be forged by output".
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Conflicts with:** none
- **Ordering note:** No dependency left. #163, #164, #165, #172 and #173, which share `src/nl_shell/session.py`, `src/nl_shell/session_terminal.py` or their tests, are all merged and in the base. #163 filters inside the copy; this one decides which bytes are handed to it. The bytes added here must go through that filter too, and it removes a marker the command prints.
- **Surfaces:** cli
- **Difficulty:** medium
- **Scope:** Which part of a command's PTY output is copied to the real terminal. In the same patch: pty-protocol v1 §6.2 gets the rule and the limits from "Which bytes are the command's"; the marker's definition in §1.3 (`docs/design/specs/pty-protocol/v1.md:231-234`) says that the marker bounds the capture and not the copy; §6.6 (`:618-628`), which bars bytes read after a done record from the screen, allows the command's own last bytes read between `D` and the end of the run; and architecture §8.4 (`docs/design/architecture/08-crosscutting-concepts.md:148-158`) says how far the copy goes, which `AGENTS.md` "Docs currency" requires. The threat model changes in two places (`.oss-scanner/threat_model.md`), worded as under "Threat model": the must-hold entry "Completion and exit codes can't be forged by output" (`:182`), and new Known gaps entries beside the §6 mirror entries (`:561-581`). / out of scope: any change to the records or the rcfile; making the marker unreadable or unforgeable; what the capture keeps after a forged marker (a separate gap, below); filtering the copied bytes (#163); forged fd-3 records (#135); runs without a terminal, whose results must not change.
- **Repro instruction:** With a `Terminal` on an `os.openpty()` pair, run `t=$(declare -f __nls_done | grep -o '7700;[0-9a-f]*'); printf 'before\n'; printf '\033]%s\007' "$t"; printf 'AFTER\n'`.
- **External dependencies:** `ptyprocess`, `proc-syscall`, `tiocsti-off`, `ptrace-scope`
- **Test file:** `tests/test_session_terminal.py` (extend it; C4 keeps modified `tests/test_*.py` files and reverts only production hunks)
- **Citations expected:** Do must cite path:line on the target branch for every change.
- **Prior-art check (triage cycles):** By paths `src/nl_shell/session.py` and `src/nl_shell/session_terminal.py`: the coupling came with #102 (`5998858`); the Codex review of the old PR #157 raised it and it was deferred as a design change. #163, #164, #165, #172 and #173 have since changed these files; none of them changes when the copy ends. No PR is open.
- **Disposition hint:** likely-fix

**Milestone:** M0 — REPL prototype (assigned by the maintainer, 2026-12-09). **ADRs:** ADR-0014. **Threat-model input:** 1 (command output).

## Which bytes are the command's

`D` carries no position in the PTY stream. If `D` is already waiting, the bytes `marker X marker` can mean that the command printed `marker X` before the real marker, or that the prompt hook printed `X marker` after it. nl-shell cannot tell these apart, so the brief sets the rule, and it leans towards showing:

- Text after a marker, read while `D` is not yet readable on the control channel (checked after the PTY read), is the command's and is shown at once.
- Text after a marker, read when `D` is readable, is held. The command has ended, so nobody waits for it. Once the output up to `E` has been read, everything before the **last** marker is shown and everything after it is dropped as the hook's.

This needs no change to the protocol's records. Its two limits go into §6.2:

1. A prompt hook that prints the marker itself gets its text up to that marker shown. That is extra text on the screen before nl-shell's next prompt, not hidden text. Do not pin it in a test.
2. The PTY can deliver bytes slightly after `E` is read. The wait for them must be bounded, so text that arrives later than that can still be lost. Say in the build notes which bound was used and what it costs an ordinary command.

Whether a forged marker itself is copied does not matter; it is not text.

## Threat model

No new input and no moved trust boundary: command output is already input 1. What changes is what the file promises and which limits it admits.

- **Must hold (`:182`):** a command can read the end-of-output marker and print it. That does not end the copy to the real terminal; only the `D` record does, within the limits below. The marker bounds the capture only.
- **Known gaps, new:**
  1. Text the PTY delivers after the bounded wait that follows `E` is not shown, and `mirror_dropped` does not say so. Give the bound that was used.
  2. A prompt hook from `~/.bashrc` that prints the marker itself gets its text up to that marker shown. It is extra text, not hidden text.
  3. A printed marker still ends the capture early, with `output_truncated` False, so the result and the state block can lack output the user saw. This is the gap "A related gap this brief does not close" describes; it exists on `main` and the file does not name it yet.

Do not write that printed text can no longer hide output: the entry "The §6 mirror filter does not stop spoofing" (`:561`) stays true.

## Facts Do needs

- The PTY and the control channel are two descriptors, so arrival order between them says nothing by itself. What is certain is the order in which bash writes: command output, then the real marker, then `D`, then the user's `PROMPT_COMMAND` output, then the snapshot, `E` and the prompt (`RCFILE`, `__nls_done`).
- So if bytes that follow a marker are the prompt hook's, `D` is already readable on the control channel when they are read from the PTY. If `D` is not there, the marker was not the real one.
- The other way round, when `D` is read the PTY may still hold the command's last output and the real marker.
- `_await_output_end` waits only until some marker was seen (`src/nl_shell/session.py:1122-1131`). After a forged one it returns at once, and late output is lost. Case (3) covers that.
- Every byte for the terminal goes through `_Ownership.mirror`, which filters and queues it (`src/nl_shell/session_terminal.py:618-625`). `settle` ends the filter and writes out the queue when the result is built (`:667-691`, called at `src/nl_shell/session.py:1146`), so held text must be handed to `mirror` before that.
- The capture's own rules stay: nothing from the alternate screen, and nothing after a forwarded byte.
- Text without a newline must reach the terminal at once, as it does today (`src/nl_shell/session.py:529-531`). Holding output until `D` would fail case (2).

## A related gap this brief does not close

A forged marker also ends the capture early, with `output_truncated` False (confirmed at Plan, also without a terminal). ADR-0014's Context names this harm ("a forged marker would end capture early"), and the proposed ADR-0030 §3 treats capture loss without a declared truncation as a filter failure. The issue asks only about the terminal copy. Do not write a test that pins the shortened capture as correct, and mention the gap in the build notes.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a draft PR
MAY happen during the cycle. The PR MUST NOT be marked ready before sign-off accepts.

## Plan-review response

Plan-review response: findings 1 to 3 accepted. The ambiguity is real; the brief now sets a rule, bounds the guarantee and needs no protocol change. Case (3) forces the read order, and a draft of it was confirmed red on `main`. The other spec paragraphs and architecture §8.4 are in scope.
- Milestone: the brief stands. The triage comment is from 2026-10-22; the maintainer (`eduralph`) put the issue on "M0 — REPL prototype", which is open, on 2026-12-09 (GitHub issue timeline). `notes.json` does not carry the milestone field.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — T5 Judgment — Enforce the 256 KiB tail limit on the final read. A real PTY supplied 264,000 bytes, consuming 1,856 bytes beyond the documented cutoff that can include background output (`src/nl_shell/session.py:1215`, `src/nl_shell/session.py:1535`, `docs/design/specs/pty-protocol/v1.md:552`).; **Regression: prompt-hook text and the shell prompt reach the terminal for a command that prints no marker, if the control channel breaks before `D` is accepted** (`src/nl_shell/session.py:1130`, `:568`). `feed(chunk, done is not None)` treats "no `D` parsed" as "the command is still running". That is wrong when `control()` has just degraded the tracker or seen EOF: `done` stays None for good, so everything after the *real* marker in that chunk is mirrored at once.; **Command text can still be lost with `mirror_dropped` False, in a case no listed limit covers** (`src/nl_shell/session.py:566-587`, `:1144`). Held text is dropped as the hook's when no later marker arrives, but a command can keep the real marker off the PTY.. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Account for stdout restored by the prompt hook. In three real Bash runs, AFTER disappeared with status 0 and `mirror_dropped=False` because fd 1 at E cannot establish where the earlier marker went (`src/nl_shell/session.py:216`, `src/nl_shell/session.py:1438`, `src/nl_shell/session.py:601`).; T5 Judgment — Enforce the 50 ms cutoff for newly arriving bytes. With delayed reads, the final drain took bytes written at 60 and 90 ms that could belong to background output. The size test extends the deadline to five seconds (`src/nl_shell/session.py:1243`, `tests/test_session_terminal.py:1968`, `docs/design/specs/pty-protocol/v1.md:554`).; **A command's text can still be lost with `mirror_dropped` False, in a case no listed limit covers** (`src/nl_shell/session.py:1429`, `:1457`, `:601`; `docs/design/specs/pty-protocol/v1.md:557`). `marked` is inferred only from bash's fds at `E`, but fd 1 being the terminal does not mean the marker arrived in a recognisable form.. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: The core fix is right, but the brief's invariant ("all text it writes before its `D` record reaches the real terminal, or `mirror_dropped` says it did not") can't be met. `D` carries no position in the PTY stream, so nl-shell has to guess whose the last text is. Three attempts guessed in different ways and each left new holes. Narrow the guarantee in the new brief. Keep (from the iteration 3 patch): - The copy goes on past a printed marker until `D`, with the filter in place, and the held text before the last marker is shown. - The bounded read at the end of the run, and the tests for both. Drop: - The comparison with the first prompt (`_is_prompt`, `_first_prompt`, `_Ownership.shown`). `mirror_dropped` keeps the meaning it has on `main`. Reproduced at sign-off: with `PROMPT_COMMAND='echo in $PWD'`, every command after `cd /` reports a loss though nothing was lost; with a hook that prints `AFTERNOON`, a lost `AFTER` is still silent because it matches the start. List as a known limit in pty-protocol v1 §6.2 and the threat model: - A command that prints the marker and then keeps the real one off the PTY (fd 1 moved, `stty olcuc`) can lose its last text without a report. Reliable detection becomes a separate issue; it probably needs a protocol change. - The third limit on prompt isolation (`D` kept from arriving while the channel stays open) needs an explicit decision in the brief, which allows only two limits now. Fix, each with a test that forces the timing: - Regression: when the prompt hook itself exits bash after the command closed fd 3, the hook's text is shown (`PROMPT_COMMAND='if [[ -n $leave ]]; then echo HOOK-TEXT; exit; fi'`, command `leave=1; printf 'mine\n'; exec 3>&-`, late PTY reads: 3 of 3 runs, never on `main`). An exited bash without `D` does not prove that no hook ran. - Race (adversary, not re-run at sign-off): `_exited()` reads `/proc/<pid>/stat` once, while a dying bash can still be `R`, so the last text before `exit` was lost in 5 of 60 runs under load. The present test sleeps in every read and can't catch it. - Deadline (reviewer, not re-run at sign-off): `_read_tail` does not check the clock between readiness and the read, so it took bytes written at 65 ms despite the 50 ms limit. Decide in the brief: a shell that is stopped (`kill -STOP $$`) loses unread output without a report under load. `main` does this too. Either cover it with the bounded read or list it as a limit.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  The core fix is right, but the brief's invariant ("all text it writes before its `D` record reaches the real terminal, or `mirror_dropped` says it did not") can't be met. `D` carries no position in the PTY stream, so nl-shell has to guess whose the last text is. Three attempts guessed in different ways and each left new holes. Narrow the guarantee in the new brief.

  Keep (from the iteration 3 patch):
  - The copy goes on past a printed marker until `D`, with the filter in place, and the held text before the last marker is shown.
  - The bounded read at the end of the run, and the tests for both.

  Drop:
  - The comparison with the first prompt (`_is_prompt`, `_first_prompt`, `_Ownership.shown`). `mirror_dropped` keeps the meaning it has on `main`. Reproduced at sign-off: with `PROMPT_COMMAND='echo in $PWD'`, every command after `cd /` reports a loss though nothing was lost; with a hook that prints `AFTERNOON`, a lost `AFTER` is still silent because it matches the start.

  List as a known limit in pty-protocol v1 §6.2 and the threat model:
  - A command that prints the marker and then keeps the real one off the PTY (fd 1 moved, `stty olcuc`) can lose its last text without a report. Reliable detection becomes a separate issue; it probably needs a protocol change.
  - The third limit on prompt isolation (`D` kept from arriving while the channel stays open) needs an explicit decision in the brief, which allows only two limits now.

  Fix, each with a test that forces the timing:
  - Regression: when the prompt hook itself exits bash after the command closed fd 3, the hook's text is shown (`PROMPT_COMMAND='if [[ -n $leave ]]; then echo HOOK-TEXT; exit; fi'`, command `leave=1; printf 'mine\n'; exec 3>&-`, late PTY reads: 3 of 3 runs, never on `main`). An exited bash without `D` does not prove that no hook ran.
  - Race (adversary, not re-run at sign-off): `_exited()` reads `/proc/<pid>/stat` once, while a dying bash can still be `R`, so the last text before `exit` was lost in 5 of 60 runs under load. The present test sleeps in every read and can't catch it.
  - Deadline (reviewer, not re-run at sign-off): `_read_tail` does not check the clock between readiness and the read, so it took bytes written at 65 ms despite the 50 ms limit.

  Decide in the brief: a shell that is stopped (`kill -STOP $$`) loses unread output without a report under load. `main` does this too. Either cover it with the bounded read or list it as a limit.
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
