# Build notes — issue 278

## Target and rationale

- Base: `origin/fix/182-adr-0026-non-bug-priority` at `9fe3eff422f2f83a454f3ca0ddde31e62ac9c8ee`. The harness's detached HEAD differed, so I used a detached checkout of the exact onto commit inside `$PDCA_WORKTREE`.
- Added a 36-line policy section after the general severity scale (`.github/triage/prompt.md:16-23` on the onto branch). It copies all 21 rated items under their original levels (`.oss-scanner/threat_model.md:373-406`) and uses the ADR's four label mappings (`docs/design/adr/0026-issue-priority-scheme.md:53-56`). It tells the model to return the unprefixed severity value used by the schema (`.github/triage/triage_priority.py:63,128`).
- Addressed the carry-forward by making precedence conditional on setting `security` to true **and** the threat model rating the case. This uses the existing flag (`.github/triage/prompt.md:46-50`). In every other case the general scale applies, including the unchanged secret-leak clause (`.github/triage/prompt.md:18`).
- Appended three regression checks at `.github/triage/test_triage_priority.py:627`. They compare the source and classifier-input bullet lists per level while allowing line wrapping and item reordering, and separately pin the flag-qualified precedence and secret-leak fallback. This keeps the automated rules in step with the documented rules (`docs/design/adr/0026-issue-priority-scheme.md:22,53-56`).
- Ruled out just adding the four mappings or handling the example leak alone. The prompt loader sends only the prompt file as policy (`.github/triage/triage_priority.py:514-516,638,651`), so either approach would leave threat-model criteria out of the system input. Ruled out changing priority computation or testing live classification because the brief's observable is the policy text that gets sent, not a model's compliance with it.

## Red → green and refutation

Ran the triage suite named in `brief.md` and documented at `.github/triage/test_triage_priority.py:3`, bounded by `timeout 30s`.

```sh
timeout 30s python3 -I -m unittest discover -s .github/triage -v
```

- **(a) Genuine red — yes.** With the new tests present, I restored `.github/triage/prompt.md` from the exact onto commit and ran the suite. I repeated that revert after the first green and got the same result. Both red runs exited **1**, ran **73 tests**, and reported `FAILED (failures=2)` with no errors. Both failures were in `test_triage_priority.SecuritySeverityPrompt`:
  - `test_prompt_rates_every_threat_model_item_at_its_mapped_level` — `Missing section: Threat-model severity`.
  - `test_threat_model_takes_precedence_only_for_flagged_rated_cases` — `Missing section: Threat-model severity`.
  - With the production prompt restored to the patched version, the final run exited **0**, ran **73 tests**, and reported `OK` with no failures or errors.
- **(b) Production path — yes.** The tests read the real `(tp.HERE / "prompt.md")`, exactly the file `run_classify` reads and passes to `classify_issue` (`.github/triage/triage_priority.py:38,638,651`). That function sends the text as the system prompt (`.github/triage/triage_priority.py:514-516`). No stand-in prompt, SDK call, or claim about live model labels is needed.
- **(c) Fixture includes the fault — yes.** The red run reads the unchanged onto prompt, which preserves the general secret-leak clause but lacks the threat-model section (`.github/triage/prompt.md:18-23`), together with the actual threat-model list, including its Medium env/output secret-leak rating (`.oss-scanner/threat_model.md:396-399`). To refute false greens, I also ran each mutation of the real patched prompt independently. Each run executed **73 tests** and exited **1**:
  - Deleted the Low error-message leak item (`.oss-scanner/threat_model.md:403-404`) — the item check failed for Low.
  - Moved that item into Medium — the item check failed for Low and Medium.
  - Removed the `security` flag condition — the precedence check failed.
  - Removed `or a secret leaks` — the general critical check failed.

The brief identifies C4 as unable to exercise `.github/` changes. The evidence above comes from the actual offline triage suite, not a C4 result.

## Commit readiness

Activated the target's configured secret-guard hook in the detached checkout and ran `git hook run pre-commit` with both deliverable paths staged (`.pre-commit-config.yaml:1-9,14-38`). Exit 0. Both Gitleaks checks passed and the machine-local-files hook had no matching paths. The target's hook config contains no formatter. `git diff --cached --check` passed and `git apply --cached --check` accepted the exported patch against a fresh index of the onto commit. No commit, push or PR was made.
