## Summary
**User impact:** When the model proposes a long command, nl-shell prints it as one long line. Your terminal wraps that line wherever it runs out of room and marks nothing, so you cannot easily see where the command really ends or whether a break has hidden a space. The risk label shown next to the command is the model's own guess, not a checked result. You are being asked to judge a command you may not be able to read correctly.

This PR wraps long proposed commands onto clearly marked continuation rows so the whole command, including its end, stays readable. It also adds the confirmation step that the upcoming turn pipeline (#78) will use: the step shows exactly the command that was checked, makes invisible or unusual characters visible, and approves only the exact text you saw, at the level of care the command needs.

Reported in [#74](https://github.com/getwyrd/nl-shell/issues/74).

## What to look at
- **The preview you see today.** Ask for something that produces a long command in a narrow terminal (or set `COLUMNS=40`). The command now breaks onto rows that start with `  > `, and its last word is still there.
- **The new confirmation step.** It is a standalone function, and nothing in the REPL calls it yet; #78 wires it in. You can try it directly from the checkout (with `PYTHONPATH=src` and the dev dependencies):
  ```
  python -c "import io;from nl_shell import confirm;o=io.StringIO();print(confirm.confirm(\"printf 'café'; printf two\",lambda p:'y',o,width=30));print(o.getvalue())"
  ```
  The output shows `2 commands`, the `é` as `\u{e9}`, rows wrapped within 30 columns, and the original text (with a real `é`) returned as the approval.
- **How much confirmation each kind of command needs.** Ordinary changes take `y`. Destructive and privileged commands need the user to type the thing being acted on, or `yes` when there is nothing to type. An edited command is checked again before anything can be approved.
- **A known limitation.** Today's policy gate cannot yet name the item a command acts on (that arrives with #197/#198). Until then, destructive and privileged commands are declined rather than approved on a guess.

## Root cause
`show_proposal` printed each command line as a single `  | ` row with no width limit (`src/nl_shell/repl.py:65`), so the terminal's unmarked soft wrap decided where the line broke, and the header carried the model's `risk` field. `main` also has no confirmation interaction tied to the policy gate's verdict, which the threat model lists as owed by #74 (`.oss-scanner/threat_model.md:135-137`, `:159-160`).

## Fix
- `src/nl_shell/render.py`: adds `command_rows()`, a shared row renderer that wraps at a given width (counting display cells), keeps every escape sequence whole on one row, and marks continuations. In confirmation mode it escapes every non-printable-ASCII character with the existing character policy, spelled as `\u{…}` through `escape_char(…, braces=True)`, doubles literal backslashes, and escapes spaces at a row edge so a break cannot hide or invent one. It raises `DisplayTooNarrow` when a complete piece cannot fit. `escape()` behaves as before.
- `src/nl_shell/repl.py`: `show_proposal` takes a `width`, and `Repl` passes the terminal width (`COLUMNS` overrides it). Ordinary Unicode is still shown as written.
- `src/nl_shell/confirm.py` (new): `confirm(source, read, out, *, width, classify=…, edit=…, sudo_warm=…, background_waiting=…)`. Before each prompt it classifies the exact current source through an injectable classifier (default `gate.classify`) and counts the parsed commands. It shows the full source (with the privileged portion marked with `*`), then applies the consent rule for that class (`docs/design/architecture/08-crosscutting-concepts.md:73-82`) and returns the approved source unchanged, or `None`. It declines on a rejected verdict, a missing operand, an operand that reads as `y`/`yes`/`n`/`no` or is blank, Esc, Ctrl-C or EOF, an over-narrow terminal, and Enter alone. The warm-sudo warning appears only for mutating, session-altering and destructive commands (ADR-0015). The step also names a caller-supplied sensitive match (ADR-0025) and shows only `background output waiting` for pending background output, never the bytes.
- `.oss-scanner/threat_model.md`: describes the confirmation and the waiting notice as **available for #78 to wire in**, not as active protection.

## Verification
- **Claim:** a long preview row fits the width, shows marked continuations, and keeps the tail.
  **Checked:** `src/nl_shell/repl.py:57-67` on `main` prints `"printf '" + "x"*84 + "' final-label"` as a single 109-column row at `COLUMNS=80`.
  **Test:** `tests/test_backend.py::test_long_proposal_wraps_without_losing_the_tail` fails on `main` (109 > 80, no `  > ` row) and passes with this change. The 2,000-character case (which replaces the old expectation at `tests/test_backend.py:439`) is now checked at a fixed width.
- **Claim:** confirmation shows the whole source the gate classified, escaped and counted, and approves that exact text.
  **Checked:** `src/nl_shell/gate/__init__.py:147` / `:174` and `src/nl_shell/gate/parse.py:199` classify and parse the same source. The hidden-character policy stays the one at `src/nl_shell/proposal.py:133` and `src/nl_shell/gate/__init__.py:168`.
  **Test:** `test_confirmation_uses_the_gate_character_policy`, `…_preserves_source_and_counts_parsed_invocations` (`printf 'one'; printf 'two'` → `2 commands`, a quoted newline counts as 1), `…_wraps_whole_escapes_and_preserves_tail`, `…_distinguishes_a_space_at_the_wrap_boundary`, and `…_declines_when_a_complete_escape_cannot_fit`.
- **Claim:** edits are reclassified before consent, and stale prompt data is dropped.
  **Test:** `…_reclassifies_edits_and_replaces_prompt_metadata` (mutating → destructive: `y` no longer approves, but the new operand does), `…_reclassifies_the_real_shell_level_after_an_edit` (real gate), and `…_rejects_an_unclassifiable_edit`.
- **Claim:** only the reply the class requires approves, and every other reply declines.
  **Checked:** consent table at `docs/design/architecture/08-crosscutting-concepts.md:73-82` on `main`.
  **Test:** `…_cancellation_and_wrong_answers_do_not_approve` (Enter, Esc, Ctrl-C, wrong text), `…_requires_the_operand_or_an_explicit_absence`, `…_declines_operands_that_collide_with_approval_controls` (`y`, `Y`, `yes`, `YES`, `n`, `N`, `no`, `No`, empty, whitespace-only), and `…_frames_operand_text_and_privileged_span_boundaries`.
- **Claim:** context notices follow the specs.
  **Checked:** `docs/design/adr/0015-sudo-handling-v2.md:68`, `docs/design/adr/0025-sensitive-paths.md:31`, `src/nl_shell/session.py:844`, and `.oss-scanner/threat_model.md:153`.
  **Test:** `…_sudo_warning_depends_on_class_and_cache` and `…_names_current_sensitive_match_and_only_signals_background`.
- **Whole suite:** with the production changes reverted, 72 of the 151 tests in `tests/test_backend.py` fail. The preview tests fail on behavior, and the rest fail because `confirm` does not exist yet. All 151 pass with the change. The full nl-shell suite passes (1402 tests).

Fixes #74
