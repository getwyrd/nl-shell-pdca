## Summary
**User impact:** Only bug reports got a priority from the Issue priority workflow. Every feature request, documentation issue and research question was left with a comment saying "no priority", and no severity, reach or priority labels. Today that is all 90 open issues without a priority. A feature request marked `release-gating` was also never treated as at least P1, which ADR-0026 requires.

This PR gives every issue type a priority from the same ADR-0026 table. It also lets a back-fill rate the issues that were skipped only because of their type, once each. It fills two gaps in the ADR itself: areas that were missing, and two different severity scales for security reports.

Reported in [#182](https://github.com/getwyrd/nl-shell/issues/182).

## What to look at
- For feature, documentation and research issues, severity now means "how much it matters if this is not done". It is usually minor or trivial. The priority comes from the same table as for bugs.
- The "security issues are at least P1" rule stays bugs-only. The release-gating, accessibility and deferred-review rules apply to every type.
- A back-fill picks up an issue a second time only if its single triage comment is the old "no priority for its type" row and it has no priority and no `needs-triage` label. No issue gets a third triage comment.
- Try it with `python3 -I -m unittest discover -s .github/triage -v`. It runs offline, needs no SDK, and finishes with `OK` (70 tests).
- ADR-0026 is still Proposed, so it is edited in place.

## Root cause
`PRIORITISED_TYPES` was `("bug",)`, so `build_plan` posted the "no priority" row for every other type. The release-gating floor and the other overrides were therefore never reached for them. `skip_reason` also treated any earlier triage comment as "already triaged", so those issues could not be revisited even after the rule changed.

## Fix
- `triage_priority.py`: removed `PRIORITISED_TYPES` and the "no priority" row. Every type now takes the existing unsure → `needs-triage`, else `compute_priority` path. When the type is not `bug`, only the security flag is masked. The model's free-form override reason is left out of the comment when that flag was ignored, so the comment never calls a non-bug a "security or safety bug".
- Back-fill: `skip_reason` gets a `backfill` mode. It allows one more pass only for an issue with exactly one triage comment that is bot-authored, starts with the marker and contains the exact legacy row, and that has no priority and no `needs-triage`. `apply_plan` rechecks this and keeps the comment-count guard, so a replay cannot add a third comment.
- `prompt.md`, `labels.json`, ADR-0026: severity/reach wording for non-bug types. Five new areas: `backend`, `config`, `proposals`, `packaging` and `automation`. The ADR also maps the threat model's Critical/High/Medium/Low one-to-one to `sev:critical/major/minor/trivial`, and the threat model governs security reports.

## Verification
- **Claim:** `enhancement`, `documentation` and `research` verdicts get `sev:*`, `reach:*` and `priority:P*` from the ADR-0026 table, and the "no priority" row is gone.
- **Checked:** `.github/triage/triage_priority.py:366-390` on `main` — the unsure and placed branches are now shared by every type, and `PRIORITISED_TYPES` (`:62-64`) is removed.
- **Test:** `.github/triage/test_triage_priority.py` — `test_non_bug_types_get_table_priority` fails before the change and passes after it.

- **Claim:** Release-gating, accessibility and deferred-review floors apply to non-bug types. The security floor does not, and a `bug` with the security flag still gets at least P1.
- **Checked:** `triage_priority.py:73-82`, `:185-204`, `:375-390` — only the security flag is masked for non-bugs, and the model's override text is dropped from the comment when it was.
- **Test:** `test_security_floor_is_only_for_bugs`, `test_non_bug_security_flag_preserves_other_overrides` and `test_existing_non_bug_label_wins_over_a_bug_verdict` fail before the change and pass after it. A trivial × adversarial enhancement with the security flag gets P3.

- **Claim:** An unsure non-bug verdict gets `needs-triage` and no priority labels.
- **Checked:** `triage_priority.py:369-375`.
- **Test:** `test_unsure_sets_needs_triage_and_no_priority` covers all four types. It fails before the change for the three non-bug types.

- **Claim:** A back-fill revisits only issues left without a priority because of their type, and only once.
- **Checked:** `triage_priority.py:289-308`, `:543-580`, `:594-617`, `:630-640` — a bot-authored, marker-led comment with the exact legacy row, exactly one triage comment, and no priority or `needs-triage`. The check is used before the batch limit, again before classification, and again at apply time.
- **Test:** `Backfill.test_only_legacy_type_exclusions_get_one_backfill_pass` fails before the change and passes after it. It covers an issue that already has a priority, one with `needs-triage`, one with two bot comments, a human copy of the legacy row, and a replay after the priority label is removed. The earlier detection logic was checked against all 90 live issues, and each has exactly one matching bot comment.

- **Claim:** Every area named in ADR-0026 exists in `labels.json` and the prompt, and the threat model's severity scale maps one-to-one.
- **Checked:** `.github/triage/labels.json:14-22`, `.github/triage/prompt.md:29-39`, `docs/design/adr/0026-issue-priority-scheme.md:36-58`, and `.oss-scanner/threat_model.md:373-406`.

Full suite: with the production changes reverted, it exits 1 (70 tests, 15 failing assertions across 6 tests). With them applied it exits 0 (70 tests, `OK`). The back-fill on the live repository is not part of this PR. The maintainer dispatches it after merge.

Fixes #182
