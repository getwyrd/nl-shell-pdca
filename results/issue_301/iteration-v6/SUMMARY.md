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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (441 of 755 failed), green with it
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

Review #301, which adds raises-only evidence from immediate Ubuntu Bash `-c` operands while retaining the unreadable-code floor.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines separate evidence rules for complete text and expanding text, with observable expectations for each origin, unsupported forms and shared-budget exhaustion. `docs/design/specs/policy-gate/v1.md:218`, `tests/test_gate_partial_evidence.py:654`. |
| C2 Reproduction (red pre-fix) | PASS | The stashed base reproduced the missed hard refusal in both origins and failed 441 of 755 cases with the new tests retained. `tests/test_gate_partial_evidence.py:45`, `gate-logs/C4-verify.log:37`. |
| C3 Change | PASS | The patch stays within the approved immediate Bash forms and adds evidence to the existing verdict, preserving its class floor, opacity reason and prior rejections. `targets/ubuntu-26.04/commands.toml:405`, `src/nl_shell/gate/__init__.py:251`. |
| C4 Verification (red→green) | PASS | Stashing and restoring the patch independently gave 441 failures before the fix and 755 passes after it with the pinned walker and grammar. `tests/test_gate_partial_evidence.py:45`, `gate-logs/C4-verify.log:17901`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Fix redirect placement for UTF-8 filenames so an unrelated non-ASCII redirect target cannot suppress established evidence from a later Bash invocation. Reproduced in both origins. `src/nl_shell/gate/parse.py:365`, `docs/design/specs/policy-gate/v1.md:246`. |
| T1 Structure | PASS | The ordinary verdict and the added evidence use the same classification entry point and work allowances, so either Bash form reaches the same fail-closed budget handling. `src/nl_shell/gate/__init__.py:240`, `src/nl_shell/gate/__init__.py:268`, `tests/test_gate_partial_evidence.py:654`. |
| T2 Shape | PASS | The Ubuntu policy, vectors, spec, architecture and threat model cover the new decision surface. The threat-model touch check was independently confirmed across all six affected policy and spec paths. `targets/ubuntu-26.04/commands.toml:416`, `docs/design/architecture/08-crosscutting-concepts.md:82`, `gate-logs/T2-threat-model.log:10`. |
| T3 Runtime | PASS | The frozen whole suite passed 6,605 tests with two skips. Locally, 5,310 focused tests passed and the whole-suite rerun had 52 socket-permission failures, all in the existing reader and teacher tests. `gate-logs/T3-suite.log:113`, `tests/test_reader.py:291`, `tests/test_teacher_client.py:249`. |
| T4 Contribution | N/A | The contribution audit is deferred until the commit message and PR description are drafted at publish. The independent documentation immutability, link, ADR index and checker tests passed. `gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:21`. |
| T5 Judgment | PASS | The two-origin assertions distinguish a hard refusal from a proposal-only rejection and check that an expanding operand contributes only completed option effects. `tests/test_gate_partial_evidence.py:37`, `tests/test_gate_partial_evidence.py:413`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the two documented Bash forms and their fallback boundaries cover the intended Ubuntu confirmation behavior. Unsupported forms keep the original opaque floor and may still be confirmed. `docs/design/specs/policy-gate/v1.md:218`, `.oss-scanner/threat_model.md:252`. |

### C5 finding

`_without_redirects` interprets every walker offset against the current string. Masking an earlier redirect replaces each Unicode character with one ASCII space, changing the byte positions of later redirects. Convert offsets against the original UTF-8 text and apply the masks at the resulting character positions. `src/nl_shell/gate/parse.py:362`.

I compared the inert input `: >'cafe'; x=1; bash -c 'printf %s $x' >/dev/null` with the same input using `café`. Bash syntax checking and the pinned walk accepted both. The placement helper proved the later invocation only with `cafe`. Through the public classifier, both typed and proposal origins walked the inner text with `cafe` and skipped it with `café`, retaining the opaque reason in both cases. Add a regression alongside the tests for interference from neighboring commands. `src/nl_shell/gate/parse.py:402`, `tests/test_gate_partial_evidence.py:711`.

### Prior art

