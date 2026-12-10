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
