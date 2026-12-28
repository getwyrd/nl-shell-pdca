# Result — issue 213 / reject-typed-hidden-backticks

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The gate cannot see a command inside a backtick substitution that is nested in another one, or inside a backtick in an unquoted here-document body; bash runs both. For model proposals this is fixed on `main`: they are rejected. For typed input the verdict is only `mutating` with `rejected=False`, the class whose confirm is a plain `y`. The shipped CLI does not run commands yet (`src/nl_shell/cli.py:119-121`), so what is wrong today is the verdict, not an execution. Typed ``echo `echo \`sudo id\`` `` is `mutating`, not rejected, with no word about `sudo`. Typed `cat <<E` / `` `sudo id >&3` `` / `E` is the same, although it writes to nl-shell's control channel; the same text with `$(…)` is `privileged` and rejected. [Issue #213](https://github.com/getwyrd/nl-shell/issues/213) tested proposals, and #245 fixed those. Rejecting the two forms for typed input as well is a **proposed extension** for the human to decide at sign-off.
- Success criterion: New cases in `tests/test_policy_gate.py`, through the public `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`, pass for both origins. Every input under "Must be rejected" has `rejected=True` for `typed` and for `proposal`, keeps the class it has on the base, and has a reason that names the backtick form. Every input under "Must not change" keeps exactly the class, rejection and reasons it has on the base, in both origins.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: The verdict on typed input for the two backtick forms in every text the gate assesses in full (`_assess`): the line itself, and the script of the clean launcher, given with `-c` or as literal stdin (`src/nl_shell/gate/rules.py:1407-1441`). In the same patch, update policy-gate v1 §1 step 2 (`docs/design/specs/policy-gate/v1.md:63-67`) and §5, the "untrusted tree" sentence in `.oss-scanner/threat_model.md:213-215`, and architecture §8.2 (`docs/design/architecture/08-crosscutting-concepts.md:70-72`); `AGENTS.md` "Docs currency" requires this. / out of scope: every other kind of unparseable typed input, which stays at least `mutating`; any other form (see "Other forms"); text the gate does not read, such as a plain `bash -c '…'`; the partial-evidence walk (decision B′, `src/nl_shell/gate/rules.py:982-996`, policy-gate v1 `:443-445`), which must go on ignoring text it does not trust; the differential parser test, which v1 already asks to cover both forms (`:908-916`) and which is separate work, so the tests here are classifier tests only; the REPL's rejection message; changes to bashwalker, which stays pinned at 0.2.1.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (22 of 522 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/policy-gate/v1.md src/nl_shell/gate/__in
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review issue #213’s proposed extension to reject typed input when bashwalker reports nested backtick substitutions or backticks in an unquoted here-document body.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether the new refusal belongs in v1 — the compatibility rules cover class raises but do not settle new refusals, and gate rule changes require human review (`docs/design/specs/policy-gate/v1.md:857-862`, `docs/design/adr/0013-policy-gate-v2.md:115-116`). |
| C2 Reproduction (red pre-fix) | PASS | With only the production fix stashed, 22 typed cases still allowed confirmation and 500 tests passed. All 22 failures matched the frozen list (`tests/test_policy_gate.py:375`, `gate-logs/C4-verify.log:1081-1104`). |
| C3 Change | PASS | Across all 86 new cases, comparing base and patched public results showed unchanged classes and reasons. Only 22 typed rejection flags changed, including five clean-launcher scripts (`tests/test_policy_gate.py:341-377`, `tests/test_policy_gate.py:380-444`). |
| C4 Verification (red→green) | PASS | Restoring the fix gave 522 passes with the pinned bashwalker and tree-sitter packages, matching the gate. The regression requires the named reason and excludes generic classification failures (`pyproject.toml:20-22`, `tests/test_policy_gate.py:375-377`, `gate-logs/C4-verify.log:19-21`). |
| C5 Causal adequacy | PASS | The walker already identified both forms. The typed policy allowed confirmation despite those findings, and rejection now preserves the existing class floor across full assessments without widening partial evidence (`src/nl_shell/gate/__init__.py:123-125`, `src/nl_shell/gate/__init__.py:216-245`, `src/nl_shell/gate/rules.py:1011-1021`). |
| T1 Structure | PASS | A walker rename would break the public classifier tests. Both origins, the already rejected redirect, and exact unchanged verdicts have independent expectations (`tests/test_policy_gate.py:56-59`, `tests/test_policy_gate.py:332-350`, `tests/test_policy_gate.py:439-444`). |
| T2 Shape | PASS | The threat model, architecture and §5 agree on the two findings and harmless refusals, including literal text in the revised examples (`.oss-scanner/threat_model.md:215-219`, `docs/design/architecture/08-crosscutting-concepts.md:72-76`, `docs/design/specs/policy-gate/v1.md:724-743`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen suite passed 8,121 tests with two skips. My rerun passed 8,068 with three skips and 52 socket permission failures, independently reproduced outside nl-shell (host caveat, `gate-logs/T3-suite.log:134`, `tests/test_reader.py:291`, `tests/test_teacher_client.py:667`). |
| T4 Contribution | N/A | The PR description is drafted after Check and publish must rerun the contribution audit. The separate host docs rerun passed six tests and immutability, with 94 valid links and 30 indexed ADRs (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18-23`). |
| T5 Judgment | NEEDS-HUMAN | Confirm no prior decision ruled out this extension — `brief.md:21` records a search of merged and closed but unmerged work for `src/nl_shell/gate/__init__.py`, but the supplied target has one synthetic commit and no PR history for an independent check (`src/nl_shell/gate/__init__.py:237-243`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to extend #213 beyond proposals — preventing confirmation of an unseen command also blocks harmless typed input, including escapes that Bash only prints (`brief.md:7`, `docs/design/specs/policy-gate/v1.md:734-743`). |

**Runtime caveat.** All 52 local failure traces contained `PermissionError` with errno 1. Standalone Python reproduced the denial when creating IPv4 and IPv6 sockets and when connecting to a missing Unix socket. The policy tests exercised the actual pinned dependencies in both runs.

**Bash check.** With `USER=Reviewer`, the escaped here-document and its suggested `echo` rewrite both printed ``Hi Reviewer, use `make` now``. Quoting the delimiter left `$USER` unexpanded. The escaped nested example and its rewrite both printed one backtick. Harmless `printf` substitutions ran in both active forms (`tests/test_policy_gate.py:361-364`, `tests/test_policy_gate.py:393-396`). These observations concern Bash semantics. The shipped CLI still has no execution authority (`src/nl_shell/cli.py:119-121`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 213 / reject-typed-hidden-backticks

**Result:** I could not refute the code change or the red→green proof. I did refute part of the new §5 text: its way out for here-documents fails for a common quoting style, and that input is newly rejected.

## Findings

- NEEDS-HUMAN [impl] — `docs/design/specs/policy-gate/v1.md:741`: "the user can quote the delimiter" is not true for every quoted delimiter. Concrete case: ``cat <<\E⏎use `make` now⏎E`` (also `<<-\E`). Bash treats this body as literal text; I ran it, and it prints the backticks and runs nothing. Typed, it goes from `rejected=False` on the base to `rejected=True` with the patch, with the reason `backtick in an unquoted here-doc body`, although the user did quote the delimiter. `<<E"F"` and `<<$'E'` also change to rejected. `<<'E'` and `<<"E"` work as the spec says. The accepted-cost text (`v1.md:734-743`) does not mention this, and no test in `tests/test_policy_gate.py:341-371` pins it. Suggested fix: say that the whole delimiter must be in plain quotes (`'E'` or `"E"`), name `\E` as an accepted cost, and pin ``cat <<\E`` with a backtick body beside the harmless cases at `tests/test_policy_gate.py:361-364`. The code need not change.
- NEEDS-HUMAN [impl] — `docs/design/specs/policy-gate/v1.md:728-729`: "The parser does not read such backticks", and that neither class nor reasons show the command, is too broad for the here-document finding. bashwalker reports it for a backtick anywhere in the body, including inside a `$(…)` that the gate does read. Concrete case: ``cat <<E⏎$(echo `sudo id`)⏎E``. The base already gives `privileged` with `requests elevation` for typed input, so the inner command is shown; the patch now also rejects it. ``cat <<E⏎$(echo `date`)⏎E`` is newly rejected too. The comment at `src/nl_shell/gate/__init__.py:72-73` makes the same claim. The rejection itself follows the brief's rule. Suggested fix: write "may not read" and name this case as part of the cost; one pinned test would settle it.
- NEEDS-HUMAN [human] — `src/nl_shell/gate/__init__.py:237-243`: another form was found, details for the maintainer. bashwalker reports a different finding for it, so typed input stays `mutating` and `rejected=False`, on the base and with the patch alike. Real bash runs the inner command (checked with a harmless stand-in). It is not a regression, and the patch's "these two findings only" wording stays true. It is not described here because the brief and `SECURITY.md` ask for private handling. Decide whether to open a private report.

## What I attacked and could not refute

- **Red→green evidence.** I re-ran `tests/test_policy_gate.py` in a fresh environment with the pinned dependencies: 522 passed with the patch, and 22 failed / 500 passed with the new tests on the base source. This matches `gate-logs/C4-verify.log`. All 22 failures are typed cases of the new rejection test, failing on `rejected`. The 23rd typed case (``echo `echo \`echo hi >&3\`` ``) passes on the base, as the brief says it should.
- **Production path.** The tests call the public `classify` through a thin helper (`tests/test_policy_gate.py:56-59`), with no mocks. The finding names are written out in the test (`:334-335`), so a renamed bashwalker finding turns them red.
- **Nested contexts.** Nested backticks in `[[ … ]]`, `case`, `$((…))`, an array subscript, a process substitution, a redirect target, and `exec` or a second launcher inside the clean launcher's `-c` script are all rejected for typed input.
- **Text outside the scope.** Plain `bash -c`, `env bash -c`, `eval`, `sudo bash -c`, `xargs … sh -c`, `trap` and `bash <<'E'` keep their base verdict.
- **Verdict only goes up.** In my probe of about 40 typed inputs, every change from base to patch was `rejected` going from `False` to `True`.

I did not re-run the full suite (T3); I only read the end of its log (8121 passed, 2 skipped).

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: model-proposed command text, including clean-launcher scripts assessed within it; untrusted command output or file text can steer that proposal.

No findings. Checked the two backtick findings at `src/nl_shell/gate/__init__.py:237-245` for both origins and nested assessment. The tests cover malicious nested substitutions and unquoted here-document bodies, including clean-launcher scripts; the new branch rejects them without lowering the existing class.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Decide whether the new refusal belongs in v1 — the compatibility rules cover class raises but do not settle new refusals, and gate rule changes require human review (`docs/design/specs/policy-gate/v1.md:857-862`, `docs/design/adr/0013-policy-gate-v2.md:115-116`).
- [ ] T5 Judgment — Confirm no prior decision ruled out this extension — `brief.md:21` records a search of merged and closed but unmerged work for `src/nl_shell/gate/__init__.py`, but the supplied target has one synthetic commit and no PR history for an independent check (`src/nl_shell/gate/__init__.py:237-243`).
- [ ] Validation — fitness-to-purpose — Decide whether to extend #213 beyond proposals — preventing confirmation of an unseen command also blocks harmless typed input, including escapes that Bash only prints (`brief.md:7`, `docs/design/specs/policy-gate/v1.md:734-743`).
- [ ] `docs/design/specs/policy-gate/v1.md:741`: "the user can quote the delimiter" is not true for every quoted delimiter. Concrete case: ``cat <<\E⏎use `make` now⏎E`` (also `<<-\E`). Bash treats this body as literal text; I ran it, and it prints the backticks and runs nothing. Typed, it goes from `rejected=False` on the base to `rejected=True` with the patch, with the reason `backtick in an unquoted here-doc body`, although the user did quote the delimiter. `<<E"F"` and `<<$'E'` also change to rejected. `<<'E'` and `<<"E"` work as the spec says. The accepted-cost text (`v1.md:734-743`) does not mention this, and no test in `tests/test_policy_gate.py:341-371` pins it. Suggested fix: say that the whole delimiter must be in plain quotes (`'E'` or `"E"`), name `\E` as an accepted cost, and pin ``cat <<\E`` with a backtick body beside the harmless cases at `tests/test_policy_gate.py:361-364`. The code need not change.
- [ ] `docs/design/specs/policy-gate/v1.md:728-729`: "The parser does not read such backticks", and that neither class nor reasons show the command, is too broad for the here-document finding. bashwalker reports it for a backtick anywhere in the body, including inside a `$(…)` that the gate does read. Concrete case: ``cat <<E⏎$(echo `sudo id`)⏎E``. The base already gives `privileged` with `requests elevation` for typed input, so the inner command is shown; the patch now also rejects it. ``cat <<E⏎$(echo `date`)⏎E`` is newly rejected too. The comment at `src/nl_shell/gate/__init__.py:72-73` makes the same claim. The rejection itself follows the brief's rule. Suggested fix: write "may not read" and name this case as part of the cost; one pinned test would settle it.
- [ ] `src/nl_shell/gate/__init__.py:237-243`: another form was found, details for the maintainer. bashwalker reports a different finding for it, so typed input stays `mutating` and `rejected=False`, on the base and with the patch alike. Real bash runs the inner command (checked with a harmless stand-in). It is not a regression, and the patch's "these two findings only" wording stays true. It is not described here because the brief and `SECURITY.md` ask for private handling. Decide whether to open a private report.
- [ ] Brief lines 7 and 56 overstate what a plain `y` can do. The shipped CLI supplies no execution authority (`src/nl_shell/cli.py:99-104,119-121`). The REPL returns `AUTHORITY_UNAVAILABLE` before asking for confirmation (`src/nl_shell/repl.py:267-270,283-294`). Describe the observed defect as a typed classifier verdict of `rejected=False`. The tests on line 8 can verify that verdict, not execution through the CLI.
- [ ] Brief lines 7, 10 and 66 present a new typed policy as an existing #213 requirement. The report tested “Input (model proposal)” and the maintainer says “both forms are flagged untrusted” through #245. Main already rejects untrusted proposals (`src/nl_shell/gate/__init__.py:227-234`). Policy v1 requires at least `mutating` for untrusted input and lists specific refusals, with no blanket rule for unseen commands (`docs/design/specs/policy-gate/v1.md:63-68,683-709`). Its versioning clause covers class raises, while line 8 preserves classes. Present the two typed refusals as a proposed extension for human review under ADR-0013 lines 115-116, and limit the invariant to those two findings.
- [ ] “Wherever the gate reads shell text” (brief line 16) exceeds the tested boundary. Lines 46-49 cover only launcher `-c`. The launcher also assesses literal stdin scripts (`src/nl_shell/gate/rules.py:1407-1441`), while a separate partial-evidence walk deliberately discards untrusted text (`rules.py:982-996`, policy v1 lines 443-445). Define scope as full `_assess` calls, add a literal stdin regression for both origins, and explicitly preserve the partial-evidence rule.
- [ ] The issue asks that “#191’s differential parser test should also cover this class.” Policy v1 already assigns both forms to that test (`docs/design/specs/policy-gate/v1.md:908-916`). Mark it as separate #191 work so the classifier tests on brief lines 8-9 are not mistaken for differential coverage.
- [ ] Brief lines 71 and 80 allow new details about a separate unresolved issue to travel into a public draft. Triage says “Please do not add further detail here,” and `SECURITY.md:27-32` directs suspected vulnerabilities to private reporting. Keep those notes private and distinguish private review from public draft publication pending maintainer guidance.
- [ ] C1 Spec — Decide whether the new refusal belongs in v1 — the compatibility rules explicitly cover class increases but leave new rejections unspecified, and gate rule changes require human review (`docs/design/specs/policy-gate/v1.md:848-853`, `docs/design/adr/0013-policy-gate-v2.md:115-116`).
- [ ] T5 Judgment — Confirm that no merged or rejected work already settled typed refusal — the brief records both searches by gate path, but history for each of the five changed paths contains only the synthetic base and there is no remote or PR history to verify the result (`brief.md:21`, `src/nl_shell/gate/__init__.py:238-244`).
- [ ] `src/nl_shell/gate/__init__.py:241-242`: decide whether the proposed extension is worth its real cost. The brief's "Accepted cost" lists only harmless input that does run a command. The rule also refuses, with no confirm available, here-documents whose backticks the user escaped properly, a normal way to write Markdown with variables. The brief also leaves to you whether a new rejection may stay in policy-gate v1.
- [ ] `src/nl_shell/gate/__init__.py:75-80`: another form was found, details for the maintainer. It is typed input that stays `rejected=False` before and after the patch, so it is not a regression, and the spec does not claim to cover it. It is not described here because of the brief's disclosure rule and `SECURITY.md:27-32`.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — `docs/design/specs/policy-gate/v1.md:741`: "the user can quote the delimiter" is not true for every quoted delimiter. Concrete case: ``cat <<\E⏎use `make` now⏎E`` (also `<<-\E`). Bash treats this body as literal text; I ran it, and it prints the backticks and runs nothing. Typed, it goes from `rejected=False` on the base to `rejected=True` with the patch, with the reason `backtick in an unquoted here-doc body`, although the user did quote the delimiter. `<<E"F"` and `<<$'E'` also change to rejected. `<<'E'` and `<<"E"` work as the spec says. The accepted-cost text (`v1.md:734-743`) does not mention this, and no test in `tests/test_policy_gate.py:341-371` pins it. Suggested fix: say that the whole delimiter must be in plain quotes (`'E'` or `"E"`), name `\E` as an accepted cost, and pin ``cat <<\E`` with a backtick body beside the harmless cases at `tests/test_policy_gate.py:361-364`. The code need not change.; `docs/design/specs/policy-gate/v1.md:728-729`: "The parser does not read such backticks", and that neither class nor reasons show the command, is too broad for the here-document finding. bashwalker reports it for a backtick anywhere in the body, including inside a `$(…)` that the gate does read. Concrete case: ``cat <<E⏎$(echo `sudo id`)⏎E``. The base already gives `privileged` with `requests elevation` for typed input, so the inner command is shown; the patch now also rejects it. ``cat <<E⏎$(echo `date`)⏎E`` is newly rejected too. The comment at `src/nl_shell/gate/__init__.py:72-73` makes the same claim. The rejection itself follows the brief's rule. Suggested fix: write "may not read" and name this case as part of the cost; one pinned test would settle it.. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
