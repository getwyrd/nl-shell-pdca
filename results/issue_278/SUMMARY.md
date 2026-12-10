# Result — issue 278 / triage-prompt-threat-model-severity

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: PR #277 (branch `fix/182-adr-0026-non-bug-priority`) adds to ADR-0026 §1
  (`docs/design/adr/0026-issue-priority-scheme.md:56-59` on that branch): for security
  reports the threat model's severity governs, mapped Critical→`sev:critical`,
  High→`sev:major`, Medium→`sev:minor`, Low→`sev:trivial`. But the automated triager only
  sees `.github/triage/prompt.md` (`run_classify` reads it at
  `.github/triage/triage_priority.py:627`; `classify_issue` at `:498` sends prompt + issue
  text), and the prompt still has only the general severity scale, where
  "`critical`: … or a secret leaks" (`prompt.md:18`). The threat model
  (`.oss-scanner/threat_model.md`, section *How we rate severity*, from line 373) rates
  several security outcomes differently, e.g. "secrets from the environment or command
  output reach the state block, the session log or `:context` despite the filter" is
  **Medium** (→ `sev:minor`), but the bot labels such a report `sev:critical`. So the bot
  cannot follow the rule the ADR now states. (Codex review P2 on #277.)
- Success criterion: The classifier's actual input (`prompt.md` as loaded by
  `run_classify`) states the threat model's Critical / High / Medium / Low criteria with
  their `sev:*` mapping, and that **when the model sets the `security` flag and the
  threat model rates the case**, that level takes precedence over the general
  descriptions; the general `critical` line keeps "or a secret leaks", so a secret leak
  the threat model does not rate is still `critical`; and every rated item listed under the threat model's *How we rate
  severity* appears in the prompt under the level the threat model gives it. A test in
  `.github/triage/test_triage_priority.py` reads both files and fails if a threat-model
  rated item is missing from the prompt or sits under a different level, if the
  precedence statement (tied to the `security` flag) is absent, or if the general
  `critical` line no longer covers a secret leak — red on the current branch head, green after the fix.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Give the classifier prompt the security-specific severity criteria and the
  precedence rule from ADR-0026 §1, consistent with the threat model. The precedence
  applies when the model sets the `security` flag (defined in the prompt's flags section)
  and the case is one the threat model rates; otherwise the general scale applies
  unchanged. Leave the general `critical` line as it is, including "or a secret leaks"
  (ADR-0026's §1 table on the onto branch keeps it too). Keep the prompt short: the threat model's items, not its prose. Add
  the consistency test. / out of scope: changing the threat model's ratings; changing
  ADR-0026 (its §1 text on the branch is correct); priority computation and overrides in
  `triage_priority.py`; the back-fill; #275 and #276.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): unverifiable — patch ships no test (changed: .github/triage/prompt.md .github/triage/test_triage_priority.py)
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — no security-relevant path touched
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

# Check review — issue 278 / triage-prompt-threat-model-severity

**Task under review:** ADR-0026 §1 (on PR #277) says the threat model's severity governs security reports, but the triage bot's only input, `.github/triage/prompt.md`, does not contain the threat model's ratings. As a result the bot rates every secret leak `critical`, including cases the threat model rates Medium. The fix adds the threat model's Critical/High/Medium/Low items, mapped to `sev:*`, to the prompt. They take precedence only when the `security` flag is set and the threat model rates the case. A consistency test keeps the prompt and the threat model in step.

**Target-state caveat:** `$PDCA_TARGET` was built from `7152ba0` (main), not from the onto branch `origin/fix/182-adr-0026-non-bug-priority`. The patch's hunk headers show onto-branch context: the line "Severity and reach set a priority for every type", and the test file at `:625`. The target has different wording at prompt.md:12 and the test file ends at `:530`. The patch still applied as-is: the content matches `patch.diff` exactly and only the hunk offsets differ. Citations below are against the target; anything specific to the onto branch is grounded on `patch.diff`. This is not a patch defect.

**What I re-ran myself** (in `$PDCA_TARGET`, `python3 -I -m unittest discover -s .github/triage`):
- **Patched:** 70 tests, `OK`, exit 0.
- **Prompt reverted, new test kept:** `FAILED (failures=2)`. The two failures are `test_prompt_rates_every_threat_model_item_at_its_mapped_level` and `test_threat_model_takes_precedence_only_for_flagged_rated_cases`.
  - `test_general_critical_severity_still_covers_secret_leaks` stays green before the fix. That is correct: it is a regression guard for the line the previous attempt wrongly removed.
- **Mutation probes** (each restored afterwards; the final tree is identical to `patch.diff`):

  | Mutation | Result |
  |---|---|
  | Delete a High item | FAIL, High |
  | Move a High item to Low | FAIL, High and Low |
  | Remove "or a secret leaks" from the general `critical` line | FAIL, the secret-leak test |
  | Delete the precedence paragraph | FAIL, the precedence test |

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief names the defect with grounded cites: prompt.md:18 has the general `critical` line with "or a secret leaks"; threat_model.md:373-406 is the *How we rate severity* list; triage_priority.py:627 is where `run_classify` loads the prompt. The success criterion is falsifiable offline, and the iteration-1 carry-forward (keep "or a secret leaks", tie precedence to the `security` flag) is spelled out. |
| C2 Reproduction (red pre-fix) | PASS | No C2 gate exists. My own re-run with prompt.md reverted and the new test kept: 70 tests, FAILED (failures=2), the two threat-model tests. Red is real and offline, as the brief's Falsifiability section predicts. |
| C3 Change | PASS | The diff is limited to the brief's scope: a new `## Threat-model severity` section in .github/triage/prompt.md (target lines 23-57) and a `SecuritySeverityPrompt` test class appended to test_triage_priority.py. ADR-0026, the threat model and `triage_priority.py` logic are untouched, and the general `critical` line (prompt.md:18) is unchanged. |
| C4 Verification (red→green) | PASS | The C4 gate log (gate-logs/C4-verify.log, exit 77) is `PDCA-UNVERIFIABLE`, as the brief expected, because `.github/` counts as non-behavioural. That is a gate limitation, not a patch defect. My own red→green re-run goes from 2 failures to 70 passing / OK, and the mutation probes show each assertion fails when its property is broken. |
| C5 Causal adequacy | PASS | The cause is missing information in the classifier's only input (`prompt.md` read whole at triage_priority.py:627). The fix adds that information and pins it to its source (threat_model.md:373) with a test, so it removes the cause rather than guarding a symptom. The symptom-guard smell-test does not fire: no capability probe or runtime guard is added. |
| T1 Structure | PASS | No gate is configured. On reading: the section sits right after the general severity scale (prompt.md:23), and the tests follow the file's existing `unittest.TestCase` style. One small point: the `security` flag is used at prompt.md:25 but only defined at prompt.md:81. That forward reference is acceptable for an LLM prompt and not worth an iteration. |
| T2 Shape | PASS | gate-logs/T2-threat-model.log: `PDCA-EVIDENCE: no security-relevant path touched`, exit 0. The threat model is deliberately left unchanged; it is the source being copied, and editing it is out of scope. |
| T3 Runtime | PASS | gate-logs/T3-suite.log: 1505 passed, 1 skipped, exit 0. That gate runs the nl-shell pytest suite, which does not include `.github/triage`. I covered that by running the triage unittest suite myself: 70 tests, OK. |
| T4 Contribution | N/A | The T4-contribution row is `deferred` (gate-logs/T4-contribution.log: `pr-description.md not drafted yet`). Its substantive audit re-runs at publish. The other T4 row, host-docs, passes (gate-logs/host-docs.log: docs-immutability OK, 0 broken links, 30 ADRs with 0 problems). |
| T5 Judgment | PASS | The prompt section copies the threat model's items word for word, not its prose, as the scope asks. The test compares items as sets per level in both directions, so a missing, extra or moved item fails it. Two minor brittleness points: the precedence test pins one exact sentence, and the parser expects the `- **Level:**` / `  - item` layout. Both fail loudly rather than silently, which suits a consistency check. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the prompt wording is enough for the bot to apply ADR-0026 §1 before the ~90-issue back-fill. Two things the offline tests cannot show: (1) whether the model reliably judges "the threat model rates the case", given that the threat model itself puts "session log" under both High (secret output → session log) and Medium (env/output secrets → session log despite the filter); (2) whether labels actually change, since the brief puts that out of scope. Suggested spot-check: run `run_classify` on a synthetic issue "env secret reaches `:context` despite the filter" and check the result is `sev:minor` with `security` set. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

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

### Advisory — security-review

# Security review — issue 278 / triage-prompt-threat-model-severity

**Attacker-reachable inputs touched: none.** None of the inputs the threat model lists as untrusted (`.oss-scanner/threat_model.md:61-106`: command output, file names, env vars, session state, model output, history, reader output, model socket, install artifacts, training data, dev teacher) reaches the changed lines. The patch edits a repo-owned, maintainer-controlled classifier prompt (`.github/triage/prompt.md:23-57`) and appends an offline test (`.github/triage/test_triage_priority.py:630-688`) that reads two checked-in files. Neither ships in nl-shell or runs on the user's machine.

What I checked:

- **Issue text going into the triage bot.** Anyone can file an issue, so the issue text is attacker-written, even though the threat model does not list it. The patch leaves its handling as it was. The text still arrives inside `<issue>` tags and the prompt says to treat it as data (`.github/triage/prompt.md:5`). `run_classify` still loads the prompt from `HERE / "prompt.md"` (`.github/triage/triage_priority.py:627`), and the code still computes the priority, not the model (`triage_priority.py:16`).
- **Could a reporter steer severity through the new section?** An issue author can describe a leak in the wording of a Medium item ("reaches the state block … despite the filter") to get `sev:minor` where the old prompt gave `sev:critical`. This is the rule the brief and ADR-0026 §1 intend, not a hole. The reporter can only lower the label on their own issue, maintainers can still override, and the general `critical` line still keeps "or a secret leaks" for leaks the threat model doesn't rate (`prompt.md:18`, pinned by `test_general_critical_severity_still_covers_secret_leaks`). No finding.
- **Undisclosed vulnerabilities.** The `vulnerability_report` suppression of public reasons (`prompt.md:97`, `triage_priority.py:407`) is unchanged. The new section adds no text that would make the bot quote or post report details. No finding.
- **Could the prompt drift from the threat model?** The new test parses `## How we rate severity` (`threat_model.md:373-406`) and checks that every rated item appears in the prompt under its mapped level. A later threat-model edit that isn't carried into the prompt fails the suite, and that closes the gap the brief describes. The items in `prompt.md:29-57` match `threat_model.md:379-406` word for word. The T3 log shows the suite green (1505 passed, 1 skipped). No finding.
- **The test itself.** It does only file reads under the repo (`tp.HERE`, `tp.HERE.parents[1]`): no subprocess, no network, no paths taken from input. No finding.
- **T2 gate:** "no security-relevant path touched". That matches my reading: the patch changes no runtime gate, classifier or confirm code.

**No security findings.** The patch changes no nl-shell runtime behaviour and does not weaken how the triage bot handles issue text from the public.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] CLEARED (maintainer, 2026-12-09): accepted; labelling is spot-checked in the back-fill dry run (`--limit 20`) after merge. — Validation — fitness-to-purpose — Decide whether the prompt wording is enough for the bot to apply ADR-0026 §1 before the ~90-issue back-fill. Two things the offline tests cannot show: (1) whether the model reliably judges "the threat model rates the case", given that the threat model itself puts "session log" under both High (secret output → session log) and Medium (env/output secrets → session log despite the filter); (2) whether labels actually change, since the brief puts that out of scope. Suggested spot-check: run `run_classify` on a synthetic issue "env secret reaches `:context` despite the filter" and check the result is `sev:minor` with `security` set.
- [x] CLEARED (maintainer, 2026-12-09): accepted as-is; widening the `security` flag definition filed as #279. — `.github/triage/prompt.md:25` makes the precedence depend on the `security` flag. But the flag's definition at `.github/triage/prompt.md:81` lists "a secret leaving the machine", and the brief's own motivating case does not obviously fit it. That case is "secrets from the environment or command output reach the state block, the session log or `:context` despite the filter" (Medium, `prompt.md:50-51`), and the secret stays local there: the model is local and so is the session log. A model that reads `:81` literally leaves `security` false. The precedence then does not apply, and the general `critical` line ("or a secret leaks", `:18`) labels the report `sev:critical` again. That is the exact mislabel #278 reports. The flag does arguably also cover it through "a check that can be bypassed" (the filter). Since actual labelling can't be tested offline, a human should decide whether to also widen the flag definition (for example to "a secret reaching a model, log or file it should not"), or whether to accept the current wording. This follows the sign-off choice from iteration 1, so it is a scope/fitness decision rather than a builder slip.
- [x] CLEARED (maintainer, 2026-12-09): accepted as-is; a "highest level wins" tie-break filed as #279. — The patch copies two ambiguities from the threat model into the classifier. It does so faithfully, so the threat model is the source, but the patch is what makes them affect labels:
- [x] CLEARED (maintainer, 2026-12-09): red→green reproduced independently on origin/fix/182-adr-0026-non-bug-priority with `python3 -I -m unittest discover -s .github/triage` — prompt change reverted: 73 ran, 2 failed; applied: 73 ran, OK. — C4 fix verified: bundle test red pre-fix, green post-fix (pytest) unverifiable — patch ships no test (changed: .github/triage/prompt.md .github/triage/test_triage_priority.py)

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: eduralph / 2026-12-09

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
