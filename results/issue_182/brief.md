# Brief — issue 182 / adr-0026-non-bug-priority

> The Plan artifact. Do reads ONLY this file.

- **Slug:** adr-0026-non-bug-priority
- **Defect:** The Issue priority workflow gives a priority only to `bug` issues. ADR-0026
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
- **Success criterion:** With the patch applied, (1) `plan(...)` for a verdict of type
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
- **Falsifiability:** RED is reachable on the developer machine: the triage unit tests are
  offline and need no SDK (`.github/workflows/triage-priority.yml` job `test`). But the
  instance's C4 gate (`engine/scripts/run-verify.sh`) classifies everything under
  `.github/` as non-behavioral and only runs `tests/` with pytest, so C4 will report
  `PDCA-UNVERIFIABLE` (non-gating, → SUMMARY §6). Do MUST therefore run the unittest suite
  itself in both legs — production change reverted (new tests red) and applied (all
  green) — and record both outputs (exit code, counts, the failing test names on red) in
  build-notes.md. Sign-off re-runs the same two commands. The PR's own CI (`triage tests`
  job, triggered by `.github/triage/**` paths) is supplementary evidence only.
- **Invariant to restore:** Every open issue the triage workflow classifies leaves with
  either a `priority:*` label derived from ADR-0026's table and overrides, or
  `needs-triage` with what is missing — whatever its type — and the automated pass never
  comments on one issue more than the ADR allows. Source: ADR-0026 §4.1 ("Set type …,
  plus severity, reach, area, and a `priority:*` label"), §3 (overrides apply "whatever
  the table says"), and the one-pass rule in `triage_priority.py:299-301`.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Surfaces:** data
- **Difficulty:** medium
- **Scope:** One change to the triage scheme and its implementation, so that issues of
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
- **Repro instruction:** On getwyrd/nl-shell @ main, run
  `python3 -I -m unittest discover -s .github/triage -v` → green today, and
  `test_non_bug_types_get_no_priority` passes, asserting that an `enhancement` verdict
  gets no `priority:` label. Live evidence: issue #260's triage comment ("`no priority` |
  ADR-0026 does not yet define a priority for enhancement issues (#182)") and the
  workflow log line `#266: skipped (was already triaged)` (run 47662424997).
- **External dependencies:** none
- **Test file:** `.github/triage/test_triage_priority.py` (append; replace the
  no-priority test). Not seen by C4 — see Falsifiability.
- **Citations expected:** Do must cite path:line on the target branch for every change.
  Mirror the bug path's composition in `plan()` (`triage_priority.py:369-389`: unsure →
  `needs-triage`, else `compute_priority` with `LABEL_FLOORS`) rather than writing a
  second priority computation.
- **Prior-art check (triage cycles):** `gh search issues --repo getwyrd/nl-shell
  "ADR-0026 non-bug"` → only #182; no open PR touches `.github/triage/`. #179 (merged)
  introduced the scheme and deferred these points to #182. Ralphovi/autobook ADR-0003
  solved point 1 the same way (`PRIORITISED_TYPES = TYPES`).
- **Disposition hint:** likely-fix

## STOP discipline

Draft only until Check sign-off. Do not branch, push or open a PR; the publish step owns
that after sign-off. The PR MUST NOT be marked ready before sign-off accepts.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Security floor (>= P1) applies to bugs only; enhancement, documentation and research take the table priority plus release-gating, accessibility and deferred-review floors.
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*). Everything else in it was acceptable: the back-fill detection was verified against all 90 live issues (each has exactly one bot comment containing the legacy row and starting with the marker), and red→green was reproduced independently.
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result). Add a test for non-bug + security flag.
