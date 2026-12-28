# Brief — issue 163 / filter-mirrored-output

> The Plan artifact (docs 02 §PLAN). Do reads ONLY this file. Line numbers are from `main` @ `91ff99f`.

- **Slug:** filter-mirrored-output
- **Defect:** Command output is copied to the user's real terminal byte for byte (`_Ownership.mirror`, `src/nl_shell/session_terminal.py:357-368`). Untrusted output, such as `cat` of a repository file, can write the clipboard (OSC 52), set the title, make the terminal type an answer into the session (terminal queries), or conceal text (SGR 8) that the capture still holds. [Issue #163](https://github.com/getwyrd/nl-shell/issues/163).
- **Success criterion:** In `tests/test_session_terminal.py`, output a real bash prints through `run(…, terminal=…)` reaches the stand-in terminal with everything in the "Removed" list below gone and everything in the "Kept" list unchanged, in each spelling listed. The same holds for the filter fed whole and one byte at a time. `CommandResult.output` is byte for byte what it is on the base this is built on, which already holds #164 (not on `main`, where a lone `0x9b` still switches capture). A prompt without a newline that is not inside an unfinished string still appears at once. The cases under "Limits that must hold" are tested too.
- **Falsifiability:** Red on `main` in the ordinary `.venv` pytest that `C4-verify` runs, with a real bash on a PTY and no VM. Confirmed at Plan: `printf '\033]52;c;QUFB\007\033[8mhide\033[0m \033[31mred\033[0m\n'` arrives at the stand-in terminal unchanged. The end-to-end cases use existing public API and carry the red. Import any new name inside the test body, as the file already does, so the red leg still collects.
- **Invariant to restore:** The copy never sends the real terminal a complete sequence from the "Removed" list, so a command's output cannot write the clipboard, change the title, make the terminal send input back, or conceal text with SGR 8. While the run lasts this holds for the bytes the terminal actually receives, however the output is split, queued or cut; the one limit is a terminal that stalls until the run ends ("Limits that must hold"). It is not a promise that all text is visible: erasing, cursor movement and equal colours can still hide it. Sources: threat model, "Output rendering is filtered everywhere" (`.oss-scanner/threat_model.md:170-172`), the known gap at `:498-503` and the condition at `:518`; High row "output writes the clipboard".
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Depends on:** 164
- **Conflicts with:** 176
- **Ordering note:** #164 settles, in the same file, that a lone `0x9b` is not a control for a UTF-8 terminal, and this builds on that recogniser. #176 changes which bytes are handed to the copy; either order works, but both edit `tests/test_session_terminal.py`. Stay out of `src/nl_shell/session.py`, which #172 edits in the same wave.
- **Surfaces:** cli
- **Difficulty:** medium
- **Scope:** What of a command's output may reach the real terminal. In the same patch: pty-protocol v1 §6.2 gets the rule and the two lists; the threat model's known gap (`:498-503`) and its open condition (`:518`) are updated, and where `:170-172` promises that printed text cannot "spoof nl-shell's own UI", what this filter does not stop (erasing, cursor movement, equal colours) stays listed as an open risk; architecture §8.4 says that full-screen programs run through the filter. / out of scope: showing background output (nothing prints it yet, but the filter must be usable for it, spec §6.6); `:history`; cursor movement and colours used to imitate nl-shell's own screen outside the alternate screen; text hidden by equal foreground and background colours; modes a program leaves switched on; turning on execution in the CLI (#266).
- **Repro instruction:** With a `Terminal` on an `os.openpty()` pair, run the `printf` above and read the pair's master.
- **External dependencies:** `ptyprocess`, `proc-syscall`, `tiocsti-off`, `ptrace-scope`
- **Test file:** `tests/test_session_terminal.py` (extend it; C4 keeps modified `tests/test_*.py` files and reverts only production hunks)
- **Citations expected:** Do must cite path:line on the target branch for every change. The peer for a filter that holds a sequence split across reads is `_AltScreen`, `src/nl_shell/session_terminal.py:123-168`.
- **Prior-art check (triage cycles):** By path `src/nl_shell/session_terminal.py`: #102 (`5998858`) added the unfiltered copy and recorded the gap; nothing filters it since. `src/nl_shell/render.py` escapes text that nl-shell prints itself and would destroy colours here. #78, which this was meant to block, is closed, but the CLI still gives no execution authority (`src/nl_shell/cli.py:119-121`), so the copy is not reachable by users. #266 will make it so and must wait for this. No open PR and no closed unmerged PR touches the file.
- **Disposition hint:** likely-fix

**Milestone:** M0 — REPL prototype. **ADRs:** ADR-0014, ADR-0016. **Threat-model input:** 1 (command output).

## Removed

