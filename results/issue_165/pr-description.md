## Summary
**User impact:** if a command points one of the shell's own output or input streams at a file with a hostile name, the message explaining why the session stopped carries that name as is. Anything that displays the message could then have its clipboard written, show extra made-up lines or miss hidden characters. nl-shell's own prompt does not display this message today, so this affects code that reads it from the session.

This PR writes such characters in the file name as visible escapes, so the message stays on one line and the name can still be recognized.

Reported in [#165](https://github.com/getwyrd/nl-shell/issues/165).

## What to look at
The change is small: the file name is escaped before it is put into the message.

To try it, start a session and run `exec 2>$'a\nb.log'` (a file name containing a line break). The session stops as before, and the reason now shows `a\x0ab.log` on one line.

Two effects to be aware of:
- A backslash in a file name now shows doubled, so typed text such as `\x1b` cannot be mistaken for a real escape character.
- A byte that is not valid UTF-8, such as `0xff`, shows as `\udcff`.

## Root cause
`Session._fds_match` interpolated the `readlink` result for a changed fd 0, 1 or 2 straight into the degrade reason. That one string becomes `Session.degraded_reason`, `SessionDegraded.reason` and `str(exc)`.

## Fix
- `_fds_match` passes the target through `render.escape(target, backslash=True, one_line=True)`.
- `render.escape` gains `one_line`, which also escapes LF and TAB. It is off by default, so existing callers behave as before.
- The `pty-protocol/v1` spec, the threat model and the building block view state the rule. It covers only this reason; other degrade reasons are not changed.

`!r` alone would leave U+2800 raw, and `render.escape` without the new option leaves LF and TAB raw.

## Verification
- **Claim:** the changed fd's target reaches none of the three forms of the reason with a control character, lone surrogate or hidden character.
- **Checked:** `src/nl_shell/session.py:1358-1359` escapes the target before the reason is built; `src/nl_shell/render.py:172-189` adds the single-line option.
- **Claim:** characters are escaped, not dropped, and ordinary names are unchanged.
- **Checked:** `tests/test_session.py:1139-1165` requires the exact escaped name and the fd number, for an OSC 52 sequence, newline, TAB, U+202E, U+2800, byte `0xff`, a typed `\x1b` and `plain.log`, in a real bash on a PTY.
- **Test:** `test_redirected_fd_target_is_escaped_in_the_reason` in `tests/test_session.py`: the seven non-plain cases fail without the fix and all eight pass with it. The full suite passed with the patch (7797 passed, 2 skipped).
- **Docs:** `docs/design/specs/pty-protocol/v1.md:428-431`, `.oss-scanner/threat_model.md:173-176`, `docs/design/architecture/05-building-block-view.md:57`.

Fixes #165
