fix(session): Treat a lone 0x9b as text in alternate-screen capture

## Summary
**User impact:** What nl-shell records as a command's result can differ from what you saw. Output containing one particular stray byte could make nl-shell record text from a full-screen view that it should leave out, or leave out text that was on your normal screen.

This PR makes nl-shell ignore that byte when deciding whether a full-screen view is open, as a UTF-8 terminal does.

Reported in [#164](https://github.com/getwyrd/nl-shell/issues/164).

## What to look at
The behaviour change is in how `src/nl_shell/session_terminal.py` recognises the sequences that switch screens. To try it by hand in a UTF-8 terminal, have an nl-shell session run this as a single command:

```bash
printf 'MAIN\n\033[?1049hSA\233?1049lLEAK\n'; sleep 2; printf '\033[?1049lBACK\n'
```

`LEAK` should show on the full-screen view during the pause and be absent from the recorded result. `MAIN` and `BACK` should be recorded.

**The trade-off to decide on:** nl-shell now assumes the real terminal decodes UTF-8. On a terminal that acts on the raw byte `0x9b`:

- `9B ?47h` opens the alternate screen while capture continues, which adds untrusted text to an already untrusted result.
- `9B ?47l` closes a screen opened with `ESC [?47h` while capture stays paused, so later normal-screen output is missing from the result.

The spec and the threat model record both. In the threat model they are listed under "Known gaps".

## Root cause
The two patterns that recognise private mode sequences made the `C2` of `C2 9B` optional, so a bare `0x9b` counted as CSI unless it was part of a UTF-8 character. A UTF-8 terminal decodes a bare `0x9b` as U+FFFD, so the capture filter changed its alternate-screen state when the terminal did not. The bare byte was accepted on purpose in 59988582859b1003c8c9cc9467d5ae09257f6fcc; this PR reverses that choice.

## Fix
- Both patterns now require `ESC [` or `C2 9B`.
- `_c1_csi_at` and the context kept between reads are removed. They only decided whether a bare `0x9b` was text.
- pty-protocol v1 §6.2 (a draft, changed in place), architecture §8.4 and the threat model state the UTF-8 assumption.
- One existing expectation in each of two tests asserted the old behaviour and is updated.

## Verification
- **Claim:** A lone `0x9b` neither stops nor resumes capture, including after ASCII, a finished UTF-8 character, `F5` or `C0`, fed whole or byte by byte.
- **Checked:** `src/nl_shell/session_terminal.py:70-75` and `:106-130`.
- **Test:** `test_lone_9b_neither_resumes_nor_stops_capture` (`tests/test_session_terminal.py:248`).

- **Claim:** An unfinished lone-`0x9b` sequence is not held back from the result.
- **Checked:** `src/nl_shell/session_terminal.py:73-84`.
- **Test:** `test_unfinished_lone_9b_sequence_is_not_held_back` (`tests/test_session_terminal.py:264`).

- **Claim:** `C2 9B` still works when split between reads, and `0x9b` inside another character stays text.
- **Checked:** `src/nl_shell/session_terminal.py:70-75`.
- **Test:** `test_utf8_encoded_csi_split_between_reads_sets_and_resets` (`tests/test_session_terminal.py:273`) and `test_utf8_text_is_not_read_as_8_bit_csi_when_split_across_reads` (`:219`). These guard against overreach.

- **Red to green:** with the production change reverted, 17 of the 50 tests in `tests/test_session_terminal.py` fail; with it, all 50 pass. The full suite reported 7810 passed and 2 skipped.
- **Not tested:** that a real terminal ignores a lone `0x9b`. The tests use a PTY pair with no terminal emulator, and the manual steps above have not been run.

Fixes #164
