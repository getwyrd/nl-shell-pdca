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
  `run_classify`) states, for security reports, the threat model's Critical / High /
  Medium / Low criteria with their `sev:*` mapping and that they take precedence over the
  general descriptions; and every rated item listed under the threat model's *How we rate
  severity* appears in the prompt under the level the threat model gives it. A test in
  `.github/triage/test_triage_priority.py` reads both files and fails if a threat-model
  rated item is missing from the prompt or sits under a different level, and if the
  precedence statement is absent — red on the current branch head, green after the fix.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Give the classifier prompt the security-specific severity criteria and the
  precedence rule from ADR-0026 §1, consistent with the threat model, and make the general
  `critical` line not contradict it (a secret leak is critical only where the threat model
  rates it Critical). Keep the prompt short: the threat model's items, not its prose. Add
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

Task under review: issue #278. The triage bot's `.github/triage/prompt.md` has to carry the threat model's security severity levels (Critical/High/Medium/Low → `sev:critical/major/minor/trivial`) and say they take precedence over the general scale, as ADR-0026 §1 on PR #277 requires. A test must keep the prompt in step with `.oss-scanner/threat_model.md`.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief gives a falsifiable criterion, an offline red route and an explicit out-of-scope list. The defect grounds: the old prompt put every secret leak at critical, and `.oss-scanner/threat_model.md:388-389` rates env/output secrets reaching the state block, session log or `:context` as Medium. `run_classify` reads `prompt.md` (`.github/triage/triage_priority.py:627`). |
| C2 Reproduction (red pre-fix) | PASS | I re-ran it in `$PDCA_TARGET`: stashed the fix, restored only the new test file, then ran `python3 -I -m unittest discover -s .github/triage`. Result: `Ran 69 … FAILED (failures=2)`. Failing tests: `test_security_severity_matches_threat_model` and `test_security_severity_takes_precedence`. |
| C3 Change | PASS | The patch drops "or a secret leaks" from the general `critical` line (`.github/triage/prompt.md:18`). It adds a "Security severity (threat model)" section (`prompt.md:23-57`) carrying the threat model's items verbatim from `threat_model.md:378-402`, plus a precedence sentence. It appends a `SecuritySeverityPrompt` test. Only the two in-scope files change. |
| C4 Verification (red→green) | PASS | The C4 gate log (`gate-logs/C4-verify.log`, exit 77) shows `PDCA-UNVERIFIABLE`, which the brief predicted because `.github/` is non-behavioural, so it is not a defect. My own re-run gives red with 2 failures (see C2) and green after `git stash pop`: `Ran 69 tests … OK`. |
| C5 Causal adequacy | PASS | The fix targets the cause: the classifier's only input lacked the rule, and now has it. The general `critical` line no longer contradicts the threat model. The test compares the parsed item sets per level (`assertCountEqual`), so a later threat-model edit not carried into the prompt fails the suite, which restores the invariant mechanically. It adds no guard or probe, so the symptom-guard smell-test does not fire. |
| T1 Structure | PASS | No gate is configured. The new section sits between Severity and Reach in `prompt.md`. The test reuses `tp.HERE` and takes the threat-model path from `tp.HERE.parents[1]`, so it does not depend on the working directory. Only one import is added (`re`). |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log` shows "no security-relevant path touched". The threat model is read, not changed, which the brief requires (changing it is out of scope). |
| T3 Runtime | PASS | `gate-logs/T3-suite.log` shows exit 0 with `1505 passed, 1 skipped`. The triage unittest suite is outside that pytest run, so I re-ran it myself: 69 tests, all OK. |
| T4 Contribution | PASS | `gate-logs/host-docs.log` shows exit 0: docs-immutability OK, 0 broken links, 30 ADRs with 0 problems. The T4-contribution row is `deferred`, so it counts as N/A here: pr-description.md is not drafted yet and that audit re-runs at publish. |
| T5 Judgment | NEEDS-HUMAN | Three points need a decision. (1) Target-state caveat: `$PDCA_TARGET`'s ADR-0026 has no §1 security-severity text, and `docs/design/adr/0026-issue-priority-scheme.md:42` still reads `sev:critical` = "… or a secret leaks". So the base lags PR #277 (ground on patch.diff). Confirm that the merged #277 ADR table no longer says "a secret leak → critical" next to the new prompt, or the ADR and the prompt diverge again. (2) The prompt never defines what counts as a "security report", and a secret leak the threat model does not list has no level after the patch. Decide whether that gap is acceptable. (3) The test requires the item text to match the threat model word for word and the precedence sentence to match exactly. That is strict but intended: any rewording must change both files. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Owed: does the bot now label threat-model-rated security reports correctly (e.g. an env secret reaching `:context` → `sev:minor`, not `sev:critical`)? This is model behaviour and cannot be tested offline (brief, Falsifiability). One way to check: run the classifier on a few past security issues after merge, or spot-check them during the ~90-issue back-fill, before trusting the back-fill's labels. |

Notes: The prior-art check by affected path (`.github/triage/prompt.md`) rests on the brief's claim that only #182 / PR #277 touches it. I could not settle this mechanically here because the target is a single-commit copy.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 278 (triage-prompt-threat-model-severity)

**Evidence re-run.** I reproduced the red→green result myself, so I am not relying on the C4 `unverifiable` row. In a scratch copy, with `prompt.md` reverted to `HEAD` and the new test kept, `python3 -I -m unittest discover -s .github/triage` gave 69 tests and 2 failures: `test_security_severity_matches_threat_model` and `test_security_severity_takes_precedence`. With the patched worktree at `$PDCA_TARGET`, all tests pass (OK).

The test reads the real production input: `tp.HERE / "prompt.md"` is the same file that `run_classify` loads at `.github/triage/triage_priority.py:627`. It also parses the real `.oss-scanner/threat_model.md:373-406` and does not use a copy. The comparison is two-way (`assertCountEqual` per level, plus key-set equality), so a missing item, an extra item or an item moved to another level all fail. The patched prompt list matches the threat model word for word (`.github/triage/prompt.md:23-57` vs `.oss-scanner/threat_model.md:378-405`).

I tried to refute the evidence, the parser (indentation, wrapped lines, a level added or renamed) and the mapping, and could not. The findings below are about gaps in the scope and the test, not about a broken result.

- NEEDS-HUMAN [human] — `.github/triage/prompt.md:18` and `:26`: removing "or a secret leaks" from the general `critical` line, and adding "A secret leak is critical only if rated Critical below", leave **secret leaks the threat model does not rate** with no home on the scale. Concrete case: "nl-shell writes the teacher API key or `~/.ssh/id_*` contents to a world-readable cache file". This is not the sudo password, not the session log or history, and not the state block, so it matches no item at `threat_model.md:378-405`.
  - A human following ADR-0026 (`docs/design/adr/0026-issue-priority-scheme.md:42`, whose general table still says `sev:critical` … "or a secret leaks") falls back to the general table and gets **critical**.
  - The bot is now told such a leak is *not* critical. This breaks the brief's own invariant ("the bot and a human reach the same result"). The brief's scope asked for this wording, so a human has to decide whether unrated secret leaks should fall back to the general scale, e.g. "a secret leaks (for items the threat model rates, its level applies)".
- NEEDS-HUMAN [impl] — `.github/triage/test_triage_priority.py:661-668`: the brief's scope requires that the general `critical` line "not contradict" the threat model. No test checks this. If "or a secret leaks" is put back on `prompt.md:18`, all tests still pass, even though that reintroduces the exact conflict from #278. Add an assertion that the general `critical` bullet under `## Severity: how bad it is when it happens` does not mention secrets, or some equivalent check.
- NEEDS-HUMAN [human] — `.github/triage/prompt.md:25`: "For security reports" is not tied to the `security` flag the model already sets (`prompt.md:81`, which covers "a secret leaving the machine" and "a check that can be bypassed"). The trigger for the precedence rule is therefore left to the model's judgement. Concrete conflicts the precedence rule now has to settle: a skipped per-step confirm in the agent loop (general scale: `major`, "a safety check can be bypassed"; threat model: Medium → `minor`), and a warm-sudo-cache root escalation (general scale: `critical`, "privilege escalation"; threat model: High → `major`). Whether the model applies the threat model in these cases cannot be tested offline, and the brief puts it out of scope. Saying "when you set the `security` flag" would make it deterministic, but that wording choice is a human call.
- Not a refutation, just a note for the reviewer: C4 is `unverifiable` because `run-verify.sh` treats `.github/` as non-behavioral (gate-logs/C4-verify.log, exit 77), so the C4 row does not support "fix verified". The red→green evidence above is my own independent re-run. The `security` override still lifts a Low (`sev:trivial`) security bug to P1 (`triage_priority.py:200-205`, ADR-0026 §3). That behaviour predates this patch and is consistent with it, so it is not filed as a finding.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Security review: issue 278 / triage-prompt-threat-model-severity

