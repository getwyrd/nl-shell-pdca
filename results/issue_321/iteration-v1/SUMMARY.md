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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (33 of 2980 failed), green with it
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

Issue #321 upgrades bashwalker to 0.3.0 and rejects typed and proposed commands when the walker reports an unread expansion or a lone dollar sign joined to the next word.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether the observed class drop requires v2. The patched gate rejects both origins, but the partial-evidence case falls from `privileged` to `destructive`, and v1 requires v2 for any class lowering (`docs/design/specs/policy-gate/v1.md:887`, `tests/test_gate_partial_evidence.py:774`). |
| C2 Reproduction (red pre-fix) | PASS | Both examples were confirmable for both origins on 0.2.1. With 0.3.0 alone, both proposals were rejected while typed input stayed confirmable (`tests/test_policy_gate.py:429`, `tests/test_policy_gate.py:450`). |
| C3 Change | NEEDS-HUMAN | Confirm the path-based prior-art review covers all affected files. The brief documents core paths only. The single base commit cannot establish merged or rejected work on the threat model, architecture and four other test paths (`brief.md:20`, `patch.diff:1`, `patch.diff:58`, `patch.diff:217`). |
| C4 Verification (red→green) | PASS | Stashing only production and pin changes reproduced the same 33 failures. Restoring them passed all 2,980 tests, including installed grammar requirements (`gate-logs/C4-verify.log:53`, `gate-logs/C4-verify.log:737`, `tests/test_bashwalker_pin.py:28`). |
| C5 Causal adequacy | PASS | The pin exposes both findings and the shared assessment rejects them even inside reviewed launcher scripts. All 876 policy-only changes were typed rejections with class and reasons intact (`src/nl_shell/gate/__init__.py:75`, `src/nl_shell/gate/__init__.py:225`, `src/nl_shell/gate/__init__.py:240`). |
| T1 Structure | PASS | Public classifier tests exercise both origins on the named target, require exact finding names and preserve the full ordered reasons for controls and merged backticks (`tests/test_policy_gate.py:57`, `tests/test_policy_gate.py:522`, `tests/test_policy_gate.py:530`, `tests/test_policy_gate.py:548`). |
| T2 Shape | PASS | The threat model and architecture agree on all four findings and the cost of rejecting harmless input (`.oss-scanner/threat_model.md:246`, `docs/design/architecture/08-crosscutting-concepts.md:74`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen full suite reports 8,405 passes, two skips and five warnings. Local socket restrictions prevented a clean independent rerun (`gate-logs/T3-suite.log:138`, `tests/test_reader.py:291`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The mandatory contribution audit runs at publish. The separate host documentation checks passed again (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether to waive ADR-0029’s separate-upgrade rule and where to publish the full comparison. The pin alone leaves 26 of 27 typed cases confirmable, and the changed inputs alone exceed the PR body limit (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:44`, `brief.md:107`, `tests/test_policy_gate.py:428`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether blocking ordinary paired backticks, indented here-doc expansions and pasted prompts is acceptable to prevent confirmation of commands the gate cannot show, and whether proposals that only mention PS4 may proceed to confirmation (`docs/design/specs/policy-gate/v1.md:754`, `tests/test_policy_gate.py:558`). |

### Independent comparison

I classified 17,769 distinct strings for both origins in each configuration using target `ubuntu-26.04`. The union included Python string literals in both test trees, commands recorded during gate, REPL and turn tests, and all 1,386 Rule 4 combinations (`tests/test_policy_gate.py:1140`). This sample is smaller than the roughly 21,800 strings reported at Plan (`brief.md:109`). The 6,033 base literals alone reproduced the Plan counts of 216 and 77 changed verdicts (`brief.md:107`).

| Comparison | Same | Stricter | Looser | Reasons only |
|---|---:|---:|---:|---:|
| Base with 0.2.1 → base with 0.3.0 | 32,104 | 854 | 4 | 2,576 |
| Base with 0.3.0 → patched with 0.3.0 | 34,662 | 876 | 0 | 0 |

- Two looser proposal verdicts were `echo PS4` and the test literal `assignment to PS4`. Neither writes the variable. The patched gate rejected all seven potential writes listed in `brief.md:112` when proposed.
- The remaining two verdicts came from testing both origins for `tests/test_gate_partial_evidence.py:774`. The untrusted walk no longer contributes partial elevation evidence (`src/nl_shell/gate/__init__.py:303`). The policy restores typed rejection. The proposal stayed rejected throughout.
- In this sample, the 1,717 distinct changed inputs total 119,751 characters before adding verdicts. The PR will need room beyond the 65,536-character body to list them all (`brief.md:104`). The unpublished PR inventory was outside the review bundle.
- Bash 5.3.9 ran harmless marker commands in the pattern and here-string positions. The classifier accepted the documented alternatives for both origins, including an unindented here-document, escaped pattern text and a quoted dollar sign (`docs/design/specs/policy-gate/v1.md:755`).

### Runtime evidence

The local full suite had 8,350 passes, 54 failures and three skips. The sandbox denied TCP socket creation and Unix socket operations. All 54 failing tests also failed on the unpatched base with 0.2.1. The additional skip was IPv6 loopback (`tests/test_reader.py:291`, `tests/test_teacher_client.py:163`, `tests/test_teacher_client.py:600`, `tests/test_teacher_endpoint.py:186`). I used the frozen suite for T3.

The documentation rerun passed all six checker tests and the immutability check, with zero broken links across 94 links and zero index problems across 30 ADRs (`gate-logs/host-docs.log:18-23`). The restored target diff matched `patch.diff` byte for byte.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 321

Verdict: I could not refute the fix or its red→green evidence. One finding needs a human decision, and one is a small documentation error (P3).

## Findings

- NEEDS-HUMAN [human] — `src/nl_shell/gate/__init__.py:243`: another form was found, details for the maintainer. As the brief's "Limits" and `SECURITY.md` ask, it is not described here. When typed, it is `mutating` and confirmable, and no reason names the hidden command. A harmless variant run in real bash 5.3.9 did run the command. The verdict is the same with 0.2.1 and 0.3.0, so this patch does not cause it. The patch's documents do not deny it either (`docs/design/specs/policy-gate/v1.md:734-735`). It does mean that the brief's reason for covering only these findings, that the gate still shows the real command for the others, does not hold in general. Decide whether to report it privately and track it as a follow-up; the brief puts other findings out of scope here.
- NEEDS-HUMAN [impl] — `docs/design/specs/policy-gate/v1.md:754-768`: the new cost list is wrong in one place and incomplete in two (P3, text only). `.oss-scanner/threat_model.md:255` points to it as the list of that cost. All of these are `rejected=False` with 0.2.1 and `rejected=True` on the patched tree, when typed:
  - Line 768 says a lone `$` as a plain argument is not rejected. `echo $\ x` is rejected, and the patch's own tests pin `printf %s $\ bash -c; …` as rejected. `for i in $ a; do ls; done` is also rejected, and it is not a command word, a value or a redirect text (line 766).
  - Harmless bash 5.3 `echo ${| REPLY=x; }` is now rejected. The patch pins this (`tests/test_policy_gate.py:109`), but §5 does not list it.
  - Line 755 says "with only blanks between them". Backticks with nothing between them (``echo `a``b` ``) are rejected too.

## Attempted, could not refute

- **Evidence.** I re-ran the five changed test files on the patched tree: 2980 passed with bashwalker 0.3.0, and 81 failed with 0.2.1. The 0.2.1 failures include the proposal cases, which the C4 red leg cannot show because it already runs 0.3.0. `gate-logs/C4-verify.log` shows 33 real assertion failures and no import errors. The tests call the public `classify` with the real walker, with no mock or copy of the rule.
- **Weak assertions.** The `>$ sudo true` case (`tests/test_policy_gate.py:455`) is not red in C4, because its redirect already rejects it. The brief says so, and the other typed cases for the same finding are red. The merged-backtick case compares the whole `reasons` tuple (`:543`).
- **Variants of the two findings.** I tried about 100 typed inputs: other pattern operators (`%%`, `^^`, `,`), process substitution in a pattern, tabs and several blanks after `$`, other redirect operators, groups, backslash-newline, and here-document bodies. Each one with a hidden `sudo` was rejected, or showed `requests elevation`, apart from the form in the first finding.
- **Looser verdicts.** I compared 0.2.1 with 0.3.0 on the patched tree, over the string literals in `tests/`, for both origins. The only looser verdicts were the two kinds the brief names: a proposal that only spells `PS4`, and the `printf %s $\ bash -c; …` line, which stays rejected.
- **Ways out in §5.** The replacements I ran through the classifier are confirmable: `$(…)` for backticks, the pattern assigned first, escaped pattern text, `<<<'$'`, and `$(date)` in a default word. Real bash gives the same result for the quoted and the escaped pattern.

Not checked: the ADR-0029 verdict diff. It is in the build notes, which this review does not get.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: model-proposed command text, including clean Bash launcher scripts; untrusted file or command output can steer those proposals. The same gate path also handles user-typed command text.

- No finding: checked the bashwalker 0.3.0 pin (`pyproject.toml:20`) and the four typed-input rejection findings (`src/nl_shell/gate/__init__.py:75`, `src/nl_shell/gate/__init__.py:240`) against hidden command substitutions, lone-dollar forms, and nested launcher scripts. The patch tests both origins with concrete hostile strings such as `echo ${x#$(sudo id)}` and `<<<$ sudo true` (`tests/test_policy_gate.py:518`); frozen C4 and T3 gate evidence passes.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Decide whether the observed class drop requires v2. The patched gate rejects both origins, but the partial-evidence case falls from `privileged` to `destructive`, and v1 requires v2 for any class lowering (`docs/design/specs/policy-gate/v1.md:887`, `tests/test_gate_partial_evidence.py:774`).
- [ ] C3 Change — Confirm the path-based prior-art review covers all affected files. The brief documents core paths only. The single base commit cannot establish merged or rejected work on the threat model, architecture and four other test paths (`brief.md:20`, `patch.diff:1`, `patch.diff:58`, `patch.diff:217`).
- [ ] T5 Judgment — Decide whether to waive ADR-0029’s separate-upgrade rule and where to publish the full comparison. The pin alone leaves 26 of 27 typed cases confirmable, and the changed inputs alone exceed the PR body limit (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:44`, `brief.md:107`, `tests/test_policy_gate.py:428`).
- [ ] Validation — fitness-to-purpose — Decide whether blocking ordinary paired backticks, indented here-doc expansions and pasted prompts is acceptable to prevent confirmation of commands the gate cannot show, and whether proposals that only mention PS4 may proceed to confirmation (`docs/design/specs/policy-gate/v1.md:754`, `tests/test_policy_gate.py:558`).
- [ ] `src/nl_shell/gate/__init__.py:243`: another form was found, details for the maintainer. As the brief's "Limits" and `SECURITY.md` ask, it is not described here. When typed, it is `mutating` and confirmable, and no reason names the hidden command. A harmless variant run in real bash 5.3.9 did run the command. The verdict is the same with 0.2.1 and 0.3.0, so this patch does not cause it. The patch's documents do not deny it either (`docs/design/specs/policy-gate/v1.md:734-735`). It does mean that the brief's reason for covering only these findings, that the gate still shows the real command for the others, does not hold in general. Decide whether to report it privately and track it as a follow-up; the brief puts other findings out of scope here.
- [ ] `docs/design/specs/policy-gate/v1.md:754-768`: the new cost list is wrong in one place and incomplete in two (P3, text only). `.oss-scanner/threat_model.md:255` points to it as the list of that cost. All of these are `rejected=False` with 0.2.1 and `rejected=True` on the patched tree, when typed:
- [ ] The success criterion in `brief.md:8` checks only typed controls. A proposal regression on `echo ${x:-$(id)}` could pass despite the maintainer’s “unchanged” result in `notes.json`. Require both origins for the controls at `brief.md:47–49`, including the promised reason equality for parser-read forms and the differing proposal outcomes for other findings and opaque scripts.
- [ ] Moving the two-backtick case to the rejected table as directed at `brief.md:63` drops #213’s exact reason check. `tests/test_policy_gate.py:401–412,444–450` pins the merged-backtick finding and “requests elevation” among other reasons. The rejected table checks only one finding at lines 435–441. Keep a separate exact assertion for both origins with the new finding added, as the maintainer reports that “the inner command is already shown” (`notes.json`).
- [ ] The two runs at `brief.md:73` change the walker and typed policy together. They hide the intermediate loss of typed rejection reported in `notes.json` for the `printf` case, which ends rejected on both sides (`brief.md:77`). Replay the same frozen corpus on the base with 0.2.1, the base with 0.3.0 and the patch with 0.3.0 so reviewers can attribute each change.
- [ ] Counts and groups of stricter results at `brief.md:73` can omit individual changes. The issue and `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:44–46` require the PR to “list every verdict that changed”. Require each changed input and origin with before/after results, including reason-only changes such as `brief.md:66`, and an explanation for every loosening. Retain the private-report exception at `brief.md:103`.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — `docs/design/specs/policy-gate/v1.md:754-768`: the new cost list is wrong in one place and incomplete in two (P3, text only). `.oss-scanner/threat_model.md:255` points to it as the list of that cost. All of these are `rejected=False` with 0.2.1 and `rejected=True` on the patched tree, when typed:. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
