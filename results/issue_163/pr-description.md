## Summary
**User impact:** Showing an untrusted file, for example with `cat`, could silently change your clipboard or window title, make your terminal type text into the session, or hide text on screen. The command line does not run commands for users yet, so this has to be closed before it does (#266).

This PR filters what a command prints before it reaches your terminal. Colours and cursor movement still work, and the captured result is unchanged. The cost: a program that asks the terminal a question no longer gets an answer.

Reported in [#163](https://github.com/getwyrd/nl-shell/issues/163).

Builds on #322 (commit 523339400c4e32dbd35395dd68ec85e4c04b1881). Please merge that first.

## What to look at
The main change is a new output filter next to the existing screen-capture logic, in `src/nl_shell/session_terminal.py`. The protocol spec lists what it removes, what it keeps and where it stops.

To try it, run this through a session attached to a terminal:

```
printf '\033]52;c;QUFB\007\033[8mhide\033[0m \033[31mred\033[0m\n'
```

Before the change the terminal received all of it. Now the clipboard write is gone, "hide" is visible and "red" is still red.

Limits worth a decision before you approve:
- Printed text can still imitate nl-shell's screen, or hide text by erasing, cursor movement or equal colours.
- Some kept sequences can make some terminals send input: focus and mouse reporting, the locator controls, and `CSI ? … c`. Colour-scheme reports (`ESC [?2031h`) also pass, and the spec's list does not name them.
- A terminal that stops reading until a command ends can be left with the start of one sequence.
- Titles set the tmux/screen way (`ESC k`) are removed too. On a terminal without that extension, this hides text it would have shown.

## Root cause
The copy of command output to the real terminal was unfiltered: every byte read from the command was queued and written as it was. A terminal treats some of those bytes as instructions, whoever wrote the file that was printed.

## Fix
- `OutputFilter` passes only text and complete sequences, including when a sequence is split across reads. It removes control strings, requests the terminal answers, window operations, printing, conceal (by SGR 8 or the rectangle controls) and private mode 2048.
- Both the `ESC [` form and the UTF-8 C1 form are handled. A raw C1 byte is dropped on its own.
- A control string is removed up to 4096 bytes. Past that, output is ordinary text again and still filtered.
- The 1 MiB queue takes a sequence whole or not at all, and an unfinished sequence is dropped at the end of a run.
- The pty-protocol spec (§6.2), architecture notes and threat model are updated.

Two behaviours to know about:
- In a sequence that also has an 8, an underline colour `58;5;n` is sent as `58:5:n`.
- SGR numbers over 999 are removed outside colour groups, even without an 8, but kept inside them (`CSI 38;5;1000m` passes). The spec's wording on this does not match and needs a follow-up.

## Verification
- **Claim:** the listed sequences do not reach the terminal, and the rest arrives unchanged, apart from the rewrites above.
- **Checked:** `src/nl_shell/session_terminal.py:186-214` (removed control sequences) and `:273-428` (the filter).
- **Test:** `tests/test_session_terminal.py:1190` (the example above) and `:1202` (the removed and kept tables, printed by a real bash, in both forms).
- **Claim:** splitting the output does not change the result.
- **Test:** `tests/test_session_terminal.py:1221` and `:1230`.
- **Claim:** a full queue or a stalled terminal does not complete a removed sequence.
- **Checked:** `src/nl_shell/session_terminal.py:618-639`.
- **Test:** `tests/test_session_terminal.py:1477` and `:1615`.
- **Claim:** prompts without a newline still appear at once.
- **Test:** `tests/test_session_terminal.py:1242`.
- **Before and after:** with the production change reverted, 86 of the 161 tests in the file fail; with it, all pass. Some of those failures only reflect that the filter class did not exist, but the end-to-end tests use the existing API. The full suite passes.
- **Not tested:** a real terminal emulator, or `vim`, `less` and `htop` themselves. What a terminal does with a given sequence rests on documentation and general knowledge.

Fixes #163
