# Build notes: issue 176, mirror-until-done-record

Line numbers are the target base (`2ea4d5e`, which contains `1e4b52d`) unless marked "new".

## What changed and why

- **`src/nl_shell/session.py:471-533` (`_Output`)**: capture and copy no longer share one end.
  The capture still ends at the first marker. The copy goes on through `_copy_after_marker`
  (new :566): text read while `D` is not readable goes to the terminal at once; text read
  later is held, and shown up to the last marker.
  - Held text is released as soon as a later marker arrives, not only after `E`. The result
    is the same, because everything before *a* later marker is also before the *last* one,
    and the buffer stays small.
  - Markers now go through `_Ownership.mirror` too. The #163 filter removes them, and it then
    parses the stream as a terminal would. Leaving them out would let `ESC ] 0 ; x`, marker,
    `text` swallow `text` as part of the unfinished title string.
  - A marker *before* readline ends the paste (a background job can print it, as it is the
    same all session) no longer blanks the copy. The capture then cannot be delimited and the
    session degrades at `E`, as on `main`.
- **`session.py:1035-1080` (the loop)**: the control channel is checked after the PTY read and
  before the bytes are judged. The work at `E` moved out of `control()` into the loop, so the
  chunk just read is fed before the tail is read.
- **`_read_tail` (new :1208)**: the bounded read after `E`, only with a terminal. It also runs
  when the command's own snapshot degrades the session after `D`.
- **`session_terminal.py:478-480`**: docstring only.
- **Docs**: pty-protocol v1 §1.3 (:231-234), §6.2 (after :533), §6.6 (:618-628) and the test
  list (:677); architecture §8.4 (:158-161); threat model :182 and three Known gaps before
  the entry "The §6 mirror filter keeps sequences…".

## The bound after `E`, and its cost

Read until nothing arrives for 10 ms. After 50 ms, take only what is already there. Read at
most 256 KiB, which is also the cap on held text. I measured 19,000 bytes unread in a PTY on
this kernel, and the kernel's tty buffer limit is 64 KiB, so the command's bytes fit.

Cost, median of 40 runs of `true`: with a terminal 61.9 ms -> 73.4 ms; without a terminal
62.2 -> 62.4 ms. So about 11 ms per command. It cannot be skipped for "ordinary" commands:
nl-shell cannot tell a real marker from a forged one. Stopping at the prompt's own
`ESC [?2004h` was ruled out because a command can print that as well.

The hook's stdin drain normally puts about 50 ms between the command's last output and `E`,
so text arriving after this bound should be rare. It is still possible, and is documented.

Side effect: a background job's bytes that arrive during this read are dropped, as those just
before it already were. Added to the known limit in §6.6.

## Ruled out

- Holding all output until `D`: fails criterion (2).
- A position or a nonce in `D`: changes the records, which is out of scope.
- Hiding text when the session degrades with no `D` read (`<marker>; echo AFTER; exit`): the
  command had not ended, so that text is shown.

## Refuting the test

`engine/scripts/run-verify.sh`: PASS. 178 passed with the fix; 13 of 178 failed with the
production hunks reverted.

- **(a) Genuine red? Yes**, for (1), (2) and (3), each with one and two markers.
  - My first version was hollow. A quoting slip made the helper print a *wrong* marker, so
    (1)-(3) passed without the fix although the gate said PASS.
    `test_the_helper_prints_the_real_marker` now compares it with the session's marker.
  - Mutants of the fix: no tail read -> 4 failures (the first version missed the healthy case,
    because the paste's echo released the gate too early); never hold -> 13 failures; no
    channel check after the PTY read -> 2 failures, from a test added for it.
  - (4) and (5) are guards and pass on `main`, as the brief says.
  - `test_held_text_is_bounded_and_a_cut_is_reported` fails on `main` only because
    `_TAIL_LIMIT` is missing there. It is a bound check, not evidence for the defect.
- **(b) Production path? Yes.** Real bash, `Session.run`, `Terminal` and the filter. Four
  tests wrap `_read_pty` only to delay, reorder or inject bytes; the bound test feeds the
  real `_Output` and `_Ownership`.
- **(c) Fixture includes the fault? Yes.** The commands read the marker with
  `declare -f __nls_done` and print it. The background-job test injects the marker at the
  exact point instead of racing a real job.

The new tests also passed 4 times in a row with twice as many busy loops as CPUs.

## For the human

- **Whole suite here: 5 failed, 8473 passed, 2 skipped.** The 5 are in
  `test_teacher_client.py` and `test_teacher_endpoint.py`. They fail the same way with
  `session.py` at `HEAD`, with `PermissionError` on unix sockets, which this sandbox blocks.
  The T3 gate has to confirm them outside it. That run came before the last test edits;
  production code has not changed since, and the final test file passed in C4.
- **Gap left open, as the brief says:** a printed marker still ends the *capture* early with
  `output_truncated` False. No test pins that as correct; it is now in the threat model.
- The repo has no formatter. Its commit hooks are the secret guard: gitleaks on the patch
  found nothing, but the hook itself was not run. The docs checks (immutability, links, ADR
  index) pass.
- `work/` in the output directory holds scratch files only.
