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
  `priority:P1`; (3) a non-bug verdict marked unsure gets `needs-triage`, as a bug does;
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
     follows the same §2 table and §3 overrides (incl. `release-gating` ≥ P1,
     accessibility ≥ P2, deferred review priority). Prior art: Ralphovi/autobook's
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

# Check review — issue #182 / adr-0026-non-bug-priority

**Task under review:** extend the ADR-0026 issue-priority workflow so `enhancement`/`documentation`/`research` issues get `sev:`/`reach:`/`priority:` (or `needs-triage`) through the same table and overrides as `bug`, including the `release-gating` ≥ P1 floor; allow exactly one back-fill re-triage of issues the earlier pass left unprioritised because of their type; add the missing `area:*` labels; and map the threat model's Critical/High/Medium/Low onto `sev:*`.

**Re-run evidence (reviewer, in `$PDCA_TARGET`):** `python3 -I -m unittest discover -s .github/triage` → patched: `Ran 70 tests … OK` (exit 0). Red leg (production files reverted via `git stash`, the patched test file kept): `Ran 70 tests … FAILED (failures=9)`. The failing tests are `test_legacy_type_skip_is_backfilled_once_through_classify_and_apply`, `test_existing_non_bug_label_wins_over_a_bug_verdict`, `test_non_bug_release_gating_raises_p3_to_p1`, `test_non_bug_types_get_priority_from_the_table` ×3 subtests, and `test_unsure_non_bug_gets_needs_triage` ×3 subtests. Pre-fix tree with the old tests: `Ran 67 … OK`. The patch was popped back afterwards, and the tree shows the same 5 modified files.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief has a falsifiable defect with live evidence (#260 comment, run 47662424997), six success criteria, an invariant (ADR-0026 §3/§4.1), and explicit out-of-scope items. It also states up front that C4 is unverifiable for `.github/` and requires a manual unittest red/green. |
| C2 Reproduction (red pre-fix) | PASS | Reproduced independently. On the pre-fix base, the new tests fail 9/70 against the old `PRIORITISED_TYPES=("bug",)` path, and the old suite is green (67 OK), so the defect was asserted as behaviour. No gate is configured for this row; the evidence is my own re-run. |
| C3 Change | PASS | The patch removes the type gate so non-bugs fall into the bug composition: `unsure`→`needs-triage`, otherwise `compute_priority` with `LABEL_FLOORS` (`.github/triage/triage_priority.py:373`). The brief asked for this rather than a second computation. Back-fill eligibility is added at `triage_priority.py:307`, `:571`, `:587`, `:614`, `:646`, `:672`. Areas, prompt and ADR §1–§4 are updated. All changes stay within the scope the brief names. |
| C4 Verification (red→green) | PASS | The gate row is `unverifiable` (`gate-logs/C4-verify.log`: exit 77, "patch ships no test"), because run-verify only covers `tests/`. As the brief planned, I re-ran the offline unittest suite in both legs: 9 FAIL reverted → 70 OK applied. This is a real red→green with no stubbed external dependency (the brief lists none). The human should note that the green comes from the reviewer's re-run, not from the C4 gate. |
| C5 Causal adequacy | PASS | The cause (`PRIORITISED_TYPES` gate and the one-pass skip) is removed, not guarded, so the symptom-guard smell-test does not fire. `release-gating` now reaches `LABEL_FLOORS` for non-bugs (test at `test_triage_priority.py:403`). Stranded issues get exactly one back-fill: the gate requires `triage_count==1`, a legacy row, and no `needs-triage` at classify and again at apply. Replay or a later batch cannot post a third comment (`test_triage_priority.py:271`). |
| T1 Structure | PASS | No gate is configured. On reading: legacy detection is data-driven and exact-match (`triage_priority.py:63-67`, matched line-wise at `:571`). `Plan.backfill` is schema-checked as a bool in `check_plan`, so a tampered plan file cannot switch it on with a non-bool. The `triage_comments` return type changed from count to list of bodies, and its only caller (`fetch_issue`) and its test (`test_triage_priority.py:248`) were updated. A grep found no other users. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log`: "no security-relevant path touched" (exit 0). The ADR now links the threat model's severity section (`docs/design/adr/0026-issue-priority-scheme.md:51-55`), and the anchor `## How we rate severity` exists at `.oss-scanner/threat_model.md:373`. The threat model itself is unchanged, as intended. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: 1505 passed, 1 skipped, exit 0. That suite does not exercise `.github/triage`; the triage suite's 70/70 green is my own re-run (see C4). |
| T4 Contribution | PASS | `gate-logs/host-docs.log` (exit 0): docs-immutability OK, 91 links / 0 broken, 30 ADRs / 0 problems. The `T4-contribution` row is `deferred` (N/A here): `pr-description.md` is drafted after Check, and the contribcheck gate re-runs at publish. |
| T5 Judgment | NEEDS-HUMAN | Two decisions owed. (a) Do you accept that legacy detection depends on the bot comment starting with `MARKER\n` and containing the exact old row (`triage_priority.py:571`)? Any drift in the posted text (e.g. CRLF normalisation, or a hand edit of the bot comment) silently leaves that issue stranded, not double-commented. This fails safe but is invisible; a dry-run back-fill (`classify --all --dry-run`) after merge will show whether all 90 issues are picked up. (b) The new areas cover only the paths #182 lists. Other top-level modules (`src/*/agent.py`, `cli.py`, `router.py`, `confirm.py`, `gate/`) still rely on existing areas or none. You need to accept that as in scope or open a follow-up. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether rating "severity = cost of not doing it" (usually minor/trivial → P2/P3) actually gives a useful order across the 90 stranded non-bug issues. Also confirm that release-gating non-bugs such as #6 landing at P1 matches maintainer intent. Only the post-merge back-fill on the live repo shows this, and it is out of scope. Suggested check: `python3 .github/triage/triage_priority.py classify --all --limit 20 --dry-run` with `ANTHROPIC_API_KEY` set; read the planned labels before dispatching the real back-fill. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 182 / adr-0026-non-bug-priority

**Red→green check (re-run myself):** `python3 -I -m unittest discover -s .github/triage` on the patched target ran 70 tests, all OK. I copied the patched tests next to the pre-fix `triage_priority.py` (`git show HEAD:`) in my scratch dir and ran them again: **9 failures**. The failing tests were `test_legacy_type_skip_is_backfilled_once_through_classify_and_apply`, `test_existing_non_bug_label_wins_over_a_bug_verdict`, `test_non_bug_release_gating_raises_p3_to_p1`, `test_non_bug_types_get_priority_from_the_table` (×3 subtests) and `test_unsure_non_bug_gets_needs_triage` (×3). The tests call the production `build_plan`, `skip_reason`, `fetch_issue`, `open_untriaged`, `run_classify` and `run_apply`. Only `gh`, the SDK and `classify_issue` are faked. The proof holds, and C4's `unverifiable` is the expected `.github/` blind spot, not a defect.

## Findings

- NEEDS-HUMAN [human] — `.github/triage/triage_priority.py:78-79` together with `docs/design/adr/0026-issue-priority-scheme.md:83` and `:105`. The patch applies **all** §3 overrides to every type, including the `security` floor. The ADR still says "Security or safety **bugs** get at least P1", and the brief lists only release-gating, accessibility and deferred-review as the overrides that carry over. Concrete case: an `enhancement` hardening request rated `sev:trivial` × `reach:adversarial` with `flags.security=True`. `compute_priority('trivial','adversarial',{'security':True},…)` returns `(1, 3, ['security or safety bug (at least P1)'])`, so the issue gets `priority:P1`. The posted comment also calls an enhancement a "security or safety bug". The prompt's `security` flag (`prompt.md:53`) fires for anything "about a security or safety property", so this affects the threat-model-driven enhancements in the 90-issue back-fill. No test covers non-bug + security. A human needs to decide whether the security floor applies to non-bug types. Then either restrict `FLOORS["security"]` to `bug` or reword ADR §3 and the note text.
- NEEDS-HUMAN [human] — `.github/triage/triage_priority.py:63-67`, `:571`. Eligibility for a back-fill depends on an **exact-string** match on the legacy row, and the comment must start with `MARKER + "\n"`. This matches the wording at base `triage_priority.py:367-368`. The checkout is a single squashed commit, though, so I could not confirm that every one of the 90 live comments used this wording. An older wording, or a bot comment a maintainer edited in the web UI (which turns `\n` into `\r\n` and breaks `startswith`), would leave an issue silently ineligible. The failure mode is safe: no extra comment is posted, but the issue still has no priority. Before relying on it, run `--all --dry-run` on getwyrd/nl-shell after merge and check that about 90 issues are picked up.
- Not a defect, noted to show I checked: a legacy issue that the back-fill leaves at `needs-triage` (triage_count 2) can still get **one** edit retry, because `MAX_RETRIES = 2` and the guard is `2 > 2 → False` (`triage_priority.py:314`). That makes 3 bot comments in total. This is not caused by a back-fill, matches the brief ("no third comment from back-fills") and ADR `:129-133`, and stays within the normal 1 + 2 cap.
- I also tried to break the double-comment guard and found nothing. Removing `"needs-triage" not in issue.labels` from `:307-311` is caught by fixture issue 5 in the final `run_classify`, and by the apply-time step in the test. Removing the `backfill` recheck at apply (`apply_plan`) is caught by the maintainer-edit loop. Rerunning apply is blocked by the `triage_count` mismatch. A non-bot lookalike comment (fixture 1) and a closed issue (fixture 6) are excluded. Event-driven runs (`all=False`) never re-triage a legacy issue (`skip_reason` leaves the non-back-fill path unchanged).

Bottom line: the evidence is real and the mechanics hold up. The one substantive objection is about policy: the security floor now applies to non-bug types without the ADR or the brief sanctioning it.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory security review — issue 182 / adr-0026-non-bug-priority

**Attacker-reachable inputs touched (per `.oss-scanner/threat_model.md` "Where untrusted input enters"): none.** The patch changes only the GitHub issue-triage tooling (`.github/triage/*`) and ADR-0026. The threat model covers the nl-shell runtime: command output, files, environment, session state, model output, history, the reader, the model socket, install artifacts, training data and the teacher endpoint. None of these reaches the changed code. The patch adds no product code under `src/` or `targets/`, and the T2 gate agrees: "no security-relevant path touched" (`gate-logs/T2-threat-model.log`).

The threat model does not cover public issue text, but ADR-0026 treats it as untrusted (`docs/design/adr/0026-issue-priority-scheme.md:135`). So I also checked the patch against that boundary, without severity labels because the threat model's scale doesn't apply to the triage workflow:

- **Faking a legacy comment to get an extra back-fill pass: not possible.** `legacy_type_skip` (`.github/triage/triage_priority.py:571-572`) is true only when the issue has exactly one comment that carries `MARKER`, was posted by `BOT_LOGIN` (`:550-554`) and contains one of the exact `LEGACY_TYPE_SKIP_ROWS` lines (`:63`). The only text an issue author can get into a bot comment is model reasons. `scrub()` (`:250-262`) flattens those to a single line and removes `|` and backticks, so a reason can never form a whole `` | `no priority` | … `` row. The `{kind}` in each row comes from the fixed `TYPES` enum. No other workflow posts comments as `github-actions[bot]`: a grep of `.github/workflows` for `createComment` and `gh issue comment` found nothing. Even if the check could be fooled, the gain is limited to one extra model request and one comment per issue (`:307-311` requires `triage_count == 1`).
- **Who can start a back-fill.** `--all` is passed only when a maintainer runs `workflow_dispatch` with no issue number (`.github/workflows/triage-priority.yml`, Classify step). Issue events (`opened`, `reopened`, `edited`) always run with `--issue`, so an issue author cannot reach `backfill=True` on classify (`:646`, `:672`).
- **Trust between the two jobs.** The new plan field `backfill` is type-checked in `check_plan` (`:478-479`). A tampered plan that sets `backfill: true` gains nothing new. At apply time `skip_reason` re-reads the issue (`:614`), and with `backfill=True` it is stricter than the edit-retry path. It still allows only the legacy one-time pass, on fresh labels, and the `triage_count` equality check (`:610`) still blocks replays. The apply job's label allowlist and its comment checks (comment starts with `MARKER`, length cap) are unchanged.
- **Cost.** The extra pass happens once per issue and only on a maintainer-run back-fill, bounded by `--limit`. The patch's test checks that replays and later batches cannot post a third comment (`.github/triage/test_triage_priority.py`, `test_legacy_type_skip_is_backfilled_once_through_classify_and_apply`, around patch lines 331-403). The test also covers the hostile cases: a comment that copies the legacy row but was posted by a non-bot user, a legacy-row issue that already has a priority, one with `needs-triage`, and a closed one.
- **Prompt injection to raise priority.** With this patch, non-bug issues get `priority:*` labels from model-chosen severity and reach. An issue author could still steer the model toward a high priority, but before this patch they could already do that by having the model call the issue a `bug`. The labels are advisory and the maintainer can change them (ADR-0026 §4), so the patch does not widen the attack surface. No finding.
- **Re-run check.** I ran `python3 -I -m unittest discover -s .github/triage` on the patched target: 70 tests, OK.

**Findings: none.** No new attacker-reachable input and no broken "What must hold" property; the triage-specific boundary checks above found nothing.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Two decisions owed. (a) Do you accept that legacy detection depends on the bot comment starting with `MARKER\n` and containing the exact old row (`triage_priority.py:571`)? Any drift in the posted text (e.g. CRLF normalisation, or a hand edit of the bot comment) silently leaves that issue stranded, not double-commented. This fails safe but is invisible; a dry-run back-fill (`classify --all --dry-run`) after merge will show whether all 90 issues are picked up. (b) The new areas cover only the paths #182 lists. Other top-level modules (`src/*/agent.py`, `cli.py`, `router.py`, `confirm.py`, `gate/`) still rely on existing areas or none. You need to accept that as in scope or open a follow-up.
- [ ] Validation — fitness-to-purpose — Decide whether rating "severity = cost of not doing it" (usually minor/trivial → P2/P3) actually gives a useful order across the 90 stranded non-bug issues. Also confirm that release-gating non-bugs such as #6 landing at P1 matches maintainer intent. Only the post-merge back-fill on the live repo shows this, and it is out of scope. Suggested check: `python3 .github/triage/triage_priority.py classify --all --limit 20 --dry-run` with `ANTHROPIC_API_KEY` set; read the planned labels before dispatching the real back-fill.
- [ ] `.github/triage/triage_priority.py:78-79` together with `docs/design/adr/0026-issue-priority-scheme.md:83` and `:105`. The patch applies **all** §3 overrides to every type, including the `security` floor. The ADR still says "Security or safety **bugs** get at least P1", and the brief lists only release-gating, accessibility and deferred-review as the overrides that carry over. Concrete case: an `enhancement` hardening request rated `sev:trivial` × `reach:adversarial` with `flags.security=True`. `compute_priority('trivial','adversarial',{'security':True},…)` returns `(1, 3, ['security or safety bug (at least P1)'])`, so the issue gets `priority:P1`. The posted comment also calls an enhancement a "security or safety bug". The prompt's `security` flag (`prompt.md:53`) fires for anything "about a security or safety property", so this affects the threat-model-driven enhancements in the 90-issue back-fill. No test covers non-bug + security. A human needs to decide whether the security floor applies to non-bug types. Then either restrict `FLOORS["security"]` to `bug` or reword ADR §3 and the note text.
- [ ] `.github/triage/triage_priority.py:63-67`, `:571`. Eligibility for a back-fill depends on an **exact-string** match on the legacy row, and the comment must start with `MARKER + "\n"`. This matches the wording at base `triage_priority.py:367-368`. The checkout is a single squashed commit, though, so I could not confirm that every one of the 90 live comments used this wording. An older wording, or a bot comment a maintainer edited in the web UI (which turns `\n` into `\r\n` and breaks `startswith`), would leave an issue silently ineligible. The failure mode is safe: no extra comment is posted, but the issue still has no priority. Before relying on it, run `--all --dry-run` on getwyrd/nl-shell after merge and check that about 90 issues are picked up.
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix (pytest) unverifiable — patch ships no test (changed: .github/triage/labels.json .github/triage/prompt.md .github/triage/test_triage_priority.py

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
- Iteration delta (if iterating): Security floor (>= P1) applies to bugs only; enhancement, documentation and research take the table priority plus release-gating, accessibility and deferred-review floors.
- By / date: eduralph / 2026-12-09

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
