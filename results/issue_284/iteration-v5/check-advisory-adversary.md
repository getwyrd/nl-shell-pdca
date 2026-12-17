# Adversarial review — issue 284 (literal Bash text)

## Evidence: re-run, could not refute

- Green leg re-run at `$PDCA_TARGET` with the pinned walker (bashwalker 0.2.1, tree-sitter-bash 0.25.1): `tests/test_gate_text.py` gives 92 passed. The red leg in `gate-logs/C4-verify.log` shows 44 of 888 failing on the reverted base. Every new production-behaviour case fails as its own test, and the decision B and §5 feed controls pass in both legs, which matches the brief.
- The tests call the public `nl_shell.gate.classify` (`tests/test_gate_text.py:697-698`). They don't mock anything and don't re-implement the classifier.
- The budget pair is discriminating (`tests/test_gate_text.py:849-861`). If the outer walk were not charged, the second 682-statement inner walk would get 4,096 − 2,047 = 2,049 ≥ 2,047 units and pass. The test therefore proves that the outer walk counts, as the brief requires.

## Attacks that did not break the fix

All of these were run through `classify` for both origins, comparing base and patch:

- **Environment injection stays opaque:** `BASH_ENV=…`, `env PS4='$(…)' bash -xc`, `SHELLOPTS=`/`BASHOPTS=` prefixes and `sudo BASH_ENV=… bash -c`.
- **`eval -- 'sudo rm -rf /'`** matches the direct verdict.
- **Stacked here-strings:** `bash <<<'true' <<<'sudo rm -rf /'` reads the last feed and is rejected.
- **xargs and find:** `xargs -I {} bash -c 'rm {}'` and `find -exec bash -c 'rm {}'` stay opaque.
- **Nested `bash -s` fed by an outer feed** stays opaque.
- **Here-documents with `<<-`** stay unparseable or opaque.
- **`bash -c 'true' --norc`:** the `--norc` becomes `$0`, so the verdict is correct.
- **The previous round's issues are fixed:** `-k`/`-a` are dropped from `literal_options`, positional words are re-checked (`src/nl_shell/gate/rules.py:432`, `self.conservative(positional, …)`), and a stdin-fed program now passes `_Input(stdin.kind)` to its commands.
- **One change in proposal rejection was checked and is not a defect.** `eval sudo rm -rf /` (proposal) was rejected on base and is now non-rejected `privileged`. That is exactly the direct `sudo rm -rf /` verdict, which is what the brief asks for.

## Findings

- NEEDS-HUMAN [impl] — **Nested `trap` actions now run unassessed, and this lowers both the class and a proposal rejection.** The cause is at `src/nl_shell/gate/rules.py:466` together with the `alias`/`trap` row at `targets/ubuntu-26.04/commands.toml:563-568` (`operand_role = "stored-code"`, floor `session-altering`). Once the `bash -c` text is accepted as literal, its inner `trap` is classed only by the session-builtin floor. In a non-interactive `bash -c`, though, an `EXIT` trap runs **within this same command**. It is not stored for a later session.
  - **Case 1:** `sudo bash -c 'trap "rm -rf /" EXIT'` with origin `proposal`. On base: `privileged`, **rejected**, `runs code the gate cannot read`. Patched: `privileged`, **not rejected**, reasons only `requests elevation`, `not allowlisted`, `session builtin`. The recursive removal is never seen.
  - **Case 2:** `bash -c 'trap "sudo rm -rf /" EXIT'` (both origins). Base: `destructive`. Patched: `session-altering`, not rejected, with no elevation reason.
  - **Why it counts:** the brief excludes #206 stored-code analysis from scope, so this action text is unresolved executable text. The brief's invariant says such text "retains its conservative policy floor", and spec §4.1 (`docs/design/specs/policy-gate/v1.md:173-174`) only lists runtime-expanded text, file/pipe programs, expanding heredocs and other grammars as staying opaque. Stored-code operands are missing from that list.
  - **Fix:** inside a nested `BashText`, treat `operand_role = "stored-code"` operands as `code()` (OPAQUE, elevation-aware), or keep the enclosing text at decision B when it contains them. Add both cases to `test_unresolved_text_uses_decision_b` / `test_positional_words_keep_elevation`.
- NEEDS-HUMAN [human] — **For typed input, nested programs the walker flags as unreadable drop from `destructive` to the direct typed verdict.** The code path is `src/nl_shell/gate/__init__.py:213`: `pending=None` only blocks further nesting, while the inner layer's commands are still assessed under typed Rule 1, which only raises to `mutating`.
  - **Case:** `bash -c $'shopt -s expand_aliases\nalias x="sudo rm -rf /"\nx'` with origin `typed`. Base: `destructive`, opaque. Patched: `session-altering`, not rejected, with no elevation or removal reason. Executed, this really runs `sudo rm -rf /`, because aliases expand on the next line once `expand_aliases` is on.
  - **Brief conflict:** this follows the brief literally ("as the direct classifier does", Regression evidence ¶1, for `true &&`), and the direct typed form has the same verdict. But it conflicts with the brief's own invariant that "unresolved executable text retains its conservative policy floor". A human should decide whether walker-flagged untrusted nested text (alias definitions, read-changing shell options, "shell code the walker does not see") should keep the opaque floor for typed input, as opposed to plain syntax errors like `true &&`.
- **Minor, not tagged:** the threat-model sentence at `.oss-scanner/threat_model.md` (patch hunk, "Runtime-expanded text, pipes or files supplying code, unreviewed options and other grammars stay opaque") overstates coverage while the `trap` finding above stands. It should name stored-code operands inside nested programs, or the fix should make the sentence true.

<!-- pdca:leaf-complete -->
