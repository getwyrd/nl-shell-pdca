# Adversarial review: issue 176, mirror-until-done-record

One concrete case breaks the literal wording of criterion (5). I could not refute the red→green evidence.

## Findings

- NEEDS-HUMAN [human] — **Junk on fd 3 without a newline still puts the prompt hook's text on the terminal. `main` hides it.** `src/nl_shell/session.py:1142`, `src/nl_shell/pty_protocol.py:241`.
  - Case: `PROMPT_COMMAND='echo HOOK-TEXT'`, command `printf 'mine\n'; printf 'Z ' >&3`. No forged marker, no background job.
  - Result on the patched tree with a real bash 5.3: the terminal shows `mine\r\nHOOK-TEXT\r\n`. On the base source it shows `mine\r\n`. Both then raise `SessionDegraded` ("'H' arrived out of order").
  - Cause: the junk joins the next record into `Z D 1 0 0`. That is a well-formed record of an unknown type, so it is ignored. `D` is lost, but `command_over` stays False until `H` arrives, and the hook's text read before that is copied at once.
  - `sleep 0.3 & printf 'mine\n'; exec 3>&-` has the same effect: the hook's text, bash's "Bad file descriptor" errors and the prompt are shown. `main` shows none of them.
  - Why a human must decide: the brief contradicts itself. Criterion (5) says the hook's line stays hidden "also when the command closes fd 3 or writes junk to it". Limit 3 accepts extra text whenever a command keeps `D` from arriving. If limit 3 wins, no code change is needed, but criterion (5) is not met as written. The documented limit (`docs/design/specs/pty-protocol/v1.md:571`, `.oss-scanner/threat_model.md:583`) names only the background-job example and "about 1 s later"; the `Z ` case needs no job and degrades as soon as `H` arrives. The leaked text is extra, filtered text, not hidden output.

- **C4's green does not cover that case.** `tests/test_session_terminal.py:2021` tests junk only as `echo junk >&3`, which is newline-terminated and malformed, so the channel counts as broken at once. It also always delays the PTY reads until bash is at its prompt or gone. With reads delayed like that, the `Z ` case passes too; it fails only with normal timing. This is a consequence of the finding above, not a separate item.

- **Minor test gap, no action required.** Changing the second `range(2)` (`src/nl_shell/session.py:1201`, in `_finish_copy`) to `range(1)` fails none of the 61 tests I selected. No selected test has both unread records and a closed channel at the last read. I found no wrong behaviour there.

## Attempted and not refuted

- **Red→green.** `gate-logs/C4-verify.log` shows 30 of 203 failing without the fix and 203 passing with it. I did not re-run the full red leg. I re-ran 39 of the new and related tests on the patched tree and they pass. The end-to-end tests drive the real `Session.run` with a real bash. Several of the 30 red tests call helpers that do not exist on `main` (`_read_tail`, the new `_Output.feed` signature), so they are red by construction; the end-to-end tests for criteria (1) to (4) are red too.
- **Can the tests fail?** I broke the fix in 12 ways (control check after a read, `command_over` on a closed channel, following records after degrading, the capture guard, the hold limit, last versus first marker, the 10/50 ms wait, and others). 11 were caught; the exception is the gap above.
- **Carry-forward, criterion (3) determinism.** The sleep is gone. `tests/test_session_terminal.py:1787` prints `AFTER` only once `FORGED` is on the terminal, and asserts that nothing past `FORGED` was read before `E`.
- **Carry-forward, documentation.** `docs/design/specs/pty-protocol/v1.md` §6.2 and the threat model now say that an intact channel is enough for the hook's text to show when no marker arrives.
- **Load.** 43 selected tests passed 4 times out of 4 with 24 busy loops on 16 CPUs.
- **Other inputs.** An `EXIT` trap with `exit`, unfinished input (`if`, an open quote), and output ending in a lone ESC gave the same terminal text and result as the base source. Malformed junk without a newline (`printf junk >&3`, `printf 'D 1' >&3`) and a complete unknown record (`printf 'Z\n' >&3`) do not leak the hook's text.

<!-- pdca:leaf-complete -->
