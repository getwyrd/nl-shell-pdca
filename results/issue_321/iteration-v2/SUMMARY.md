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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (50 of 3030 failed), green with it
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

Issue #321 upgrades bashwalker to 0.3.0 and requires rejection of unread expansions and misparsed lone dollars in typed commands, proposals and reviewed launcher scripts.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether v1 can cover the new rejections and the observed drop from `privileged` to `destructive` for both origins. The line remains rejected, but v1 requires v2 for class reductions (`docs/design/specs/policy-gate/v1.md:903-906`, `tests/test_gate_partial_evidence.py:774-782`). |
| C2 Reproduction (red pre-fix) | PASS | Both examples were confirmable as `mutating` for both origins on 0.2.1. On the stashed base with 0.3.0 only proposals were rejected (`tests/test_policy_gate.py:429`, `tests/test_policy_gate.py:461`, `gate-logs/C4-verify.log:205`, `gate-logs/C4-verify.log:683`). |
| C3 Change | NEEDS-HUMAN | Decide whether to bundle the rule with the upgrade because the pin alone leaves typed commands confirmable. ADR-0029 calls for a separate upgrade and a complete verdict list. Confirm the remaining path history described below (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`, `brief.md:20`). |
| C4 Verification (red→green) | PASS | With the five test files retained and 0.3.0 installed, stashing the production change gave 50 failures and 2,980 passes. Restoring it gave 3,030 passes, matching `gate-logs/C4-verify.log:54` and `gate-logs/C4-verify.log:1045-1047`. |
| C5 Causal adequacy | PASS | The pin supplies the missing findings and the shared assessment rejects them at both depths. All 892 verdicts changed by the rule alone were typed rejections with class and reasons intact (`src/nl_shell/gate/__init__.py:75-82`, `src/nl_shell/gate/__init__.py:225-248`). |
| T1 Structure | PASS | The public Ubuntu classifier tests would catch a renamed finding, blanket rejection of other parse problems or loss of the merged command's elevation reason (`tests/test_policy_gate.py:56-59`, `tests/test_policy_gate.py:542-581`). |
| T2 Shape | PASS | The threat model and architecture agree on all four findings and the cost to ordinary commands (`.oss-scanner/threat_model.md:246-255`, `docs/design/architecture/08-crosscutting-concepts.md:74-81`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen whole-suite run recorded 8,455 passes, two skips and five warnings (`gate-logs/T3-suite.log:129-140`). Local socket permissions prevented a full repeat (see below). |
| T4 Contribution | N/A | The PR description is drafted after Check and the mandatory publish gate reruns the contribution audit (`gate-logs/T4-contribution.log:10`). The separate host documentation checks passed again (`gate-logs/host-docs.log:18-23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | P3 — Narrow the here-document workaround in `docs/design/specs/policy-gate/v1.md:760-765`. “The same expansions” includes backticks. Both origins still reject an unindented backtick body, so advise switching those to `$(…)` too (`tests/test_policy_gate.py:369`, `tests/test_policy_gate.py:399`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether preventing confirmation of hidden commands justifies refusing ordinary input such as `echo "$USER $(date)"` and whether the pin's proposal relaxations are acceptable (`docs/design/adr/0013-policy-gate-v2.md:115-116`, `tests/test_policy_gate.py:443-452`, `tests/test_policy_gate.py:584-589`). |

### Evidence for sign-off

**Version and scope.** I used both interpreters named in `brief.md:95-97` with tree-sitter 0.27.0 and tree-sitter-bash 0.25.1. On the original pin, 99 of 247 selected policy cases failed, including both origins of both reproductions. I restored the production files and confirmed the target diff matched `patch.diff` byte for byte.

I compared both origins for 17,794 distinct strings from base and patched test literals, observed classifier calls and all 1,386 Rule 4 combinations (`tests/test_policy_gate.py:1166-1180`). On the 6,033 base literals I reproduced the 216 and 77 changes in `brief.md:107`. My broader sample is smaller than Plan's estimate (`brief.md:109`). Check the complete per-input list for publication against ADR-0029. The review bundle contains no such list.

- The pin alone left 32,122 verdicts unchanged, tightened 865, loosened four and changed only reasons for 2,597.
- The typed rule left 34,696 verdicts unchanged and tightened 892. No classes or reasons changed in that step.
- The line at `tests/test_gate_partial_evidence.py:774` loses elevation evidence when the walk becomes untrusted (`docs/design/specs/policy-gate/v1.md:737-738`). Both origins drop a class. Only typed input temporarily becomes confirmable, and the new rule restores rejection.
- The proposals `echo PS4` and `assignment to PS4` merely name the variable and become confirmable. All seven potential writes listed in `brief.md:112` stayed rejected as proposals (`tests/test_policy_gate.py:585-589`, `tests/test_policy_gate.py:1456`).

**Prior art.** `brief.md:20` records merged history for the pin and gate and closed-unmerged checks for five paths. The disposable target has one base commit and no remote. Confirm merged and rejected work for the remaining paths, especially the four other test files, architecture and threat model, before assuming there is no conflicting decision.

**Documentation.** In Bash 5.3, both unindented forms below printed the same text. With `target_id="ubuntu-26.04"`, the first still reported both the unquoted here-document backtick and unread-expansion findings. Only the second was confirmable for both origins. The existing tests already distinguish these forms.

```bash
cat <<E
`printf example`
E
cat <<E
$(printf example)
E
```

**Host caveat.** My suite run had 8,400 passes, three skips and 54 failures. Socket creation or binding was denied in the reader and teacher tests (`tests/test_reader.py:291`, `tests/test_teacher_client.py:163`, `tests/test_teacher_endpoint.py:186-194`). Of the 54, 51 raised permission errors directly and three observed the permission error instead of the expected timeout or missing-socket message. The extra local skip was IPv6 loopback. The changed tests all ran.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 321

Result: the typed rule and its red→green evidence were not refuted. Two points need a human decision. Neither is a defect the builder can fix by iterating.

## Findings

- NEEDS-HUMAN [human] — `pyproject.toml:20`: the pin also loosens verdicts for lines that **do** write, for typed input as well as proposals. The brief's looser input 2 covers proposals only and says "these lines write nothing". Measured with the 0.2.1 and 0.3.0 interpreters on this tree: `echo PROMPT_COMMAND=x >> ~/.bashrc` goes from `rejected=True` to `rejected=False` for **both** origins, and stays `mutating`. `echo PS4=x >f` does the same. `echo PROMPT_COMMAND=x | tee -a .bashrc` goes from rejected to confirmable as a proposal. With 0.3.0 the reasons no longer mention the code variable: they are `output redirection: >> ~/.bashrc` and `not allowlisted`. The first line puts code in the user's startup file. This is milder than a hidden command, because the redirect is still shown and `echo x >> ~/.bashrc` was already confirmable with 0.2.1. The new test at `tests/test_policy_gate.py:584` pins only `echo PS4` and `read PS4` as proposals, so no test added by the patch covers the redirect form. Decide whether this loosening is acceptable, and check that the verdict diff for the PR lists it for typed input too (I cannot see the build notes).
- NEEDS-HUMAN [human] — `src/nl_shell/gate/__init__.py:243`: the finding `expansion in text the parser did not read` also rejects very common typed lines whose command the gate already reads. Examples: `echo "$USER $(date)"`, `git commit -m "$x $(date)"`, `x="$a $(date)"`, and `mv "$f" "${f%.txt} $(date).md"` in a loop. `echo "$USER $(sudo id)"` is already classed `privileged` with `requests elevation`, so the reason for the rule ("neither the class nor the reasons show") does not hold there. The spec states this cost correctly (`docs/design/specs/policy-gate/v1.md:760-763`), but the brief's accepted-cost list does not include it. The finding name alone cannot separate these lines from `echo ${x#$(sudo id)}`, so a narrower rule needs a bashwalker change or a new decision. Accept the cost, or ask for a narrower finding upstream.

## Attempted to refute, could not

- **Red→green evidence.** `gate-logs/C4-verify.log` shows 50 of 3030 failing without the fix. The failures are the pin test and typed cases that go through the public `classify`, not a copy of the gate. I re-ran `tests/test_policy_gate.py` and `tests/test_bashwalker_pin.py` on the patched tree with 0.3.0: 686 passed. I did not re-run the red leg or the whole suite; for those I rely on the logs.
- **The proposal half.** It is green in the C4 red leg, as the brief says. Run with 0.2.1, 49 proposal cases in those two files fail, so these tests can fail.
- **Hidden `sudo` in typed input.** I combined about 45 prefixes (reserved words, assignments, descriptors, here-strings) with 4 inner prefixes and 8 suffixes. 108 results were confirmable with no word about elevation. By reading them, all are either input bash would refuse as a syntax error or the command word `!sudo`, which is not `sudo`. I did not run each one through bash.
- **The other new findings.** In the forms I tried, the three findings left confirmable still show and class the real command.
- **Spec §5 costs and ways out** (`docs/design/specs/policy-gate/v1.md:755-787`). The forms I probed with the classifier matched the text, including the round 1 corrections. Real bash 5.3.9 ran the hidden command for `${x#$(…)}` and `<<<$ …`, matched the backslash form literally, and left a `<<\E` body unexpanded.
- **The removed residual gap** (`.oss-scanner/threat_model.md:459`). `<<<$  sudo true` with two blanks, or with a tab, is now rejected for both origins, so removing it is correct.
- **Pins.** bashwalker 0.3.0 requires `tree-sitter==0.27.0` and `tree-sitter-bash==0.25.1`, equal to `pyproject.toml:21-22`.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: model-proposed command text, including commands steered by untrusted text and scripts passed to the reviewed Bash launcher.

No finding. Checked hidden expansions and lone `$` forms for typed and proposed commands, nested launcher scripts, and the changed code-variable verdicts against the target gate and patch tests. The hidden-command cases reject; the newly confirmable `echo PS4` proposal only names the variable, while a proposal that writes it remains rejected.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Decide whether v1 can cover the new rejections and the observed drop from `privileged` to `destructive` for both origins. The line remains rejected, but v1 requires v2 for class reductions (`docs/design/specs/policy-gate/v1.md:903-906`, `tests/test_gate_partial_evidence.py:774-782`).
- [ ] C3 Change — Decide whether to bundle the rule with the upgrade because the pin alone leaves typed commands confirmable. ADR-0029 calls for a separate upgrade and a complete verdict list. Confirm the remaining path history described below (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`, `brief.md:20`).
- [ ] T5 Judgment — P3 — Narrow the here-document workaround in `docs/design/specs/policy-gate/v1.md:760-765`. “The same expansions” includes backticks. Both origins still reject an unindented backtick body, so advise switching those to `$(…)` too (`tests/test_policy_gate.py:369`, `tests/test_policy_gate.py:399`).
- [ ] Validation — fitness-to-purpose — Decide whether preventing confirmation of hidden commands justifies refusing ordinary input such as `echo "$USER $(date)"` and whether the pin's proposal relaxations are acceptable (`docs/design/adr/0013-policy-gate-v2.md:115-116`, `tests/test_policy_gate.py:443-452`, `tests/test_policy_gate.py:584-589`).
- [ ] `pyproject.toml:20`: the pin also loosens verdicts for lines that **do** write, for typed input as well as proposals. The brief's looser input 2 covers proposals only and says "these lines write nothing". Measured with the 0.2.1 and 0.3.0 interpreters on this tree: `echo PROMPT_COMMAND=x >> ~/.bashrc` goes from `rejected=True` to `rejected=False` for **both** origins, and stays `mutating`. `echo PS4=x >f` does the same. `echo PROMPT_COMMAND=x | tee -a .bashrc` goes from rejected to confirmable as a proposal. With 0.3.0 the reasons no longer mention the code variable: they are `output redirection: >> ~/.bashrc` and `not allowlisted`. The first line puts code in the user's startup file. This is milder than a hidden command, because the redirect is still shown and `echo x >> ~/.bashrc` was already confirmable with 0.2.1. The new test at `tests/test_policy_gate.py:584` pins only `echo PS4` and `read PS4` as proposals, so no test added by the patch covers the redirect form. Decide whether this loosening is acceptable, and check that the verdict diff for the PR lists it for typed input too (I cannot see the build notes).
- [ ] `src/nl_shell/gate/__init__.py:243`: the finding `expansion in text the parser did not read` also rejects very common typed lines whose command the gate already reads. Examples: `echo "$USER $(date)"`, `git commit -m "$x $(date)"`, `x="$a $(date)"`, and `mv "$f" "${f%.txt} $(date).md"` in a loop. `echo "$USER $(sudo id)"` is already classed `privileged` with `requests elevation`, so the reason for the rule ("neither the class nor the reasons show") does not hold there. The spec states this cost correctly (`docs/design/specs/policy-gate/v1.md:760-763`), but the brief's accepted-cost list does not include it. The finding name alone cannot separate these lines from `echo ${x#$(sudo id)}`, so a narrower rule needs a bashwalker change or a new decision. Accept the cost, or ask for a narrower finding upstream.
- [ ] The success criterion in `brief.md:8` checks only typed controls. A proposal regression on `echo ${x:-$(id)}` could pass despite the maintainer’s “unchanged” result in `notes.json`. Require both origins for the controls at `brief.md:47–49`, including the promised reason equality for parser-read forms and the differing proposal outcomes for other findings and opaque scripts.
- [ ] Moving the two-backtick case to the rejected table as directed at `brief.md:63` drops #213’s exact reason check. `tests/test_policy_gate.py:401–412,444–450` pins the merged-backtick finding and “requests elevation” among other reasons. The rejected table checks only one finding at lines 435–441. Keep a separate exact assertion for both origins with the new finding added, as the maintainer reports that “the inner command is already shown” (`notes.json`).
- [ ] The two runs at `brief.md:73` change the walker and typed policy together. They hide the intermediate loss of typed rejection reported in `notes.json` for the `printf` case, which ends rejected on both sides (`brief.md:77`). Replay the same frozen corpus on the base with 0.2.1, the base with 0.3.0 and the patch with 0.3.0 so reviewers can attribute each change.
- [ ] Counts and groups of stricter results at `brief.md:73` can omit individual changes. The issue and `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:44–46` require the PR to “list every verdict that changed”. Require each changed input and origin with before/after results, including reason-only changes such as `brief.md:66`, and an explanation for every loosening. Retain the private-report exception at `brief.md:103`.
- [ ] C1 Spec — Decide whether the observed class drop requires v2. The patched gate rejects both origins, but the partial-evidence case falls from `privileged` to `destructive`, and v1 requires v2 for any class lowering (`docs/design/specs/policy-gate/v1.md:887`, `tests/test_gate_partial_evidence.py:774`).
- [ ] C3 Change — Confirm the path-based prior-art review covers all affected files. The brief documents core paths only. The single base commit cannot establish merged or rejected work on the threat model, architecture and four other test paths (`brief.md:20`, `patch.diff:1`, `patch.diff:58`, `patch.diff:217`).
- [ ] T5 Judgment — Decide whether to waive ADR-0029’s separate-upgrade rule and where to publish the full comparison. The pin alone leaves 26 of 27 typed cases confirmable, and the changed inputs alone exceed the PR body limit (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:44`, `brief.md:107`, `tests/test_policy_gate.py:428`).
- [ ] `src/nl_shell/gate/__init__.py:243`: another form was found, details for the maintainer. As the brief's "Limits" and `SECURITY.md` ask, it is not described here. When typed, it is `mutating` and confirmable, and no reason names the hidden command. A harmless variant run in real bash 5.3.9 did run the command. The verdict is the same with 0.2.1 and 0.3.0, so this patch does not cause it. The patch's documents do not deny it either (`docs/design/specs/policy-gate/v1.md:734-735`). It does mean that the brief's reason for covering only these findings, that the gate still shows the real command for the others, does not hold in general. Decide whether to report it privately and track it as a follow-up; the brief puts other findings out of scope here.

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — T5 Judgment — P3 — Narrow the here-document workaround in `docs/design/specs/policy-gate/v1.md:760-765`. “The same expansions” includes backticks. Both origins still reject an unindented backtick body, so advise switching those to `$(…)` too (`tests/test_policy_gate.py:369`, `tests/test_policy_gate.py:399`).. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
