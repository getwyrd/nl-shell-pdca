# Build notes — issue 176 / mirror-until-done-record (iteration 5)

Line numbers `base:` are `main` @ `2ea4d5e`; `new:` are with `patch.diff` applied.

## What this iteration changed

It starts from `iteration-v4/patch.diff`. The production code is the same as there except for
two comments (`src/nl_shell/session.py` new:357 and new:589). The rest is tests and docs.

1. **Criterion 3 no longer depends on timing (T5 finding).** I reproduced the finding first:
   with a 550 ms pause before the first read, all four cases passed although the last read
   never held `AFTER`. Now bash waits at a FIFO (`gate`, `tests/test_session_terminal.py`
   new:1675) and prints `AFTER` only once `FORGED` is on the terminal. The test also asserts
   that nothing after `FORGED` was read before `E` (new:1787). With the last read removed it
   fails, with and without that pause.
2. **The missing-marker limit is worded correctly (adversary finding).** I measured the cases on
   the patch and on `main`. With an intact channel, `exec >/dev/null` shows the hook's error
   output, and also the prompt if nl-shell reads late. `stty olcuc` shows all of the hook's text
   and the prompt. `main` prints the same in the cases I ran on both. Corrected in the spec
   (new:537-586, §6.6 new:672-676), the threat model (new:574-600, 636-639) and the code comment.
3. **The same measurement showed one more loss, now documented.** After `exec >/dev/null`, the
   command's own last error output is dropped if only the last read gets it. No forged marker
   is needed. This follows from the brief's exception in rule 4, and `main` loses it too.

Two things the findings did not ask for:

- **Other tests relied on a sleep too, so I fixed them the same way:** criterion 1 (new:1716),
  the two stopped-shell tests (new:1932, 1947) and the "late read" helper (new:1989), which now
  waits until bash is back at its prompt or gone.
- **The test for criterion 4 could hang on a busy machine.** It failed in 2 of 3 runs under load
  with `SessionTimeout`. The test caused this, not the fix: it left all 17 KB unread, and I
  measured that a writer can stall from about 15.4 KB on when nobody reads. It now reads the
  first 8 to 12 KB as usual and holds back the rest (new:1866, 1890).
  Consequence: on `main` it now shows output up to line 1530 (`exit`) and 2220 (stop), not
  nothing and 841 as the brief says.

New test: `test_the_hook_is_not_shown_when_the_command_ends_during_the_last_read` (new:1960). It
covers the control check after the last read (rule 4), which no test caught before.

## The whole patch

| Change | Where |
|---|---|
| The copy goes on past a marker; text after one is shown at once while the command is not over, else held | `src/nl_shell/session.py` base:471-544, new:483-606 |
| Control channel checked after each PTY read; `E` is handled after that read is fed | `session.py` base:1046-1053 and 1075-1081, new:1130-1156 |
| The last read at every end with a result or `SessionDegraded`, and one more control check | `session.py` new:349-358, 1197-1204, 1224-1251 |
| "Is the command over?" (`command_over`, `_watch`) | `src/nl_shell/pty_protocol.py` base:152-260, new:152-283 |
| Comments and docstrings | `session.py` base:138, 901; `src/nl_shell/session_terminal.py` base:478-480 |
| Spec §1.3, §6.2, §6.6, test list | `docs/design/specs/pty-protocol/v1.md` base:234, 534, 619, 628, 677 |
| Architecture §8.4 | `docs/design/architecture/08-crosscutting-concepts.md` base:160-161 |
| Threat model: must-hold entry, limits, #120 entry | `.oss-scanner/threat_model.md` base:182, 570, 606 |

Decisions kept from iteration 4, worth a look at sign-off:

- **`pty_protocol.py` is touched, which the brief does not mention** (24 added lines). On `main`
  the tracker ignores all records once the session degrades. The check after the last read would
  then see nothing if nl-shell finds bash stopped before it read `D`, and the hook's text would
  be shown. The shorter rule "any degrade means over" loses the text of a command that stops the
  shell. Mutants M1 and M2 below are these two versions. Events and degrade reasons are unchanged.
