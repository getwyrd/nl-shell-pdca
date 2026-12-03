# Advisory security review — issue 74 / confirm-command-fidelity

**Attacker-reachable inputs this diff touches:** the model's proposal text (threat model "Where untrusted input enters" item 5). It reaches `show_proposal` (preview) and, as `source`, the new `confirm()`. The operand and sensitive location come from the caller's classifier over that same model-controlled `source`, so they count as model-derived too. Buffered PTY output (item 1) reaches the confirm only as a boolean flag, never as bytes.

**Verdict: no finding at any severity on the threat model's scale.** No NEEDS-HUMAN items.

## What I checked

- **What the user confirms is exactly what runs (Critical class).** `src/nl_shell/confirm.py:562-629` returns the same `source` variable that was classified, displayed and prompted for. An edit replaces `source` before the loop classifies it again (`:623-626`). There is no window where one string is shown and another is returned. Display escaping happens only in `render.command_rows` and never changes `source`.
- **Space at a wrap boundary (High finding carried over from round 3).** Fixed at `src/nl_shell/render.py:104-119`. Leading spaces on every row are shown as `\u{20}`, and trailing spaces move to the next row, where they become escapes. I reproduced this with the render layer alone:
  - `"rm -rf "+"a"*65+" ~/ projects"` at width 80 renders as `… ~/` then `  > \u{20}projects`.
  - The no-space variant renders as `~/p` then `rojects`.
  - A run of spaces renders as `\u{20}\u{20}…`.
  
  At privileged-span segment boundaries (`confirm.py:526-539`) I probed spans (7,11), (6,11) and (7,12) over `printf sudo x`. A space on either side of every boundary shows as `\u{20}`. The progress loop always terminates: each row starts with leading spaces escaped, so a row is never only raw spaces and every row moves forward. `tests/test_backend.py:290-302` pins the width-80 and width-79 cases.
- **Hidden, non-ASCII and backslash spoofing.** In confirm mode, `_escape_pieces` (`render.py:65-80`) escapes every character outside `' '..'~'` with braces and doubles backslashes. A literal `\u{e9}` therefore shows as `\\u{e9}`, and an actual `é` shows as `\u{e9}`. Command, sensitive-location and operand rows are all ASCII-only with no raw LF. Model text cannot start a row at column 0 or forge the fixed header lines, such as `Type the literal operand…` or `Matched sensitive location:`.
- **Operand framing (round-3 finding).** The operand now sits on its own framed row (`confirm.py:594-596`). Approval is exact string equality (`:629`). `""`, `"y"`, ESC and ETX operands decline (`:580`), and so do UNKNOWN operands (`:609-611`). Tests at `tests/test_backend.py:391-431` cover these.
- **Rejected verdict shown as privileged (round-3 finding).** `verdict.rejected` is checked before any layout (`confirm.py:564-566`). The 20,000-character source now prints only `Command rejected.` (`tests/test_backend.py:305-307`).
- **Narrow width crash (round-3 finding).** `DisplayTooNarrow` is caught and the confirm declines (`confirm.py:597-599`). I reproduced the frame-too-narrow and piece-too-narrow cases, including negative widths. All of them raise `DisplayTooNarrow`, which is then caught.
- **Preview path (`repl.py:143-165`).** `DisplayTooNarrow` is not caught here, but nothing can trigger it. The proposal parser rejects hidden characters and runs of too many marks, so no escape piece reaches the preview. The width is clamped to 8 or more, `get_cwidth` is at most 2, and a TAB always fits at column 4. The preview still shows a raw space at a wrap boundary. It is not a consent surface ("nothing runs yet"), and the terminal's own soft wrap had the same ambiguity before this patch, so the patch adds no risk here.
- **Consent level and fresh verdict.** Every iteration calls `classify` again with `origin="typed", label=None` after an edit, and it replaces the operand, span and sensitive location (`:562`, `:625`). Read-only returns `None` without a prompt. Cancellation, EOF and Ctrl-C all decline (`:627-628`). With the default classifier, which supplies no operand, destructive and privileged commands always decline. This fails closed.
- **Sudo warning (High class).** The warning appears for mutating, session-altering and destructive commands when the cache is warm, and not for privileged commands (`:601-602`). This matches the threat model ("every mutating, session-altering or destructive confirm") and ADR-0015. `tests/test_backend.py:433-448` covers it.
- **Background output during a confirm (High class).** Only `BACKGROUND_NOTICE` is printed. No buffered bytes reach `confirm()` (`:603-604`), and the test asserts that the PTY bytes are absent.
- **Resource use.** Output grows linearly with the source: at most about 10 display characters per code point, or one row per space at the narrowest width that still fits. The gate's input cap, plus the pre-display rejection, bounds this.
- **Threat model update (`.oss-scanner/threat_model.md:135-141`, `:162-164`).** The new text accurately describes the code, including that #78 still has to wire it in.

## Scope note (not a finding)

`confirm()` has no taint input, so taint and clean-room handling of privileged proposals stays with the #78 caller, as the brief scopes it. I could not run `confirm()` end-to-end here because `tree_sitter` and `prompt_toolkit` are not installed in this sandbox. I ran the render-layer probes directly. For the gate-dependent paths I relied on the frozen gate evidence: C4 went red without the fix (46 of 125 failed) and green with it, and T3 passed 1376 tests. That gap does not leave any finding unconfirmed.

<!-- pdca:leaf-complete -->
