# Adversarial review — issue 74 / confirm-command-fidelity (iteration 6)

Scope: this round's single carry-forward bug (the operand vocabulary) plus a re-check of the earlier fixes (rejected-before-layout, width decline, wrap-boundary spaces, operand framing). Everything is grounded on `$PDCA_TARGET`.

- NEEDS-HUMAN [human] — **Toolchain unavailable; verdict provisional.** I could not re-run the red→green proof. The sandbox `python3` has neither `bashwalker` (imported at `src/nl_shell/gate/parse.py:19`) nor `prompt_toolkit`, so `nl_shell.confirm` will not import. I adjudicated from `gate-logs/C4-verify.log` (72 of 151 tests red, green with the fix), `gate-logs/T3-suite.log` (1402 passed) and by reading the code. This is not a refutation.
- **The C4 red is mostly import failures, not behaviour (informational, not a refutation).** Most of the 72 red tests fail only because `nl_shell.confirm` does not exist on the base. The one behavioural red is the preview test at `tests/test_backend.py:198-208`; the log shows `2004 <= 80` failing on the base. The brief (Falsifiability) says this is the intended design. The round-6 change at `src/nl_shell/confirm.py:593-598` was never shown red against the v5 code. Reading the code, though, the extended table at `tests/test_backend.py:411-422` would fail on v5. Under v5's `operand not in ("", "y", ...)`, the operand `no` becomes the required reply, a prompt is issued and `printf 'no'` is approved. That breaks both `prompts == []` and `approved is None`. So the test does discriminate the fix.
- **Attempted to break the operand-vocabulary fix (`src/nl_shell/confirm.py:593-598`); could not.** I tried these cases:
  - `"yes "`, `"\tno"`, `" No "` and `"y\n"`: `strip()` reduces each to the vocabulary, so the confirm declines.
  - Fullwidth `ｙ`, Cyrillic `nо`, `Yes​`, `nope`, `No.` and `ſ`: none casefold into {y, yes, n, no}. Each becomes a required operand. The operand row shows it with `\u{…}` escapes (`confirm.py:611-613`), and approval needs the exact raw reply (`confirm.py:646`). The worst outcome is a false decline, never a false approval.
  - `"\x1b "`: not excluded, but it requires the reply `"\x1b "`. That is not a reflex reply, so it is no approval risk.
  - The decline happens before any prompt (`confirm.py:626-628`), and the test asserts `prompts == []`.
- **Attempted to break the earlier fixes; could not.**
  - Rejected-before-layout: `verdict.rejected` is checked at `confirm.py:577`, before the privileged branch at `:602`.
  - Narrow width: `DisplayTooNarrow` is caught at `confirm.py:614-616`, and `width <= 3` raises at `render.py:211`.
  - Infinite loop in `render.command_rows`: I found none. Every row starts with `leading_spaces=True` (`render.py:212`), so a row can never consist only of raw spaces that the trailing-space mover (`render.py:226-227`) would pop back. When nothing fits, the empty-row guard raises instead.
  - A trailing space at a privileged-span segment edge: it moves to its own `  > \u{20}` row even when `pieces` was empty, which is the case pinned at `tests/test_backend.py:437`.
  - Edit reclassification: `classify` and `required` are recomputed on every pass of the loop (`confirm.py:575-598`), and `origin` and `label` are reset at `:642`.
- **Minor, display only (no consent impact; not tagged).** The operand row and the sensitive-location row reuse the command's `  | ` frame (`confirm.py:609-613`). In the privileged layout the tail segment begins with `  > ` (`confirm.py:552`), and the operand row that follows starts a new `  | ` row. That operand row can look like a second command row. The label lines above each block are the only separator. Approval still requires the exact operand, so at worst this causes a decline.

Verdict: I attempted to refute the vocabulary fix, the decline-before-prompt ordering, the wrap and space logic, and the edit reclassification, and could not. The only caveat is that the verdict is provisional because I could not run the code (see the first bullet).

<!-- pdca:leaf-complete -->
