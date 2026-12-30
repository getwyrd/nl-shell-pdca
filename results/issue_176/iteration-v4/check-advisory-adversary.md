# Adversary: issue 176 (mirror-until-done-record)

**Could not refute the fix.** One documentation inaccuracy needs a change. The other bullets are notes.

## Finding

- NEEDS-HUMAN [impl] — `docs/design/specs/pty-protocol/v1.md:578` and `.oss-scanner/threat_model.md:592` say the hook's error output and the prompt can be shown when the command breaks the channel *and* moves fd 1. An intact channel is enough, and moving fd 1 is not the only trigger. I reproduced both cases on the patched tree with `PROMPT_COMMAND='echo HOOKOUT; echo HOOKERR >&2; sleep 0.1'` and no forged marker:
  - `exec >/dev/null` puts `HOOKERR` on the terminal.
  - `stty olcuc; echo hi` puts `HI`, `HOOKOUT`, `HOOKERR` and the prompt `$ ` on the terminal.

  Cause: until a marker is seen, `src/nl_shell/session.py:549` copies text even when `over` is true. The exception for a missing marker (`src/nl_shell/session.py:582`) covers only the last read. The base prints the same bytes, so this is not a regression and the code follows the brief's rule 1. The fix is wording: say that whenever no real marker arrives (fd 1 moved, or `stty olcuc`), hook text read before the last read is shown, and with `olcuc` the prompt too. `docs/design/specs/pty-protocol/v1.md:558` also wrongly gives "the command moved fd 1" as the only reason for a missing marker. Low severity (P3): extra text, not hidden text.

## Notes (no action required)

- `tests/test_session_terminal.py:1825` (`test_the_prompt_is_not_shown_when_the_real_marker_is_missing`) claims more than it shows. It passes because the PTY reads are held until `E`. With normal timing, the same command and a similar stderr hook do show the hook's text (see above). It does pin the last-read exception: removing that exception turns it red.
- `src/nl_shell/session.py:1201`: no test covers the control-channel check after the last read, which the brief's rule 4 requires. With `range(2)` changed to `range(0)`, all 202 tests in `tests/test_session_terminal.py` still pass. I found no real command that needs the check, because the check in the main loop normally gets there first. This is a coverage gap, not a shown defect.
- The C4 count of 29 red tests overstates the behavioural evidence. The tests that call `_read_tail` or the new `_Output.feed`/`finish` signatures (from `tests/test_session_terminal.py`, "the text held after a marker, and the last read of a run") fail on the base because that API does not exist there. The brief says criterion (9) tests new code. The tests for (1) to (4) drive `Session.run` with a real bash and are red for the right reason.

## Attempted to refute, could not

- **Evidence.** I re-ran 42 selected tests from the changed file on the patched tree: all green. I did not re-run the bundle's red leg; `gate-logs/C4-verify.log` shows it (29 failed, 173 passed). My own probe agrees: under CPU load, forged marker plus `seq 1 2000` plus a printing hook lost all output in 25 of 25 runs on the base and 0 of 25 on the patch. The 25 plain runs were exact on both.
- **Races under load** (two busy loops per CPU, 12 runs each, patched tree). `seq 1 3000; exit`, `seq 1 3000; kill -STOP $$`, and a forged marker before and after `seq 1 3000` followed by `LAST` were byte-exact. A forged marker with `exec 3>&-`, and junk on fd 3, never leaked the hook or the prompt.
- **Weak tests.** These mutants were all caught: no control check after a PTY read, only one check instead of two, no missing-marker exception, last read fed to the capture, no `_watch` (`src/nl_shell/pty_protocol.py`), no quiet wait. Two survived: the check after the last read (above), and leaving `_pending` out of the marker search in `finish`. The second ran only against the 42 selected tests.
- **Code reading.** I looked for a break in marker splitting, the hold limit, a marker before readline's end of the paste, moving the `E` handling out of `control()`, and runs without a terminal. I found none.

The test runs used the host's bash 5.3.9 and Python 3.14.4, not the gate's `.venv-bashwalker-0.3.0`.

<!-- pdca:leaf-complete -->
