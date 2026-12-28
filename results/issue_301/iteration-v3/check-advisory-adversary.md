# Adversarial review: decision B′ partial evidence (iteration 3)

Two concrete failing cases, both P3. Neither lowers a verdict below today's floor.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:750`: **rule 1 drops an option completed *before* `--` when the word after `--` starts with `-`.** `bash -c 'sudo -S -- -x $x'` and `bash -c 'sudo -S /usr/bin/rm -- -f $x'` are `destructive` and **not rejected** in both origins, with only the opaque reason.
  - The rule 2 twins (`bash -c "sudo -S -- -x $x"`, `bash -c "sudo -S /usr/bin/rm -- -f $x"`) and the direct commands are `privileged` and rejected with `forbidden stdin option`. So the gate says less when it has every byte than when it has only a prefix.
  - Cause: the `--` guard returns for the whole text, wherever the `--` stands. It is the rule 1 form of the loss that iteration 1 reported for rule 2.
  - `docs/design/specs/policy-gate/v1.md:241` documents the blanket exception. The brief, however, asks for the opaque verdict on "an option after the end-of-options marker" only "absent an independent prior reason", and `-S` is one.
  - Deleting the guard is not the fix: `sudo -- -S $x` is a pinned near miss (`tests/test_gate_partial_evidence.py:141`). Keep the effects of options completed before the marker, add both-origin tests for the two commands above, and correct the spec sentence.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/parse.py:328`: **`_DROPS` misses Unicode spaces that the walk also drops, so rule 1 wrongly rejects typed input.** Take `bash <U+2003> -c 'sudo -S $x'` (a bare em space as its own word).
  - Bash passes three arguments, the first being U+2003, so it would try to run a script of that name. `-c` is not its first argument. Confirmed with real bash.
  - The walk publishes only `bash`, `-c`, `sudo -S $x`. The source has no `_DROPS` match, so `respelled == source` (`parse.py:374`) accepts the words as complete.
  - Result: `privileged` and rejected, typed input included, with `forbidden stdin option`. The base gives typed input an unrejected `destructive`. U+1680, U+2028 and U+3000 behave the same; U+00A0, U+202F and U+200B do not.
  - This contradicts the spec condition that the walk "must also have published every argument" (`docs/design/specs/policy-gate/v1.md:226`). The hidden-argument tests cover only escaped blanks, `\v`, `\f`, `\r` and closes. Low impact: it only over-raises, and the input already carries a hidden-character warning.

Attempted and could not refute:

- **Red→green.** Reproduced with the pinned walker: 337 passed at `$PDCA_TARGET`; 128 failed and 209 passed with the same test file on the pre-fix base, matching C4. The tests call the public `gate.classify` with the shipped Ubuntu policy. I did not re-run the whole T3 suite; its frozen log shows 6187 passed, 2 skipped.
- **Raises only.** I compared base and patched verdicts on 29,784 generated commands (wrappers, redirects, feeds, assignments, session changes, malformed text) in both origins. No class was lowered, and no rejection or reason was lost.
- **Rule 2 over-raising.** For each raised prefix in that corpus, I replaced `$x` with five literal completions. Each direct command carried the added reasons, and the typed rejection where there was one. The iteration 2 `-h VALUE` defect is fixed.
- **Argument proof against real bash.** Of 6,181 generated spellings, 1,013 gained the `-S` evidence. Apart from the Unicode-space case above, the only mismatches were two inputs whose own redirects fail, so bash never starts the command. The iteration 2 `bash\ -c` defect is fixed.

<!-- pdca:leaf-complete -->
