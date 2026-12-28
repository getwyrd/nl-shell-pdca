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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (708 of 1075 failed), green with it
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

# Advisory review — NOT COMPLETED

The reviewer did not produce a verdict table (reviewer leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.).

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — re-run the Check reviewer; this bundle has no advisory review and must not be accepted until one exists.

### Advisory — adversary

# Adversarial review: decision B′ partial evidence (iteration 8)

One concrete gap found. It is a missed raise: no wrong refusal, and no drop below today's floor. The red→green evidence and the argument proof held.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:754-758` (`complete_text`): **a `--` that ends the options of one `find -exec` child removes the evidence of a later, separate `-exec`.** (Low severity.)
  - Failing case: `bash -c 'find . -exec grep -- -x {} \; -exec sudo -S chown a {} $x'` is `destructive` and not rejected, in both origins. The direct command is `privileged` and rejected in both.
  - Controls: with `grep -- x` or `grep -e -x` in the first child, the text form is rejected. With the `sudo -S` action placed before the `grep -- -x` action, it is rejected too.
  - The same loss without `-S`: `… \; -exec sudo chown a {} $x` stays `destructive`, while the direct command is `privileged` and rejects a proposal.
  - Cause: `words = fixed[: marker + 1]` cuts the whole outer argv at the first real marker. That `--` ends only `grep`'s options. After `\;`, `find` reads a new action, so the later `-S` does not stand after an end-of-options marker that applies to it. With `sudo` replaced by a harmless `echo`, real `find` ran the second action.
  - The spec sentence at `docs/design/specs/policy-gate/v1.md:275` covers this only by its literal wording. Its examples (`sudo -- -S`, `sudo rm -- -f`) all concern options the marker does govern, and no test pins the `find` case.
  - Fix: limit the cut to the `-exec` child that holds the marker. Or keep the floor, name this limit in spec §4.1 and the threat model, and pin it in both origins. `bash -c 'find . -exec sudo -- -S {} $x'` must keep the floor either way.

## Attempted to refute, could not

- **Red→green.** Re-run here: `tests/test_gate_partial_evidence.py` gives 1075 passed on the patched tree, and 708 failed / 367 passed with that test file on the pre-fix source. This matches C4. The tests call the public classifier with the shipped Ubuntu rules. I did not re-run the whole suite and rely on the T3 log for it.
- **Wrong refusal from the option rules.** I compared about 55,000 generated texts in both quote forms and both origins with the direct command. None was rejected where the direct command was not, none got a class above both the direct one and the floor, and none lost the opaque reason.
- **Argument proof, false evidence (`src/nl_shell/gate/parse.py:441`, `placed_in_source`).** I generated 1.5 million inputs with odd blanks, redirects, quotes, here-docs and Unicode spaces around the command. About 29,000 gained the refusal from B′ alone, and I ran those in real bash with a stub `bash` that prints its arguments. In 14 the stub printed nothing, because of a failed redirect or a short-circuited `||`. No case showed a different argument list.
- **Argument proof, interference from neighbours.** 600,000 generated neighbours gave no new case in the samples I read (the 25 shortest per run). What remained was a form the spec already leaves at the floor, a substitution or expansion attached to the command itself, or a line the first walk misreads before this patch acts (`$` alone on the line before, or `\v#`).
- **Iteration 7 items.** The `xargs -I-` cases and the `A=$(id)` limit are pinned by passing tests, and the search now spends the command allowance.
- **Budget.** Inputs with many `bash -c` commands newly reach decision C: about 190 distinct ones in 4 KB behind `x=1;`, and 8 KB without it. An 8 KB script of escaped blanks with one such command also does. Spec §4.1 and the threat model state this, and iteration 4 accepted it.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched are model-proposed Bash command text, its arguments and redirects, and the unresolved expansions in its `-c` operand. A text-only attacker can steer the model through untrusted context, and shell state can determine what those expansions would produce at runtime.

- No security finding in this diff. At `src/nl_shell/gate/__init__.py:268`, decision B′ adds evidence after the ordinary gate verdict. I checked the argv proof at `src/nl_shell/gate/parse.py:441` and the complete-text and expanding-text paths at `src/nl_shell/gate/rules.py:718` and `src/nl_shell/gate/rules.py:769` for hidden arguments, incorrect option boundaries, loss of prior rejections, and shared-budget exhaustion.
- The tests exercise both origins, including hidden arguments at `tests/test_gate_partial_evidence.py:800`, replacement of an apparent end-of-options marker at `tests/test_gate_partial_evidence.py:507`, preservation of prior rejections at `tests/test_gate_partial_evidence.py:854`, and search-budget exhaustion at `tests/test_gate_partial_evidence.py:1027`. The frozen C4 log records 1,075 passing tests with the patch and 708 failures with the fix reversed. The frozen T3 log records 6,925 passing tests and two skips.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] leaf produced no usable verdict (needs a human) — re-run the Check reviewer; this bundle has no advisory review and must not be accepted until one exists.
- [x] `src/nl_shell/gate/rules.py:754-758` (`complete_text`): **a `--` that ends the options of one `find -exec` child removes the evidence of a later, separate `-exec`.** (Low severity.)
- [x] size backstop — this slice is behaving oversized: 7 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- By / date: Eduard Ralph / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- File an issue: a `--` in one `find -exec` child hides evidence from a later `-exec` (`rules.py:754-758`); limit the cut to that child, or document and pin it.
- File an issue: `test_accepted_text_is_what_real_bash_runs` checks only a prefix of the `-c` text; compare the whole operand.
