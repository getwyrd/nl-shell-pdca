# Result — issue 301 / gate-partial-evidence-floor

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The selected Ubuntu Bash `-c` fallback returns decision B for partial input and misses independently established facts such as a completed literal elevation option. On `931247c`, the generic fallback at `src/nl_shell/gate/rules.py:389-418,448-450,498-501` cannot recover these facts from the whole command-text operand. The fallback itself is deliberate: only the exact clean launcher with a literal operand gets full assessment (`:558-568,619-641`), and §4.1 says unreadable words "are never split or evaluated". B′ is a narrow exception to that sentence. It admits specific evidence from the opaque path and keeps the path opaque. Parent #205 authorizes it: "**Decision B′** (raises only): before decision B applies to non-literal text in a parsed grammar, parse the text with each expansion … standing as one unknown word, and class what can be seen. The result is the higher of that class and decision B's `destructive`." Its success criterion names `bash -c "sudo -i $x"` with a bare `bash`. A bare `bash` may contribute because B′ never lowers a verdict or removes the unreadable-code reason, so it needs no proof of the launch environment. #285 carried B′ into this child.
- Success criterion: `tests/test_gate_partial_evidence.py` demonstrates decision B′ on the bounded immediate Bash `-c` forms below. B is at least `destructive` with `runs code the gate cannot read` plus independently earned rejections. B′ keeps that reason, floor and those rejections and adds only facts established in the supported grammar. Require shipped Ubuntu sudo cases for option-specific and unresolved elevated argv reasons, both origins, opaque near misses and decision C on shared-budget exhaustion.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Raises-only policy for the immediate reviewed Bash `-c` forms below, shipped Ubuntu vectors and bounded changes to spec and threat model. As a child of #205, amend the blanket statement at `docs/design/specs/policy-gate/v1.md:147-154` and the uncertainty guarantee at `.oss-scanner/threat_model.md:233-243` to describe which established facts may be added while unresolved text remains opaque. Out of scope are `sh`, `su`, nested/stored code, arbitrary outer interpolation, stdin and file-backed scripts, forwarding and split-string grammar changes, and #206. Decision B′ is defined in #205, which says the spec states it as part of §4.1. It only raises, which §Versioning allows within v1. For the outer-expansion form use the word parts the pinned walker publishes; do not re-lex the source. Update architecture §8.3 (`docs/design/architecture/08-crosscutting-concepts.md`) in the same PR if its description of the gate changes, as `AGENTS.md` (Docs currency) requires. ADRs are not edited and the walker pin does not change (ADR-0029).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (103 of 293 failed), green with it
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

Review Ubuntu’s decision B′ for immediate Bash `-c`: recover established command and option facts while retaining the opaque-code floor and existing rejections.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the merged and closed/rejected prior-art search covered every changed path, including the architecture update, so sign-off accounts for overlapping work. The brief records a grouped search and the disposable target has one synthetic base commit. `brief.md:19`, `docs/design/architecture/08-crosscutting-concepts.md:82`. |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the shipped Ubuntu policy returned unrejected `destructive` for the targeted sudo cases in both origins, reproducing the missing evidence. `tests/test_gate_partial_evidence.py:44`, `tests/test_gate_partial_evidence.py:184`, `gate-logs/C4-verify.log:44`. |
| C3 Change | PASS | Existing classification establishes the floor before B′ runs, and the supplemental assessment is scoped to the marked immediate Bash invocation. `src/nl_shell/gate/rules.py:1289`, `targets/ubuntu-26.04/commands.toml:405`. |
| C4 Verification (red→green) | PASS | The independent stash/pop run reproduced 103 failures with the patch stashed and all 293 bundle tests passed after restoration. The installed parser pins passed and the real walker reached decision C under the reduced shared budget. `tests/test_bashwalker_pin.py:28`, `tests/test_gate_partial_evidence.py:333`, `gate-logs/C4-verify.log:2810`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the argument proof depend on the Bash invocation being reviewed. An unrelated escaped blank can still erase a proven sudo option and its rejection in both origins. `src/nl_shell/gate/parse.py:347`, `src/nl_shell/gate/rules.py:689`, `docs/design/specs/policy-gate/v1.md:224`. |
| T1 Structure | PASS | The two evidence forms have separate eligibility checks and use the established target assessment and shared budgets. `src/nl_shell/gate/rules.py:692`, `src/nl_shell/gate/rules.py:715`, `src/nl_shell/gate/rules.py:737`, `src/nl_shell/gate/__init__.py:240`. |
| T2 Shape | PASS | The affected paths match the threat-model gate log, and the spec, threat model and architecture describe the added evidence and its opaque floor. `gate-logs/T2-threat-model.log:10`, `.oss-scanner/threat_model.md:244`, `docs/design/specs/policy-gate/v1.md:218`, `docs/design/architecture/08-crosscutting-concepts.md:82`. |
| T3 Runtime | PASS | Local policy tests and shipped vectors returned 4,838 passed and one skipped. The sandbox denied listener creation, so the frozen whole-suite run supplies runtime evidence for the real local IPv4 and Unix listeners, with 6,143 passed and two skipped. `tests/test_policy_gate.py:870`, `tests/test_teacher_client.py:153`, `gate-logs/T3-suite.log:107`. |
| T4 Contribution | N/A | The PR description is drafted after Check and the substantive contribution audit runs at publish. The separate host documentation checks passed on rerun. `gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18`. |
| T5 Judgment | PASS | Both-origin assertions distinguish a completed rejection from an option still waiting for its value, and the split-string controls pin the deliberate scope boundary. `tests/test_gate_partial_evidence.py:212`, `tests/test_gate_partial_evidence.py:231`, `tests/test_gate_partial_evidence.py:144`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the two immediate Bash forms and the remaining opaque cases meet #301’s intent, including whether the remaining `destructive` confirmation for typed input is acceptable outside those forms. `docs/design/specs/policy-gate/v1.md:218`, `.oss-scanner/threat_model.md:249`. |

