# Brief — issue 278 / triage-prompt-threat-model-severity

> The Plan artifact. Do reads ONLY this file.

- **Slug:** triage-prompt-threat-model-severity
- **Defect:** PR #277 (branch `fix/182-adr-0026-non-bug-priority`) adds to ADR-0026 §1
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
- **Success criterion:** The classifier's actual input (`prompt.md` as loaded by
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
- **Falsifiability:** Red is reachable offline: `python3 -I -m unittest discover -s
  .github/triage -v` with the new test and the current `prompt.md`. The C4 gate
  (`engine/scripts/run-verify.sh`) treats `.github/` as non-behavioral and will report
  `PDCA-UNVERIFIABLE`; Do MUST run the unittest suite with the prompt change reverted
  (new test red) and applied (all green) and record both outputs (exit code, counts,
  failing test names) in build-notes.md. Whether the model then *labels* such reports
  correctly is not testable offline and is out of scope for the criterion.
- **Invariant to restore:** The rules ADR-0026 states for automated triage are the rules
  the classifier is given: anything the ADR says the bot applies must be present in the
  bot's input (ADR-0026 §4: the bot follows "the same rules, so the bot and a human reach
  the same result"). Kept in step mechanically, so a later edit to the threat model's
  severity list that is not carried into the prompt fails the triage tests.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Onto branch:** origin/fix/182-adr-0026-non-bug-priority
- **Depends on:** 182
- **Ordering note:** Stacks as a commit onto PR #277 (bundle 182, COMPLETE, open draft PR)
  so the fix lands before the post-merge back-fill over ~90 issues runs.
- **Surfaces:** data
- **Difficulty:** low
- **Scope:** Give the classifier prompt the security-specific severity criteria and the
  precedence rule from ADR-0026 §1, consistent with the threat model. The precedence
  applies when the model sets the `security` flag (defined in the prompt's flags section)
  and the case is one the threat model rates; otherwise the general scale applies
  unchanged. Leave the general `critical` line as it is, including "or a secret leaks"
  (ADR-0026's §1 table on the onto branch keeps it too). Keep the prompt short: the threat model's items, not its prose. Add
  the consistency test. / out of scope: changing the threat model's ratings; changing
  ADR-0026 (its §1 text on the branch is correct); priority computation and overrides in
  `triage_priority.py`; the back-fill; #275 and #276.
- **Repro instruction:** On `origin/fix/182-adr-0026-non-bug-priority`: compare
  `.github/triage/prompt.md:16-21` with `.oss-scanner/threat_model.md:373-406` — the
  prompt has no threat-model levels and puts every secret leak at `critical`, while the
  threat model puts env/output secrets reaching the state block, session log or
  `:context` at Medium.
- **External dependencies:** none
- **Test file:** `.github/triage/test_triage_priority.py` (append). Not seen by C4 — see
  Falsifiability.
- **Citations expected:** Do must cite path:line on the onto branch for every change.
  Reading `.oss-scanner/threat_model.md` *How we rate severity* (from line 373) is
  required, as the source of the items.
- **Prior-art check (triage cycles):** Only #278 (filed from the Codex review on #277).
  #182 / bundle 182 introduced the ADR rule; nothing else touches `prompt.md`.
- **Disposition hint:** likely-fix

## STOP discipline

Draft only until Check sign-off. Do not branch, push or open a PR; the publish step stacks
the commit onto PR #277's branch after sign-off. The PR MUST NOT be marked ready before
sign-off accepts.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Keep 'or a secret leaks' on the general critical line; threat-model levels take precedence only when the threat model rates the case. Apply the threat-model section when the model sets the security flag, not 'for security reports'.
- Previous attempt preserved in `iteration-v1/`. Its threat-model section (every rated item copied verbatim under its level) and its consistency test were good; keep them. What changes: do not remove "or a secret leaks" from the general `critical` line (that left unrated leaks, e.g. an API key written to a world-readable file, with no level), and tie the precedence to the `security` flag instead of "for security reports".
