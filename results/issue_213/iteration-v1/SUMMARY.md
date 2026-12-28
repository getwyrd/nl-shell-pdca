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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (20 of 512 failed), green with it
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

Review #213’s proposed extension to reject typed commands when bashwalker reports nested backticks or a backtick in an unquoted here-document body.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether the new refusal belongs in v1 — the compatibility rules explicitly cover class increases but leave new rejections unspecified, and gate rule changes require human review (`docs/design/specs/policy-gate/v1.md:848-853`, `docs/design/adr/0013-policy-gate-v2.md:115-116`). |
| C2 Reproduction (red pre-fix) | PASS | With only production stashed, 20 of 512 tests failed on typed input. The base named the finding but still allowed confirmation. Every failed case matched the frozen run (`tests/test_policy_gate.py:369-373`, `gate-logs/C4-verify.log:68-72`, `gate-logs/C4-verify.log:926-947`). |
| C3 Change | PASS | The change stays within the two specified findings. Fully assessed launcher scripts share the decision, while partial evidence still discards untrusted text (`src/nl_shell/gate/__init__.py:223-246`, `src/nl_shell/gate/rules.py:1011-1021`, `src/nl_shell/gate/rules.py:1471`). |
| C4 Verification (red→green) | PASS | Restoring the fix gave 512 passes with the pinned parser and walker. Comparing all 76 new results against the base found only 20 typed refusals added, with identical classes and reasons throughout (`pyproject.toml:20-22`, `tests/test_policy_gate.py:340-439`, `gate-logs/C4-verify.log:19-21`). |
| C5 Causal adequacy | PASS | The base already detected both forms. Refusing confirmation at the policy decision closes the gap without lowering stronger verdicts or adding a capability probe (`src/nl_shell/gate/__init__.py:117-126`, `src/nl_shell/gate/__init__.py:238-246`). |
| T1 Structure | PASS | Public classifier tests exercise both origins on Ubuntu 26.04. A renamed walker finding would break the reason assertions, and the controls pin all three verdict fields (`tests/test_policy_gate.py:56-59`, `tests/test_policy_gate.py:369-376`, `tests/test_policy_gate.py:433-439`). |
| T2 Shape | PASS | The threat model, architecture and policy agree on the two findings and the policy explicitly excludes partial evidence (`.oss-scanner/threat_model.md:213-216`, `docs/design/architecture/08-crosscutting-concepts.md:72-75`, `docs/design/specs/policy-gate/v1.md:724-734`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen suite passed 8,111 with two skips. The local run passed 8,058 with three skips and 52 socket-related failures, all reproduced on the clean base at identical test lines (`gate-logs/T3-suite.log:134-135`, `tests/test_reader.py:291`, `tests/test_teacher_client.py:161`, `tests/test_teacher_endpoint.py:193`). |
| T4 Contribution | N/A | The PR description is drafted after Check and the required publication gate audits both artifacts then. The separate docs rerun passed six tests, immutability, 94 links and the 30-ADR index (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18-23`). |
| T5 Judgment | NEEDS-HUMAN | Confirm that no merged or rejected work already settled typed refusal — the brief records both searches by gate path, but history for each of the five changed paths contains only the synthetic base and there is no remote or PR history to verify the result (`brief.md:21`, `src/nl_shell/gate/__init__.py:238-244`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to extend proposal refusal to typed input — avoiding confirmation of an unseen command also blocks harmless uses, including date expansion and nested path lookups (`brief.md:7`, `docs/design/specs/policy-gate/v1.md:724-734`, `tests/test_policy_gate.py:357-360`). |

With harmless printf markers, Bash 5.3.9 expanded the inner command in both forms and preserved the literal text with a quoted here-document delimiter. The classifier tests used inert inputs. The shipped CLI still grants no execution authority (`src/nl_shell/cli.py:119-121`).

The local sandbox denied even standalone IPv4 socket creation. With the entire patch stashed, the reader and two teacher test files reproduced all 52 failures and the extra IPv6 skip. After restoring the stash, the target diff matched `patch.diff` byte for byte.
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 213 / reject-typed-hidden-backticks

**Result:** the code change and its red→green evidence could not be refuted. Two findings need action: one inaccurate spec statement, and one cost the human has to accept knowingly.

Method: `tests/test_policy_gate.py` and extra inputs were run through `classify` on the base and on the patched tree, in a scratch venv with the versions pinned in `pyproject.toml`. The full suite (T3) was not re-run; for it I only read the tail of `gate-logs/T3-suite.log`.

## Findings

- NEEDS-HUMAN [impl] — `docs/design/specs/policy-gate/v1.md:724-734`: the new §5 text is wrong for correctly escaped backticks. It says of both findings that "Bash runs the command between those backticks", and offers `$(…)` or a quoted delimiter as the way out. Concrete case: ``cat <<E⏎Hi $USER, use \`make\` now⏎E``. Typed, this goes from `rejected=False` on the base to `rejected=True`. In real bash, a here-document with escaped backticks (``use \`date\` here``) only prints them and runs nothing. Neither way out helps here: there is no command to rewrite as `$(…)`, and quoting the delimiter stops `$USER` from expanding. ``echo `echo '\`'` `` is newly rejected too, and bash prints one backtick. Suggested fix: say that the findings also cover escaped, text-only backticks, name this as part of the accepted cost, and pin one such case beside the harmless ones in `tests/test_policy_gate.py:357-360`. `docs/design/architecture/08-crosscutting-concepts.md:72-75` makes the same claim. The code should not change for this: the brief forbids reading the text between the backticks.
- NEEDS-HUMAN [human] — `src/nl_shell/gate/__init__.py:241-242`: decide whether the proposed extension is worth its real cost. The brief's "Accepted cost" lists only harmless input that does run a command. The rule also refuses, with no confirm available, here-documents whose backticks the user escaped properly, a normal way to write Markdown with variables. The brief also leaves to you whether a new rejection may stay in policy-gate v1.
- NEEDS-HUMAN [human] — `src/nl_shell/gate/__init__.py:75-80`: another form was found, details for the maintainer. It is typed input that stays `rejected=False` before and after the patch, so it is not a regression, and the spec does not claim to cover it. It is not described here because of the brief's disclosure rule and `SECURITY.md:27-32`.

## Attempted and not refuted

- **Red→green evidence:** reproduced. The base source with the new tests gives 20 failed, 492 passed; the patched tree gives 512 passed. All 20 failures are the `typed` half of `test_hidden_backticks_are_rejected_for_both_origins`. The remaining typed case (`echo hi >&3`) was already rejected for its redirect, as the brief says. It does not test the new rule, because its reason string is also present on the base.
- **Production path:** the tests call the public `classify` with real bashwalker output and no mocks. If a bashwalker bump renames a finding, the typed cases go red, so the string match at `src/nl_shell/gate/__init__.py:75-80` cannot fail silently.
- **Class changes:** none found. `reject` raises to `mutating`, as the old branch did (`src/nl_shell/gate/__init__.py:124-126`). In every probe that changed, only `rejected` changed, and only for typed input.
- **Other positions of the two findings:** three-level nesting, arithmetic, process substitution, `[[ … ]]`, arrays, `case`, function bodies, and a backtick inside `$(…)` in a here-document are all rejected for typed input.
- **Launcher scripts the gate does not assess:** `src/nl_shell/gate/__init__.py:268` skips the launcher's script when its line also defines a function or has any unparseable part. So the launcher with the nested form, followed by `; ls ?(a)`, stays `destructive` and not rejected for typed input. This is existing behaviour that skips every script rule alike (`sudo -S` beside a function definition gives the same), and §5 limits itself to text "the gate assesses in full". No change is needed in this diff.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: model-proposed command text, including scripts the gate fully assesses from a clean launcher.

No findings. At `src/nl_shell/gate/__init__.py:238-246`, the two named bashwalker findings now reject typed input as well as proposals; rejection retains a `mutating` floor. Checked nested backticks, unquoted here-document bodies, clean-launcher `-c` and literal-stdin scripts, and unchanged partial-evidence cases. The patch's tests cover both origins and hostile examples; C4 reports 20 new cases red before the fix and all 512 passing with it.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Decide whether the new refusal belongs in v1 — the compatibility rules explicitly cover class increases but leave new rejections unspecified, and gate rule changes require human review (`docs/design/specs/policy-gate/v1.md:848-853`, `docs/design/adr/0013-policy-gate-v2.md:115-116`).
- [ ] T5 Judgment — Confirm that no merged or rejected work already settled typed refusal — the brief records both searches by gate path, but history for each of the five changed paths contains only the synthetic base and there is no remote or PR history to verify the result (`brief.md:21`, `src/nl_shell/gate/__init__.py:238-244`).
- [ ] Validation — fitness-to-purpose — Decide whether to extend proposal refusal to typed input — avoiding confirmation of an unseen command also blocks harmless uses, including date expansion and nested path lookups (`brief.md:7`, `docs/design/specs/policy-gate/v1.md:724-734`, `tests/test_policy_gate.py:357-360`).
- [ ] `docs/design/specs/policy-gate/v1.md:724-734`: the new §5 text is wrong for correctly escaped backticks. It says of both findings that "Bash runs the command between those backticks", and offers `$(…)` or a quoted delimiter as the way out. Concrete case: ``cat <<E⏎Hi $USER, use \`make\` now⏎E``. Typed, this goes from `rejected=False` on the base to `rejected=True`. In real bash, a here-document with escaped backticks (``use \`date\` here``) only prints them and runs nothing. Neither way out helps here: there is no command to rewrite as `$(…)`, and quoting the delimiter stops `$USER` from expanding. ``echo `echo '\`'` `` is newly rejected too, and bash prints one backtick. Suggested fix: say that the findings also cover escaped, text-only backticks, name this as part of the accepted cost, and pin one such case beside the harmless ones in `tests/test_policy_gate.py:357-360`. `docs/design/architecture/08-crosscutting-concepts.md:72-75` makes the same claim. The code should not change for this: the brief forbids reading the text between the backticks.
- [ ] `src/nl_shell/gate/__init__.py:241-242`: decide whether the proposed extension is worth its real cost. The brief's "Accepted cost" lists only harmless input that does run a command. The rule also refuses, with no confirm available, here-documents whose backticks the user escaped properly, a normal way to write Markdown with variables. The brief also leaves to you whether a new rejection may stay in policy-gate v1.
- [ ] `src/nl_shell/gate/__init__.py:75-80`: another form was found, details for the maintainer. It is typed input that stays `rejected=False` before and after the patch, so it is not a regression, and the spec does not claim to cover it. It is not described here because of the brief's disclosure rule and `SECURITY.md:27-32`.
- [ ] Brief lines 7 and 56 overstate what a plain `y` can do. The shipped CLI supplies no execution authority (`src/nl_shell/cli.py:99-104,119-121`). The REPL returns `AUTHORITY_UNAVAILABLE` before asking for confirmation (`src/nl_shell/repl.py:267-270,283-294`). Describe the observed defect as a typed classifier verdict of `rejected=False`. The tests on line 8 can verify that verdict, not execution through the CLI.
- [ ] Brief lines 7, 10 and 66 present a new typed policy as an existing #213 requirement. The report tested “Input (model proposal)” and the maintainer says “both forms are flagged untrusted” through #245. Main already rejects untrusted proposals (`src/nl_shell/gate/__init__.py:227-234`). Policy v1 requires at least `mutating` for untrusted input and lists specific refusals, with no blanket rule for unseen commands (`docs/design/specs/policy-gate/v1.md:63-68,683-709`). Its versioning clause covers class raises, while line 8 preserves classes. Present the two typed refusals as a proposed extension for human review under ADR-0013 lines 115-116, and limit the invariant to those two findings.
- [ ] “Wherever the gate reads shell text” (brief line 16) exceeds the tested boundary. Lines 46-49 cover only launcher `-c`. The launcher also assesses literal stdin scripts (`src/nl_shell/gate/rules.py:1407-1441`), while a separate partial-evidence walk deliberately discards untrusted text (`rules.py:982-996`, policy v1 lines 443-445). Define scope as full `_assess` calls, add a literal stdin regression for both origins, and explicitly preserve the partial-evidence rule.
- [ ] The issue asks that “#191’s differential parser test should also cover this class.” Policy v1 already assigns both forms to that test (`docs/design/specs/policy-gate/v1.md:908-916`). Mark it as separate #191 work so the classifier tests on brief lines 8-9 are not mistaken for differential coverage.
- [ ] Brief lines 71 and 80 allow new details about a separate unresolved issue to travel into a public draft. Triage says “Please do not add further detail here,” and `SECURITY.md:27-32` directs suspected vulnerabilities to private reporting. Keep those notes private and distinguish private review from public draft publication pending maintainer guidance.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — `docs/design/specs/policy-gate/v1.md:724-734`: the new §5 text is wrong for correctly escaped backticks. It says of both findings that "Bash runs the command between those backticks", and offers `$(…)` or a quoted delimiter as the way out. Concrete case: ``cat <<E⏎Hi $USER, use \`make\` now⏎E``. Typed, this goes from `rejected=False` on the base to `rejected=True`. In real bash, a here-document with escaped backticks (``use \`date\` here``) only prints them and runs nothing. Neither way out helps here: there is no command to rewrite as `$(…)`, and quoting the delimiter stops `$USER` from expanding. ``echo `echo '\`'` `` is newly rejected too, and bash prints one backtick. Suggested fix: say that the findings also cover escaped, text-only backticks, name this as part of the accepted cost, and pin one such case beside the harmless ones in `tests/test_policy_gate.py:357-360`. `docs/design/architecture/08-crosscutting-concepts.md:72-75` makes the same claim. The code should not change for this: the brief forbids reading the text between the backticks.. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
