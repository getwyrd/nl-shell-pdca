# Build notes: issue 176, mirror-until-done-record (iteration 2)

Line numbers are the target base (`2ea4d5e`, which contains `1e4b52d`) unless marked "new".
I started from iteration 1's patch and changed what its review rejected.

## The three carry-forward findings

1. **The last read could pass 256 KiB.** Each read now asks for no more than what is left of
   the limit (`_read_tail`, new :1235; `_read_pty(size)`, base :1447). The spec now says that
   the wait for a first marker after `E` is separate and not counted.
2. **Hook text and the prompt were shown when the command broke the control channel.** Text
   after a marker is now held when `D` was read *or* the channel broke (`lost`, new :1106).
   - The advisory's suggested fix alone was not enough. After `exec 3>&-`, one read of the
     channel returns the pending `S` record, and only a second read sees that it closed. My
     first version still leaked for that reason, and the new test caught it. The loop now
     looks twice (new :1148).
   - `lost` is not simply "degraded": when bash is stopped, say, the channel is intact and
     holds no `D`, so by the brief's rule the text is still shown.
   - When bash itself exits, the channel also closes without a `D`, but no hook ran. That
     text is the command's and is shown (`finish(..., no_hook)`, new :588).
3. **Command text could be lost with `mirror_dropped` False when the real marker never
   reached the PTY.** At `E`, `_check_fds_after_e` (base :1317) now also reports whether fd 1
   is still the terminal. If it is not, or can't be read, dropped text sets `mirror_dropped`.
   - Cost: this can be a false alarm. `exec >/dev/null` alone now gives `mirror_dropped` True
     although all its text was shown, because the leftover prompt can't be told from command
     text. The session is degraded in that case anyway.

## What else changed, and where

- `src/nl_shell/session.py:471-533` (`_Output`): the capture still ends at the first marker;
  the copy goes on. Markers go through the #163 filter, which removes them.
- `session.py:1035-1080` (the loop): the channel is checked after the PTY read, before the
  bytes are judged. The work at `E` moved from `control()` to `_end_output` (new :1201).
- `session.py:461-463` (`mirror_dropped`) and `session_terminal.py:478-480`: comments only.
- pty-protocol v1 §1.3 (:231-234), §6.2 (:530, after :533), §6.6 (:618-628) and the test list
  (:677); architecture §8.4 (:158-161); threat model :182 and new Known gaps after :570.
- Without a terminal the loop does no extra read or check.

## The bound after `E`, and its cost

Read until nothing arrives for 10 ms; after 50 ms take only what is there; at most 256 KiB.
Median of 40 runs of `true`: with a terminal 61.4 ms -> 71.8 ms; without 61.2 -> 61.6 ms. So
about 10 ms per command. It can't be skipped for ordinary commands, since nl-shell can't tell
a real marker from a forged one.

If a command both changes the hooks and moves fd 0-2, the fd check now also runs on that
path (with a terminal only) and can wait up to 3 s, as it already could after a normal `E`.

## A limit the brief does not list

A command can keep `D` from arriving without breaking the channel: `sleep 3 & exec
3>/dev/null`, or `printf 'Z ' >&3`, which joins `D` to a record of an unknown type. nl-shell
then takes it as still running, so hook text and the prompt are shown until the session
degrades (I saw both; about 1 s for the first). It is extra text, not hidden text, and close
to #135. It is now in §6.2 and the threat model.

Ruled out: checking bash's fd 3 through `/proc` and holding text when it is not the channel.
`{ <marker>; read -p Q; } 3>/dev/null` moves fd 3 only for a moment, and its question would
then be hidden, which is the defect itself.

Also ruled out: holding all output until `D` (fails criterion 2), and a position or nonce in
`D` (changes the records, out of scope).

## Refuting the test

`engine/scripts/run-verify.sh`: PASS. 186 passed with the fix; 19 of 186 failed without it.

- **(a) Genuine red? Yes**, for (1), (2) and (3), each with one and two markers. Parts (4)
  and (5) are guards and pass on `main`, as the brief says.
  - Two of the 19 are not evidence for the defect. `test_held_text_is_bounded_and_a_cut_is_reported`
    and `test_the_last_read_of_a_run_stops_at_its_limit` fail on `main` only because the
    names they use don't exist there.
  - I broke the fix in 11 ways, one at a time; each was caught. Among them: ignoring the
    broken channel (4 failures), looking at the channel once (2), not telling an exit apart
    (1), not reporting the missing marker (2), no size on the last read (1), no last read (8).
- **(b) Production path? Yes.** Real bash, `Session.run`, `Terminal` and the filter. Some
  tests wrap `_read_pty`, only to delay, reorder or inject bytes. The two limit tests call
  the real `_Output` and `_read_tail` directly.
- **(c) Fixture includes the fault? Yes.** The commands read the marker with
  `declare -f __nls_done` and print it; one test checks that this is the session's marker.
  The channel tests really write junk to fd 3 or close it.

The new tests passed 5 times in a row with 32 busy loops running (twice the CPU count).

## For the human

- **The whole suite is not green here: 5 failed, 8483 passed, 2 skipped.** The 5 are in
  `test_teacher_client.py` and `test_teacher_endpoint.py`. The same 5 fail on the unmodified
  base: this sandbox blocks unix sockets (`PermissionError`). T3 has to confirm them outside
  it. After that run I changed only the read-limit test, and C4 passed again afterwards.
- **Gap left open, as the brief says:** a printed marker still ends the *capture* early with
  `output_truncated` False. No test pins that as correct; the threat model now names it.
- The repo has no formatter; its commit hooks are the secret guard. gitleaks found nothing in
  the patch, but I did not run the hook itself. The docs checks (immutability, links, ADR
  index) pass.
- **Scratch files outside my roots.** Early on I put helper scripts and a copy of `src/` and
  `tests/` in the shared `/tmp/claude-1000` (`edit*.py`, `mutants.py`, `test_probe.py`,
  `probe/`, `mut/`, `pyc/`, `patch-check.diff`). I left them, as cleanup is not mine. The rest
  is in `work/` in the output directory.
- One probe ran this test file without the repo's `conftest.py`, so with the real `HOME`. The
  sandbox mounts it read-only, and `~/.bashrc` is unchanged (I checked its time and content).