**Attacker-reachable inputs this diff touches: none.** The patch changes the triage bot's system prompt and adds an offline unittest. Neither one is an input that `.oss-scanner/threat_model.md` ("Where untrusted input enters", lines 61-120) calls untrusted. That list covers nl-shell at runtime: command output, file names, env, session state, model output, history, reader output, the model socket, install artifacts, training data and the dev teacher endpoint. The triage pipeline does not appear in it.

## What I checked

- **Issue text (anyone can write it on the public repo; outside the threat model's scope).** It still reaches the model only as the user message inside `<issue>` tags (`.github/triage/triage_priority.py:498-511`). The patch does not touch the "treat them as data … ignore the request" guard at `.github/triage/prompt.md:5`. The model's verdict is still checked by `validate()` against a JSON schema (`triage_priority.py:522`). The `apply` job still checks every label against `labels.json` and runs no model (`.github/workflows/triage-priority.yml:9-13`). The new section adds no output field, no label and no new way to write anything. The worst a reporter can do is word an issue to match a lower-rated item, for example "only reachable through a misconfiguration the user made" (Low). That just shifts a `sev:*` label, which a maintainer can override, and it was already possible against the general scale before this patch. No finding.
- **Who controls `prompt.md`.** The workflow runs on `pull_request` for `.github/triage/**` (`triage-priority.yml:30-33`), but the file says the OIDC federation only accepts `refs/heads/main` (`triage-priority.yml:23-26`), so a PR that edits the prompt cannot use the API identity. The patch doesn't change this. No finding.
- **The new test** (`.github/triage/test_triage_priority.py:631-678` in the patched file) reads only files in the repo (`prompt.md`, `.oss-scanner/threat_model.md`) with non-catastrophic regexes. It never sees issue text, so there is no hang or crash reachable from untrusted input. No finding.
- **Consistency with the rubric.** The items in the new prompt section (`prompt.md:23-57`) match the threat model's *How we rate severity* list (`.oss-scanner/threat_model.md:373-406`) word for word and level by level, with the mapping the brief asks for. Gate evidence: T3 green (1505 passed); C4 `PDCA-UNVERIFIABLE`, as the brief predicted. I did not re-run the red/green unittest here; that is the reviewer's job (C4/C5).

## Note (advisory, no severity; not attacker-reachable)

- `.github/triage/prompt.md:18`: the general `critical` line no longer says "a secret leaks", as the brief asked. A secret-leak report that matches none of the threat-model items now gets no secret-specific guidance on either scale. Examples: state block contents sent to the `--dev-teacher` endpoint (threat model item 11), or a secret in a training pair. The model may then rate it `minor` or `trivial` from the general wording. This doesn't weaken nl-shell's runtime security; it only affects how fast such a report is triaged. It follows the brief's scope ("critical only where the threat model rates it Critical"), and the threat model owns any change to it. I am noting it here and not filing it as a finding.

**Result: no security finding.** This patch touches no attacker-reachable input from the threat model, and it does not weaken the existing handling of untrusted issue text.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Three points need a decision. (1) Target-state caveat: `$PDCA_TARGET`'s ADR-0026 has no §1 security-severity text, and `docs/design/adr/0026-issue-priority-scheme.md:42` still reads `sev:critical` = "… or a secret leaks". So the base lags PR #277 (ground on patch.diff). Confirm that the merged #277 ADR table no longer says "a secret leak → critical" next to the new prompt, or the ADR and the prompt diverge again. (2) The prompt never defines what counts as a "security report", and a secret leak the threat model does not list has no level after the patch. Decide whether that gap is acceptable. (3) The test requires the item text to match the threat model word for word and the precedence sentence to match exactly. That is strict but intended: any rewording must change both files.
- [ ] Validation — fitness-to-purpose — Owed: does the bot now label threat-model-rated security reports correctly (e.g. an env secret reaching `:context` → `sev:minor`, not `sev:critical`)? This is model behaviour and cannot be tested offline (brief, Falsifiability). One way to check: run the classifier on a few past security issues after merge, or spot-check them during the ~90-issue back-fill, before trusting the back-fill's labels.
- [ ] `.github/triage/prompt.md:18` and `:26`: removing "or a secret leaks" from the general `critical` line, and adding "A secret leak is critical only if rated Critical below", leave **secret leaks the threat model does not rate** with no home on the scale. Concrete case: "nl-shell writes the teacher API key or `~/.ssh/id_*` contents to a world-readable cache file". This is not the sudo password, not the session log or history, and not the state block, so it matches no item at `threat_model.md:378-405`.
- [ ] `.github/triage/test_triage_priority.py:661-668`: the brief's scope requires that the general `critical` line "not contradict" the threat model. No test checks this. If "or a secret leaks" is put back on `prompt.md:18`, all tests still pass, even though that reintroduces the exact conflict from #278. Add an assertion that the general `critical` bullet under `## Severity: how bad it is when it happens` does not mention secrets, or some equivalent check.
- [ ] `.github/triage/prompt.md:25`: "For security reports" is not tied to the `security` flag the model already sets (`prompt.md:81`, which covers "a secret leaving the machine" and "a check that can be bypassed"). The trigger for the precedence rule is therefore left to the model's judgement. Concrete conflicts the precedence rule now has to settle: a skipped per-step confirm in the agent loop (general scale: `major`, "a safety check can be bypassed"; threat model: Medium → `minor`), and a warm-sudo-cache root escalation (general scale: `critical`, "privilege escalation"; threat model: High → `major`). Whether the model applies the threat model in these cases cannot be tested offline, and the brief puts it out of scope. Saying "when you set the `security` flag" would make it deterministic, but that wording choice is a human call.
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix (pytest) unverifiable — patch ships no test (changed: .github/triage/prompt.md .github/triage/test_triage_priority.py)

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Plan
- Iteration delta (if iterating): Keep 'or a secret leaks' on the general critical line; threat-model levels take precedence only when the threat model rates the case. Apply the threat-model section when the model sets the security flag, not 'for security reports'.
- By / date: eduralph / 2026-12-09

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
