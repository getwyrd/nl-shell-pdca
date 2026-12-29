# Adversarial review: issue 321

No implementation defect found. Two points need a human decision.

## Findings

- NEEDS-HUMAN [human] — `src/nl_shell/gate/__init__.py:75-82`: the pin plus the typed rule rejects very common, harmless input that the brief's "Accepted cost" list does not name. `echo "$USER $(date)"`, `git commit -m "$x $(date)"` and `echo "$(date) $(date)"` are `rejected=True` for typed input and for proposals with 0.3.0. With 0.2.1 the first two were `rejected=False` for both origins. The gate already reads and classes the command in these forms: `echo "$USER $(sudo id)"` is `privileged` (`tests/test_policy_gate.py:449`). So the reason for the typed rule, a command that neither the class nor the reasons show, does not apply to them. The patch follows the brief and documents the cost (`docs/design/specs/policy-gate/v1.md:761-764`). The open question is whether to accept it, or to ask bashwalker for a narrower finding first. For proposals the pin alone causes the rejection.
- NEEDS-HUMAN [human] — `src/nl_shell/gate/__init__.py:240-246`: another form was found, details for the maintainer. The form is withheld here, as the brief's "Limits" and `SECURITY.md` ask. In a random search against real bash with a harmless stub for `sudo`, some inputs ran the stub while the gate said `mutating`, `rejected=False`, with no reason about `sudo`. For some of them bashwalker 0.3.0 reports no finding at all, so a proposal is confirmable too. The two such inputs I compared give the same verdict with 0.2.1, so this is not a regression. No text in the patch is wrong because of it: `v1.md:734-735` says that not every hidden command is reported. It needs a private report, not a rebuild.

## Refutation attempts that failed

- **Red→green evidence.** `gate-logs/C4-verify.log` shows 50 of 3038 failing without the fix, and the listed failures I read are typed cases of the new rule and its changed expectations. I re-ran `tests/test_policy_gate.py` and `tests/test_bashwalker_pin.py` on the patched tree: 694 passed with bashwalker 0.3.0; 105 failed and 589 passed with 0.2.1. The tests call the public `classify`, not a copy. I did not re-run the whole suite; for that I rely on `gate-logs/T3-suite.log` (8463 passed, 2 skipped).
- **Weak assertions.** `test_hidden_command_findings_are_rejected` checks class, `rejected` and the full finding text, so a renamed finding fails it. `test_other_forms_and_findings_are_unchanged` compares the whole `reasons` tuple. The merged-backtick case keeps its exact reasons.
- **Variants of the two findings.** About 85 inputs, typed: other `${…}` operators, backticks in default and replacement words, process substitution in a pattern, here-document bodies, `<<<$` before two blanks, a tab or a newline, and `$` in redirects, assignments, `for`, `select` and `case`. None of these hid `sudo` in input that can be confirmed, apart from `echo ${#x#$(sudo id)}`, which bash refuses as a bad substitution without running it, and `eval '…'`, which the gate marks as code it cannot read.
- **Nested scripts.** With the clean launcher, the rule also applies to the script given with `-c`, with a here-string or with a here-document.
- **Documents.** The ways out in `v1.md:756-794` that I tried behave as written. Removing `<<<$  sudo true` from the residual gaps in `.oss-scanner/threat_model.md` is correct: it is now rejected.

<!-- pdca:leaf-complete -->
