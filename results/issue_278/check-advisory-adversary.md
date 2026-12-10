# Adversarial review — issue 278 / triage-prompt-threat-model-severity

**Evidence re-run (red→green):** I ran `python3 -I -m unittest discover -s .github/triage` on `$PDCA_TARGET` with the patch: `Ran 70 tests … OK`. I then ran it on a copy in my cwd with `prompt.md` set back to `HEAD`: `FAILED (failures=2)`. The two failures were `test_prompt_rates_every_threat_model_item_at_its_mapped_level` and `test_threat_model_takes_precedence_only_for_flagged_rated_cases`. So the red→green claim holds. The tests read the production files: `tp.HERE / "prompt.md"`, the same path `run_classify` loads at `.github/triage/triage_priority.py:627`, and the real `.oss-scanner/threat_model.md`. They do not use a copy.

I tried to break the evidence and the test in these ways and could not:
- A rated item missing from the prompt, an extra item, or an item under the wrong level each fails `assertCountEqual` (`.github/triage/test_triage_priority.py:671`).
- A new or renamed threat-model level fails `assertEqual(set(expected), set(labels))` (`:668`).
- A parse that silently returns nothing is caught by `assertTrue(expected[level])` (`:670`).
- Lines that wrap onto a second line are joined the same way for both files (`:652-653`).
- The prompt's items match `.oss-scanner/threat_model.md:378-406` exactly, word for word.
- "or a secret leaks" is still on the general line (`.github/triage/prompt.md:18`).

Findings:

- `.github/triage/test_triage_priority.py:683-688` (`test_general_critical_severity_still_covers_secret_leaks`) already passes before the fix. It guards against a regression of the iteration-1 mistake, but it is not part of the red proof. Only 2 of the 3 new tests go red. This matches the brief's wording ("fails if … no longer covers"), so it is not a defect. Just don't count it as red evidence.
- The gates did not verify this fix (`check-gates.json` C4 / T3). C4 is `unverifiable` (`gate-logs/C4-verify.log`: "patch ships no test"). T3 ran the nl-shell pytest suite (1505 passed), which by the C4 log's own account does not collect `.github/triage`. The only red→green evidence is the manual unittest run above, which I reproduced. "overall: pass" must not be read as meaning a gate checked this criterion.
- NEEDS-HUMAN [human] — `.github/triage/prompt.md:25` makes the precedence depend on the `security` flag. But the flag's definition at `.github/triage/prompt.md:81` lists "a secret leaving the machine", and the brief's own motivating case does not obviously fit it. That case is "secrets from the environment or command output reach the state block, the session log or `:context` despite the filter" (Medium, `prompt.md:50-51`), and the secret stays local there: the model is local and so is the session log. A model that reads `:81` literally leaves `security` false. The precedence then does not apply, and the general `critical` line ("or a secret leaks", `:18`) labels the report `sev:critical` again. That is the exact mislabel #278 reports. The flag does arguably also cover it through "a check that can be bypassed" (the filter). Since actual labelling can't be tested offline, a human should decide whether to also widen the flag definition (for example to "a secret reaching a model, log or file it should not"), or whether to accept the current wording. This follows the sign-off choice from iteration 1, so it is a scope/fitness decision rather than a builder slip.
- NEEDS-HUMAN [human] — The patch copies two ambiguities from the threat model into the classifier. It does so faithfully, so the threat model is the source, but the patch is what makes them affect labels:
  - Overlap: High includes "secret output reaches … the session log" (`prompt.md:44-45`), and Medium includes "secrets from … command output reach … the session log … despite the filter" (`prompt.md:50-51`). One report matches both, so the bot can choose either `sev:major` or `sev:minor`.
  - Low's "issues only reachable through a misconfiguration the user made" (`prompt.md:57`) is a rule about how a case is reached, not a kind of outcome. Read literally with the precedence at `:25`, it can push a Critical outcome down to `sev:trivial`, for example a sudo-password leak that only happens with an unusual user config.

  Changing the threat model's ratings is out of scope (brief). A human should decide whether the prompt needs a tie-break line, such as "if several levels match, use the highest".
- No impact on priority computation, checked as an attack: `FLOORS["security"] = (1, …)` (`.github/triage/triage_priority.py:76`) sets a P1 floor whenever the flag is set. Moving a flagged case from critical to minor therefore only changes the `sev:*` label and P0 vs P1. No flagged security bug can fall below P1. I found no failing case.

Verdict: I tried to refute the red→green evidence, the test's coverage of missing, extra and moved items, the precedence wording, the kept "or a secret leaks" line, and the priority impact, and could not. My doubts are about how the model will behave with the flag definition and the copied threat-model ambiguities. Those are human decisions, not implementation defects.

<!-- pdca:leaf-complete -->
