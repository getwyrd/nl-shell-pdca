# Adversarial review: issue 176

Two refutations reproduced against real bash 5.3.9. Both runs delay `Session._read_pty` by 0.15 s, the same injection the patch's own test uses (`tests/test_session_terminal.py:1800`). Neither showed up without the delay, so these are races, not everyday failures.

- NEEDS-HUMAN [impl] — **Regression: prompt-hook text and the shell prompt reach the terminal for a command that prints no marker, if the control channel breaks before `D` is accepted** (`src/nl_shell/session.py:1130`, `:568`). `feed(chunk, done is not None)` treats "no `D` parsed" as "the command is still running". That is wrong when `control()` has just degraded the tracker or seen EOF: `done` stays None for good, so everything after the *real* marker in that chunk is mirrored at once.
  - Setup: `~/.bashrc` has `PROMPT_COMMAND='echo HOOK-TEXT'`.
  - `printf 'mine\n'; echo junk >&3`: the base shows `mine`; the patch shows `mine`, `HOOK-TEXT`, `ESC[?2004h$ `.
  - `printf 'mine\n'; exec 3>&-`: the base shows `mine`; the patch also shows `HOOK-TEXT`, repeated `bash: 3: Bad file descriptor` lines and the prompt.
  - This breaks success criterion (5) and the statement in `docs/design/specs/pty-protocol/v1.md` §6.2 that what follows the last marker is dropped. It is not among the listed limits. The late-read test covers only healthy sessions.
  - Suggested fix: once the tracker is degraded or the channel is closed, treat the chunk as "D may have been written" (hold it, show only up to the last marker). Add the `>&3` and `3>&-` cases to the late-read test.
- NEEDS-HUMAN [impl] — **Command text can still be lost with `mirror_dropped` False, in a case no listed limit covers** (`src/nl_shell/session.py:566-587`, `:1144`). Held text is dropped as the hook's when no later marker arrives, but a command can keep the real marker off the PTY.
  - Case: print the marker, then `exec >/dev/null; printf 'AFTER\n' >&2`. With late reads the terminal shows nothing in 4 of 4 runs, and the result carried by `SessionDegraded` has `mirror_dropped` False. Without the delay `AFTER` is shown.
  - The bytes were read in time, so the "delivered after the last bounded read" limit in §6.2 and in `.oss-scanner/threat_model.md` does not describe this. The session does degrade (fd 1 changed), which limits the harm.
  - Suggested fix: set `mirror_dropped` when held text is discarded and the session degraded on the fd check, or list the case as a limit in both files.

Attempted and could not refute:

- **Red to green.** The frozen log shows 13 of 178 failing without the production change and 178 passing with it. I re-ran the 26 tests selected by `marker or end_record or hook or held` on the patched target: all pass. On the base, my own probe also loses text printed after a forged marker. The tests drive the real `Session.run` with a real bash. One of the 13 reds, `test_held_text_is_bounded_and_a_cut_is_reported`, is only an `AttributeError` on the new `_TAIL_LIMIT`, so it proves nothing about the defect; the other 12 do not depend on it.
- **Markers split across reads**, including a real marker split across the moment `D` becomes readable: by reading the code, the fragment is dropped or matched correctly.
- **`exit` with late reads:** same terminal output as the base.
- **Handling `D` before feeding the chunk:** `_Ownership.stop` ends only input forwarding, so the copy and the capture are unaffected.
- **Cost of the last read:** about 73 ms per `true` command against 62 ms on the base, one run of 40 commands each. This fits the documented 10 ms quiet wait.

I did not re-run the full suite or the C4 red leg; for those I rely on the frozen logs.

<!-- pdca:leaf-complete -->