- Every OSC string, whatever its number (52 clipboard, 0/1/2 title, others), and every DCS, SOS, PM and APC string, whole. Ended by BEL (OSC) or ST.
- Every request the terminal answers: `CSI … c` (plain, `>` and `=`), `CSI … n` (plain and `?`), `CSI … $ p`, `CSI … x`, `CSI > … q`, `CSI ? u`, `CSI … * y`, `ESC Z`, and the ENQ byte `0x05`.
- Window operations `CSI … t` and printing `CSI … i`.
- Concealed text: the SGR parameter 8 is taken out and the others in the sequence stay, so `ESC [0;8;31m` still sets red and the text is visible.

Each counts in the `ESC` form and in the UTF-8 C1 form (`C2 9B`, `C2 9D`, `C2 90`, …). A raw C1 byte that is not part of a UTF-8 character is not a control for a UTF-8 terminal (#164): only that byte is dropped, and what follows it is ordinary text. It never starts or ends a string, so a stray `0x9d` in a Latin-1 file does not swallow the text after it.

## Kept

Everything that is not in the "Removed" list, in particular:

- Ordinary text, UTF-8 included: `Û` (`C3 9B`) and `ћ` (`D1 9B`) hold a C1 byte value and must arrive whole.
- SGR other than conceal. An 8 that belongs to a colour is not conceal: `ESC [38;5;8m`, `ESC [48;5;8m`, `ESC [38:5:8m` and `ESC [38;2;8;8;8m` arrive unchanged.
- The other control bytes programs and prompts rely on: CR, LF, TAB, backspace and BEL (outside a string), and the short escapes `ESC 7`, `ESC 8`, `ESC =`, `ESC >` and `ESC ( 0`.
- The session's sudo prompt, `[nl-shell sudo <hex>] password: `, at once and complete, with the asterisks and backspaces sudo-rs prints for typed characters (ADR-0015 points 2 and 4).
- Cursor movement, erasing, scrolling, and private modes (`CSI ? … h` and `l`), including the alternate screen, mouse and bracketed paste, so `vim`, `less` and `htop` still draw.

## Limits that must hold

- **Long and unterminated strings.** The bound wins over "whole". It is 4096 bytes, counted from the first byte of the introducer to the last byte of the terminator (BEL for OSC, `ESC \` or `C2 9C` for all).
  - Terminator complete at or before byte 4096: the whole string is removed and nothing of it is shown.
  - Otherwise exactly the first 4096 bytes are dropped, and from byte 4097 on the filter is back in ordinary text: the rest is shown, still filtered. So a BEL that is byte 4096 leaves nothing, and a BEL that is byte 4097 arrives as a plain BEL. Test both, for OSC and for DCS (with `ESC \`).
  - CAN, SUB, or an `ESC` not followed by `\` ends the string early. CAN and SUB go with the string; the `ESC` starts a new sequence, filtered as usual.
  - A prompt printed after an unfinished string is part of that string until the bound, so it is not shown, as on a terminal today. Test that text after the bound appears without waiting for the command to end. The cost, readable rubbish from the tail of a long clipboard write or a sixel image, goes into the spec.
- **Cut copies.** `mirror` drops bytes when its 1 MiB queue is full and accepts more once there is room (`:363-367`). A kept sequence cut in the middle there must not join later text into a removed one (`ESC [3` … `6n`). Test this with a terminal that stops reading and then reads again.
- **A sequence only partly written.** The terminal can take the first bytes of a kept sequence and then stop reading. If it reads again during the run, the rest of that sequence comes next, or nothing that could complete it into a removed one. If it stalls until the end of the run, `settle` gives up after at most 1 s (§6.2) and the start of one kept sequence stays on the terminal; nl-shell cannot take it back. Then `mirror_dropped` is True, what the terminal received is a prefix of the filtered copy, and no removed sequence was completed. Test this with a forced short write inside a kept sequence, followed by a stall through teardown, and write the leftover into §6.2 and the threat model as a known limit.
- **End of a run.** A sequence the command itself left unfinished at the end does not reach the terminal, where it would swallow the start of nl-shell's own next line, and does not carry over into the next command.
- **`mirror_dropped`** keeps its meaning: the terminal did not take the bytes. Removing a sequence does not set it.
- Existing tests that compare the screen with raw bytes may change only for sequences in the "Removed" list.

## Limits from the design documents

- ADR-0014 Decision 4 and architecture §8.4 promise that `vim`, `less` and `htop` need no special mode. The filter must not detect programs or switch itself off on the alternate screen; the threat model says full-screen programs keep their sequences "but not those" (`:170-172`).
- The capture stays raw. ADR-0030 (proposed) removes control sequences from captured text itself, at a later boundary, and says it does not change what the terminal shows. The two filters stay separate.

## Known cost to write down

Programs that ask the terminal a question get no answer: `vim` falls back to its defaults, and tools that wait for a cursor position report may pause or draw in the wrong place. The threat model already requires this (`:518`, "OSC 52, terminal queries"). OSC 8 links lose the link and keep their text.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a draft PR
MAY happen during the cycle. The PR MUST NOT be marked ready before sign-off accepts.

## Plan-review response

Plan-review response: all four findings accepted.
- "Hide text" is narrowed to the listed controls and SGR 8, and the UI-spoofing risk stays in the threat model.
- The string bound is now a number with exact expected bytes. 4096 is a Plan choice, the same as `_HOLD_LIMIT` in `src/nl_shell/session_terminal.py:76`; a larger bound hides more output behind an unfinished string.
- The partly written sequence is specified, with its limit. Confirmed on `main`: a stalled terminal keeps what it took, and `mirror_dropped` is True.
- The capture is compared with the base that holds #164. While checking this, the raw C1 rule was made to agree with #164.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — T5 Judgment — Add the missing UTF-8 C1 variants to the shared test cases — printing, private status and several other requests have only ESC coverage, so regressions in the second spelling could pass both test paths (`brief.md:7`, `brief.md:33`, `tests/test_session_terminal.py:1008–1023`, `tests/test_session_terminal.py:1123`).. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — T5 Judgment — Preserve the carriage return inside the OSC introducer and correct the expected bytes — losing it changes the column where the following text appears, contrary to §6.2’s rule for controls inside escapes (`src/nl_shell/session_terminal.py:369–372`, `tests/test_session_terminal.py:1085`, `docs/design/specs/pty-protocol/v1.md:517–522`).. Deferred, not addressed here: 11 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: The filter design is right, but its list has gaps, reproduced on the patched filter at sign-off. Close them and keep the rest of the patch. - Always remove DECCARA (`CSI … $ r`) and DECRARA (`CSI … $ t`), whatever their parameters: xterm's ctlseqs documents attribute 8 (conceal) for both. The existing `t` entry does not match `$t`. - Always remove XTTITLEPOS (`CSI # S`): xterm answers it. - Take private mode 2048 (in-band resize reports) out of `CSI ? … h`: terminals that have it may answer at once. Keep any other modes in the same sequence, and drop the sequence if none is left. This overrides the brief's "Kept" entry for private modes, for 2048 only. - Add all of these to the pty-protocol v1 §6.2 lists and to the tests, in the `ESC` and the UTF-8 C1 spelling, including 2048 combined with another mode. - Keep `CSI ? 1004 h`, the mouse modes and `CSI ? … c`, but name them as known limits in §6.2 and the threat model: they can make some terminals send input (1004 and mouse on a later user action; `CSI ? … c` perhaps on `st`, not tested). - Correct the §6.2 stall limit: if the queue overflowed earlier in the run, the terminal holds a prefix of what was queued, not of the whole filtered copy. - Check that the threat model's statement that #78's terminal-query condition "is met" is true after these changes. - Accepted, leave as they are: the `58;5;n` to `58:5:n` rewrite, dropping SGR parameters over 999, and removing `ESC k` titles and the other extra requests §6.2 lists.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  The filter design is right, but its list has gaps, reproduced on the patched filter at sign-off. Close them and keep the rest of the patch.
  - Always remove DECCARA (`CSI … $ r`) and DECRARA (`CSI … $ t`), whatever their parameters: xterm's ctlseqs documents attribute 8 (conceal) for both. The existing `t` entry does not match `$t`.
  - Always remove XTTITLEPOS (`CSI # S`): xterm answers it.
  - Take private mode 2048 (in-band resize reports) out of `CSI ? … h`: terminals that have it may answer at once. Keep any other modes in the same sequence, and drop the sequence if none is left. This overrides the brief's "Kept" entry for private modes, for 2048 only.
  - Add all of these to the pty-protocol v1 §6.2 lists and to the tests, in the `ESC` and the UTF-8 C1 spelling, including 2048 combined with another mode.
  - Keep `CSI ? 1004 h`, the mouse modes and `CSI ? … c`, but name them as known limits in §6.2 and the threat model: they can make some terminals send input (1004 and mouse on a later user action; `CSI ? … c` perhaps on `st`, not tested).
  - Correct the §6.2 stall limit: if the queue overflowed earlier in the run, the terminal holds a prefix of what was queued, not of the whole filtered copy.
  - Check that the threat model's statement that #78's terminal-query condition "is met" is true after these changes.
  - Accepted, leave as they are: the `58;5;n` to `58:5:n` rewrite, dropping SGR parameters over 999, and removing `ESC k` titles and the other extra requests §6.2 lists.
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
