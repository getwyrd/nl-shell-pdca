## Summary
**User impact:** a command can make nl-shell stop showing its output partway
through. Anything it prints after that, a question waiting for an answer
included, never appears, while what you type still goes to the command. Output
can also go missing when the shell exits or is stopped right after a command
prints it.

This PR keeps showing the command's output until the shell itself reports that
the command is over, and reads what is still waiting before it finishes.

Reported in [#176](https://github.com/getwyrd/nl-shell/issues/176).

## What to look at
nl-shell uses a hidden marker in the output to find where a command's output
ends. A command can look that marker up and print it itself. The marker now
only limits what nl-shell records as the command's result, not what you see.

To try it, run this as a shell command in an nl-shell session. Before this
change neither `AFTER` nor the question appears, although the command is waiting
for your answer:

```bash
t=$(declare -f __nls_done | grep -o '7700;[0-9a-f]*'); printf 'before\n'; printf '\033]%s\007' "$t"; printf 'AFTER\n'; read -p 'Continue? '
```

**What this does not fix.** It is not a promise that every byte arrives:

- A command that prints the marker and then runs `exit`, closes the control
  channel (fd 3), moves its standard output or sets `stty olcuc` can still hide
  its own last text. Nothing reports the loss. Reliable detection is tracked in
  #343.
- In some cases extra text is now shown, from the prompt hook
  (`PROMPT_COMMAND`), background jobs or the prompt.
- One such case is new and not fully described by the docs in this PR. A command
  that writes an unfinished record to fd 3 (`printf 'Z ' >&3`) gets the hook's
  text shown, where `main` hides it. It needs no background job, and the text
  can appear sooner than the "about 1 s later" the listed limit mentions.
- Each command run with a terminal takes about 10 ms longer (median for `true`:
  about 64 ms before, 73 ms after). Runs without a terminal showed no slowdown.

## Root cause
The reader of the terminal output returned early for every chunk after the first
end marker, so printed text decided when the copy to the real terminal stopped.
The run loop also stopped reading once the run ended, leaving unread output
behind on a degraded run.

## Fix
- `_Output` (`src/nl_shell/session.py`) keeps copying past a marker. Text after
  a marker is shown at once while the command is not over. Once it is over, the
  text is held: what precedes a later marker is shown, the rest is dropped as
  the prompt hook's.
- The control channel is checked after each PTY read, to decide whether the
  command is over (its done record arrived, or the channel broke).
- Every run with a terminal that returns a result or raises `SessionDegraded`
  does one last bounded read, for the display only. The captured result does not
  change because of it.
- `ProtocolTracker` (`src/nl_shell/pty_protocol.py`) keeps following records
  after a session degrades for a reason outside the channel, only to learn
  whether the command is over. Events and degrade reasons are unchanged.
- The pty-protocol spec (§1.3, §6.2, §6.6, test list), architecture §8.4 and the
  threat model are updated to match.

## Verification
Line numbers are for this patch on `main` at
`2ea4d5e`.

- **Claim:** text and questions after a printed marker reach the terminal, and
  the next command still works.
  **Checked:** `src/nl_shell/session.py:551-588`;
  `tests/test_session_terminal.py:1716` and `:1737`, with a real bash on a PTY.
- **Claim:** output read after the shell reports completion appears once,
  without the hook's text.
  **Checked:** `tests/test_session_terminal.py:1787` and `:1820`.
- **Claim:** `seq 1 3000` followed by `exit` or `kill -STOP $$` is shown in full.
  **Checked:** `src/nl_shell/session.py:1154-1155` and `:1197-1251`;
  `tests/test_session_terminal.py:1890`.
- **Claim:** the hook's line and the prompt stay hidden in the tested cases:
  with and without a forged marker, late reads, a closed or spoiled control
  channel, a hook that exits or stops the shell.
  **Checked:** `tests/test_session_terminal.py:1947-2051`. The unfinished-record
  case above is not covered by these tests.
- **Claim:** the last read adds nothing to the captured result and keeps to its
  time and size limits.
  **Checked:** `tests/test_session_terminal.py:1834` and `:2169-2255`.
- **Test:** `tests/test_session_terminal.py` — 203 tests pass with the fix; 30
  fail with the production changes reverted. Some of those 30 fail only because
  they use names this patch adds; the end-to-end tests for lost text fail on the
  missing output itself.
- **Full suite:** 8505 passed, 2 skipped. Run locally with bash 5.3.9 only.

Fixes #176
