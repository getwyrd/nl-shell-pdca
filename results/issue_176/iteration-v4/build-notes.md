# Build notes — issue 176 / mirror-until-done-record (iteration 4)

Line numbers `base:` are `main` @ `2ea4d5e`; `new:` are with `patch.diff` applied.

## What changed

Started from `iteration-v3/patch.diff`, as the brief says.

| Change | Where |
|---|---|
| The copy goes on past a marker. After it, text is shown at once while the command is not over, else held; what lies before a later marker is shown, the rest dropped | `src/nl_shell/session.py` base:471-544, new:483-606 (`_Output.feed`, `_hold`, `finish`) |
| The control channel is checked after each PTY read, before the read is judged; handling of `E` moved out of `control()` so the read is fed first | `session.py` base:1046-1053 and 1075-1081, new:1130-1156 |
| The last read, at every end with a result or `SessionDegraded`, also for a stopped shell; one more control check after it | `session.py` new:1197-1205 (`_finish_copy`), new:1224-1252 (`_read_tail`), constants new:349-359 |
| "Is the command over?" (`command_over`) | `src/nl_shell/pty_protocol.py` base:152-260 |
| Comment/docstring only | `session.py` base:138, 901; `src/nl_shell/session_terminal.py` base:478-480 |
| Spec §1.3, §6.2 (rules, last read, six limits), §6.6 (two exceptions), test list | `docs/design/specs/pty-protocol/v1.md` base:234, 534, 619, 628, 677 |
| Architecture §8.4 | `docs/design/architecture/08-crosscutting-concepts.md` base:160-161 |
| Must-hold entry, the limits, and the #120 entry that the last read also touches | `.oss-scanner/threat_model.md` base:182, 570, 606 |

Removed from iteration 3, with tests and docs: `_is_prompt`, `_first_prompt`, `_PROMPT_START`,
`_Ownership.shown`, `_exited`, `no_hook`, and every place where `_Output` set `mirror_dropped`.
Its comment and the spec sentence are as on `main`.

## Decisions to look at

1. **`pty_protocol.py` is touched, which the brief does not mention.** Rule 4 wants the control
   channel checked once more after the last read. On `main` the tracker ignores everything
   after it degrades. If nl-shell finds bash stopped before it has read `D`, that last check
   would see nothing, and the hook's text would be shown (`PROMPT_COMMAND='…; kill -STOP $$'`).
   The opposite shortcut, "any degrade means over", loses the text of a command that stops
   the shell. So the tracker follows the records on by its own rules, only to answer
   `command_over` (24 added lines). Events, degrade reason and `on_record` are unchanged. Both
   mistakes were tried as mutants (M1, M2 below) and a test fails for each.
2. **The last read uses its own `os.read`, not `_read_pty`.** `_read_pty` degrades the session
   on end-of-file. The last read is for the copy only, so if bash dies in those 10 ms the
   run's result stands and the next run finds out, as on `main`.
3. **When the 256 KiB hold is full, exactly the oldest 256 KiB are kept.** Iteration 3 cut the
   middle out, which could join two unrelated pieces of text.
4. **The check for a record after `E` stays before the last read**, at the point where `main`
   does it, so the longer run does not change which run reports such a record.

Limits are documented, not detected and not pinned in tests, as the brief asks.

## Evidence

- **C4** (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` pointed at this output directory), on the
  final patch: green 202 of 202; red with the production hunks reverted, 29 of 202 failed.
- **T3** (`engine/scripts/run-suite.sh`): 8499 passed, 2 skipped, **5 failed**. The five are in
  `tests/test_teacher_client.py` (3) and `tests/test_teacher_endpoint.py` (2), all from
  `PermissionError` on a Unix socket, which this builder's sandbox refuses. The same five fail on
  the unpatched base here. They should pass in Check's T3, but I could not show that. After
  this run only one paragraph of the spec was re-wrapped.
- **Under load** (64 busy loops, 16 CPUs), `x=$(seq 1 3000); echo "$x"; …`, runs that lost
  output, 40 each, by a throwaway test that is not in the patch:

  | | `main` | patched |
  |---|---|---|
  | `exit` | 27 | 0 |
  | `kill -STOP $$` | 21 | 0 |

- The new tests ran three times under the same load: 53 of 53 passed each time.
- **Cost:** median of 40 runs of `true` with a terminal 63.9 ms on `main`, 73.1 ms patched.
  Without a terminal 65.8 and 63.0 ms, so no slowdown there.
- Threat-model check, docs checks (immutability, links, ADR index) and gitleaks pass. The repo
  has no formatter; its commit hooks are the machine-local-files check and gitleaks.
- Only bash 5.3.9 was available here. 5.1 and 5.2 run in the target's CI.

## Refuting the tests

**(a) Genuine red? Yes.** Reverting the production hunks turns 29 tests red. The behaviour tests
fail on the missing text itself, for example `b'before\r\n' == b'before\r\nAFTER\r\nLAST'`, the
question that never shows, and for (4) nothing at `exit` and a stop at line 825. Some
of the 29 prove less: the unit tests of the last read and of the held text go red because
`_read_tail`, `_TAIL_LIMIT` or the new `feed` argument do not exist on the base. They test new
code (criterion 9).
The plain cases of (5), the no-marker capture test, the `$PWD` hook and the fd 1 test pass on
the base too, as the brief says: they guard against overreach. Mutants show they can fail:

| Mutant | Tests that fail |
|---|---|
| M1 tracker ignores the channel after an outside degrade | hook that stops the shell (2) |
| M2 any degrade counts as over | text after a marker when the shell stops (1) |
| M3 no control check after a PTY read | late reads, broken channel, hook that exits (10) |
| M4 no "`D` but no marker" exception | prompt not shown with fd 1 moved (1) |
| M5 the last read is captured | shown but not captured (1) |
| M6 held text shown at the end | 26, including all plain cases of (5) |

**(b) Production path? Yes.** `Session.run` with a real bash on a PTY and the real `Terminal`; an
`os.openpty()` pair stands in for the user's terminal, as in the rest of the file. The two
`_Output` tests and the last-read tests call the production methods directly.

**(c) Fixture includes the fault? Yes.** The commands read the session's real marker from
`__nls_done` and print it (one test checks that it equals the session's own). Late or held reads,
a pause past the deadline, a closed or spoiled fd 3, a hook that exits or stops bash, and a
stopped shell are all forced, not left to load.

## Criterion to test

| Criterion | Test (`tests/test_session_terminal.py`) |
|---|---|
| 1, 7, 8 | `test_text_after_a_printed_marker_reaches_the_terminal` |
| 2 | `test_a_question_after_a_printed_marker_shows_while_the_command_waits` |
| 3 | `test_text_read_after_the_end_record_reaches_the_terminal`, `test_all_output_read_after_the_end_record_is_shown_without_the_hook` |
| 4 | `test_all_output_is_shown_when_the_shell_exits_or_stops` |
| 5 | `test_the_hook_is_not_shown`, `…_when_the_command_breaks_the_control_channel`, `…_when_it_stops_the_shell` |
| 6 | `test_the_last_read_is_shown_but_not_captured`, `test_a_command_that_prints_no_marker_is_captured_and_shown_as_before` |
| 7 (`cd /`) | `test_a_hook_whose_text_changes_is_no_loss` |
| 9 | `test_a_pause_before_the_last_read_of_a_run_loses_nothing`, `test_the_last_read_of_a_run_…` (3) |
