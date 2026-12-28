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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (599 of 947 failed), green with it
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

Review of #301, which adds raises-only policy evidence to the opaque fallback for immediate Ubuntu Bash `-c` commands with a trailing unresolved scalar.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines separate acceptance cases for literal and expanding text, with observable expectations for each origin, the opaque floor and budget exhaustion (`brief.md:25`, `brief.md:30`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the direct comparison failed as expected: the complete-text case stayed destructive and unrejected. In total 599 of 947 cases failed (`tests/test_gate_partial_evidence.py:77`, `gate-logs/C4-verify.log:61`). |
| C3 Change | PASS | Eligibility is confined to the selected Bash policy row and the immediate three-word invocation, so other interpreter rows and wrapper grammars retain their existing handling (`targets/ubuntu-26.04/commands.toml:405`, `src/nl_shell/gate/rules.py:1323`). |
| C4 Verification (red→green) | PASS | Stash and restore reproduced 599 failures and then 947 passes using the pinned parser and walker. The exhaustion test verified that the second child walk receives zero remaining allowance (`tests/test_gate_partial_evidence.py:828`, `gate-logs/C4-verify.log:24558`). |
| C5 Causal adequacy | PASS | The fix recovers established option and argv facts at the point where opaque text previously lost them. It accumulates those facts alongside the existing verdict, including its opaque reason and prior rejections (`src/nl_shell/gate/__init__.py:268`, `tests/test_gate_partial_evidence.py:804`). |
| T1 Structure | PASS | The normal classifier still owns the result and resolves the origin and policy once. The additional assessment shares its command allowance and the same walker allowance, including when a second walk is needed to place an invocation (`src/nl_shell/gate/__init__.py:240`, `src/nl_shell/gate/__init__.py:275`). |
| T2 Shape | PASS | The policy specification and threat model describe what proves an argument boundary and where opaque confirmation remains possible. The threat-model touch check was reproduced and the architecture documents the same raises-only behavior (`docs/design/specs/policy-gate/v1.md:228`, `.oss-scanner/threat_model.md:244`, `docs/design/architecture/08-crosscutting-concepts.md:82`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The gate host reports 6,797 passed and two skipped. The reviewer reran 3,903 neighboring gate cases successfully and confirmed that local suite failures came from denied socket operations in the reader and teacher tests (`gate-logs/T3-suite.log:116`, `tests/test_reader.py:291`, `tests/test_teacher_client.py:248`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish. The separate host docs gate passed and was reproduced (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18`). |
| T5 Judgment | PASS | Both-origin cases cover the intended raises and the opaque controls. Real Bash argument checks and the shared-budget tests exercise the distinction between a fully placed invocation and unrelated text that resembles one (`tests/test_gate_partial_evidence.py:406`, `tests/test_gate_partial_evidence.py:723`, `tests/test_gate_partial_evidence.py:898`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the two evidence forms cover the immediate Bash cases #301 should protect, given that valid commands outside the proof conditions can still reach destructive confirmation without an option-specific refusal (`docs/design/specs/policy-gate/v1.md:242`, `.oss-scanner/threat_model.md:257`). |

Prior art was checked by all nine affected file paths against merged `main` history. The only closed, unmerged PR returned by the repository search was #227, whose sole changed file is the linked-issue workflow. The supplied tree matches the patch on its folded base and the production changes were restored after the red run. [Merged history](https://github.com/getwyrd/nl-shell/commits/main/) · [PR #227 files](https://github.com/getwyrd/nl-shell/pull/227/files)

The local full-suite rerun finished with 6,744 passed, 52 socket-related failures and three skipped. Review-sandbox escalation for a listener-enabled rerun was unavailable. The frozen T3 log supplies the full-suite result with the listener dependency exercised. The prior-round brief calls for a separate security review, whose current result is outside this bundle (`brief.md:99`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: decision B′ partial evidence (iteration 7)

**Result:** I could not refute the central claim. The red→green proof reproduces, and I found no false raise and no
borrowed argument proof. I did find two under-raises where the code and spec §4.1 disagree. Both fall back to today's
floor, so neither drops below the earlier verdict.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/parse.py:366` (`_own_words`) and `docs/design/specs/policy-gate/v1.md:232`:
  **an unquoted substitution in the command's own prefix assignment removes the evidence, and the spec does not say so.**
  - `A=$(id) bash -c 'sudo -S $x'` and `A=$((1)) bash -c 'sudo -S $x'` stay `destructive` and unrejected in both origins.
    The result is the same behind `x=1;`. The walk trusts these inputs.
  - ``A="$(id)" bash -c …``, ``A=`id` bash -c …`` and `A=$HOME bash -c …` are `privileged` and rejected with
    `forbidden stdin option`.
  - The spec asks only for "a plain `NAME=VALUE`". It names the unquoted `$(…)` / `$((…))` limit for a redirect's
    target only (`v1.md:233-234`), so a reader would expect `A=$(id)` to count.
  - The limits test covers `>$(true)`, `y+=2` and `y=(1 2)`, but not this form (`tests/test_gate_partial_evidence.py:284`).
  - Smallest fix: name assignment values in that spec sentence and pin one case in both origins. The proof itself does
    not need to change. This is a documentation gap, not an unsound proof, so I do not think it triggers the
    iteration 6 fallback.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:753` with `:766` and `:961`: **a `--` that is an option's value is
  still taken for the end-of-options marker when `xargs` replaces it.** Low severity (P3), because the input is contrived.
  - `bash -c 'xargs -I- sudo -u -- -S $x'` keeps only the floor in both origins. The direct command is `privileged` and
    rejected, and so is the text form with `-I%`. `-I -` and `-I --` fail the same way.
  - Cause: `dash_values` records words by `id()`, but `_replaced` (`rules.py:357`) builds a new `Word` for each argument
    that contains the replacement string. The `--` in `fixed` is therefore never recognised as a value.
  - This contradicts "A `--` that a row reads as an option's value is not the marker" (`v1.md:277`).
  - Fix it, or name the limit in the spec. A follow-up issue would also be reasonable at this severity.

## Attempted and not refuted

- **Red→green evidence.** I re-ran the bundle test with the pinned dependencies: 947 passed with the patch. With the
  production, policy and doc changes reverted, 599 failed and 348 passed, the same counts as `gate-logs/C4-verify.log`.
  The failures are assertion failures through the public `gate.classify`, not import errors. I did not re-run the whole
  suite (T3); for that I rely on `gate-logs/T3-suite.log`.
- **Argument proof, false accepts** (`src/nl_shell/gate/parse.py:397`, `placed_in_source`). I generated 56,000 inputs in
  four seeded runs, mixing redirects, here-docs, substitutions, reserved words, escaped newlines, lone `-`, `case`,
  functions and `coproc`. About 9,900 were classified with `forbidden stdin option`, and real bash ran them. No accepted
  command received a different `-c` text or a hidden argument. Eight outputs were flagged. I read them as artefacts of
  my harness (background jobs writing into the next record, or `sudo -S` standing as its own command). An earlier run
  of 12,000 flagged only suffixes joined to the text, such as `'…'2>&1`, which bash also joins.
- **Over-raising.** I compared about 120 command texts with their direct commands, in both rules and both origins. No text
  form was rejected where the direct command was not. Apart from the second finding, the under-raises I saw match limits the
  spec names: code-taking rows, split strings, non-literal words such as `~/a`, the real `--` marker and untrusted text.
- **Resource bounds.** Inputs at the 8192-byte cap with hundreds of distinct commands or redirects took at most 0.31 s
  and ended in decision C or the floor. A long list of ordinary `bash -c '… $x'` commands can now reach decision C. The
  spec documents this and an earlier sign-off accepted it.
- **Earlier findings.** The iteration 1-6 cases are in the bundle test, and that test passes here.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory review — security-review — NOT COMPLETED

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-advisory-security-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] Validation — fitness-to-purpose — Decide whether the two evidence forms cover the immediate Bash cases #301 should protect, given that valid commands outside the proof conditions can still reach destructive confirmation without an option-specific refusal (`docs/design/specs/policy-gate/v1.md:242`, `.oss-scanner/threat_model.md:257`).
- [ ] `src/nl_shell/gate/parse.py:366` (`_own_words`) and `docs/design/specs/policy-gate/v1.md:232`: **an unquoted substitution in the command's own prefix assignment removes the evidence, and the spec does not say so.**
- [ ] `src/nl_shell/gate/rules.py:753` with `:766` and `:961`: **a `--` that is an option's value is still taken for the end-of-options marker when `xargs` replaces it.** Low severity (P3), because the input is contrived.
- [ ] leaf produced no usable verdict (needs a human) — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.
- [ ] size backstop — this slice is behaving oversized: 6 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Keep the current design, both rules and the rewritten argument proof; no split. Three narrow fixes remain, then re-run Check. All were checked at sign-off on the patched tree, in both origins. None is a wrong refusal or a drop below today's floor. 1. Bound the matching work of the argument proof (`src/nl_shell/gate/parse.py:372-395`, `_places`). It compares every possible command start with every wanted command, and spec §4.1 says the second walk spends the shared allowances, but this work is charged to none. The security review counted 30,100 prefix comparisons for 100 distinct `bash -c 'printf %s N $x'` statements and 120,200 for 200. The time stays small under the 8 KiB cap: the slowest input tried, 350 distinct commands of the form `bash -c 'aN $x' >fN;`, took 0.34 s against 0.06 s on the base. The `gap` pattern lists every distinct redirect, so it grows with the input too. Make the matching close to linear, or charge it to a shared allowance so that exhaustion is decision C. Ordinary inputs must keep their verdict and must not newly reach decision C. Add a test that bounds the matching work itself, by count and not by wall time; the test at `tests/test_gate_partial_evidence.py:913` only covers the walker after the matching. 2. Name a limit that the spec leaves out (`docs/design/specs/policy-gate/v1.md:232`, `parse.py:366`, `_own_words`). `A=$(id) bash -c 'sudo -S $x'`, `A=$((1)) bash -c 'sudo -S $x'` and `A=<(id) bash -c 'sudo -S $x'` keep only the floor, also behind `x=1;`. With `A="$(id)"`, a backtick substitution or `A=$HOME` the same command is `privileged` and rejected. The spec asks only for "a plain `NAME=VALUE`" and names the unquoted `$(…)`, `$((…))` and process substitution limit for a redirect's target alone. Keep the behaviour, say that the same limit holds for an assignment's value, and pin one case in both origins next to the other limits (`tests/test_gate_partial_evidence.py:284`). Check that the threat model agrees. 3. A `--` that `xargs` replaces is still taken for the end-of-options marker (`src/nl_shell/gate/rules.py:753`, `:766`, `:961`). `bash -c 'xargs -I- sudo -u -- -S $x'` stays `destructive` and unrejected, while the direct command and the text form with `-I%` are `privileged` and rejected. `-I -` and `-I --` fail the same way. This contradicts the spec sentence that a `--` read as an option's value is not the marker. Cause: `dash_values` records words by `id()`, but `_replaced` (`rules.py:357`) builds a new `Word`, so the `--` in `fixed` is never recognised. `bash -c 'xargs -I- sudo -- -S $x'` and `bash -c 'xargs -I- sudo -S -- -x $x'` also keep only the floor, while both direct commands are rejected: with `-I-` that `--` is replaced by input, so it is not a proven marker either. Do not weaken the real marker: `bash -c 'xargs -I% sudo -- -S $x'` and `bash -c 'sudo -- -S $x'` must keep only the floor. Add both-origin tests. If this cannot be done simply, keep the floor and name the limit in spec §4.1 instead. Keep all iteration 1-6 cases passing. On the fallback named in iteration 6 (remove the second walk): items 1 and 2 are a missing work bound and a gap in the spec, not an unsound proof, so do not use it for them. It stays the way out if the matching cannot be bounded without losing soundness. The security-review leaf failed in Check again. Codex's session log shows the provider's cyber policy blocked the response, not a fault in the patch. A re-run by hand at sign-off completed with item 1 as its only finding. The changed code still needs a completed security review in the next Check.
- By / date: Eduard Ralph / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
