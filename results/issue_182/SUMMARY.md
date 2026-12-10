# Result — issue 182 / adr-0026-non-bug-priority

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The Issue priority workflow gives a priority only to `bug` issues. ADR-0026
  defines severity and reach as failure descriptions, and `.github/triage/triage_priority.py:62-64`
  restricts `PRIORITISED_TYPES` to `("bug",)`, so every `enhancement`, `documentation` and
  `research` issue gets the comment row "no priority — ADR-0026 does not yet define a priority
  for … (#182)" (`triage_priority.py:366-368`) and no `sev:`/`reach:`/`priority:` labels. On
  getwyrd/nl-shell at 7152ba0, all 90 open issues without a `priority:*` label are non-bug
  (69 enhancement, 11 documentation, 10 research). Because the label floors in
  `LABEL_FLOORS` (`triage_priority.py:79-82`) are only reached on the bug path, a
  `release-gating` non-bug issue (e.g. #6) also gets no priority, contrary to ADR-0026 §3
  ("`release-gating` means at least P1, whatever the table says"). And since an issue is
  triaged only once (`skip_reason`, `triage_priority.py:289-308`: any earlier triage comment
  → "was already triaged"), those 90 issues can never get a priority from the workflow,
  even after the rule changes. Issue #182 also lists two gaps in the ADR itself: the
  `area:*` set misses parts of the repo (`backend.py`, `config.py`, `prompts.py`,
  `proposal.py`, packaging, `scripts/`, `.github/workflows`), and ADR-0026's severity scale
  is not mapped to the threat model's Critical/High/Medium/Low scale
  (`.oss-scanner/threat_model.md:373-400`), so one report can get two severities.
- Success criterion: With the patch applied, (1) `plan(...)` for a verdict of type
  `enhancement`, `documentation` or `research` with a placeable severity and reach adds the
  `sev:*`, `reach:*` and the `priority:P*` label that ADR-0026's §2 table and §3 overrides give
  (the same computation a `bug` gets), and no longer posts the "does not yet define a
  priority (#182)" row; (2) a non-bug issue carrying `release-gating` gets at least
  `priority:P1`; (2b) the security floor applies to `bug` only: a non-bug verdict with
  `flags.security` set gets the table priority (plus the release-gating, accessibility and
  deferred-review floors), e.g. `enhancement` × `sev:trivial` × `reach:adversarial` with
  the security flag → `priority:P3`, and its comment never calls it a "security or safety
  bug"; a `bug` with the security flag still gets at least P1; (3) a non-bug verdict marked unsure gets `needs-triage`, as a bug does;
  (4) an issue whose only triage comment came from the earlier pass that left it without a
  priority *because of its type* (open, no `priority:*`, no `needs-triage`) is eligible for
  exactly one further automated pass on a back-fill (`--all`), while an issue that already
  has a priority, or was already re-triaged once, is still skipped — no issue ever gets a
  third triage comment from back-fills; (5) every area the ADR names exists in
  `.github/triage/labels.json` and the prompt, and every top-level path the issue lists
  maps to one; (6) ADR-0026 states how non-bug types are rated, the release-gating floor
  for them, the new areas, and a one-to-one mapping from the threat model's
  Critical/High/Medium/Low to `sev:*`. Criteria 1–4 are shown by
  `python3 -I -m unittest discover -s .github/triage -v` going red with the production
  change reverted and green with it.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: One change to the triage scheme and its implementation, so that issues of
  every type get a priority:
  1. **Non-bug types.** Severity and reach apply to every type. For `enhancement`,
     `documentation` and `research`, severity is *how much it matters if it is not done*
     — usually `minor` or `trivial`, higher only when its absence causes one of the
     severity outcomes — and reach is how many users that absence affects. Priority
     follows the same §2 table and the §3 overrides `release-gating` ≥ P1,
     accessibility ≥ P2 and deferred review priority. **The security override (≥ P1)
     stays bugs-only** — maintainer decision at sign-off of iteration 1; ADR-0026 §3
     keeps "Security or safety bugs get at least P1" and says it does not apply to the
     other types. Prior art: Ralphovi/autobook's
     ADR-0003 §4 and its triage prompt ("For an enhancement, documentation or spike issue,
     severity is how much it matters if it is not done"), where every type is prioritised.
     Update ADR-0026 (status Proposed, so it may be edited in place), `prompt.md`
     (replace "Severity and reach are only used for a `bug`…"), and
     `triage_priority.py` (`PRIORITISED_TYPES`, the "no priority" row, the #182 comment
     at `:62-64`).
  2. **Re-triage of issues left without a priority by type.** A back-fill reaches the
     issues the earlier pass skipped only because of their type, once each; see
     success criterion 4. Keep the existing cost bounds (`--limit`, one request per
     issue).
  3. **Area coverage.** Add areas (or extend existing area descriptions) so `backend.py`,
     `config.py`, `prompts.py`, `proposal.py`, packaging, `scripts/` and
     `.github/workflows` each have an area, in ADR-0026 §1, `labels.json` (with the
     same colour scheme and the `*` owner fallback) and `prompt.md`. The apply job
     creates missing labels itself.
  4. **Severity scale.** In ADR-0026 §1, map the threat model's Critical/High/Medium/Low
     (`.oss-scanner/threat_model.md:373`) one-to-one onto `sev:critical/major/minor/trivial`
     and say which document governs when they disagree, so a report gets one severity.
  Update `test_non_bug_types_get_no_priority` (`test_triage_priority.py:312`), which
  asserts the old behaviour.
  / out of scope: re-running the back-fill on the live repository (the maintainer
  dispatches it after merge); the four open questions in ADR-0026's Consequences other
  than what #182 names; changing priority labels on issues that already have one;
  the workflow's two-job permission split; other repositories' triage.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): unverifiable — patch ships no test (changed: .github/triage/labels.json .github/triage/prompt.md .github/triage/test_triage_priority.py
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

Task under review: issue #182. Make the ADR-0026 triage workflow give `enhancement`, `documentation` and `research` issues a severity/reach/priority. Keep the security floor for bugs only. Allow one back-fill re-triage of issues that the old type exclusion left without a priority. Cover the missing areas, and map the threat model's severity scale onto `sev:*`.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | brief.md has a falsifiable criterion (1–6). It includes the sign-off decision from iteration 1 (security floor for bugs only), which became criterion 2b, and a scope with stated exclusions. The prior-art check was re-run: `gh search issues "ADR-0026 non-bug"` finds only #182. No open PR touches `.github/triage/`. #179/#188/#194/#235/#252 are all merged. |
| C2 Reproduction (red pre-fix) | PASS | I re-ran it myself in $PDCA_TARGET: production stashed, new tests kept. `python3 -I -m unittest discover -s .github/triage` gave Ran 70, FAILED (failures=15): non-bug table priority ×3, security-floor-only-for-bugs ×3, non-bug overrides ×4, unsure-non-bug ×3, existing-non-bug-label, and legacy back-fill. These are exactly the criterion 1–4 behaviours. |
| C3 Change | PASS | The patch covers the 5 files the brief names. It removes `PRIORITISED_TYPES` and reuses the bug path's `compute_priority` (.github/triage/triage_priority.py:369-395). It adds `LEGACY_NO_PRIORITY_ROW` with a once-only back-fill exemption (:54-58, :303-306, :572-574). Also: 5 new areas (labels.json, prompt.md:38-42), and ADR §1/§3/§4 edits. Nothing is out of scope. |
| C4 Verification (red→green) | PASS | gate-logs/C4-verify.log reports `PDCA-UNVERIFIABLE` (exit 77). The brief predicted this: run-verify.sh classifies `.github/` as non-behavioural and only runs pytest on `tests/`. So this is a gate-scope limit, not a patch defect. I replaced it with my own red→green run of the brief's oracle: red 15 failures/70 → green `Ran 70 … OK`, exit 0. |
| C5 Causal adequacy | PASS | The fix removes the cause, the type gate at the old `:62-64`/`:366-368`, rather than guarding a symptom. The capability-probe smell test does not apply. The one-pass bound still holds: classify only exempts with `backfill=args.all` (:647), and apply requires `fresh.triage_count == plan.triage_count` (:612). So no issue can get a third comment. The test removes the priority label and re-applies, and gets no new comment. |
| T1 Structure | PASS | No new module. The legacy predicate is one compiled regex, and `is_triage_comment` is factored out and shared by `triage_comments` and `fetch_issue` (:548-556). The priority is computed in one place only, as the brief asked. |
| T2 Shape | PASS | gate-logs/T2-threat-model.log: "no security-relevant path touched" (exit 0). The ADR's new threat-model link (`#how-we-rate-severity`) matches the heading at .oss-scanner/threat_model.md:373. The labels.json colours (`0e8a16`) and `*` owner fallback are unchanged. |
| T3 Runtime | PASS | gate-logs/T3-suite.log: 1505 passed, 1 skipped, exit 0. The triage unittest suite is outside that pytest run; I ran it myself and it is green (70 OK). |
| T4 Contribution | PASS | host-docs.log: docs-immutability OK, 0 broken links in 68 files, adr_index 30 ADRs / 0 problems (exit 0). The T4-contribution row is `deferred` (counts as N/A: pr-description.md is not drafted yet, and the publish gate re-runs it). |
| T5 Judgment | PASS | One small trade-off to note at sign-off. When a non-bug has the security flag, the model's whole `overrides` reason is dropped from the priority row (:393), even when another override (release-gating/accessibility) applied. The mechanical notes ("release-gating (at least P1)") still explain the floor, so this is a wording loss, not a priority error. labels.json `_comment` also drops "match the labels already in the repository", which is correct now that 5 labels will be created. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decision owed: are the ADR-0026 wording and the 5 new areas (`backend`, `config`, `proposals`, `packaging`, `automation`) the scheme you want? And is a one-shot `--all` back-fill over about 90 issues (one model request each, bounded by `--limit`) acceptable to dispatch after merge? This changes the labels and comments on every open non-bug issue. Some modules (agent.py, router.py, reader.py, confirm.py, cli.py, gate/) still have no explicit area; #182 did not list them. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 182 / adr-0026-non-bug-priority (iteration 2)

**Evidence re-run by me, not taken on trust.** With the patch applied at `$PDCA_TARGET`, `python3 -I -m unittest discover -s .github/triage` gives 70 tests, OK. I then put the pre-fix `triage_priority.py` (`git show HEAD:`) next to the patched tests in a scratch copy, and 15 subtests fail: the back-fill test, non-bug table priority ×3, security floor ×3, the non-bug security/override set ×4, existing-label ×1, unsure ×3. The tests call the production `build_plan`/`skip_reason`/`fetch_issue`/`run_classify`/`apply_plan`, with only `gh` and `classify_issue` mocked. Nothing re-implements the production logic. C4 being `unverifiable` (gate-logs/C4-verify.log) is the outcome the brief predicted for `.github/` and does not count as a refutation. T3 is green: 1505 passed.

What I tried to refute, and could not:
- **Security floor leaking into non-bugs through `LABEL_FLOORS`.** `.github/triage/triage_priority.py:81-84` lists only `release-gating` and `accessibility`, so an issue labelled `security` gets no label floor. Criterion 2b holds.
- **Unsure handling.** `.github/triage/triage_priority.py:370` now runs the unsure check for every type, which matches criterion 3.
- **A third triage comment from back-fills.** The `triage_count == 1` guard at `.github/triage/triage_priority.py:304` and the `fresh.triage_count != plan.triage_count` check in `apply_plan` together block a rerun or a second back-fill. The test covers this, including a priority label removed afterwards.
- **Mutation checks.** I disabled the `ignore_security` assignment (`:377`) and dropped the `backfill=True` at apply time (`:615`). Both turn the suite red, so those branches are pinned by tests.

Findings (all minor; none shows the fix is wrong):

- NEEDS-HUMAN [impl] — The `c["body"].startswith(MARKER + "\n")` guard at `.github/triage/triage_priority.py:573` is not tested. I deleted it and all 70 tests still passed. Case the test misses: a bot comment that has the legacy row but does not start with the marker. The legacy row is the only content that guard checks. Fix: add a case to `test_only_legacy_type_exclusions_get_one_backfill_pass` (`.github/triage/test_triage_priority.py:270`) where the bot's legacy-row comment has text before the marker, and assert the issue is not chosen.
- NEEDS-HUMAN [impl] — `retry=args.retry and not args.all` at `.github/triage/triage_priority.py:647` is also not tested. Changing it back to `retry=args.retry` leaves the suite green. The workflow never passes `--retry` together with `--all` (`.github/workflows/triage-priority.yml:158-166`), so in practice this is defensive code and today's behaviour does not change. Either add a test for it or drop the change.
- The `:393` change also drops the model's whole `overrides` reason, including the accessibility or release-gating reasoning, whenever a non-bug carries the security flag. Only the generated notes are kept. The test pins this (`test_non_bug_security_flag_preserves_other_overrides`), and it is the safe choice, since the reason text might call the issue a "security bug". It does lose some context in the comment. There is also no row telling the maintainer that the model flagged security on a non-bug. That issue could be a bug the model typed wrongly, and the comment says nothing about it. This is a judgement call for sign-off, not a defect.
- Scope note, not a finding against this diff: after the new areas are added, `src/` still has modules with no clear area: `agent.py`, `router.py`, `confirm.py`, `gate/`, `cli.py` and `render.py`. Criterion 5 only requires the paths #182 lists, and those are all covered. The new ADR wording "follow the source folders and their responsibilities" (`docs/design/adr/0026-issue-priority-scheme.md:69`) relies on the reader to place the rest.

Verdict: I could not refute the fix. Red→green is real and goes through the production code. The two tagged items are gaps in test strength, not wrong behaviour.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Security review: issue 182 / adr-0026-non-bug-priority

**Attacker-reachable inputs touched (per the threat model): none.** The "Where untrusted input enters" list in `.oss-scanner/threat_model.md` (items 1–11) covers the nl-shell runtime: command output, file names, env, session state, model proposals, history, reader output, the model socket, install artifacts, training data and the teacher endpoint. This diff changes only the GitHub issue-triage tooling under `.github/triage/`, plus ADR-0026. Those files never ship and never run in the REPL, gate or PTY path. T2 agrees (`gate-logs/T2-threat-model.log`: "no security-relevant path touched"). So the findings below are **unrated**, because the threat model's severity scale does not apply to this surface.

ADR-0026 §4 does treat GitHub issue text (written by anyone) as untrusted. I checked that path with my own judgment:

- **Forging the legacy row to get extra triage passes.** No finding. `legacy_type_exclusion` (`.github/triage/triage_priority.py:572-574` after the patch) counts only comments that pass `is_triage_comment`, which checks the marker **and** `BOT_LOGIN`. Test issue 5 covers this case: a contributor-authored copy of the row is ignored. Could the bot's own comment be made to carry the row? Model-written reasons go through `scrub` (`triage_priority.py:254-256`), which joins whitespace (no newlines) and removes `` ` `` and `|`. The anchored, multiline `LEGACY_NO_PRIORITY_ROW` therefore cannot match anything a new comment can contain. The worst case is still bounded: `triage_count == 1` is required, so an issue gets at most one extra pass (one model request) and never a third comment. Test issue 4 and the "priority later removed" leg of `test_only_legacy_type_exclusions_get_one_backfill_pass` cover this.
- **Re-triage from event-driven runs.** No finding. `apply_plan` now always passes `backfill=True` (`triage_priority.py:615`), but apply only acts on plans the classify job made. Classify passes `backfill=args.all` (`:647`), and `--all` is only set on a manual dispatch with no issue number (`.github/workflows/triage-priority.yml:164-165`). An `edited` or `reopened` event that an attacker triggers on a legacy issue still gets "was already triaged". The `triage_count` equality check at apply (`:612`) still blocks reruns of the same plan.
- **Inflating priority on non-bug issues through issue text.** No new capability. Issues filed from `enhancement.yml` now get a table priority, so injected text claiming "a deferred review (P0)" can reach `review_priority` → `priority:P0` on an enhancement (`compute_priority`, `:195-197`). That path already existed for anyone filing with the bug template, and the patch *narrows* the other model-flag lever: the security floor is now dropped for non-bugs (`:376-379`), and `test_security_floor_is_only_for_bugs` checks this. `release-gating` comes from existing labels, which a non-maintainer cannot set. Pre-existing and not widened by this diff.
- **Model reason contradicting the ignored security flag.** No finding. The `overrides` reason is suppressed when the flag was ignored (`:393`). `test_non_bug_security_flag_preserves_other_overrides` passes a hostile reason ("This is a security or safety bug as well.") and checks that it is not posted.
- **New area labels.** No finding. They come from the static `labels.json`, the model's areas are validated against that set, and owner assignment falls back to `*`. No new write capability; the apply job's permissions are unchanged.
- **Test coverage of the adversarial cases.** Adequate. The forged-row, double-pass and hostile-reason cases above each have a test in `.github/triage/test_triage_priority.py`.

No NEEDS-HUMAN items: nothing found on an attacker-reachable path, and nothing on the triage path warrants a human decision.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Validation — fitness-to-purpose — CLEARED (maintainer, 2026-12-09): ADR-0026 wording and the 5 new areas accepted; back-fill after merge, dry run (`--limit 20`) first; the uncovered modules are follow-up #275. — Decision owed: are the ADR-0026 wording and the 5 new areas (`backend`, `config`, `proposals`, `packaging`, `automation`) the scheme you want? And is a one-shot `--all` back-fill over about 90 issues (one model request each, bounded by `--limit`) acceptable to dispatch after merge? This changes the labels and comments on every open non-bug issue. Some modules (agent.py, router.py, reader.py, confirm.py, cli.py, gate/) still have no explicit area; #182 did not list them.
- [x] CLEARED (maintainer, 2026-12-09): accepted as-is — all 90 live bot comments start with the marker (checked at Plan of iteration 2); test gap filed as #276. — The `c["body"].startswith(MARKER + "\n")` guard at `.github/triage/triage_priority.py:573` is not tested. I deleted it and all 70 tests still passed. Case the test misses: a bot comment that has the legacy row but does not start with the marker. The legacy row is the only content that guard checks. Fix: add a case to `test_only_legacy_type_exclusions_get_one_backfill_pass` (`.github/triage/test_triage_priority.py:270`) where the bot's legacy-row comment has text before the marker, and assert the issue is not chosen.
- [x] CLEARED (maintainer, 2026-12-09): accepted as-is — harmless defensive guard, the workflow never combines `--retry` with `--all`; test gap filed as #276. — `retry=args.retry and not args.all` at `.github/triage/triage_priority.py:647` is also not tested. Changing it back to `retry=args.retry` leaves the suite green. The workflow never passes `--retry` together with `--all` (`.github/workflows/triage-priority.yml:158-166`), so in practice this is defensive code and today's behaviour does not change. Either add a test for it or drop the change.
- [x] CLEARED (maintainer, 2026-12-09): red→green reproduced independently on a clean origin/main worktree with `python3 -I -m unittest discover -s .github/triage` — production change reverted: 70 ran, 15 failed; applied: 70 ran, OK. — C4 fix verified: bundle test red pre-fix, green post-fix (pytest) unverifiable — patch ships no test (changed: .github/triage/labels.json .github/triage/prompt.md .github/triage/test_triage_priority.py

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
