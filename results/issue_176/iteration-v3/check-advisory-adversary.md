# Adversarial review: issue 176, round 3

Both findings were reproduced against the unmodified `$PDCA_TARGET/src` (bash 5.3.9, 16 cores). "Under load" means 64 busy loops running at the same time. No read was delayed for the counts below. The exit and stop counts were taken with logging wrappers around `_exited` and `finish`; they return the original results, and the `_exited` wrapper re-checks only after its result is taken.

- NEEDS-HUMAN [impl] — **Command text is lost when bash exits, because `_exited()` is checked too early** (`src/nl_shell/session.py:1241`, `:1565-1574`).
  - Failing case: the command reads the marker, prints it, then runs `printf 'AFTER\n'; exit`. Under load, `AFTER` never reached the terminal in 5 of 60 runs. With `x=$(seq 1 3000); echo "$x"; exit` after the forged marker, the end of the output was lost in 3 of 60 runs. Both were 0 of 60 without load. The same `AFTER` command without the forged marker lost nothing in 60 runs under load.
  - Cause: a dying bash closes fd 3 and the PTY before it becomes a zombie. nl-shell sees the closed channel and reads `/proc/<pid>/stat` once, while the state is still `R`. So `no_hook` is False and the held text is dropped as the prompt hook's. In every one of the 8 losses the logged state was `R`, and a second check 100 ms later said "exited".
  - This breaks the patch's own rule, "if bash exited before `D`, no hook ran, so it is the command's and is copied" (`docs/design/specs/pty-protocol/v1.md:557-559`), and it is not among the listed limits. The internal `mirror_dropped` is set, but the caller never sees it: `SessionDegraded.result` is None because there was no `D`.
  - Possible fix: when the channel closed without `D`, wait a short, bounded time for bash to exit before deciding.

- NEEDS-HUMAN [impl] — **The exit test cannot catch that race** (`tests/test_session_terminal.py:1848`, and the job variant after it).
  - Both tests use `_read_the_pty_late`, which sleeps 0.15 s in every PTY read. Bash is a zombie long before `_exited()` runs. I ran the first test 80 times under the same load and it passed 80 times, while the undelayed command loses text.
  - A deterministic test can make the first `stat` read report `R` and the next one `Z` (`proc_root` is already injectable), then require `AFTER` on the screen.

- NEEDS-HUMAN [impl] — **If the shell is stopped, unread output is lost with no report, and the new spec text does not list this** (`src/nl_shell/session.py:1231-1233`, `:1239`; `docs/design/specs/pty-protocol/v1.md:538`, limits from `:568`).
  - Failing case, with no forged marker: `x=$(seq 1 3000); echo "$x"; kill -STOP $$`. Under load the screen stopped early in 29 of 60 runs (for example after 8,190 of about 16,900 bytes) with `mirror_dropped` False. It was 0 of 60 without load.
  - Cause: `_end_output` skips the last read when there is neither `D` nor a broken channel. That output was written before the stop, and no hook ran, so it can only be the command's (or a background job's).
  - The unpatched code loses it at a similar rate (11 of 25, against 11 of 25 patched), so this is not a regression. But the patch adds the claim that the copy "covers everything the command writes before its `D` record", and its docstring chooses to skip this case. Either do the bounded read and show it, or add it to the limits in §6.2 and in the threat model.

## Attempted to refute, could not

- **Red to green.** `gate-logs/C4-verify.log` shows 200 passed with the fix, and 32 failed with production code reverted. The end-to-end tests drive a real `Session.run` with a real bash. I ran the new tests (39 selected) three times under load, and all passed. Some of the 32 red results are unit tests of new helpers (`_read_tail`, `finish`), which fail on the old code only because the helpers do not exist. The behavioural tests are red on their own, so this does not weaken the proof.
- **Text lost in a healthy session with `mirror_dropped` False.** Tried moving fd 1 away with the hook restoring it, over repeated commands, and a forged marker followed by 3,000 lines under load. Every run showed the text.
- **Hook or prompt text leaking for ordinary commands.** Tried `cd`, `false`, `stty -echo`, `stty cols`, `read -e`, output without a newline, the alternate screen, and job notices. No leak, and no false `mirror_dropped`.
- **`mirror_dropped` True without a loss.** It happens when a background job writes at the end of a run, as the spec's limits already say.
- **Not covered here:** bash 5.1 and 5.2, and the full suite. For the suite I relied on `gate-logs/T3-suite.log` (8502 passed, 2 skipped).

<!-- pdca:leaf-complete -->
