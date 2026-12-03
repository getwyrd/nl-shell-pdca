# Advisory security review — issue 74 / confirm-command-fidelity (iteration 6)

**Attacker-reachable inputs this diff touches:** the model's proposal text (threat model "Where untrusted input enters" item 5). It reaches the new `confirm()` as `source`, and caller-supplied operand and sensitive-location metadata derived from it. It also reaches the existing proposal preview through `show_proposal`. The background-output flag is a bool and carries no buffered bytes. Edited text is the user's own and trusted.

**Result: no finding.** I found nothing that rates on the threat model's severity scale. The deferrals carried from iterations 4 and 5 (rejected verdict shown as privileged, operand bleeding into the prompt, no width floor, invisible space at a wrap boundary, yes/no operand collision) are fixed in this patch, so I have not raised them again.

What I checked, against the patched source at `$PDCA_TARGET`. I ran probes with the gate's own venv (`nl-shell-pdca/.venv`), read-only, and scratch scripts in the cwd.

- **What is shown vs. what runs (Critical class).** `src/nl_shell/confirm.py:646` returns the unmodified `source`. Escaping happens only in the display pieces (`src/nl_shell/render.py:65-80`, `:87-125`). In ascii_only mode every character outside `" "`–`"~"` becomes `\u{…}` and backslashes are doubled, so a literal `\u{e9}` and a real `é` print differently. A leading space on a row is escaped (`render.py:104-108`), and a trailing space is pushed to the next row, where it gets escaped (`render.py:116-119`). Probes:
  - `"printf a" + " "*40` at width 20 shows every space as `\u{20}`.
  - Privileged spans `(0,7)`, `(7,9)` and `(6,7)` over `"sudo rm  x"` show every boundary space escaped and every segment with its own marker.
  - Tested by `tests/test_backend.py:295` (space at the wrap boundary, widths 80 and 79) and `:425` (span boundary).
- **Rejected or could-not-class input.** `confirm.py:577` checks `verdict.rejected` before any layout. A 9,000-character source, 3,000 nested `(` and 1,000 nested `$(` all print only `Command rejected.` with no rows and no prompt (`tests/test_backend.py:305`, `:375`). Typed input the gate classes mutating but cannot parse (`echo $(`, backslash-newline, `<<-`, `${ x; }`) did not raise. The `shell_layer` count call at `confirm.py:580-584` catches `GateFailure`.
- **Narrow terminal.** `DisplayTooNarrow` is raised while the rows are built into `lines` and caught at `confirm.py:614`, before anything prints. So there is no partial display and no approval (`tests/test_backend.py:310`). The preview's floor of 8 columns (`repl.py:164`) cannot raise for an accepted `Command`, because the proposal parser already rejects hidden characters and long mark runs, so no escape piece wider than 4 columns reaches it. I probed TAB, wide CJK and combining marks at width 8 without an exception.
- **Approval-reply spoofing by a model-chosen operand.** `confirm.py:590-598` declines operands that are empty, `y`/`yes`/`n`/`no` in any case or with surrounding whitespace, ESC, or ETX. `tests/test_backend.py:410-422` covers 13 values for both typed classes. The operand appears on its own framed, escaped row (`confirm.py:611-613`), so it cannot run into the prompt text. The approval check is an exact `==`. A Unicode look-alike operand such as fullwidth `Ｙ` is not caught by `casefold` but needs an exact typed match. That can only cause a false decline, never a reflexive approval.
- **Fresh verdict after edits.** `confirm.py:640-643` resets origin and label to `typed`/`None` and loops back to `classify`. Operand, span and sensitive-location metadata all come from the new `Assessment` (`tests/test_backend.py:330`, `:361`, `:464`).
- **Sudo warning and background notice.** The warning shows for mutating, session-altering and destructive only (`confirm.py:618`), as ADR-0015 point 6 requires. Only the fixed notice string prints. Buffered bytes never reach `out` (`tests/test_backend.py:446`, `:464`).
- **UI spoofing from source text.** Every source, operand and sensitive-location row has a frame prefix, and LF and controls are escaped. So no proposal text can print a line that looks like `Confirmation: …` or a prompt.

Not a finding, noted for #78: with real `gate.classify` the default `_classify` (`confirm.py:535-536`) supplies `Operand.UNKNOWN`. Every real destructive or privileged verdict therefore declines with "cannot be approved" until #78 supplies operand data. This is fail-closed and in scope by design. In the proposal preview a raw TAB or space can still end a row invisibly (`render.py:116`, guarded by `ascii_only`). The preview is not a consent surface ("Nothing runs yet"), and the terminal's own soft wrap already behaved this way.

No NEEDS-HUMAN items.

<!-- pdca:leaf-complete -->
