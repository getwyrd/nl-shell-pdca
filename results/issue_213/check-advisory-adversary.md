# Adversarial review: issue 213, iteration 3

I could not refute the fix within the scope of the brief. There are no `[impl]` findings.

## For the human

- NEEDS-HUMAN [human] — `src/nl_shell/gate/__init__.py:238-244`: another form was found, details for the maintainer. For it, typed input stays `rejected=False` with the patch, as on the base. The brief puts other forms out of scope and `SECURITY.md:27-32` asks for private reports, so it is not described here. The patch does not claim to cover every form (`docs/design/specs/policy-gate/v1.md:730`), so this is not a defect of the diff. Decide whether it needs a private report before #213 is closed as fully solved.
- NEEDS-HUMAN [human] — `docs/design/specs/policy-gate/v1.md:724-747`: rejecting these two findings for typed input is a policy choice that the tests cannot settle. Everyday harmless input is now refused without a confirm, for example typed ``git commit -F - <<E⏎fix `foo`⏎E`` (`rejected=False` on the base, `True` with the patch). The text names this kind of cost correctly. Sign-off must accept the cost, and also that a new rejection stays in policy-gate v1.

## Attempts that did not refute the fix

- **Red→green, `tests/test_policy_gate.py:329-458`.** I re-ran the file with the pinned `bashwalker==0.2.1`, `tree-sitter==0.27.0` and `tree-sitter-bash==0.25.1`. Without the production change: 29 failed, 505 passed. With it: 534 passed. This matches `gate-logs/C4-verify.log`. The 29 failures are all typed cases. The tests call the public `classify`, so they exercise the production path. I did not re-run the whole suite (T3); I only read its log.
- **Tests that pass for the wrong reason.** The new cases check class, rejection and the exact reason. "Must not change" compares the full tuple of reasons and passes on the base too. If a later bashwalker renames a finding, the set at `src/nl_shell/gate/__init__.py:75-80` stops matching and the typed cases fail, as the brief asks.
- **A lowered class, `src/nl_shell/gate/__init__.py:241-242`.** The new branch calls `reject` in place of `raise_to("mutating", …)`. `_Tally.reject` (`:124-126`) also raises to `mutating`, so the class cannot drop. `privileged`, `destructive` and `session-altering` cases keep their class.
- **Other positions of the two forms.** I classified about 45 more inputs on the base and with the patch: `[[ ]]`, `case`, `for`, arithmetic, process substitution, `coproc`, subscripts, CRLF, an unclosed backtick, a double-quoted launcher script. Every input for which bashwalker reports one of the two findings is rejected. No other verdict changed.
- **Text the gate does not read.** The launcher behind a second `env`, `find -exec`, `xargs` or `sudo`, and `eval`, keep their floor. This agrees with `docs/design/specs/policy-gate/v1.md:731-733` and with the launcher rule in the same spec.
- **The corrected claims from iterations 1 and 2, `docs/design/specs/policy-gate/v1.md:734-747`.** In bash 5.3.9, escaped backticks, `<<\E`, `<<-\E`, `<<E"F"` and `<<$'E'` print the backticks and run nothing, as the text says. Whole delimiters in plain quotes are not rejected, also with a space, a dot or a hyphen in them, and with `<<-`. The `$(…)` case is `privileged` with "requests elevation" and rejected. These cases are now pinned in the tests, apart from the delimiters with a space, dot or hyphen and the quoted `<<-` forms.

<!-- pdca:leaf-complete -->
