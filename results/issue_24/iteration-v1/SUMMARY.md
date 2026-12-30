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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): unverifiable — no behavioral production change to revert (test-only or docs-only patch)
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — no security-relevant path touched
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: fail — T3 FAIL — nl-shell suite red (pytest exit 1)
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Issue #24 calls for replayable Ubuntu 26.04 privilege prompts, feedback and no-prompt outcomes backed by guest captures so #13 can test password detection offline.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The 13 required cases distinguish usable replay bytes from guest provenance and give each a falsifiable check (`brief.md:7`, `brief.md:32-44`, `brief.md:50`). |
| C2 Reproduction (red pre-fix) | PASS | With the test retained on the base, all 18 cases collected and failed inside the test on the absent TOML, as required (`tests/test_sudo_pty_vectors.py:59`, `tests/test_sudo_pty_vectors.py:122`, `tests/test_sudo_pty_vectors.py:175`). |
| C3 Change | FAIL | The only new file is the validator. Neither the corpus nor the dated findings ship, leaving #13 without any observed bytes to replay (`patch.diff:1-6`, `brief.md:6`, `docs/design/adr/0015-sudo-handling-v2.md:81-83`). |
| C4 Verification (red→green) | FAIL | Restoring the patch left all 18 tests red at the same file open (`tests/test_sudo_pty_vectors.py:22`, `tests/test_sudo_pty_vectors.py:59`). The independent rerun establishes this failure. The wrapper exited 77 without running a comparison (`gate-logs/C4-verify.log:7-10`). |
| C5 Causal adequacy | NEEDS-HUMAN | Provide access to the pinned disposable guest for capture and independent checks — both libvirt connections were denied, so the default prompt and conflicting override remain unobserved by Check (`brief.md:16`, `brief.md:50-52`). |
| T1 Structure | PASS | The offline test reads the repository path inside the test body and needs no live privilege command, keeping it safe to run outside the VM (`tests/test_sudo_pty_vectors.py:21-22`, `tests/test_sudo_pty_vectors.py:58-60`, `tests/conftest.py:63-70`). |
| T2 Shape | PASS | The independent lists match all 13 required and five optional IDs. The test-only patch changes no runtime trust boundary (`tests/test_sudo_pty_vectors.py:25-46`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | FAIL | Both frozen suite runs reported 18 failures, all in the new module on the missing corpus, with 8,463 passes and two skips each (`gate-logs/T3-suite.log:162`, `gate-logs/T3-suite.log:720-738`, `gate-logs/T3-suite.log:892`, `gate-logs/T3-suite.log:1450-1468`). |
| T4 Contribution | N/A | The PR description is drafted later and the contribution audit reruns at publish (`gate-logs/T4-contribution.log:10`). The separate host documentation checks passed independently and in `gate-logs/host-docs.log:18-23`. |
| T5 Judgment | NEEDS-HUMAN | Confirm the prior-art search covers the reviewed base — `brief.md:19` records path checks against merged history and closed-unmerged PRs, but the one-commit copy has no remote or PR records to verify earlier work independently. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the observed bytes and non-prompt outcomes faithfully represent the stock guest for #13 — no capture ledger was supplied to check digests, replay ranges or credential exclusion. Keep #24 open until #13 consumes the vectors (`brief.md:11`, `brief.md:50`). |

### Evidence and follow-up

**Missing data.** The patch matched the disposable target. Stashing with the new test retained and popping the stash produced identical failures under `python3 -m pytest -q tests/test_sudo_pty_vectors.py`. Supply `targets/ubuntu-26.04/sudo-pty-vectors.toml` and `docs/research/sudo-rs-ubuntu-26.04.md` together with the bundle's `manual-validation.md`. Rerun the same command with the corpus present. All 17 mutation diagnostics worked on isolated in-memory inputs, but the shipped tests stop before any mutation at `tests/test_sudo_pty_vectors.py:175`.

**Local limits.** The full local suite stopped during collection because `bashwalker` was missing. The two frozen runs reached the tests. The local import error is separate from the reproducible missing-file failure. Path-filtered Git history and the base tree contained none of the three deliverables.

**Guest checks.** Both `virsh -c qemu:///session list --all` and `virsh -c qemu:///system list --all` returned “Operation not permitted” on their sockets. No host privilege commands ran. On a clean disposable Ubuntu 26.04 guest, check the installed sudo-rs version against `targets/ubuntu-26.04/target.toml:27-33`. Use a password-required test account and a real PTY with output-only recording per `brief.md:15`.

1. In the guest, run `sudo -k` before each independent trial. Run `env -u SUDO_PROMPT sudo -v` for the default and `SUDO_PROMPT='env trial: ' sudo -p 'option trial: ' -v` for the conflict, using the capture ledger's exact distinct strings for comparison. Check which prompt appears and preserve trailing spaces and feedback. Discard any capture with echoed input.
2. Compare both observations with the ledger. For each shipped ID, recompute SHA-256 over the full output hexdump, compare the selected ranges with decoded replay bytes and verify the outcome against exit and helper or agent evidence (`brief.md:24-26`, `brief.md:50`). The relevant password and warm-cache rules are at `.oss-scanner/threat_model.md:138-146`.
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 24

**Refuted as a delivery of the brief.** The patch adds only the validator test. The corpus it validates and the findings document do not exist. No defect was found in the validator itself.

- NEEDS-HUMAN [human] — **The deliverable is missing, so there is no green leg.** `tests/test_sudo_pty_vectors.py:22` points at `targets/ubuntu-26.04/sudo-pty-vectors.toml`, which is absent from both `patch.diff` and the target. `docs/research/sudo-rs-ubuntu-26.04.md`, cited as existing evidence at `tests/test_sudo_pty_vectors.py:5`, is absent too.
  - Re-run at `$PDCA_TARGET`: 18 of 18 tests fail with `FileNotFoundError`. `gate-logs/T3-suite.log` shows the same 18 failures and no others (8463 passed), so T3 is red because of this patch, not the environment.
  - None of the 13 required observations is delivered, and #13 gets no bytes to use. Merging as is would turn the suite red.
  - Tagged `[human]` because the bytes must come from a real Ubuntu 26.04 guest, and the brief says an operator must provide access. I cannot tell from my inputs whether access was attempted this round. Another build without a guest cannot fix this honestly: inventing a corpus to turn T3 green would be worse than the current red. Decision needed: provide the guest, or park the issue.

- **C4 is not evidence for the fix.** `check-gates.json` records C4 as `unverifiable` ("no behavioral production change to revert"), after 0.01 s, so neither leg ran. Only the absent-corpus red leg has been observed, via T3 and my re-run. After the corpus lands, confirm that C4 actually runs both legs; if it still classifies the patch as test-only or docs-only, the falsifiability step in the brief remains unproven.

- **A future green run will not show that the corpus is genuine.** I passed `problems()` (`tests/test_sudo_pty_vectors.py:73`) an invented corpus: `sudo-default` with `pty_hex = "00"` and digest `"a"*64`, and the other 12 cases `unavailable` with the empty-capture digest. It returned no problems. The brief and the module docstring both accept this limit, so it is not a test defect. It does mean the digest recomputation, byte comparison and the two witnessed cases (`sudo-default`, `sudo-option-over-env`) remain mandatory at Check.

## Attempted and could not refute

- **Validator rejections:** using an in-memory, contract-valid corpus, I ran all 17 `BREAKAGES` mutations. Each produced its expected problem, including upper-case, odd-length, separated and trailing-newline hex. The negative tests should therefore work once a valid corpus exists.
- **Crash on malformed input:** a list-valued `id` is reported as an unknown case, not raised as an exception.
- **Required and supplemental IDs:** both sets match the brief and are not derived from the corpus.
- **Red-leg shape:** the file collects without the corpus and fails inside the test bodies, as the brief requires.
- **Live privilege commands:** the test runs none.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: none.

No attacker-reachable input touched: the diff adds only an offline pytest corpus validator at `tests/test_sudo_pty_vectors.py:58-117`; it adds no runtime reader, shell execution, model input, or confirmation path. The fixed corpus path is absent on the reviewed head, so the test fails before it can validate any file contents. No security finding.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Provide access to the pinned disposable guest for capture and independent checks — both libvirt connections were denied, so the default prompt and conflicting override remain unobserved by Check (`brief.md:16`, `brief.md:50-52`).
- [ ] T5 Judgment — Confirm the prior-art search covers the reviewed base — `brief.md:19` records path checks against merged history and closed-unmerged PRs, but the one-commit copy has no remote or PR records to verify earlier work independently.
- [ ] Validation — fitness-to-purpose — Decide whether the observed bytes and non-prompt outcomes faithfully represent the stock guest for #13 — no capture ledger was supplied to check digests, replay ranges or credential exclusion. Keep #24 open until #13 consumes the vectors (`brief.md:11`, `brief.md:50`).
- [ ] **The deliverable is missing, so there is no green leg.** `tests/test_sudo_pty_vectors.py:22` points at `targets/ubuntu-26.04/sudo-pty-vectors.toml`, which is absent from both `patch.diff` and the target. `docs/research/sudo-rs-ubuntu-26.04.md`, cited as existing evidence at `tests/test_sudo_pty_vectors.py:5`, is absent too.
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix (pytest) unverifiable — no behavioral production change to revert (test-only or docs-only patch)
- [ ] T3 runtime: the whole nl-shell pytest suite on the patched worktree FAILED (gating) — T3 FAIL — nl-shell suite red (pytest exit 1)
- [ ] external dependency: reference VM (C7 slices: sudo, VM tests) — no guest was reachable from the Do sandbox, so none of the 13 required cases was captured; the corpus, the findings and manual-validation.md do not exist and the success criterion is unmet
- [ ] **The issue's "Done when" is only half covered, and the brief doesn't say whether the PR closes #24.** The thread says: "**Done when:** the findings are written down and M0.5's prompt detection is tested against them." The brief puts #13's detector out of scope (Scope, Ordering note), which is correct. But it never says the PR must *reference* #24 rather than *close* it. Without that, a `Closes #24` in the PR body would close a research issue whose second condition (detection tested against the findings) depends on #13. The planner should state the closing-keyword policy, or move the remaining half onto #13.
- [ ] **"Complete stable case IDs" can't be checked because the brief never lists the IDs.** The Test file line says to "Assert complete stable case IDs". Required observations 1–4 describe the cases in prose, and several of them can split into many cases: cold/warm on the same PTY and on a second PTY, after invalidation, stock vs modified expiry, su/pkexec terminal vs agent vs unavailable, doas baseline vs separate snapshot. Do will invent both the corpus and the expected ID set, so the C4 test checks the corpus against itself. Check can't spot a dropped case such as "`-p` with a different `SUDO_PROMPT`" unless the brief fixes the required ID list, or at least a minimum enumerated list. Without one, the Falsifiability claim "A required case missing from the capture … fails acceptance" has nothing to compare against.
- [ ] **The corpus schema and byte encoding aren't specified, even though #13 is the named consumer.** The success criterion says "#13 can consume the corpus without inventing strings". However, the brief gives no keys and no byte-encoding rule (TOML basic string with `\u001b`/`\r` escapes, hex, base64?). It also doesn't say how an "explicit outcome" for a non-PTY case is represented, e.g. `outcome = "no-pty-prompt"` vs `"agent"` vs `"unavailable"`. The precedent it mirrors documents its keys inline (`gate-vectors.toml:8-10`). Without a fixed schema, #13 may have to reshape the data, and "round-trippable" has no fixed meaning to test. The brief should require a key/encoding header comment in the TOML, as `gate-vectors.toml` has, and name the outcome vocabulary.
- [ ] **Provenance is self-attested, so the Check-side criterion depends on trust.** Falsifiability says "C4 proves the artifact is usable, not that the guest emitted it. Separately, Check compares decoded fixture bytes … with the dated guest evidence." Do writes both the bytes and the "dated guest evidence" (`docs/research/sudo-rs-ubuntu-26.04.md` or `manual-validation.md`), so the comparison can only find internal inconsistency, not fabrication. If provenance matters (the brief says "unverifiable provenance fails acceptance"), name a concrete artifact. Options include a raw `script(1)`/typescript capture or hexdump per case, a sha256 of it recorded in the TOML, and the guest image/snapshot ID plus `dpkg -l sudo-rs` output. Otherwise "unverifiable provenance" has no test.
- [ ] **There's no rule for when observations contradict facts already shipped in the repo, which risks a hidden second change.** `targets/ubuntu-26.04/target.toml:31-33` pins `[sudo] version = "0.2.13"` as "the version nl-shell's sudo handling was checked against". `docs/design/architecture/08-crosscutting-concepts.md:148` and `docs/plan.md:162` assert "`pwfeedback` on by default", and ADR-0015:29-34 asserts that `-p` overrides `SUDO_PROMPT` and that `doas` is not installed. If the guest's sudo-rs version differs, or an observation contradicts one of these, Do will be tempted to edit target.toml or the ADR or architecture docs "while we're here". The brief only covers the threat model ("record any discrepancy against the observations, not as a silent change to policy"). Extend that rule to target.toml, ADR-0015 (status `Proposed`, line 4) and the architecture docs: findings record the discrepancy and a follow-up issue is filed, with no edits in this bundle. Or explicitly allow the target.toml version bump.
- [ ] **The doas snapshot and the modified-timeout guest go beyond the issue, and "Difficulty: low" understates the work.** The thread asks for the "doas prompt format" and `timestamp_timeout` behaviour. The brief turns these into two extra guest configurations: "a separate snapshot with Ubuntu's doas package" and "expiry with an explicitly recorded short timeout in a separate guest configuration". It also adds second-PTY, invalidation and pkexec-agent variants. These are all defensible, but they make this a multi-snapshot VM characterization that depends on #22's guest (External dependencies), not a "low" data change. The brief also doesn't say which of these cases are *required* for acceptance and which are optional. It uses "if available" for doas, but the expiry and second-PTY cases have no such qualifier. Mark the optional cases explicitly so a missing doas package or graphical agent doesn't block sign-off.
- [ ] **The pwfeedback bytes can leak a credential property.** Required observation 3 asks for "the actual bytes it emits", but asterisk feedback encodes the password length. The brief says to use a throwaway account and never record keystrokes, which is adequate only if the throwaway password is also disposable and unrelated to anything else. State that, or require a fixed known dummy password length documented in the findings, so the corpus doesn't need sanitizing later.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — T3 runtime: the whole nl-shell pytest suite on the patched worktree FAILED (gating) — T3 FAIL — nl-shell suite red (pytest exit 1). Deferred, not addressed here: 11 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