- **The last read uses its own `os.read`.** `_read_pty` degrades the session on end-of-file, but
  this read is for the copy only.

## Evidence

- **C4** (`engine/scripts/run-verify.sh`), final patch: 203 of 203 green; 30 of 203 red with the
  production hunks reverted.
- **T3** (`engine/scripts/run-suite.sh`), final patch: 8500 passed, 2 skipped, **5 failed**. All
  five are in `tests/test_teacher_client.py` and `tests/test_teacher_endpoint.py`, with
  `PermissionError` on a Unix socket, which this builder's sandbox refuses. The same five fail
  here on the unpatched base. They should pass in Check's T3; I could not show that.
- **Under load** (64 busy loops, 16 CPUs): the new tests passed 6 of 6 times after the fix to
  criterion 4's test. Runs that lost output, 40 each, by a throwaway test:

  | | `main` | patched |
  |---|---|---|
  | `x=$(seq 1 3000); echo "$x"; exit` | 20 | 0 |
  | the same with `kill -STOP $$` | 22 | 0 |
  | `seq 1 3000; exit`, reads held | 40 | 0 |
  | the same with `kill -STOP $$` | 40 | 0 |

- Threat-model check, docs checks (tests, immutability, links, ADR index) and gitleaks on every
  changed file pass. The repo has no formatter.
- Not measured again: the cost per command. Iteration 4 measured 63.9 ms on `main` and 73.1 ms
  patched (median, `true`, with a terminal), and no slowdown without one.
- Only bash 5.3.9 was available here. 5.1 and 5.2 run in the target's CI.

## Refuting the tests

**(a) Genuine red? Yes.** 30 tests fail with the fix reverted. Those for (1) to (4) fail on the
missing text or question itself, for example `b'before\r\n'` instead of
`b'before\r\nFORGED\r\nAFTER\r\n'`. Eight others go red only because they use names the patch
adds: the tests of the last read and of held text (criterion 9) and the new test above. The plain
cases of (5) and the overreach guards for (6) and (7) pass on `main`, as the brief says. Mutants
show that the tests can fail (run on the 48 new and related tests):

| Mutant | Tests that fail |
|---|---|
| M1 tracker ignores the channel after an outside degrade | 3 |
| M2 any degrade counts as over | 1 |
| M3 no control check after a PTY read | 10 (9 after the late-read helper changed) |
| M4 no "`D` but no marker" exception | 1 |
| M5 the last read is captured | 1 |
| M6 held text shown at the end | 32 |
| M7 no control check after the last read | 1 (none in iteration 4) |
| M8 no last read | 8, also with the 550 ms pause |

**(b) Production path? Yes.** `Session.run` with a real bash on a PTY and the real `Terminal`; an
`os.openpty()` pair stands in for the user's terminal, as in the rest of the file. The unit tests
call the production `_Output` and `_read_tail` directly.

**(c) Fixture includes the fault? Yes.** The commands read the session's real marker from
`__nls_done` and print it. Held and late reads, a pause past the deadline, a closed or spoiled
fd 3, a hook that exits or stops bash, and a stopped shell are all forced.

## Criterion to test

| Criterion | Test |
|---|---|
| 1, 7, 8 | `test_text_after_a_printed_marker_reaches_the_terminal` |
| 2 | `test_a_question_after_a_printed_marker_shows_while_the_command_waits` |
| 3 | `test_text_read_after_the_end_record_reaches_the_terminal`, `test_all_output_read_after_the_end_record_is_shown_without_the_hook` |
| 4 | `test_all_output_is_shown_when_the_shell_exits_or_stops` |
| 5 | `test_the_hook_is_not_shown` and its variants (`…_breaks_the_control_channel`, `…_stops_the_shell`, `…_ends_during_the_last_read`) |
| 6 | `test_the_last_read_is_shown_but_not_captured`, `test_a_command_that_prints_no_marker_is_captured_and_shown_as_before` |
| 7 (`cd /`) | `test_a_hook_whose_text_changes_is_no_loss` |
| 9 | `test_a_pause_before_the_last_read_of_a_run_loses_nothing`, `test_the_last_read_of_a_run_…` (3) |