I checked merged history for all nine affected paths, including the architecture and the new test path. The earlier merged work supplies the target policy, walker pin, and Bash assessment and budget rules. The only closed unmerged PR returned by the repository query had no overlapping paths. [#282](https://github.com/getwyrd/nl-shell/pull/282) · [#290](https://github.com/getwyrd/nl-shell/pull/290) · [#293](https://github.com/getwyrd/nl-shell/pull/293) · [#294](https://github.com/getwyrd/nl-shell/pull/294) · [#227](https://github.com/getwyrd/nl-shell/pull/227)

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: decision B′ partial evidence

Result: the red→green proof holds and I found no verdict that drops. One concrete input class breaks the "same as the direct command" rule of complete text.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:726`: **complete text drops all evidence when the command holds a bare `{}`**, the usual `find -exec` and `xargs -I{}` form.
  - `bash -c 'find . -exec sudo -S chown {} $x'` is `destructive` and **not rejected** in both origins, with only the opaque reason. The direct `find . -exec sudo -S chown {} $x` is `privileged` and rejected in both, with `forbidden stdin option`. `bash -c 'xargs -I{} sudo -S $x'` and `bash -c 'sudo -S mv {} $x'` lose it the same way. With `-I R`, `bash -c 'xargs -I R sudo -u -- -S $x'` is rejected.
  - Cause: the guard is `all(w.literal for w in fixed)`, and the walker publishes `{}` as not literal. Bash never expands it. `_verbatim` (`src/nl_shell/gate/rules.py:317`) already exists for exactly this, but the new code does not use it.
  - It contradicts `docs/design/specs/policy-gate/v1.md:254-256`: words "literal up to a last one" add "what the same command gives when written directly". No test covers a `{}` in the text.
  - Trial in a scratch copy: `any(_verbatim(w) is None for w in fixed)` gives the direct class and rejection for the `find` and `sudo -S mv` cases, `bash -c '{} $x'` stays at the floor, and all 755 bundle tests still pass. Add both-origin tests. It is an under-raise, never a drop below the pre-fix verdict.

- Note, no action needed in this PR: `src/nl_shell/gate/parse.py:398-399` and `docs/design/specs/policy-gate/v1.md:240` imply that a comment cannot supply a command. It can when the pinned walker misreads the comment. In `true $\  # ; bash -c 'sudo -S $x'` real bash runs only `true`, but the walker publishes the commented command and both walks agree on it, so typed input is now rejected (it was `destructive` before). The cause is older than this diff: `true $\  # ; sudo -S $x` is already rejected on the pre-fix base. It fails closed, the input is contrived, and the walker pin is out of scope.

## Attempted and not refuted

- **Evidence.** Re-run here with the pinned `bashwalker` 0.2.1: 441 of 755 tests fail without the production change and all 755 pass with it, matching `gate-logs/C4-verify.log`. The tests call the public `gate.classify` on the shipped Ubuntu policy, not a copy. I did not re-run the whole suite (T3); its log shows 6605 passed, 2 skipped.
- **Raises only.** 40,000 generated `bash -c` inputs, both origins, before against after: no lower class, no lost rejection, no lost reason. Inputs that end in decision C were left out of this comparison.
- **Argument proof** (`src/nl_shell/gate/parse.py:389`). The 4,426 of those inputs that gained typed `forbidden stdin option` were run against real bash with a stub that prints its arguments. I excluded inputs that move or duplicate fd 0 or 1 with a trailing `-`, because they break the stub's output. Apart from the comment misread above and one line of the same shape where bash printed nothing, each input really ran at least one `bash` with exactly `-c TEXT`. For inputs with several `bash -c` commands, this does not show which one gave the evidence.
- **Option rules.** 4,792 option and `--` combinations over the shipped rows: neither form ever exceeds the direct command's class (or the floor) or rejects where it does not. The direct commands themselves are unchanged.
- **Cost.** Inputs filled to the 8,192-byte cap (many distinct texts, redirects, here-docs, blanks, backslashes) finish within 0.25 s. The large ones reach decision C, as the spec now says.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory review — security-review — NOT COMPLETED

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-advisory-security-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Fix redirect placement for UTF-8 filenames so an unrelated non-ASCII redirect target cannot suppress established evidence from a later Bash invocation. Reproduced in both origins. `src/nl_shell/gate/parse.py:365`, `docs/design/specs/policy-gate/v1.md:246`.
- [x] Validation — fitness-to-purpose — Decide whether the two documented Bash forms and their fallback boundaries cover the intended Ubuntu confirmation behavior. Unsupported forms keep the original opaque floor and may still be confirmed. `docs/design/specs/policy-gate/v1.md:218`, `.oss-scanner/threat_model.md:252`.
- [ ] `src/nl_shell/gate/rules.py:726`: **complete text drops all evidence when the command holds a bare `{}`**, the usual `find -exec` and `xargs -I{}` form.
- [ ] leaf produced no usable verdict (needs a human) — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.
- [x] `brief.md:4` presents the whole-word fallback as the defect. The target deliberately reserves full operand assessment for the exact clean launcher prefix and a literal operand (`src/nl_shell/gate/rules.py:558–568,619–641`). The current spec also says unreadable payload words “are never split or evaluated” (`docs/design/specs/policy-gate/v1.md:147–159`). Frame B′ as an exception that admits specific evidence from the opaque path, and state what authorizes a bare `bash -c` to contribute that evidence.
- [x] The three red-to-green cases at `brief.md:6,25–26` all start unrejected, leaving the promise to preserve existing rejections at `brief.md:7` untested. The opaque path itself rejects elevated proposals (`src/nl_shell/gate/rules.py:448–450`), with an existing regression at `tests/test_gate_bash_command_string.py:150–153`. Add an explicit preservation case at the B′ boundary, pinning the prior rejection and its reason alongside any new evidence.
- [x] The sibling exhaustion check at `brief.md:28` can pass from ordinary root work alone. The root walk charges the shared allowance before dispatch (`src/nl_shell/gate/__init__.py:186–187,233–243`, `src/nl_shell/gate/parse.py:226–232`), and the fallback already charges command work (`src/nl_shell/gate/rules.py:389–392,448–450,460–467`). Pin which counter should run out and its exact reason, and require a same-limit control or work observation demonstrating that the partial assessment consumed the allowance.
- [x] `brief.md:13,25–27` bundles two distinct recognition rules. The inner case has complete source bytes for a bounded Bash walk. The outer case has only outer word parts and needs its own proof that the literal prefix forms complete tokens in the child Bash syntax. The generic `text` effect receives a single operand (`src/nl_shell/gate/rules.py:498–501`), and the selected shell row shares that effect between `bash` and `rbash` (`targets/ubuntu-26.04/commands.toml:396–405`). Pin launcher aliases and eligible option forms for each rule, and add an outer control where literal whitespace fails to establish a child token boundary.
- [x] `brief.md:14` lists `bashwalker-work-count` as an external dependency without a resolvable reference. `pyproject.toml:17–22` pins `bashwalker==0.2.1`, and `src/nl_shell/gate/parse.py:228–232` already consumes `walked.work`. Identify this as the existing pinned API if that is the intended dependency. The declared repo and branch match the supplied target at `931247c`, and `dependency-state.json:2–5` confirms #291 is `COMPLETE`.
- [x] `brief.md:4,13,32` attributes the B′ scope to #205 and #285 and claims tracker support. This run supplied neither `notes.json` nor `sources/`, so the tracker record could not substantiate those claims or reveal prior attempts and maintainer constraints. Add the source excerpts that authorize the literal-inner and expanding-outer cases, especially the bare launcher boundary.
- [ ] size backstop — this slice is behaving oversized: 5 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] T5 Judgment — Confirm the prior-art search covered each affected path before accepting the scope. The brief records merged precedents and no closed unmerged match, but the supplied target has one synthetic commit and no remote, so the path-level search cannot be corroborated from the bundle. `brief.md:19`
- [x] C1 Spec — Confirm the merged and closed/rejected prior-art search covered every changed path, including the architecture update, so sign-off accounts for overlapping work. The brief records a grouped search and the disposable target has one synthetic base commit. `brief.md:19`, `docs/design/architecture/08-crosscutting-concepts.md:82`.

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
- Iteration delta (if iterating): Keep the current design and both rules; no split. Two narrow bugs and one related form remain, then re-run Check. Bugs 1 and 2 were reproduced at sign-off on the patched tree, in both origins. Both only miss a raise, but both contradict spec §4.1 as this patch writes it. 1. Rule 1 drops all evidence when the text holds a bare `{}` (`src/nl_shell/gate/rules.py:726`, `complete_text`, `all(w.literal for w in fixed)`). `bash -c 'find . -exec sudo -S chown {} $x'`, `bash -c 'sudo -S mv {} $x'` and `bash -c 'sudo chown {} $x'` stay `destructive` and unrejected. The direct commands are `privileged`; the two with `-S` are rejected in both origins, and `sudo chown {} $x` is rejected as a proposal. The walker publishes `{}` as not literal, but bash never expands it, and `_verbatim` in the same file already handles that. Tried at sign-off in a scratch copy: `any(_verbatim(w) is None for w in fixed)` gives the direct class and rejection for all three, `bash -c '{} $x'` keeps the floor, and the whole suite still passes (6605 passed, 2 skipped). Add both-origin tests. That change does NOT cover the attached form: `bash -c 'xargs -I{} sudo -S $x'` still stays `destructive`, while the direct command and `bash -c 'xargs -I R sudo -S $x'` are rejected. Either handle a word such as `-I{}` soundly (only where bash passes it unchanged; a real brace expansion must keep the floor), or keep the floor and name the limit in spec §4.1 and the threat model. Pin the result in both origins. 2. The argument proof misplaces redirects after a non-ASCII redirect target (`src/nl_shell/gate/parse.py:365`, `_without_redirects`). `: >'café'; x=1; bash -c 'sudo -S $x' >/dev/null` is `destructive` and unrejected; with `cafe` it is `privileged` and rejected. Cause: `r.start` is a byte offset into the original input, but it is applied to `source` after earlier redirects were replaced by one blank per character, which changes the byte positions. Tried at sign-off: compute the position from the bytes of the original input, taken once before the loop. The character positions do not move, so nothing else changes; the cases tried, including `日本語` with a redirect between, are then rejected, and the whole suite still passes. Add both-origin tests beside those for interference from neighbouring commands. Keep all iteration 1-5 cases passing. The argument proof (`placed_in_source` and its helpers) has had a finding in every round. If it cannot be made sound this time, or the next Check finds another fault in it, use the iteration 5 fallback instead of another patch: remove the second walk, use only the commands `published_in_full` places, state the limit in spec §4.1 and the threat model, and change the tests that pin the lost forms (`x=1; ...`, `if`, parentheses). The security-review leaf failed this round (codex exit 1, cause not shown in its log), so this version of the patch has had no security review. It must complete on the next attempt.
- By / date: Eduard Ralph / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
