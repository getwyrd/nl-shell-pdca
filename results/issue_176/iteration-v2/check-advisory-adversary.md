# Adversarial review: issue 176, iteration 2

- NEEDS-HUMAN [impl] — **A command's text can still be lost with `mirror_dropped` False, in a case no listed limit covers** (`src/nl_shell/session.py:1429`, `:1457`, `:601`; `docs/design/specs/pty-protocol/v1.md:557`). `marked` is inferred only from bash's fds at `E`, but fd 1 being the terminal does not mean the marker arrived in a recognisable form.
  - Failing case: `t=$(declare -f __nls_done | grep -o '7700;[0-9a-f]*'); printf 'before\n'; printf '\033]%s\007' "$t"; stty olcuc; printf 'AFTER\n'`. `OLCUC` makes the PTY upper-case the hex token of the real marker, so `rfind(self.end)` never matches it. If `AFTER` is read once `D` is readable, it is held, taken for the hook's text and dropped. The fds are unchanged, so `marked` is True and the loss is not reported. The forged marker already set `_delimited`, so `_await_output_end` does not degrade the session either.
  - Evidence: a private `openpty` pair with `OLCUC` returned the marker upper-cased. Feeding those bytes to the real `_Output`, with `over=True` and `marked=True`, showed only `before`, with `delimited` True and `mirror_dropped` False. **Not reproduced end to end with bash**: my scenario run was blocked (see below). In a real run the loss depends on `AFTER` being read after `D`.
  - By reading only, the same inference fails if fd 1 is elsewhere when the marker is printed and is restored before `E`, for example by a trap or a `PROMPT_COMMAND` element.
  - Possible fix: decide `marked` from evidence that the real marker was read, or also require the PTY's output flags to match the baseline at `E`. Otherwise set `mirror_dropped`. Add a test, and correct the "Two exceptions" text in §6.2. This is the remaining part of the third finding carried forward from iteration 1.

## Attempted and not refuted

- **Red→green evidence.** I re-ran the green side for 25 selected tests in `tests/test_session_terminal.py`: all passed. I did not re-run the red side. The frozen `gate-logs/C4-verify.log` shows 19 of 186 failing without the fix and 186 passing with it. The end-to-end tests drive the real `Session.run` with a real bash. Two of the 19 (`test_held_text_is_bounded_and_a_cut_is_reported`, `test_the_last_read_of_a_run_stops_at_its_limit`) use names that exist only in the fix, so their red proves nothing about the defect; the other failures carry the proof.
- **256 KiB limit on the last read** (iteration 1, first finding). `src/nl_shell/session.py:1235` now passes the remaining size to each read. By reading, it cannot overshoot, and a test pins it.
- **Hook text shown after a broken control channel** (iteration 1, second finding). `lost` is passed as `over` at `src/nl_shell/session.py:1152`, and the spoiled and closed cases passed in my run.
- **Markers split across reads, and the cut in held text** (`src/nl_shell/session.py:563`). By reading, I found no input that hides the command's text or joins a false marker across the cut.

## Not run

- Auto mode denied my end-to-end script against a live session. Its cases were `stty olcuc`, a trap that restores fd 1 (using `kill -USR1 $$`) and a background job writing at the end of the run. I did not retry it. Those cases have no live result from me.

<!-- pdca:leaf-complete -->
