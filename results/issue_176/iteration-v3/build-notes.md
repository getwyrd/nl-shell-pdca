# Build notes: issue 176, mirror-until-done-record (iteration 3)

Line numbers are the target base (`2ea4d5e`, which contains `1e4b52d`) unless marked "new".
I started from iteration 2's patch and replaced the part its review rejected.

## The carry-forward findings

**1 and 3. Lost text with `mirror_dropped` False (fd 1 put back by the hook; `stty olcuc`).**
Both are the same mistake: iteration 2 looked at bash's fds at `E` to decide whether the real
marker had reached the PTY. That can't work, since anything can be put back before `E`, and a
command can do it alone by redefining a function the hook calls. The PTY stream can't settle
it either: `marker AFTER` and `marker HOOK` look the same.

So nl-shell no longer infers anything:
- At session start, before any command, it keeps what followed the marker at the first
  prompt: the hook's text and the prompt (`_first_prompt`, new `session.py:886`).
- Text dropped at the end of a run must be that, the prompt alone, or the start of either
  (`_is_prompt`, new :614). Anything else sets `mirror_dropped`.
- Only what the output filter lets through is compared, so changing titles don't count.

The fd check at `E` (base :1317) is back to what `main` has.

**2. The last read took bytes written after 50 ms.** No read starts after 50 ms now
(`_read_tail`, new :1261). If something is still waiting then, or at the 256 KiB limit,
`mirror_dropped` is True. The new test has a writer that never pauses and a slow reader.

## Needs your judgement: false reports

**A prompt hook that prints visible text that changes (a clock, `$PWD`, "exit 1") now makes
`mirror_dropped` True on commands that lost nothing.** One test records this
(`test_text_of_the_hook_that_is_not_known_is_dropped_and_reported`), and it is in §6.2 and
the threat model. Nothing in `src/` reads the flag yet; the REPL (#78) will.

- I chose this because the brief's invariant allows no unreported loss beyond its two limits.
- The alternative is to list the restored-fd case as a further limit. That removes
  `_is_prompt`, `_first_prompt` and `_Ownership.shown` (about 25 lines) and all false reports,
  but the loss both reviews found stays silent.
- No false reports in 1,760 ordinary runs (8 kinds of `~/.bashrc`, idle and with 32 busy
  loops), nor in 160 runs with Ctrl-C, typed answers, typed-ahead keys and background jobs.

## Other changes in this round

- A marker split between a read before `D` and one after it is now found (new :568).
  Otherwise its second half would have caused a false report.
- If bash exits but a job keeps the PTY open, the command's last text is shown. Iteration 2
  only noticed an exit when the PTY closed (`_exited`, new :1565).

## Unchanged from iteration 2, and where

- `session.py:471-533` (`_Output`): the capture ends at the first marker, the copy goes on.
- `session.py:1035-1080` (the loop): the control channel is checked after each PTY read and
  before the bytes are judged; it looks twice, as a closed channel only shows on the second
  look. The work at `E` moved to `_end_output` (new :1228).
- pty-protocol v1 §1.3 (:231-234), §6.2 (:530, after :533), §6.6 (:618-628), test list (:677);
  architecture §8.4 (:158-161); threat model :182 and new Known gaps after :570.
- Without a terminal, a run does no extra read or check.

## The bound after `E`, and its cost

Until nothing arrives for 10 ms, at most 50 ms, at most 256 KiB.
- Each command with a terminal takes about 11 ms longer (median of `true`: 64 ms on the base,
  75 ms now). Session start takes about 10 ms longer, terminal or not.
- A PTY held about 22 KB unread here, and a poll never missed a finished write in 200,000
  tries, so in practice all of the command's output is there when `E` is read.

## Limits beyond the brief's two

All are in §6.2 and the threat model:
- the false reports above; a background job writing at that moment also causes one;
- if the real marker is missing, a last text identical to what the first prompt showed is
  dropped without a report;
- (from iteration 2) a command can keep `D` from arriving without breaking the channel. The
  hook's text and the prompt are then shown until the session degrades. This is extra text,
  not hidden text, and it is the deferred C3 question.

Ruled out: holding all output until `D` (fails criterion 2); a position or nonce in `D`
(changes the records, out of scope); reading fd 1 when `D` arrives (a race with the hook).

## Refuting the test

`engine/scripts/run-verify.sh`: C4 PASS. 200 passed with the fix; 32 of 200 failed without it.

- **(a) Genuine red? Yes**, for (1), (2) and (3), each with one and two markers. Parts (4) and
  (5) are guards that pass on `main`, as the brief says.
  - 7 of the 32 are not evidence for the defect. Four use names or arguments that `main`
    lacks: `test_held_text_is_bounded_and_a_cut_is_reported`,
    `test_a_marker_split_between_two_reads_is_found` and the two `test_the_last_read_…` tests.
    Three only expect the new report: the changing hook and both flood cases.
  - I broke the fix in 16 ways, one at a time. The first round missed one (not reporting held
    text that was cut), so I added a test; now each is caught.
- **(b) Production path? Yes.** Real bash, `Session.run`, `Terminal` and the filter. Some tests
  wrap `_read_pty`, only to delay, reorder or inject bytes. The limit and split tests call the
  real `_Output` and `_read_tail` directly.
- **(c) Fixture includes the fault? Yes.** The commands read the marker with
  `declare -f __nls_done` and print it. The lost-marker tests really move fd 1 or set `olcuc`,
  and put it back from the hook or from a redefined function.

The new tests passed 5 times in a row with 32 busy loops running (twice the CPU count).

## For the human

- **The whole suite is not green here: 5 failed, 8497 passed, 2 skipped.** The 5 are in
  `test_teacher_client.py` and `test_teacher_endpoint.py`. The same 5 fail on the unmodified
  base, with `PermissionError`: this sandbox blocks unix sockets. T3 has to confirm them
  outside it.
- **Gap left open, as the brief says:** a printed marker still ends the *capture* early with
  `output_truncated` False. No test pins that as correct; the threat model now names it.
- The repo has no formatter; its commit hooks are the secret guard. gitleaks found nothing in
  the patch, but I did not run the hook itself. The docs checks pass (immutability, links, ADR
  index).
- My probes, the mutation script and the logs are in `work/` in the output directory.
