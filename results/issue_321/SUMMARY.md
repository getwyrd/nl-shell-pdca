# Result — issue 321 / bashwalker-0-3-0-typed-hidden-expansion

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The gate's pinned walker, bashwalker 0.2.1, misses some commands that bash runs. For ``echo ${x#$(sudo id)}`` and `<<<$ sudo true` the gate answers `mutating`, not rejected, for proposals and typed input alike, and no reason mentions a parse problem or `sudo`. bashwalker 0.3.0 reports both forms. With 0.3.0 and no other change, proposals are rejected, but typed input is only marked "unparseable", stays `mutating`, and can be confirmed with a plain `y`. The shipped CLI does not run commands yet, so what is wrong today is the verdict, not an execution.
- Success criterion: With bashwalker 0.3.0 installed, `pyproject.toml` pins `bashwalker==0.3.0` (tree-sitter pins unchanged and equal to what 0.3.0 requires), and new cases in `tests/test_policy_gate.py`, through the public `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`, pass: every input under "Must be rejected" has `rejected=True` for `typed` and for `proposal`, has the class listed there, and has a reason that names the finding; every input under "Must stay confirmable when typed" has, for `typed` and for `proposal`, exactly the class, `rejected` value and reasons given there; and ``echo `id` `sudo id` `` has exactly the reasons given under "The merged-backtick case", for both origins. The whole suite passes, with only the existing expectations listed under "Tests that must change" altered.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: The walker pin, and the typed verdict for the findings `expansion in text the parser did not read` and ``lone `$` the parser joined to the word after it``, in every text `_assess` handles: the line itself, and the script of the clean launcher, given with `-c` or as literal stdin. In the same patch: the affected tests, the documents listed under "Documents", and the verdict diff that ADR-0029 requires (in the build notes, for the PR text). Threat model: `.oss-scanner/threat_model.md:239-249` is updated. / out of scope: every other finding, which leaves typed input confirmable (see "Why only these two"); text the gate does not read, such as a plain `bash -c '…'`; decision B′, which goes on ignoring text it does not trust; reading the unread text in nl-shell to decide whether it is harmful (ADR-0029 leaves the parse to bashwalker); new bashwalker 0.3.0 API; the differential parser test; the REPL's rejection message; class rules and allowlists.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (50 of 3038 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/policy-gate/v1.md pyproject.toml src/nl_
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Issue #321 calls for upgrading bashwalker to 0.3.0 and rejecting both typed input and proposals when either new finding may conceal a command.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether the observed drop from `privileged` to `destructive` requires v2. Both origins still reject the line, but the spec requires v2 for any class lowering (`docs/design/specs/policy-gate/v1.md:913`, `tests/test_gate_partial_evidence.py:774`). |
| C2 Reproduction (red pre-fix) | PASS | Both examples were confirmable for both origins on 0.2.1. On unchanged code with 0.3.0, only typed input remained confirmable despite the named findings (`gate-logs/C4-verify.log:205`, `gate-logs/C4-verify.log:683`). |
| C3 Change | NEEDS-HUMAN | Confirm prior work on the six paths omitted from the recorded history check. The single-commit target cannot exclude an earlier rejection of those test or documentation changes (`brief.md:20`). |
| C4 Verification (red→green) | PASS | Stashing only production changes reproduced the same 50 failures with 0.3.0. Restoring them passed all 3,038 tests, including the installed grammar checks (`gate-logs/C4-verify.log:54`, `gate-logs/C4-verify.log:1045`, `tests/test_bashwalker_pin.py:28`). |
| C5 Causal adequacy | PASS | The upgrade alone left the typed decision open. Applying the same rejection policy to the line and fully assessed scripts closed it without changing unrelated findings or opaque scripts (`src/nl_shell/gate/__init__.py:225`, `src/nl_shell/gate/__init__.py:240`, `tests/test_policy_gate.py:564`). |
| T1 Structure | PASS | Parsing stays with the pinned walker. The existing policy decision preserves stronger classes and adds no second parser or execution path (`pyproject.toml:20`, `src/nl_shell/gate/__init__.py:126`, `src/nl_shell/gate/__init__.py:243`). |
| T2 Shape | PASS | The threat model, architecture and spec agree on the four findings and warn that harmless input can also be rejected (`.oss-scanner/threat_model.md:246`, `docs/design/architecture/08-crosscutting-concepts.md:74`, `docs/design/specs/policy-gate/v1.md:724`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen full suite reports 8,463 passed and 2 skipped. The independent run hit sandbox socket restrictions outside the changed gate tests (`gate-logs/T3-suite.log:139`, `tests/test_reader.py:291`, `tests/test_teacher_client.py:163`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution audit runs at publish (`gate-logs/T4-contribution.log:10`). The independent host documentation checks passed (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether to combine the pin and policy change despite ADR-0029’s separate-upgrade rule, and reconcile the corpus counts before relying on the required verdict list. The pin alone permits typed confirmation (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:44–46`, `brief.md:109`, `brief.md:141`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the extra protection warrants rejecting common harmless input such as `echo "$USER $(date)"`, and separately whether proposals that merely mention `PS4` should become confirmable (`docs/design/specs/policy-gate/v1.md:761`, `tests/test_policy_gate.py:596`). |

### Independent checks

- **Verdict comparison.** I collected 17,815 distinct strings from base and patched test literals, runtime classifier calls and Rule 4 combinations. Plan reports about 21,800 (`brief.md:91–109`). The frozen logs contain no itemized comparison, so I cannot establish identical coverage. Each step below covers 35,630 verdicts across both origins.
  - **0.2.1 → 0.3.0 on the base** gave 32,162 unchanged, 865 stricter, 4 looser and 2,599 with only reasons changed. Two proposals lost a code-variable rejection. The other two loosenings were the same class drop for both origins when the untrusted line no longer supplied partial evidence (`tests/test_policy_gate.py:471`, `docs/design/specs/policy-gate/v1.md:737`).
  - **Adding the typed rule on 0.3.0** left 34,738 unchanged and made 892 typed verdicts stricter. It restored rejection on the lower-class line. No classes, reasons or proposals changed in this step.
- **Here-document correction.** Both origins rejected backticks even without indentation and accepted unindented `$(date)`. Bash 5.3.9 expanded both harmless forms using `printf ok`. The updated advice addresses the previous finding (`docs/design/specs/policy-gate/v1.md:765–768`, `tests/test_policy_gate.py:369`, `tests/test_policy_gate.py:399`).
- **Host evidence.** The local suite ran in groups with 8,408 passes, 3 skips and 54 failures. All 54 showed socket permission errors, including the tests expecting timeouts or missing sockets. IPv6 loopback was unavailable. The frozen run completed with five PTY warnings (`gate-logs/T3-suite.log:129–140`). I also reproduced the threat-model touch check, six documentation checker tests, immutability, 94 valid links and 30 ADRs with no index problems.
- **Prior art.** The brief records merged work by path and a closed-unmerged search for five paths. The remaining paths are `.oss-scanner/threat_model.md`, `docs/design/architecture/08-crosscutting-concepts.md`, `tests/test_policy_gate.py`, `tests/test_gate_bash_command_string.py`, `tests/test_gate_bash_stdin.py` and `tests/test_gate_partial_evidence.py`. The supplied target has one synthetic base commit and no remote.
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 321

No implementation defect found. Two points need a human decision.

## Findings

- NEEDS-HUMAN [human] — `src/nl_shell/gate/__init__.py:75-82`: the pin plus the typed rule rejects very common, harmless input that the brief's "Accepted cost" list does not name. `echo "$USER $(date)"`, `git commit -m "$x $(date)"` and `echo "$(date) $(date)"` are `rejected=True` for typed input and for proposals with 0.3.0. With 0.2.1 the first two were `rejected=False` for both origins. The gate already reads and classes the command in these forms: `echo "$USER $(sudo id)"` is `privileged` (`tests/test_policy_gate.py:449`). So the reason for the typed rule, a command that neither the class nor the reasons show, does not apply to them. The patch follows the brief and documents the cost (`docs/design/specs/policy-gate/v1.md:761-764`). The open question is whether to accept it, or to ask bashwalker for a narrower finding first. For proposals the pin alone causes the rejection.
- NEEDS-HUMAN [human] — `src/nl_shell/gate/__init__.py:240-246`: another form was found, details for the maintainer. The form is withheld here, as the brief's "Limits" and `SECURITY.md` ask. In a random search against real bash with a harmless stub for `sudo`, some inputs ran the stub while the gate said `mutating`, `rejected=False`, with no reason about `sudo`. For some of them bashwalker 0.3.0 reports no finding at all, so a proposal is confirmable too. The two such inputs I compared give the same verdict with 0.2.1, so this is not a regression. No text in the patch is wrong because of it: `v1.md:734-735` says that not every hidden command is reported. It needs a private report, not a rebuild.

## Refutation attempts that failed

- **Red→green evidence.** `gate-logs/C4-verify.log` shows 50 of 3038 failing without the fix, and the listed failures I read are typed cases of the new rule and its changed expectations. I re-ran `tests/test_policy_gate.py` and `tests/test_bashwalker_pin.py` on the patched tree: 694 passed with bashwalker 0.3.0; 105 failed and 589 passed with 0.2.1. The tests call the public `classify`, not a copy. I did not re-run the whole suite; for that I rely on `gate-logs/T3-suite.log` (8463 passed, 2 skipped).
- **Weak assertions.** `test_hidden_command_findings_are_rejected` checks class, `rejected` and the full finding text, so a renamed finding fails it. `test_other_forms_and_findings_are_unchanged` compares the whole `reasons` tuple. The merged-backtick case keeps its exact reasons.
- **Variants of the two findings.** About 85 inputs, typed: other `${…}` operators, backticks in default and replacement words, process substitution in a pattern, here-document bodies, `<<<$` before two blanks, a tab or a newline, and `$` in redirects, assignments, `for`, `select` and `case`. None of these hid `sudo` in input that can be confirmed, apart from `echo ${#x#$(sudo id)}`, which bash refuses as a bad substitution without running it, and `eval '…'`, which the gate marks as code it cannot read.
- **Nested scripts.** With the clean launcher, the rule also applies to the script given with `-c`, with a here-string or with a here-document.
- **Documents.** The ways out in `v1.md:756-794` that I tried behave as written. Removing `<<<$  sudo true` from the residual gaps in `.oss-scanner/threat_model.md` is correct: it is now rejected.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: model command proposals and typed shell input, including script text assessed from the reviewed Bash launcher.

- No finding. Checked the new bashwalker findings against the typed and proposal rejection paths at `src/nl_shell/gate/__init__.py:75` and `src/nl_shell/gate/__init__.py:240`. The patch's tests cover hidden expansions, lone `$` forms, nested launcher scripts, and confirmable parser findings for both origins; C4 and the full suite pass.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Decide whether the observed drop from `privileged` to `destructive` requires v2. Both origins still reject the line, but the spec requires v2 for any class lowering (`docs/design/specs/policy-gate/v1.md:913`, `tests/test_gate_partial_evidence.py:774`).
- [x] C3 Change — Confirm prior work on the six paths omitted from the recorded history check. The single-commit target cannot exclude an earlier rejection of those test or documentation changes (`brief.md:20`).
- [x] T5 Judgment — Decide whether to combine the pin and policy change despite ADR-0029’s separate-upgrade rule, and reconcile the corpus counts before relying on the required verdict list. The pin alone permits typed confirmation (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:44–46`, `brief.md:109`, `brief.md:141`).
- [x] Validation — fitness-to-purpose — Decide whether the extra protection warrants rejecting common harmless input such as `echo "$USER $(date)"`, and separately whether proposals that merely mention `PS4` should become confirmable (`docs/design/specs/policy-gate/v1.md:761`, `tests/test_policy_gate.py:596`).
- [x] `src/nl_shell/gate/__init__.py:75-82`: the pin plus the typed rule rejects very common, harmless input that the brief's "Accepted cost" list does not name. `echo "$USER $(date)"`, `git commit -m "$x $(date)"` and `echo "$(date) $(date)"` are `rejected=True` for typed input and for proposals with 0.3.0. With 0.2.1 the first two were `rejected=False` for both origins. The gate already reads and classes the command in these forms: `echo "$USER $(sudo id)"` is `privileged` (`tests/test_policy_gate.py:449`). So the reason for the typed rule, a command that neither the class nor the reasons show, does not apply to them. The patch follows the brief and documents the cost (`docs/design/specs/policy-gate/v1.md:761-764`). The open question is whether to accept it, or to ask bashwalker for a narrower finding first. For proposals the pin alone causes the rejection.
- [x] `src/nl_shell/gate/__init__.py:240-246`: another form was found, details for the maintainer. The form is withheld here, as the brief's "Limits" and `SECURITY.md` ask. In a random search against real bash with a harmless stub for `sudo`, some inputs ran the stub while the gate said `mutating`, `rejected=False`, with no reason about `sudo`. For some of them bashwalker 0.3.0 reports no finding at all, so a proposal is confirmable too. The two such inputs I compared give the same verdict with 0.2.1, so this is not a regression. No text in the patch is wrong because of it: `v1.md:734-735` says that not every hidden command is reported. It needs a private report, not a rebuild.
- [x] The success criterion in `brief.md:8` checks only typed controls. A proposal regression on `echo ${x:-$(id)}` could pass despite the maintainer’s “unchanged” result in `notes.json`. Require both origins for the controls at `brief.md:47–49`, including the promised reason equality for parser-read forms and the differing proposal outcomes for other findings and opaque scripts.
- [x] Moving the two-backtick case to the rejected table as directed at `brief.md:63` drops #213’s exact reason check. `tests/test_policy_gate.py:401–412,444–450` pins the merged-backtick finding and “requests elevation” among other reasons. The rejected table checks only one finding at lines 435–441. Keep a separate exact assertion for both origins with the new finding added, as the maintainer reports that “the inner command is already shown” (`notes.json`).
- [x] The two runs at `brief.md:73` change the walker and typed policy together. They hide the intermediate loss of typed rejection reported in `notes.json` for the `printf` case, which ends rejected on both sides (`brief.md:77`). Replay the same frozen corpus on the base with 0.2.1, the base with 0.3.0 and the patch with 0.3.0 so reviewers can attribute each change.
- [x] Counts and groups of stricter results at `brief.md:73` can omit individual changes. The issue and `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:44–46` require the PR to “list every verdict that changed”. Require each changed input and origin with before/after results, including reason-only changes such as `brief.md:66`, and an explanation for every loosening. Retain the private-report exception at `brief.md:103`.
- [x] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Decide whether the observed class drop requires v2. The patched gate rejects both origins, but the partial-evidence case falls from `privileged` to `destructive`, and v1 requires v2 for any class lowering (`docs/design/specs/policy-gate/v1.md:887`, `tests/test_gate_partial_evidence.py:774`).
- [x] C3 Change — Confirm the path-based prior-art review covers all affected files. The brief documents core paths only. The single base commit cannot establish merged or rejected work on the threat model, architecture and four other test paths (`brief.md:20`, `patch.diff:1`, `patch.diff:58`, `patch.diff:217`).
- [x] T5 Judgment — Decide whether to waive ADR-0029’s separate-upgrade rule and where to publish the full comparison. The pin alone leaves 26 of 27 typed cases confirmable, and the changed inputs alone exceed the PR body limit (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:44`, `brief.md:107`, `tests/test_policy_gate.py:428`).
- [x] `src/nl_shell/gate/__init__.py:243`: another form was found, details for the maintainer. As the brief's "Limits" and `SECURITY.md` ask, it is not described here. When typed, it is `mutating` and confirmable, and no reason names the hidden command. A harmless variant run in real bash 5.3.9 did run the command. The verdict is the same with 0.2.1 and 0.3.0, so this patch does not cause it. The patch's documents do not deny it either (`docs/design/specs/policy-gate/v1.md:734-735`). It does mean that the brief's reason for covering only these findings, that the gate still shows the real command for the others, does not hold in general. Decide whether to report it privately and track it as a follow-up; the brief puts other findings out of scope here.
- [x] C1 Spec — Decide whether v1 can cover the new rejections and the observed drop from `privileged` to `destructive` for both origins. The line remains rejected, but v1 requires v2 for class reductions (`docs/design/specs/policy-gate/v1.md:903-906`, `tests/test_gate_partial_evidence.py:774-782`).
- [x] C3 Change — Decide whether to bundle the rule with the upgrade because the pin alone leaves typed commands confirmable. ADR-0029 calls for a separate upgrade and a complete verdict list. Confirm the remaining path history described below (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`, `brief.md:20`).
- [x] `pyproject.toml:20`: the pin also loosens verdicts for lines that **do** write, for typed input as well as proposals. The brief's looser input 2 covers proposals only and says "these lines write nothing". Measured with the 0.2.1 and 0.3.0 interpreters on this tree: `echo PROMPT_COMMAND=x >> ~/.bashrc` goes from `rejected=True` to `rejected=False` for **both** origins, and stays `mutating`. `echo PS4=x >f` does the same. `echo PROMPT_COMMAND=x | tee -a .bashrc` goes from rejected to confirmable as a proposal. With 0.3.0 the reasons no longer mention the code variable: they are `output redirection: >> ~/.bashrc` and `not allowlisted`. The first line puts code in the user's startup file. This is milder than a hidden command, because the redirect is still shown and `echo x >> ~/.bashrc` was already confirmable with 0.2.1. The new test at `tests/test_policy_gate.py:584` pins only `echo PS4` and `read PS4` as proposals, so no test added by the patch covers the redirect form. Decide whether this loosening is acceptable, and check that the verdict diff for the PR lists it for typed input too (I cannot see the build notes).
- [x] `src/nl_shell/gate/__init__.py:243`: the finding `expansion in text the parser did not read` also rejects very common typed lines whose command the gate already reads. Examples: `echo "$USER $(date)"`, `git commit -m "$x $(date)"`, `x="$a $(date)"`, and `mv "$f" "${f%.txt} $(date).md"` in a loop. `echo "$USER $(sudo id)"` is already classed `privileged` with `requests elevation`, so the reason for the rule ("neither the class nor the reasons show") does not hold there. The spec states this cost correctly (`docs/design/specs/policy-gate/v1.md:760-763`), but the brief's accepted-cost list does not include it. The finding name alone cannot separate these lines from `echo ${x#$(sudo id)}`, so a narrower rule needs a bashwalker change or a new decision. Accept the cost, or ask for a narrower finding upstream.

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
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up filed: bashwalker reports `echo "$USER $(date)"` as unread although it reads it — https://github.com/getwyrd/bashwalker/issues/203
- Follow-up filed: pin the typed and proposal redirect loosening (`echo PROMPT_COMMAND=x >> ~/.bashrc`); the build notes' looser-verdict account omits it, so correct the PR text — https://github.com/getwyrd/nl-shell/issues/335
- Follow-up filed: other hidden-command forms remain confirmable (inputs not recorded, not described) — https://github.com/getwyrd/nl-shell/issues/336
