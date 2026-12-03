# Adversarial review — issue 74 / confirm-command-fidelity

**Bottom line: I tried to break the fix and could not, apart from the low-severity items below.**
I re-checked the red→green evidence in `gate-logs/C4-verify.log`. I also ran
`nl_shell.confirm` against the real gate in this target, using an existing project venv
interpreter in read-only mode (`PYTHONPATH` set to `target/src`). Every approval path I
tried returns the exact source, byte for byte. Every rejection, cancellation and unknown
class returns `None`.

## What I attacked and could not break

- **Evidence (red leg).** C4's red leg fails exactly the three preview-wrap tests (109
  columns, 2004 columns, and wide Unicode not wrapped). They run through the real
  `Repl.run()` path. Green runs 138 tests with 0 skipped. T3 reports `1389 passed, 1 skipped`.
  The one skip comes from the pre-existing `conftest`/UCD gating, not from the confirmation
  helper, so the `find_spec` skip in `tests/test_backend.py:371` did not hide the new tests.
- **Approval payload.** `src/nl_shell/confirm.py:198` returns the original `source` object
  and never the escaped display. Tested with CR, LF, TAB, a literal `\u{e9}`, `café`,
  heredocs, and leading/trailing spaces: all came back unchanged.
- **Edits.** After an edit, `src/nl_shell/confirm.py:196` forces `origin="typed"` and
  `label=None`, then reclassifies on the next loop. Old operand, span and sensitive data
  cannot carry over, because `decision` is rebuilt each time round the loop.
- **Fail-closed paths.** Each of these returned `None`:
  - a rejected proposal (`3>x`)
  - could-not-class (20,000-character source)
  - read-only
  - `Operand.UNAVAILABLE`
  - an operand of `y`, `""`, ESC or `\x03`
  - KeyboardInterrupt and EOFError
- **Display injection.** `ascii_only` at `src/nl_shell/render.py:172` escapes everything
  outside printable ASCII. A sensitive match containing `\x1b` is shown as `\u{1b}`, so no
  raw control byte reaches `out`.
- **Sudo warning.** `src/nl_shell/confirm.py:180` warns only for mutating,
  session-altering and destructive confirms, matching `docs/design/adr/0015-sudo-handling-v2.md:67`.

## Findings (all low severity, none blocks accept)

- NEEDS-HUMAN [impl] — `src/nl_shell/confirm.py:166-169` + `src/nl_shell/gate/__init__.py:144`:
  a could-not-class verdict is `Result(cls="privileged", rejected=True)`. Before printing
  "Command rejected.", the confirm therefore shows `Confirmation: privileged (command count
  unavailable)` and "Privileged portion is marked with *". It then prints the whole source
  as `*` rows; I counted hundreds of rows for a 20,000-character input at width 40. Nothing
  can be approved, but the screen claims a privileged command and dumps an unbounded
  highlighted body. Suggested fix: check `verdict.rejected` before choosing the privileged
  layout.
- NEEDS-HUMAN [impl] — `src/nl_shell/confirm.py:189`: the operand is placed inside `[...]`
  with no way to tell the operand's own text from the frame. With operand
  `a] exactly to approve, or choose Edit [No]: x`, the prompt becomes
  `Type [a] exactly to approve, or choose Edit [No]: x] exactly ...`. The display is
  ASCII-safe and approval still requires the exact operand, so this can only cause a false
  decline, never a false approval. Still, part of the prompt line is controlled by the
  model through operand text in its proposal. Suggested fix: put the operand on its own
  framed row, like the command rows.
- NEEDS-HUMAN [impl] — `src/nl_shell/render.py:262-263` reached from
  `src/nl_shell/confirm.py:169`: `confirm()` has no lower bound on width. Reproduced:
  `confirm("printf \U0010ffff", ..., width=12)` raises `ValueError`, because the piece
  `\u{10ffff}` plus the frame needs 14 columns. The preview clamps to 8 at
  `src/nl_shell/repl.py:173`, but confirm leaves this to its caller. The docstring states
  the requirement and no approval leaks. However, #78 will pass the terminal width, so a
  narrow terminal will throw mid-turn instead of declining. Suggested fix: clamp the width,
  or catch the error and decline.
- `src/nl_shell/confirm.py:157` (informational): with the real gate, an empty, blank,
  comment-only or assignment-only source shows `(0 commands)` and can be approved with `y`.
  Examples: `""` approves to `""`, and `x=1` approves to `x=1`. These are harmless. The
  `mutating` class for `x=1` comes from gate policy outside this diff.
- `check-gates.json` C4 row (informational, not a refutation): "red without the fix
  (3 of 82 failed)". The 56 confirmation tests are skipped on the red leg by design (see
  the brief's Falsifiability section). So C4 proves red→green only for the preview wrap.
  All consent, edit and notice behaviour is green-only evidence. It is reasonable, since
  those tests use the real parser and gate plus targeted injected classifiers, but the
  reviewer should not count it as reproduced red→green.
- Scope note (not this diff): with the default `_classify`, the gate classes
  `sudo rm -rf /tmp/x` as `mutating`, so a plain `y` approves it. That comes from the
  existing gate and #197 (command semantics) and is outside the scope of #74. It does mean
  that #78 must supply a real operand-aware classifier before destructive and privileged
  confirms work. Until then the default `_classify` returns `Operand.UNAVAILABLE`, so those
  classes always decline: safe, but not usable yet.

<!-- pdca:leaf-complete -->
