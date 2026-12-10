# Build notes — #182

Target is `getwyrd/nl-shell` `main` at `7152ba0`. The detached worktree, local `main` and `origin/main` resolve to that commit. Citations below use line numbers at that base.

## Why this change

- Removed the type exclusion and its comment row, so every type uses the existing unsure/placed branches. Both verdict types and existing type labels are still handled by the existing type resolution. The severity/reach schema descriptions and prompt now account for the impact of leaving work undone. No second table or priority calculation was added. `.github/triage/triage_priority.py:57–82`, `:101–113`, `:347–390`, `.github/triage/prompt.md:7–27`, `docs/design/adr/0026-issue-priority-scheme.md:30–67`.
- Addressed iteration 1 by masking only the security flag when the effective type is not `bug`. Deferred-review priority and accessibility/release-gating floors still run through the original computation. When the security flag was ignored, the priority row keeps the deterministic notes for overrides that did apply and leaves out the model's free-form override reason, which could describe an ignored security override. The bug floor and its comment are unchanged. `.github/triage/triage_priority.py:73–82`, `:185–204`, `:347–358`, `:375–390`, `.github/triage/prompt.md:41–50`, `docs/design/adr/0026-issue-priority-scheme.md:80–89`.
- Back-fill eligibility requires an open issue with neither a priority nor `needs-triage`, exactly one workflow triage comment, and a bot-authored, marker-led comment containing the exact legacy row. The same predicate is used before the batch limit and again just before classification. Apply rechecks eligibility and retains the original comment-count validation, so a replay cannot add a third comment even if the priority label is removed. No model request or GitHub read was added to the existing control flow. `.github/triage/triage_priority.py:51–55`, `:264–275`, `:289–308`, `:321–322`, `:366–368`, `:397–405`, `:543–580`, `:594–617`, `:630–640`, `:653–669`, `.github/workflows/triage-priority.yml:157–161`, `docs/design/adr/0026-issue-priority-scheme.md:91–103`.
- Cross-checked the 12 areas in the ADR, label registry and prompt. The five added routes cover `backend.py` (`backend`), `config.py` (`config`), `prompts.py` and `proposal.py` (`proposals`), packaging (`packaging`), and `scripts/` and `.github/workflows` (`automation`). All use the existing area colour and inherit the `*` owner. The apply job already creates missing labels. The ADR maps Critical/High/Medium/Low to `sev:critical/major/minor/trivial` and makes the threat-model rating authoritative for security reports. `.github/triage/labels.json:2`, `:14–22`, `:32–34`, `.github/triage/prompt.md:29–39`, `.github/triage/triage_priority.py:85–98`, `:392–395`, `:583–591`, `docs/design/adr/0026-issue-priority-scheme.md:36–58`, `.oss-scanner/threat_model.md:373–406`.

## Alternatives ruled out

- Simply opening the bug-only path to all types with the flags intact failed the carry-forward rule. I temporarily disabled only the flag mask, keeping the rest of the implementation, and reran the same project suite. Exit 1, 70 tests, eight failing assertions/subtests across `test_existing_non_bug_label_wins_over_a_bug_verdict`, `test_security_floor_is_only_for_bugs`, and `test_non_bug_security_flag_preserves_other_overrides`. In particular, the trivial/adversarial enhancement got P1 instead of P3. I restored the mask. `.github/triage/triage_priority.py:75–82`, `:185–204`, `:366–390`, `.github/triage/test_triage_priority.py:312–337`.
- Allowing every previously triaged issue without a priority was rejected on correctness, not patch size. An ordinary bot comment without a priority does not prove a type exclusion. The back-fill test includes a human copy of the exact old row alongside an ordinary bot triage, a priority already set, a `needs-triage` label, and two-comment cases with no priority. `.github/triage/triage_priority.py:289–308`, `:543–580`, `.github/triage/test_triage_priority.py:210–267`.

## Verification and forced refutation

Used the brief's runner, `python3 -I -m unittest discover -s .github/triage -v`, under a 60-second timeout for each leg. This is the target's offline `triage tests` invocation. `.github/workflows/triage-priority.yml:61–73`.

**(a) Genuine red — yes.** After a successful first run, I actually reverse-applied all four non-test diffs back to `main`, leaving the new test file in place, then restored them for green. RED exited 1, with 70 tests, 15 failing assertions/subtests and no errors. GREEN exited 0, with 70 tests and `OK`. The RED failing tests were:

| Test | Failing cases |
|---|---|
| `Backfill.test_only_legacy_type_exclusions_get_one_backfill_pass` | No classifier call on the legacy issue during `--all` |
| `BuildPlan.test_existing_non_bug_label_wins_over_a_bug_verdict` | Existing documentation label, security-flagged bug verdict, missing P3 |
| `BuildPlan.test_non_bug_security_flag_preserves_other_overrides` | Four cases covering release-gating, accessibility label, accessibility flag, and deferred review |
| `BuildPlan.test_non_bug_types_get_table_priority` | Enhancement, documentation and research |
| `BuildPlan.test_security_floor_is_only_for_bugs` | Enhancement, documentation and research (bug subtest passed) |
| `BuildPlan.test_unsure_sets_needs_triage_and_no_priority` | Enhancement, documentation and research (bug subtest passed) |

Base test anchors: `.github/triage/test_triage_priority.py:210–267`, `:284–337`.

**(b) Production path — yes.** Priority tests call production verdict validation and `build_plan`, including its real priority calculation and comment composition. The back-fill test calls the real classify command path, fetch/pagination parser, selector, plan serialization/read, and apply/replay guard. Only the external model response and GitHub transport are replaced. `.github/triage/test_triage_priority.py:28–58`, `:252–267`, `.github/triage/triage_priority.py:151–204`, `:336–418`, `:477–485`, `:543–580`, `:594–617`, `:622–669`.

**(c) Fixture includes the fault — yes.** The classifier sees non-bug verdicts with explicit severity/reach, a true security flag alongside other overrides, and unsure verdicts. The back-fill fixture presents the literal legacy row as the sole bot triage comment on an open issue with neither label. The first targeted invocation skips it, `--all` selects it within a one-issue limit, apply adds a priority and a second comment, and replay plus another back-fill exclude it after deliberately removing the priority. `.github/triage/triage_priority.py:51–53`, `:289–308`, `:347–390`, `:543–580`, `:594–617`, `.github/triage/test_triage_priority.py:252–267`, `:312–337`.

The unified patch applies cleanly to the target index, the bundled test matches the patched test byte-for-byte, and `git diff --check` passes. Ran the target's installed hook via `git hook run pre-commit` with all five patch files staged in an isolated index. The machine-local path hook had no matching files, and both gitleaks hooks passed. The configured hook has no formatter. `.pre-commit-config.yaml:14–38`.

The brief identifies PDCA C4 as unable to exercise `.github/` changes. The evidence above is from the actual triage suite, not a C4 result. No live back-fill, branch creation, push or PR action was performed.
