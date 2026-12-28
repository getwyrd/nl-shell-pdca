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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (128 of 337 failed), green with it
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

Review #301 adds decision B′ to Ubuntu’s immediate Bash `-c` classification so proven command facts survive alongside the unreadable-code floor.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Both Bash forms have an observable contract for class, refusal, and opaque reason in both origins. The spec also defines the boundaries for nested code, split strings, feeds, and work exhaustion. `docs/design/specs/policy-gate/v1.md:218` |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed and the bundle tests retained, 128 of 337 tests failed on assertions. The pinned complete-text refusal and expanding-text elevation cases both reproduced the old destructive verdict. `tests/test_gate_partial_evidence.py:45`, `tests/test_gate_partial_evidence.py:195`, `gate-logs/C4-verify.log:4018` |
| C3 Change | PASS | The shipped cases gain the intended facts while preserving the previous opaque reason and independent rejections. Policy opt-in is scoped to the Ubuntu Bash row. `targets/ubuntu-26.04/commands.toml:416`, `tests/test_gate_partial_evidence.py:345` |
| C4 Verification (red→green) | PASS | Restoring the patch took the same 337 tests from 128 assertion failures to zero. The separate pin test passed, and the exhaustion test exercised the real bashwalker 0.2.1 work counter with tree-sitter-bash 0.25.1. `tests/test_bashwalker_pin.py:10`, `tests/test_gate_partial_evidence.py:369`, `gate-logs/C4-verify.log:4019` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Require the argument proof to belong to the same invocation. I reproduced an out-of-scope invocation borrowing proof from its neighbor and exhausting a budget sufficient for the one eligible text, falsely rejecting both origins. `src/nl_shell/gate/parse.py:366`, `src/nl_shell/gate/parse.py:374`, `src/nl_shell/gate/rules.py:720` |
| T1 Structure | PASS | The target policy validates the opt-in, the parser supplies evidence, and the existing command assessment owns the accumulated verdict and budget. This keeps the two forms within the existing classification path. `src/nl_shell/gate/rules.py:202`, `src/nl_shell/gate/__init__.py:240`, `src/nl_shell/gate/__init__.py:258` |
| T2 Shape | PASS | The patch updates the threat model, policy spec, and architecture for the same change in what opaque Bash text may contribute. I confirmed the affected paths and threat-model edit independently. `.oss-scanner/threat_model.md:244`, `docs/design/architecture/08-crosscutting-concepts.md:82`, `gate-logs/T2-threat-model.log:10` |
| T3 Runtime | PASS | The local gate, policy, and pin tests returned 4,882 passes and one skip. This sandbox denies socket creation, so the whole-suite evidence comes from the captured run with 6,187 passes and two skips. `tests/test_teacher_endpoint.py:194`, `gate-logs/T3-suite.log:107` |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish. Independently rerun host docs checks passed all six checker tests, immutability, 94 relative links, and the index of 30 ADRs. `gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18` |
| T5 Judgment | PASS | The brief records the prior-art search by affected paths. I corroborated the relevant merged work by changed filename and found no overlap with the closed, unmerged PR returned by GitHub. `brief.md:19`, `targets/ubuntu-26.04/gate-vectors.toml:314` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the two Bash forms cover the Ubuntu workflows this issue is meant to protect, given that other unresolved shell forms can still reach confirmation with only the opaque floor. `docs/design/specs/policy-gate/v1.md:218`, `docs/design/specs/policy-gate/v1.md:260` |

### C5 reproduction

I passed this inert input to the public classifier without executing its command text.

```bash
x=1; bash -c \  'printf %s $x'; bash -c 'printf %s $x'
```

A Bash argument-printing control confirmed three arguments after the first command name, including a single space as the actual `-c` operand. Only the second invocation is eligible. The checker returned `[True, True]`. With the walker allowance set to the measured outer walk (14), proof walk (15), and one eligible inner walk (7), the gate attempted a second inner walk with zero allowance. Both origins returned `privileged` and rejected with `could not class` and `work budget exceeded`. The eligible invocation alone stayed `destructive` and unrejected under an allowance sized for its own walks. The existing hidden-argument test covers lookalike text in a comment or a quoted operand. A regression should cover the same published words in a genuine neighboring invocation and assert that only the eligible text spends the inner walk allowance. `src/nl_shell/gate/parse.py:359`, `tests/test_gate_partial_evidence.py:308`

### Prior-art evidence

I compared patch paths with the changed-file lists for the target policy, Bash text, shared work accounting, and architecture changes. I also checked the folded-base commit for the overlapping split-string work. The new bundle test is absent from the base. The closed, unmerged search returned #227, whose sole changed path is outside this patch. [#282](https://github.com/getwyrd/nl-shell/pull/282) · [#290](https://github.com/getwyrd/nl-shell/pull/290) · [#293](https://github.com/getwyrd/nl-shell/pull/293) · [#294](https://github.com/getwyrd/nl-shell/pull/294) · [#307](https://github.com/getwyrd/nl-shell/pull/307) · [Folded base](https://github.com/getwyrd/nl-shell/commit/dc9355e4d1af5f094db5870bdd3dc96001e26fb3) · [#227](https://github.com/getwyrd/nl-shell/pull/227)

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: decision B′ partial evidence (iteration 3)

