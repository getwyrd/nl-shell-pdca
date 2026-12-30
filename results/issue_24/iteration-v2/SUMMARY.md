# Result — issue 24 / ubuntu-26-04-sudo-pty-vectors

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: Ubuntu 26.04's exact privilege-prompt and password-feedback bytes, askpass behavior and credential timeout observations are not available as replayable target data. ADR-0015 records some option and environment findings but delegates the source strings to #24. This is a characterization gap, not a demonstrated detector defect.
- Success criterion: `getwyrd/nl-shell @ main` gains a version-1 Ubuntu 26.04 corpus at `targets/ubuntu-26.04/sudo-pty-vectors.toml` containing every required ID below, with exact replayable PTY prompt/feedback bytes or an explicit non-replay outcome, backed by dated `docs/research/sudo-rs-ubuntu-26.04.md` findings and verifiable guest capture evidence, and validated offline by `tests/test_sudo_pty_vectors.py`, so #13 can use the bytes without reconstructing the prompts.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Characterize the Ubuntu 26.04 privilege surfaces below and ship the findings, replay data and offline corpus test. Out of scope: changing session, REPL or gate behavior, implementing #13 or #75, adding a runtime loader or packaging changes, and provisioning #22's permanent VM infrastructure. If the observations disagree with `targets/ubuntu-26.04/target.toml:31-33`, ADR-0015, `docs/plan.md:162`, the architecture's `08-crosscutting-concepts.md:148-150`, or the threat model, record the dated discrepancy and actual package/configuration in the findings. Flag a separate follow-up to the maintainer, and do not edit the existing claims, target pin or policy here.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): unverifiable — bundle has no patch.diff
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — no patch.diff, nothing to check
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: pass — ./scripts/pdca contribcheck
- T4 host docs checks: immutability, checker tests, links, and ADR index: fail — error: No valid patches in input (allow with "--allow-empty")
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Issue #24 asks for 13 Ubuntu 26.04 privilege-prompt observations, dated guest evidence and an offline replay test for #13.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Resolve which spec and architecture updates belong in the three-file plan. The target-file rule requires both, while the PTY spec delegates sudo prompts to ADR-0015 (`brief.md:14`, `brief.md:58`, `AGENTS.md:69-71`, `docs/design/specs/pty-protocol/v1.md:28-29`). |
| C2 Reproduction (red pre-fix) | FAIL | The corpus is absent, but focused pytest exited 4 because the test file was also absent. No test collected to demonstrate the required assertion failure (`brief.md:7`). |
| C3 Change | FAIL | The zero-byte `patch.diff` supplies none of the corpus, dated findings or test. The clean target also lacks all three, leaving #13 without replay inputs (`brief.md:6`, `docs/design/adr/0015-sudo-handling-v2.md:81-83`). |
| C4 Verification (red→green) | N/A | Unverifiable. The gate exited 77 before pytest and there was no change to stash or restore. Neither a passing corpus nor rejection of invalid cases was demonstrated (`gate-logs/C4-verify.log:7-10`, `brief.md:7`). |
| C5 Causal adequacy | NEEDS-HUMAN | Arrange access to the disposable stock guest. Both read-only libvirt connections were denied, so there is no independent observation of the default prompt or override precedence to establish guest origin (`brief.md:16`, `brief.md:50-52`). |
| T1 Structure | FAIL | The required offline test is missing. No independent check enforces the 13 IDs, byte encoding or outcome constraints, even though that test can collect without a guest (`brief.md:17`, `brief.md:32-44`). |
| T2 Shape | N/A | The threat-model scanner found no changed paths to assess. Its zero exit provides no evidence about future target data (`gate-logs/T2-threat-model.log:7-10`). |
| T3 Runtime | PASS | The frozen run shows 8,463 passed, 2 skipped and 5 warnings on the unchanged tree. This resolves the prior suite failure for this run only and gives no coverage of #24 (`gate-logs/T3-suite.log:139-140`, `brief.md:61-62`). |
| T4 Contribution | FAIL | Both docs attempts stopped at the empty patch after six checker tests passed. I reproduced Git exit 128. The separate contribution check exited 0 without further output (`gate-logs/host-docs.log:24-27`, `gate-logs/host-docs.log:42-45`, `gate-logs/T4-contribution.log:7-9`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the reported closed-unmerged PR file search covers all three paths before ruling out rejected work. Local history has no hits, and the bundle contains only the summary of the PR search (`brief.md:19`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether #13 can replay the stock behavior without exposing input. Zero of 13 cases could be matched to output bytes, status and provenance. Keep #24 open until #13 uses the vectors (`brief.md:11`, `brief.md:50`). |

### Independent checks

- The clean target's HEAD and local `origin/main` both resolve to `2ea4d5e`. For each path in `brief.md:6`, `git ls-tree HEAD` and `git log --full-history` on both `origin/main` and all available refs returned no entries. The cited precedent `59ce736` added `targets/ubuntu-26.04/gate-vectors.toml:1-10`, which covers policy decisions.
- The focused run used `python3 -B -m pytest -p no:cacheprovider -q tests/test_sudo_pty_vectors.py`. Full-suite collection in this reviewer environment stopped at the missing `bashwalker` import (`src/nl_shell/gate/rules.py:16`, `pyproject.toml:20`). T3 therefore rests on the captured run.
- I reran all six docs checker tests successfully. Separate checks on the base found zero broken links among 94 and zero ADR index problems among 30 ADRs. `git apply --check` reported “No valid patches in input”, so there was no proposed tree to check for immutability.
- For the next evidence review, the password and warm-cache rules are at `.oss-scanner/threat_model.md:138-146`, sudo passthrough is at `docs/design/architecture/08-crosscutting-concepts.md:163-166`, and the existing vector read is at `tests/test_policy_gate.py:1490-1492`. The corresponding line ranges in `brief.md:14` and `brief.md:18` have shifted.

### Guest checks still owed

Both `virsh --readonly --connect qemu:///session list --all --name` and the same check against `qemu:///system` returned “Operation not permitted”. No host privilege commands ran. The review inputs contained no `manual-validation.md`.

1. On the disposable guest only, verify the snapshot, stock defaults, locale and package versions against `targets/ubuntu-26.04/target.toml:29-33`. Use a real PTY and the password-required dummy account in `brief.md:15`. Capture output only and discard any run that echoes input.
2. Independently repeat the recorded cold default interaction with neither override, then reset credentials and repeat with distinct environment and option prompts. Require a PTY prompt for the default and identify which override actually appeared from the second capture (`brief.md:32-35`).
3. For each shipped ID, decode the offset hexdump, recompute SHA-256 over the full output, compare the selected ranges with replay bytes, and verify status and routing separately for non-prompt outcomes (`brief.md:24-26`, `brief.md:50`).
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 24 / ubuntu-26-04-sudo-pty-vectors

**Verdict: refuted. This round contains no change.** `patch.diff` is 0 bytes, so there is no fix or red→green proof to attack. The target worktree has no tracked modifications, and its HEAD equals `origin/main` (`2ea4d5e`).

- NEEDS-HUMAN [human] — None of the three deliverables exists: `targets/ubuntu-26.04/sudo-pty-vectors.toml:1`, `docs/research/sudo-rs-ubuntu-26.04.md:1` and `tests/test_sudo_pty_vectors.py:1` are all absent at `$PDCA_TARGET`. Running `python3 -m pytest -q tests/test_sudo_pty_vectors.py` there gives "file or directory not found". The success criterion is wholly unmet: 0 of 13 required case IDs are shipped, and the prompt strings that `docs/design/adr/0015-sudo-handling-v2.md:81-83` expects from #24 are still missing. Decision needed: confirm whether the builder can reach a disposable Ubuntu 26.04 guest before another rebuild. The brief says Plan could not confirm access and that an operator must provide it. A missing guest is the likely cause of the empty patch, but I cannot confirm that because `build-notes.md` is withheld. If the guest is unreachable, iterating cannot succeed honestly, since the brief forbids substituting prompt strings from documentation.
- The C4 red→green claim has no evidence. `gate-logs/C4-verify.log:10` reads "PDCA-UNVERIFIABLE: bundle has no patch.diff" (exit 77). This is not a missing toolchain: pytest runs here, but there is no test to run. Neither leg was executed.
- The T3 pass must not be read as fixing the round 1 failure. `gate-logs/T3-suite.log` (8463 passed, 2 skipped) ran on a worktree identical to `origin/main`, without `tests/test_sudo_pty_vectors.py`. It shows only that the base is green. The carry-forward item, a red suite with the round 1 patch applied, is untested.
- The T2 pass is also vacuous: `gate-logs/T2-threat-model.log:10` says "no patch.diff, nothing to check". T4-contribution checks only the PR text, so its pass does not show that anything the text describes exists.
- The gating `host-docs` failure is a consequence of the empty patch, not a documentation defect. Its 6 checker tests pass, then `git apply` stops with "No valid patches in input" on both attempts (`gate-logs/host-docs.log`). The immutability, link and ADR index checks never ran, so they are unknown, not failed.
- The guest evidence that Check must verify cannot be checked. There is no corpus or findings file to compare with captures, so the digest recomputation and the `sudo-default` and `sudo-option-over-env` spot checks could not start. The brief makes missing evidence for these block acceptance even if C4 passes.

Not attempted, for lack of a change: corpus schema and hex edge cases, whether the test can fail, and prompt or credential exposure in captures. The absence of findings on these is not a clean result.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs this diff touches: none.

No attacker-reachable input touched: `patch.diff` is empty (0 bytes), so there are no changed lines to review and no security finding.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Resolve which spec and architecture updates belong in the three-file plan. The target-file rule requires both, while the PTY spec delegates sudo prompts to ADR-0015 (`brief.md:14`, `brief.md:58`, `AGENTS.md:69-71`, `docs/design/specs/pty-protocol/v1.md:28-29`).
- [ ] C5 Causal adequacy — Arrange access to the disposable stock guest. Both read-only libvirt connections were denied, so there is no independent observation of the default prompt or override precedence to establish guest origin (`brief.md:16`, `brief.md:50-52`).
- [ ] T5 Judgment — Confirm the reported closed-unmerged PR file search covers all three paths before ruling out rejected work. Local history has no hits, and the bundle contains only the summary of the PR search (`brief.md:19`).
- [ ] Validation — fitness-to-purpose — Decide whether #13 can replay the stock behavior without exposing input. Zero of 13 cases could be matched to output bytes, status and provenance. Keep #24 open until #13 uses the vectors (`brief.md:11`, `brief.md:50`).
- [ ] None of the three deliverables exists: `targets/ubuntu-26.04/sudo-pty-vectors.toml:1`, `docs/research/sudo-rs-ubuntu-26.04.md:1` and `tests/test_sudo_pty_vectors.py:1` are all absent at `$PDCA_TARGET`. Running `python3 -m pytest -q tests/test_sudo_pty_vectors.py` there gives "file or directory not found". The success criterion is wholly unmet: 0 of 13 required case IDs are shipped, and the prompt strings that `docs/design/adr/0015-sudo-handling-v2.md:81-83` expects from #24 are still missing. Decision needed: confirm whether the builder can reach a disposable Ubuntu 26.04 guest before another rebuild. The brief says Plan could not confirm access and that an operator must provide it. A missing guest is the likely cause of the empty patch, but I cannot confirm that because `build-notes.md` is withheld. If the guest is unreachable, iterating cannot succeed honestly, since the brief forbids substituting prompt strings from documentation.
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix (pytest) unverifiable — bundle has no patch.diff
- [ ] T4 host docs checks: immutability, checker tests, links, and ADR index FAILED (gating) — error: No valid patches in input (allow with "--allow-empty")
- [ ] external dependency: reference VM (C7 slices: sudo, VM tests) — the Do sandbox cannot connect to libvirt, so none of the 13 required cases was captured; the corpus, the findings and manual-validation.md do not exist and the success criterion is unmet
- [ ] **The issue's "Done when" is only half covered, and the brief doesn't say whether the PR closes #24.** The thread says: "**Done when:** the findings are written down and M0.5's prompt detection is tested against them." The brief puts #13's detector out of scope (Scope, Ordering note), which is correct. But it never says the PR must *reference* #24 rather than *close* it. Without that, a `Closes #24` in the PR body would close a research issue whose second condition (detection tested against the findings) depends on #13. The planner should state the closing-keyword policy, or move the remaining half onto #13.
- [ ] **"Complete stable case IDs" can't be checked because the brief never lists the IDs.** The Test file line says to "Assert complete stable case IDs". Required observations 1–4 describe the cases in prose, and several of them can split into many cases: cold/warm on the same PTY and on a second PTY, after invalidation, stock vs modified expiry, su/pkexec terminal vs agent vs unavailable, doas baseline vs separate snapshot. Do will invent both the corpus and the expected ID set, so the C4 test checks the corpus against itself. Check can't spot a dropped case such as "`-p` with a different `SUDO_PROMPT`" unless the brief fixes the required ID list, or at least a minimum enumerated list. Without one, the Falsifiability claim "A required case missing from the capture … fails acceptance" has nothing to compare against.
- [ ] **The corpus schema and byte encoding aren't specified, even though #13 is the named consumer.** The success criterion says "#13 can consume the corpus without inventing strings". However, the brief gives no keys and no byte-encoding rule (TOML basic string with `\u001b`/`\r` escapes, hex, base64?). It also doesn't say how an "explicit outcome" for a non-PTY case is represented, e.g. `outcome = "no-pty-prompt"` vs `"agent"` vs `"unavailable"`. The precedent it mirrors documents its keys inline (`gate-vectors.toml:8-10`). Without a fixed schema, #13 may have to reshape the data, and "round-trippable" has no fixed meaning to test. The brief should require a key/encoding header comment in the TOML, as `gate-vectors.toml` has, and name the outcome vocabulary.
- [ ] **Provenance is self-attested, so the Check-side criterion depends on trust.** Falsifiability says "C4 proves the artifact is usable, not that the guest emitted it. Separately, Check compares decoded fixture bytes … with the dated guest evidence." Do writes both the bytes and the "dated guest evidence" (`docs/research/sudo-rs-ubuntu-26.04.md` or `manual-validation.md`), so the comparison can only find internal inconsistency, not fabrication. If provenance matters (the brief says "unverifiable provenance fails acceptance"), name a concrete artifact. Options include a raw `script(1)`/typescript capture or hexdump per case, a sha256 of it recorded in the TOML, and the guest image/snapshot ID plus `dpkg -l sudo-rs` output. Otherwise "unverifiable provenance" has no test.
- [ ] **There's no rule for when observations contradict facts already shipped in the repo, which risks a hidden second change.** `targets/ubuntu-26.04/target.toml:31-33` pins `[sudo] version = "0.2.13"` as "the version nl-shell's sudo handling was checked against". `docs/design/architecture/08-crosscutting-concepts.md:148` and `docs/plan.md:162` assert "`pwfeedback` on by default", and ADR-0015:29-34 asserts that `-p` overrides `SUDO_PROMPT` and that `doas` is not installed. If the guest's sudo-rs version differs, or an observation contradicts one of these, Do will be tempted to edit target.toml or the ADR or architecture docs "while we're here". The brief only covers the threat model ("record any discrepancy against the observations, not as a silent change to policy"). Extend that rule to target.toml, ADR-0015 (status `Proposed`, line 4) and the architecture docs: findings record the discrepancy and a follow-up issue is filed, with no edits in this bundle. Or explicitly allow the target.toml version bump.
- [ ] **The doas snapshot and the modified-timeout guest go beyond the issue, and "Difficulty: low" understates the work.** The thread asks for the "doas prompt format" and `timestamp_timeout` behaviour. The brief turns these into two extra guest configurations: "a separate snapshot with Ubuntu's doas package" and "expiry with an explicitly recorded short timeout in a separate guest configuration". It also adds second-PTY, invalidation and pkexec-agent variants. These are all defensible, but they make this a multi-snapshot VM characterization that depends on #22's guest (External dependencies), not a "low" data change. The brief also doesn't say which of these cases are *required* for acceptance and which are optional. It uses "if available" for doas, but the expiry and second-PTY cases have no such qualifier. Mark the optional cases explicitly so a missing doas package or graphical agent doesn't block sign-off.
- [ ] **The pwfeedback bytes can leak a credential property.** Required observation 3 asks for "the actual bytes it emits", but asterisk feedback encodes the password length. The brief says to use a throwaway account and never record keystrokes, which is adequate only if the throwaway password is also disposable and unrelated to anything else. State that, or require a fixed known dummy password length documented in the findings, so the corpus doesn't need sanitizing later.
- [ ] C5 Causal adequacy — Provide access to the pinned disposable guest for capture and independent checks — both libvirt connections were denied, so the default prompt and conflicting override remain unobserved by Check (`brief.md:16`, `brief.md:50-52`).
- [ ] T5 Judgment — Confirm the prior-art search covers the reviewed base — `brief.md:19` records path checks against merged history and closed-unmerged PRs, but the one-commit copy has no remote or PR records to verify earlier work independently.
- [ ] **The deliverable is missing, so there is no green leg.** `tests/test_sudo_pty_vectors.py:22` points at `targets/ubuntu-26.04/sudo-pty-vectors.toml`, which is absent from both `patch.diff` and the target. `docs/research/sudo-rs-ubuntu-26.04.md`, cited as existing evidence at `tests/test_sudo_pty_vectors.py:5`, is absent too.
- [ ] external dependency: reference VM (C7 slices: sudo, VM tests) — no guest was reachable from the Do sandbox, so none of the 13 required cases was captured; the corpus, the findings and manual-validation.md do not exist and the success criterion is unmet

## 7. Proven / not proven
- Proven by which oracle: gates overall = fail (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — T4 host docs checks: immutability, checker tests, links, and ADR index FAILED (gating) — error: No valid patches in input (allow with "--allow-empty"). Deferred, not addressed here: 12 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
