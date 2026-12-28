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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (29 of 534 failed), green with it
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

Review #213’s proposed extension to reject typed input when bashwalker reports nested backticks or a backtick in an unquoted here-document body.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether this new refusal belongs in v1 — the compatibility rules explicitly cover class increases but leave new rejections unspecified (`docs/design/specs/policy-gate/v1.md:861-866`). |
| C2 Reproduction (red pre-fix) | PASS | With only the production fix stashed, 29 assertions failed on 28 distinct typed inputs. Both original examples remained confirmable despite the findings (`gate-logs/C4-verify.log:42`, `gate-logs/C4-verify.log:131`). |
| C3 Change | NEEDS-HUMAN | Confirm the prior-art check still covers the reviewed base — `brief.md:21` records merged and closed-unmerged work by gate path, but the one-commit snapshot cannot establish intervening decisions since Plan (`brief.md:3`). |
| C4 Verification (red→green) | PASS | Restoring the fix gave 534 passes with bashwalker 0.2.1 and tree-sitter-bash 0.25.1. The local failure list matched the frozen run exactly (`pyproject.toml:20-22`, `gate-logs/C4-verify.log:19-21`, `gate-logs/C4-verify.log:538-569`). |
| C5 Causal adequacy | PASS | The base already reported both findings. The missed refusal arose in the typed verdict, and full launcher assessments share that decision while partial evidence still ignores untrusted text (`src/nl_shell/gate/__init__.py:223-246`, `src/nl_shell/gate/rules.py:1011-1021`). |
| T1 Structure | PASS | The gate relies on the pinned walker for parsing. Higher classes and accumulated reasons survive rejection, with no second parser or capability probe (`src/nl_shell/gate/__init__.py:117-126`, `src/nl_shell/gate/__init__.py:238-248`). |
| T2 Shape | PASS | The threat model and architecture limit the new refusal to the two findings and identify the cost to harmless input (`.oss-scanner/threat_model.md:213-221`, `docs/design/architecture/08-crosscutting-concepts.md:74-78`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen suite passed 8,133 tests with 2 skipped (`gate-logs/T3-suite.log:134-135`). Local socket restrictions caused the same 52 failures with and without the fix (`tests/test_reader.py:291`, `tests/test_teacher_client.py:161`, `tests/test_teacher_endpoint.py:186`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution audit is mandatory at publish (`gate-logs/T4-contribution.log:8-10`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether to extend #213 to typed commands — proposals were already rejected and this rule removes the user's option to confirm (`brief.md:7`, `docs/design/adr/0013-policy-gate-v2.md:115-116`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether preventing confirmation of hidden commands warrants refusing literal backticks, mixed expansion and text, and already visible commands too (`docs/design/specs/policy-gate/v1.md:734-747`). |

**Independent checks**

- I compared the base and patched public classifier on 48 distinct inputs for each origin. Only 28 typed rejection flags changed, all to true. Both previously rejected typed cases, all proposals, all classes and every reason matched the base (`tests/test_policy_gate.py:342-431`). Two red assertions cover the same privileged case (`tests/test_policy_gate.py:377`, `tests/test_policy_gate.py:453-458`).
- With harmless `printf` substitutions, Bash expanded the nested and unquoted examples and printed literal backticks for the escaped and alternatively quoted cases (`tests/test_policy_gate.py:367-374`). The walker exposed only `cat` for the direct here-document at `tests/test_policy_gate.py:350`, but also exposed `echo` and `sudo` for the substitution at `tests/test_policy_gate.py:377`. The latter retained `privileged` and “requests elevation” after rejection.
- The local suite had 8,080 passes and 3 skips. All 52 failures showed permission errors during socket operations or assertions about the resulting error. I stashed the fix again and reproduced the identical failure list across the three affected modules. IPv6 loopback was also unavailable (`tests/test_teacher_client.py:598`).
- The separate T4 documentation checks passed locally. All six checker tests passed, immutability held, 94 links resolved and the ADR index covered 30 records without errors (`gate-logs/host-docs.log:18-23`).
- The restored target diff matched `patch.diff` byte for byte. Its base already contained the #212 tests (`tests/test_policy_gate.py:680-686`). The snapshot identifies base `eb1ed5f` and has no remote or PR history. Plan names `91ff99f` (`brief.md:3`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 213, iteration 3

I could not refute the fix within the scope of the brief. There are no `[impl]` findings.

## For the human

- NEEDS-HUMAN [human] — `src/nl_shell/gate/__init__.py:238-244`: another form was found, details for the maintainer. For it, typed input stays `rejected=False` with the patch, as on the base. The brief puts other forms out of scope and `SECURITY.md:27-32` asks for private reports, so it is not described here. The patch does not claim to cover every form (`docs/design/specs/policy-gate/v1.md:730`), so this is not a defect of the diff. Decide whether it needs a private report before #213 is closed as fully solved.
- NEEDS-HUMAN [human] — `docs/design/specs/policy-gate/v1.md:724-747`: rejecting these two findings for typed input is a policy choice that the tests cannot settle. Everyday harmless input is now refused without a confirm, for example typed ``git commit -F - <<E⏎fix `foo`⏎E`` (`rejected=False` on the base, `True` with the patch). The text names this kind of cost correctly. Sign-off must accept the cost, and also that a new rejection stays in policy-gate v1.

## Attempts that did not refute the fix

- **Red→green, `tests/test_policy_gate.py:329-458`.** I re-ran the file with the pinned `bashwalker==0.2.1`, `tree-sitter==0.27.0` and `tree-sitter-bash==0.25.1`. Without the production change: 29 failed, 505 passed. With it: 534 passed. This matches `gate-logs/C4-verify.log`. The 29 failures are all typed cases. The tests call the public `classify`, so they exercise the production path. I did not re-run the whole suite (T3); I only read its log.
- **Tests that pass for the wrong reason.** The new cases check class, rejection and the exact reason. "Must not change" compares the full tuple of reasons and passes on the base too. If a later bashwalker renames a finding, the set at `src/nl_shell/gate/__init__.py:75-80` stops matching and the typed cases fail, as the brief asks.
- **A lowered class, `src/nl_shell/gate/__init__.py:241-242`.** The new branch calls `reject` in place of `raise_to("mutating", …)`. `_Tally.reject` (`:124-126`) also raises to `mutating`, so the class cannot drop. `privileged`, `destructive` and `session-altering` cases keep their class.
- **Other positions of the two forms.** I classified about 45 more inputs on the base and with the patch: `[[ ]]`, `case`, `for`, arithmetic, process substitution, `coproc`, subscripts, CRLF, an unclosed backtick, a double-quoted launcher script. Every input for which bashwalker reports one of the two findings is rejected. No other verdict changed.
- **Text the gate does not read.** The launcher behind a second `env`, `find -exec`, `xargs` or `sudo`, and `eval`, keep their floor. This agrees with `docs/design/specs/policy-gate/v1.md:731-733` and with the launcher rule in the same spec.
- **The corrected claims from iterations 1 and 2, `docs/design/specs/policy-gate/v1.md:734-747`.** In bash 5.3.9, escaped backticks, `<<\E`, `<<-\E`, `<<E"F"` and `<<$'E'` print the backticks and run nothing, as the text says. Whole delimiters in plain quotes are not rejected, also with a space, a dot or a hyphen in them, and with `<<-`. The `$(…)` case is `privileged` with "requests elevation" and rejected. These cases are now pinned in the tests, apart from the delimiters with a space, dot or hyphen and the quoted `<<-` forms.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: model-proposed command text, including commands steered by untrusted file contents, names, output, or session state; scripts within proposed commands that the gate assesses in full.

- No finding. These inputs reach `src/nl_shell/gate/__init__.py:238-246`; the change only adds rejection for the two named bashwalker findings and leaves the existing class floor in place. Checked nested launcher scripts and both origins against `tests/test_policy_gate.py:342-458` and the C4 red/green gate evidence; the tests include hidden `sudo` and fd 3 commands, plus unchanged cases.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Decide whether this new refusal belongs in v1 — the compatibility rules explicitly cover class increases but leave new rejections unspecified (`docs/design/specs/policy-gate/v1.md:861-866`).
- [x] C3 Change — Confirm the prior-art check still covers the reviewed base — `brief.md:21` records merged and closed-unmerged work by gate path, but the one-commit snapshot cannot establish intervening decisions since Plan (`brief.md:3`).
- [x] T5 Judgment — Decide whether to extend #213 to typed commands — proposals were already rejected and this rule removes the user's option to confirm (`brief.md:7`, `docs/design/adr/0013-policy-gate-v2.md:115-116`).
- [x] Validation — fitness-to-purpose — Decide whether preventing confirmation of hidden commands warrants refusing literal backticks, mixed expansion and text, and already visible commands too (`docs/design/specs/policy-gate/v1.md:734-747`).
- [x] `src/nl_shell/gate/__init__.py:238-244`: another form was found, details for the maintainer. For it, typed input stays `rejected=False` with the patch, as on the base. The brief puts other forms out of scope and `SECURITY.md:27-32` asks for private reports, so it is not described here. The patch does not claim to cover every form (`docs/design/specs/policy-gate/v1.md:730`), so this is not a defect of the diff. Decide whether it needs a private report before #213 is closed as fully solved.
- [x] `docs/design/specs/policy-gate/v1.md:724-747`: rejecting these two findings for typed input is a policy choice that the tests cannot settle. Everyday harmless input is now refused without a confirm, for example typed ``git commit -F - <<E⏎fix `foo`⏎E`` (`rejected=False` on the base, `True` with the patch). The text names this kind of cost correctly. Sign-off must accept the cost, and also that a new rejection stays in policy-gate v1.
- [x] Brief lines 7 and 56 overstate what a plain `y` can do. The shipped CLI supplies no execution authority (`src/nl_shell/cli.py:99-104,119-121`). The REPL returns `AUTHORITY_UNAVAILABLE` before asking for confirmation (`src/nl_shell/repl.py:267-270,283-294`). Describe the observed defect as a typed classifier verdict of `rejected=False`. The tests on line 8 can verify that verdict, not execution through the CLI.
- [x] Brief lines 7, 10 and 66 present a new typed policy as an existing #213 requirement. The report tested “Input (model proposal)” and the maintainer says “both forms are flagged untrusted” through #245. Main already rejects untrusted proposals (`src/nl_shell/gate/__init__.py:227-234`). Policy v1 requires at least `mutating` for untrusted input and lists specific refusals, with no blanket rule for unseen commands (`docs/design/specs/policy-gate/v1.md:63-68,683-709`). Its versioning clause covers class raises, while line 8 preserves classes. Present the two typed refusals as a proposed extension for human review under ADR-0013 lines 115-116, and limit the invariant to those two findings.
- [x] “Wherever the gate reads shell text” (brief line 16) exceeds the tested boundary. Lines 46-49 cover only launcher `-c`. The launcher also assesses literal stdin scripts (`src/nl_shell/gate/rules.py:1407-1441`), while a separate partial-evidence walk deliberately discards untrusted text (`rules.py:982-996`, policy v1 lines 443-445). Define scope as full `_assess` calls, add a literal stdin regression for both origins, and explicitly preserve the partial-evidence rule.
- [x] The issue asks that “#191’s differential parser test should also cover this class.” Policy v1 already assigns both forms to that test (`docs/design/specs/policy-gate/v1.md:908-916`). Mark it as separate #191 work so the classifier tests on brief lines 8-9 are not mistaken for differential coverage.
- [x] Brief lines 71 and 80 allow new details about a separate unresolved issue to travel into a public draft. Triage says “Please do not add further detail here,” and `SECURITY.md:27-32` directs suspected vulnerabilities to private reporting. Keep those notes private and distinguish private review from public draft publication pending maintainer guidance.
- [x] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Decide whether the new refusal belongs in v1 — the compatibility rules explicitly cover class increases but leave new rejections unspecified, and gate rule changes require human review (`docs/design/specs/policy-gate/v1.md:848-853`, `docs/design/adr/0013-policy-gate-v2.md:115-116`).
- [x] T5 Judgment — Confirm that no merged or rejected work already settled typed refusal — the brief records both searches by gate path, but history for each of the five changed paths contains only the synthetic base and there is no remote or PR history to verify the result (`brief.md:21`, `src/nl_shell/gate/__init__.py:238-244`).
- [x] `src/nl_shell/gate/__init__.py:241-242`: decide whether the proposed extension is worth its real cost. The brief's "Accepted cost" lists only harmless input that does run a command. The rule also refuses, with no confirm available, here-documents whose backticks the user escaped properly, a normal way to write Markdown with variables. The brief also leaves to you whether a new rejection may stay in policy-gate v1.
- [x] `src/nl_shell/gate/__init__.py:75-80`: another form was found, details for the maintainer. It is typed input that stays `rejected=False` before and after the patch, so it is not a regression, and the spec does not claim to cover it. It is not described here because of the brief's disclosure rule and `SECURITY.md:27-32`.
- [x] C1 Spec — Decide whether the new refusal belongs in v1 — the compatibility rules cover class raises but do not settle new refusals, and gate rule changes require human review (`docs/design/specs/policy-gate/v1.md:857-862`, `docs/design/adr/0013-policy-gate-v2.md:115-116`).
- [x] T5 Judgment — Confirm no prior decision ruled out this extension — `brief.md:21` records a search of merged and closed but unmerged work for `src/nl_shell/gate/__init__.py`, but the supplied target has one synthetic commit and no PR history for an independent check (`src/nl_shell/gate/__init__.py:237-243`).
- [x] `src/nl_shell/gate/__init__.py:237-243`: another form was found, details for the maintainer. bashwalker reports a different finding for it, so typed input stays `mutating` and `rejected=False`, on the base and with the patch alike. Real bash runs the inner command (checked with a harmless stand-in). It is not a regression, and the patch's "these two findings only" wording stays true. It is not described here because the brief and `SECURITY.md` ask for private handling. Decide whether to open a private report.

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
- By / date: Eduard Ralph / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up from sign-off (issue_213): getwyrd/nl-shell#321: consider raising from P2, since on bashwalker 0.2.1 model proposals are affected too; update the ``echo `id` `sudo id` `` expectation from #213 when bumping to 0.3.0.