Two concrete failing cases, both P3. Neither lowers a verdict below today's floor.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:750`: **rule 1 drops an option completed *before* `--` when the word after `--` starts with `-`.** `bash -c 'sudo -S -- -x $x'` and `bash -c 'sudo -S /usr/bin/rm -- -f $x'` are `destructive` and **not rejected** in both origins, with only the opaque reason.
  - The rule 2 twins (`bash -c "sudo -S -- -x $x"`, `bash -c "sudo -S /usr/bin/rm -- -f $x"`) and the direct commands are `privileged` and rejected with `forbidden stdin option`. So the gate says less when it has every byte than when it has only a prefix.
  - Cause: the `--` guard returns for the whole text, wherever the `--` stands. It is the rule 1 form of the loss that iteration 1 reported for rule 2.
  - `docs/design/specs/policy-gate/v1.md:241` documents the blanket exception. The brief, however, asks for the opaque verdict on "an option after the end-of-options marker" only "absent an independent prior reason", and `-S` is one.
  - Deleting the guard is not the fix: `sudo -- -S $x` is a pinned near miss (`tests/test_gate_partial_evidence.py:141`). Keep the effects of options completed before the marker, add both-origin tests for the two commands above, and correct the spec sentence.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/parse.py:328`: **`_DROPS` misses Unicode spaces that the walk also drops, so rule 1 wrongly rejects typed input.** Take `bash <U+2003> -c 'sudo -S $x'` (a bare em space as its own word).
  - Bash passes three arguments, the first being U+2003, so it would try to run a script of that name. `-c` is not its first argument. Confirmed with real bash.
  - The walk publishes only `bash`, `-c`, `sudo -S $x`. The source has no `_DROPS` match, so `respelled == source` (`parse.py:374`) accepts the words as complete.
  - Result: `privileged` and rejected, typed input included, with `forbidden stdin option`. The base gives typed input an unrejected `destructive`. U+1680, U+2028 and U+3000 behave the same; U+00A0, U+202F and U+200B do not.
  - This contradicts the spec condition that the walk "must also have published every argument" (`docs/design/specs/policy-gate/v1.md:226`). The hidden-argument tests cover only escaped blanks, `\v`, `\f`, `\r` and closes. Low impact: it only over-raises, and the input already carries a hidden-character warning.

Attempted and could not refute:

- **Red→green.** Reproduced with the pinned walker: 337 passed at `$PDCA_TARGET`; 128 failed and 209 passed with the same test file on the pre-fix base, matching C4. The tests call the public `gate.classify` with the shipped Ubuntu policy. I did not re-run the whole T3 suite; its frozen log shows 6187 passed, 2 skipped.
- **Raises only.** I compared base and patched verdicts on 29,784 generated commands (wrappers, redirects, feeds, assignments, session changes, malformed text) in both origins. No class was lowered, and no rejection or reason was lost.
- **Rule 2 over-raising.** For each raised prefix in that corpus, I replaced `$x` with five literal completions. Each direct command carried the added reasons, and the typed rejection where there was one. The iteration 2 `-h VALUE` defect is fixed.
- **Argument proof against real bash.** Of 6,181 generated spellings, 1,013 gained the `-S` evidence. Apart from the Unicode-space case above, the only mismatches were two inputs whose own redirects fail, so bash never starts the command. The iteration 2 `bash\ -c` defect is fixed.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory review — security-review — NOT COMPLETED

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-advisory-security-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Require the argument proof to belong to the same invocation. I reproduced an out-of-scope invocation borrowing proof from its neighbor and exhausting a budget sufficient for the one eligible text, falsely rejecting both origins. `src/nl_shell/gate/parse.py:366`, `src/nl_shell/gate/parse.py:374`, `src/nl_shell/gate/rules.py:720`
- [ ] Validation — fitness-to-purpose — Decide whether the two Bash forms cover the Ubuntu workflows this issue is meant to protect, given that other unresolved shell forms can still reach confirmation with only the opaque floor. `docs/design/specs/policy-gate/v1.md:218`, `docs/design/specs/policy-gate/v1.md:260`
- [ ] `src/nl_shell/gate/rules.py:750`: **rule 1 drops an option completed *before* `--` when the word after `--` starts with `-`.** `bash -c 'sudo -S -- -x $x'` and `bash -c 'sudo -S /usr/bin/rm -- -f $x'` are `destructive` and **not rejected** in both origins, with only the opaque reason.
- [ ] `src/nl_shell/gate/parse.py:328`: **`_DROPS` misses Unicode spaces that the walk also drops, so rule 1 wrongly rejects typed input.** Take `bash <U+2003> -c 'sudo -S $x'` (a bare em space as its own word).
- [ ] leaf produced no usable verdict (needs a human) — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.
- [ ] `brief.md:4` presents the whole-word fallback as the defect. The target deliberately reserves full operand assessment for the exact clean launcher prefix and a literal operand (`src/nl_shell/gate/rules.py:558–568,619–641`). The current spec also says unreadable payload words “are never split or evaluated” (`docs/design/specs/policy-gate/v1.md:147–159`). Frame B′ as an exception that admits specific evidence from the opaque path, and state what authorizes a bare `bash -c` to contribute that evidence.
- [ ] The three red-to-green cases at `brief.md:6,25–26` all start unrejected, leaving the promise to preserve existing rejections at `brief.md:7` untested. The opaque path itself rejects elevated proposals (`src/nl_shell/gate/rules.py:448–450`), with an existing regression at `tests/test_gate_bash_command_string.py:150–153`. Add an explicit preservation case at the B′ boundary, pinning the prior rejection and its reason alongside any new evidence.
- [ ] The sibling exhaustion check at `brief.md:28` can pass from ordinary root work alone. The root walk charges the shared allowance before dispatch (`src/nl_shell/gate/__init__.py:186–187,233–243`, `src/nl_shell/gate/parse.py:226–232`), and the fallback already charges command work (`src/nl_shell/gate/rules.py:389–392,448–450,460–467`). Pin which counter should run out and its exact reason, and require a same-limit control or work observation demonstrating that the partial assessment consumed the allowance.
- [ ] `brief.md:13,25–27` bundles two distinct recognition rules. The inner case has complete source bytes for a bounded Bash walk. The outer case has only outer word parts and needs its own proof that the literal prefix forms complete tokens in the child Bash syntax. The generic `text` effect receives a single operand (`src/nl_shell/gate/rules.py:498–501`), and the selected shell row shares that effect between `bash` and `rbash` (`targets/ubuntu-26.04/commands.toml:396–405`). Pin launcher aliases and eligible option forms for each rule, and add an outer control where literal whitespace fails to establish a child token boundary.
- [ ] `brief.md:14` lists `bashwalker-work-count` as an external dependency without a resolvable reference. `pyproject.toml:17–22` pins `bashwalker==0.2.1`, and `src/nl_shell/gate/parse.py:228–232` already consumes `walked.work`. Identify this as the existing pinned API if that is the intended dependency. The declared repo and branch match the supplied target at `931247c`, and `dependency-state.json:2–5` confirms #291 is `COMPLETE`.
- [ ] `brief.md:4,13,32` attributes the B′ scope to #205 and #285 and claims tracker support. This run supplied neither `notes.json` nor `sources/`, so the tracker record could not substantiate those claims or reveal prior attempts and maintainer constraints. Add the source excerpts that authorize the literal-inner and expanding-outer cases, especially the bare launcher boundary.
- [ ] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] T5 Judgment — Confirm the prior-art search covered each affected path before accepting the scope. The brief records merged precedents and no closed unmerged match, but the supplied target has one synthetic commit and no remote, so the path-level search cannot be corroborated from the bundle. `brief.md:19`
- [ ] C1 Spec — Confirm the merged and closed/rejected prior-art search covered every changed path, including the architecture update, so sign-off accounts for overlapping work. The brief records a grouped search and the disposable target has one synthetic base commit. `brief.md:19`, `docs/design/architecture/08-crosscutting-concepts.md:82`.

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
- Iteration delta (if iterating): Keep the current design and both rules; no split. Three narrow fixes remain, then re-run Check. Fix 1 is the reason for rejecting; 2 and 3 are small corrections to the argument proof. 1. Rule 1 loses an option completed BEFORE `--` (`rules.py`, `complete_text`, the `--` guard returns for the whole text). `bash -c 'sudo -S -- -x $x'` and `bash -c 'sudo -S /usr/bin/rm -- -f $x'` stay `destructive` and unrejected, while the direct commands and the rule 2 twins are `privileged` and rejected with `forbidden stdin option`. The brief asks for the opaque verdict there only "absent an independent prior reason", and `-S` is one. Do not just delete the guard: `bash -c 'sudo -- -S $x'` must stay at the floor. Keep the effects of options completed before the marker, add both-origin tests for the two commands, and correct the spec sentence in §4.1 that documents the blanket exception. 2. The argument proof can be borrowed from a neighbour (`parse.py`, `argument_check`: membership in the set of all commands of the second walk). In `x=1; bash -c \ 'printf %s $x'; bash -c 'printf %s $x'` only the second command is eligible, but both pass, and the extra inner walk can exhaust the budget and falsely reject. Tie the proof to the same invocation, and test that only the eligible text spends the inner walk allowance. Keep the iteration 1 and 2 cases passing (unrelated escaped blanks, `bash\ -c` in another command). 3. `_DROPS` (`parse.py`) misses Unicode spaces that the walk also drops: `bash <U+2003> -c 'sudo -S $x'` is wrongly rejected, typed input included. Reported the same for U+1680, U+2028 and U+3000, but not U+00A0, U+202F or U+200B. Such input must add no evidence; add tests. The security-review leaf failed this round (codex exit 1), so this patch has had no security review. It must complete on the next attempt.
- By / date: Eduard Ralph / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