**C5 reproduction.** On the patched public classifier with `ubuntu-26.04`, `x=1; echo bash -c; bash -c 'sudo -S $x'` is `privileged` and rejected for `forbidden stdin option` in both origins. Change only the earlier command to `echo bash\ -c` and both verdicts become unrejected `destructive` with the opaque reason. Bash with an argument-recording function in place of the second launcher received exactly two arguments, `-c` and the literal `sudo -S $x`. The pinned walker published the same second invocation in both inputs. With the leading assignment, the classifier uses the fallback proof, which matches the earlier command’s text against words belonging to the later call. A both-origin regression alongside the existing unrelated-gap cases should preserve B′ here and preserve opacity when the gap actually belongs to the Bash call. `src/nl_shell/gate/parse.py:347`, `tests/test_gate_partial_evidence.py:83`, `tests/test_gate_partial_evidence.py:286`.

**Verification details.** One pre-fix assertion checks for the new policy key. The remaining pre-fix output contains classifier assertion failures, including the cases cited above. The local documentation rerun passed six checker tests, immutability, 94 relative links and the 30-entry ADR index. `tests/test_gate_partial_evidence.py:385`, `gate-logs/C4-verify.log:2702`, `gate-logs/host-docs.log:20`.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: decision B′ partial evidence (#301)

One refutation landed, on rule 2. The red→green evidence and the four carried-forward fixes held.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:1228`: **rule 2 reads past `sudo -h VALUE`, an option boundary the prefix does not prove, so `bash -c "sudo -h true -S $x"` is wrongly rejected, typed input included.**
  - **Failing case:** `bash -c "sudo -h true -S $x"` is `privileged`, **rejected in both origins**, with `forbidden stdin option`. `bash -c "sudo -h true -i $x"` is `privileged` with `opens a shell`, and a proposal is rejected. Both were unrejected `destructive` before the patch.
  - **Why the boundary is unproved:** the merged `sudo` row has `-h` as `maybe_next` (`targets/ubuntu-26.04/commands.toml:39`), but the `sudo-rs` row declares it a plain flag. Under sudo-rs, `true` is the command word and `-S` is its argument. The gate's own rows show the split: `bash -c "sudo-rs -h true -S $x"` keeps the floor.
  - **Cause:** the `completed` stop covers only `arity == "union"`. A `maybe_next` option with a separate value falls through and consumes it.
  - **What it contradicts:** the patch's spec says reading ends at "one whose separate value only some implementations take" (`docs/design/specs/policy-gate/v1.md:246`). The brief requires the earlier verdict for "an unproved option boundary". The same situation with `--preserve-env true -i $x` is handled and pinned (`tests/test_gate_partial_evidence.py:244`); no test covers `-h`.
  - **Fix:** in `completed` mode, also stop at a `maybe_next` option followed by a separate non-option word. Add both-origin cases for `sudo -h true -S $x` and `sudo -h true -i $x` (floor), and `sudo -S -h true -i $x` (`-S` only). Do not change the direct scan: `tests/test_gate_commands.py:246` pins `sudo -h localhost -S …` as rejected.
  - **Severity:** low. It over-raises an unusual command and never lowers a verdict, but a typed rejection cannot be confirmed past.

- **Known limit, no action asked** — `src/nl_shell/gate/rules.py:717`: an unquoted tilde or glob before the scalar switches rule 1 off. `bash -c 'sudo -S ~/a $x'` stays unrejected `destructive`, and so does `bash -c 'sudo rm -rf /etc/* $x'`. The direct forms are `privileged`. The spec's "words are literal up to a last one" covers this, and it never falls below the old verdict.

## Attempted and could not refute

- **Red→green evidence.** Re-run in a fresh environment with the pinned dependencies: 103 of 293 tests fail on the base tree, and all 293 pass with the patch. The tests call the public `gate.classify` with the shipped Ubuntu policy, not a copy. The other 190 are near-miss and floor guards that rightly pass on both sides. All `tests/test_gate*.py` pass (4647 passed, 1 skipped).
- **Raises only.** Compared base and patch on 443 commands in both origins: many heads and options, both quotings, and roughly 30 surrounding contexts (pipelines, compound commands, substitutions, here-docs, prefix assignments). No class, rejection or reason was lost. The one exception is decision C when the command budget runs out (300 nested `sudo` words), which is specified.
- **Hidden arguments.** Generated 32,000 commands in two runs, ran those that parse in real bash with a stub `bash` function, and compared the arguments it received with the gate's evidence. In no case did the gate add evidence when bash passed a different command text, apart from a suffix joined to the scalar (`$xdo`), where `sudo -S` still runs. The remaining misses were untrusted parses, `time bash -c …` (a wrapper, documented) and existing `<<<$` and `$\ ` walker misreadings.
- **Carried-forward findings.** `sudo -S -u $x`, `-S -p $x`, `-S --user $x` and `-i -u $x` keep the completed option. `sudo -u -i $x` keeps the floor. An escaped blank in an unrelated command no longer suppresses evidence. The `env -S` exception is in the spec and tested.
- **Unbounded work.** `shows_every_argument` is not charged to a budget, but the 8 KiB input cap bounds it: the worst input I built took 0.08 s, against 0.03 s on the base tree.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs: model-proposed Bash source, including `bash` and `rbash` command strings, option spellings, and the placement of scalar expansions. Text-only attackers can steer those proposals through untrusted context. B′ examines the expansion syntax without reading its value.

- NEEDS-HUMAN [impl] — **High**, `src/nl_shell/gate/parse.py:347`. A steered proposal can put an escaped blank in an unrelated argument whose text matches two words of the later Bash invocation. The fallback treats that blank as part of the later invocation and `src/nl_shell/gate/rules.py:689` skips B′. This can leave an in-scope privileged step at the destructive floor and omit its hard refusal. An inert regression test passes the published words of `bash -c 'printf %s $x'` to `shows_every_argument` with source `x=1; printf '[%s]' bash\ -c; bash -c 'printf %s $x'`. The helper returned `False`. Replacing the earlier argument with the equivalent `'bash -c'` returned `True`, and Bash confirmed that `bash\ -c` is one argument. Both spellings should preserve the proof for the later invocation. The nearby cases in `tests/test_gate_partial_evidence.py:93` cover unrelated escaped blanks without this two-sided match.

The frozen gates confirm that all 293 bundle tests passed, with 103 failing when the production fix was reversed. Those tests cover completed forbidden options, ambiguous option boundaries, preservation of existing refusals, and shared walker exhaustion. The new finding was verified at the argument-proof helper with inert input. The public classifier was not rerun here.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm the merged and closed/rejected prior-art search covered every changed path, including the architecture update, so sign-off accounts for overlapping work. The brief records a grouped search and the disposable target has one synthetic base commit. `brief.md:19`, `docs/design/architecture/08-crosscutting-concepts.md:82`.
- [ ] C5 Causal adequacy — Make the argument proof depend on the Bash invocation being reviewed. An unrelated escaped blank can still erase a proven sudo option and its rejection in both origins. `src/nl_shell/gate/parse.py:347`, `src/nl_shell/gate/rules.py:689`, `docs/design/specs/policy-gate/v1.md:224`.
- [ ] Validation — fitness-to-purpose — Decide whether the two immediate Bash forms and the remaining opaque cases meet #301’s intent, including whether the remaining `destructive` confirmation for typed input is acceptable outside those forms. `docs/design/specs/policy-gate/v1.md:218`, `.oss-scanner/threat_model.md:249`.
- [ ] `src/nl_shell/gate/rules.py:1228`: **rule 2 reads past `sudo -h VALUE`, an option boundary the prefix does not prove, so `bash -c "sudo -h true -S $x"` is wrongly rejected, typed input included.**
- [ ] **High**, `src/nl_shell/gate/parse.py:347`. A steered proposal can put an escaped blank in an unrelated argument whose text matches two words of the later Bash invocation. The fallback treats that blank as part of the later invocation and `src/nl_shell/gate/rules.py:689` skips B′. This can leave an in-scope privileged step at the destructive floor and omit its hard refusal. An inert regression test passes the published words of `bash -c 'printf %s $x'` to `shows_every_argument` with source `x=1; printf '[%s]' bash\ -c; bash -c 'printf %s $x'`. The helper returned `False`. Replacing the earlier argument with the equivalent `'bash -c'` returned `True`, and Bash confirmed that `bash\ -c` is one argument. Both spellings should preserve the proof for the later invocation. The nearby cases in `tests/test_gate_partial_evidence.py:93` cover unrelated escaped blanks without this two-sided match.
- [ ] `brief.md:4` presents the whole-word fallback as the defect. The target deliberately reserves full operand assessment for the exact clean launcher prefix and a literal operand (`src/nl_shell/gate/rules.py:558–568,619–641`). The current spec also says unreadable payload words “are never split or evaluated” (`docs/design/specs/policy-gate/v1.md:147–159`). Frame B′ as an exception that admits specific evidence from the opaque path, and state what authorizes a bare `bash -c` to contribute that evidence.
- [ ] The three red-to-green cases at `brief.md:6,25–26` all start unrejected, leaving the promise to preserve existing rejections at `brief.md:7` untested. The opaque path itself rejects elevated proposals (`src/nl_shell/gate/rules.py:448–450`), with an existing regression at `tests/test_gate_bash_command_string.py:150–153`. Add an explicit preservation case at the B′ boundary, pinning the prior rejection and its reason alongside any new evidence.
- [ ] The sibling exhaustion check at `brief.md:28` can pass from ordinary root work alone. The root walk charges the shared allowance before dispatch (`src/nl_shell/gate/__init__.py:186–187,233–243`, `src/nl_shell/gate/parse.py:226–232`), and the fallback already charges command work (`src/nl_shell/gate/rules.py:389–392,448–450,460–467`). Pin which counter should run out and its exact reason, and require a same-limit control or work observation demonstrating that the partial assessment consumed the allowance.
- [ ] `brief.md:13,25–27` bundles two distinct recognition rules. The inner case has complete source bytes for a bounded Bash walk. The outer case has only outer word parts and needs its own proof that the literal prefix forms complete tokens in the child Bash syntax. The generic `text` effect receives a single operand (`src/nl_shell/gate/rules.py:498–501`), and the selected shell row shares that effect between `bash` and `rbash` (`targets/ubuntu-26.04/commands.toml:396–405`). Pin launcher aliases and eligible option forms for each rule, and add an outer control where literal whitespace fails to establish a child token boundary.
- [ ] `brief.md:14` lists `bashwalker-work-count` as an external dependency without a resolvable reference. `pyproject.toml:17–22` pins `bashwalker==0.2.1`, and `src/nl_shell/gate/parse.py:228–232` already consumes `walked.work`. Identify this as the existing pinned API if that is the intended dependency. The declared repo and branch match the supplied target at `931247c`, and `dependency-state.json:2–5` confirms #291 is `COMPLETE`.
- [ ] `brief.md:4,13,32` attributes the B′ scope to #205 and #285 and claims tracker support. This run supplied neither `notes.json` nor `sources/`, so the tracker record could not substantiate those claims or reveal prior attempts and maintainer constraints. Add the source excerpts that authorize the literal-inner and expanding-outer cases, especially the bare launcher boundary.
- [ ] T5 Judgment — Confirm the prior-art search covered each affected path before accepting the scope. The brief records merged precedents and no closed unmerged match, but the supplied target has one synthetic commit and no remote, so the path-level search cannot be corroborated from the bundle. `brief.md:19`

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Make the argument proof depend on the Bash invocation being reviewed. An unrelated escaped blank can still erase a proven sudo option and its rejection in both origins. `src/nl_shell/gate/parse.py:347`, `src/nl_shell/gate/rules.py:689`, `docs/design/specs/policy-gate/v1.md:224`.; `src/nl_shell/gate/rules.py:1228`: **rule 2 reads past `sudo -h VALUE`, an option boundary the prefix does not prove, so `bash -c "sudo -h true -S $x"` is wrongly rejected, typed input included.**; **High**, `src/nl_shell/gate/parse.py:347`. A steered proposal can put an escaped blank in an unrelated argument whose text matches two words of the later Bash invocation. The fallback treats that blank as part of the later invocation and `src/nl_shell/gate/rules.py:689` skips B′. This can leave an in-scope privileged step at the destructive floor and omit its hard refusal. An inert regression test passes the published words of `bash -c 'printf %s $x'` to `shows_every_argument` with source `x=1; printf '[%s]' bash\ -c; bash -c 'printf %s $x'`. The helper returned `False`. Replacing the earlier argument with the equivalent `'bash -c'` returned `True`, and Bash confirmed that `bash\ -c` is one argument. Both spellings should preserve the proof for the later invocation. The nearby cases in `tests/test_gate_partial_evidence.py:93` cover unrelated escaped blanks without this two-sided match.. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
