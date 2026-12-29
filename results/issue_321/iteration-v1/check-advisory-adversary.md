# Adversarial review: issue 321

Verdict: I could not refute the fix or its red→green evidence. One finding needs a human decision, and one is a small documentation error (P3).

## Findings

- NEEDS-HUMAN [human] — `src/nl_shell/gate/__init__.py:243`: another form was found, details for the maintainer. As the brief's "Limits" and `SECURITY.md` ask, it is not described here. When typed, it is `mutating` and confirmable, and no reason names the hidden command. A harmless variant run in real bash 5.3.9 did run the command. The verdict is the same with 0.2.1 and 0.3.0, so this patch does not cause it. The patch's documents do not deny it either (`docs/design/specs/policy-gate/v1.md:734-735`). It does mean that the brief's reason for covering only these findings, that the gate still shows the real command for the others, does not hold in general. Decide whether to report it privately and track it as a follow-up; the brief puts other findings out of scope here.
- NEEDS-HUMAN [impl] — `docs/design/specs/policy-gate/v1.md:754-768`: the new cost list is wrong in one place and incomplete in two (P3, text only). `.oss-scanner/threat_model.md:255` points to it as the list of that cost. All of these are `rejected=False` with 0.2.1 and `rejected=True` on the patched tree, when typed:
  - Line 768 says a lone `$` as a plain argument is not rejected. `echo $\ x` is rejected, and the patch's own tests pin `printf %s $\ bash -c; …` as rejected. `for i in $ a; do ls; done` is also rejected, and it is not a command word, a value or a redirect text (line 766).
  - Harmless bash 5.3 `echo ${| REPLY=x; }` is now rejected. The patch pins this (`tests/test_policy_gate.py:109`), but §5 does not list it.
  - Line 755 says "with only blanks between them". Backticks with nothing between them (``echo `a``b` ``) are rejected too.

## Attempted, could not refute

- **Evidence.** I re-ran the five changed test files on the patched tree: 2980 passed with bashwalker 0.3.0, and 81 failed with 0.2.1. The 0.2.1 failures include the proposal cases, which the C4 red leg cannot show because it already runs 0.3.0. `gate-logs/C4-verify.log` shows 33 real assertion failures and no import errors. The tests call the public `classify` with the real walker, with no mock or copy of the rule.
- **Weak assertions.** The `>$ sudo true` case (`tests/test_policy_gate.py:455`) is not red in C4, because its redirect already rejects it. The brief says so, and the other typed cases for the same finding are red. The merged-backtick case compares the whole `reasons` tuple (`:543`).
- **Variants of the two findings.** I tried about 100 typed inputs: other pattern operators (`%%`, `^^`, `,`), process substitution in a pattern, tabs and several blanks after `$`, other redirect operators, groups, backslash-newline, and here-document bodies. Each one with a hidden `sudo` was rejected, or showed `requests elevation`, apart from the form in the first finding.
- **Looser verdicts.** I compared 0.2.1 with 0.3.0 on the patched tree, over the string literals in `tests/`, for both origins. The only looser verdicts were the two kinds the brief names: a proposal that only spells `PS4`, and the `printf %s $\ bash -c; …` line, which stays rejected.
- **Ways out in §5.** The replacements I ran through the classifier are confirmable: `$(…)` for backticks, the pattern assigned first, escaped pattern text, `<<<'$'`, and `$(date)` in a default word. Real bash gives the same result for the quoted and the escaped pattern.

Not checked: the ADR-0029 verdict diff. It is in the build notes, which this review does not get.

<!-- pdca:leaf-complete -->
