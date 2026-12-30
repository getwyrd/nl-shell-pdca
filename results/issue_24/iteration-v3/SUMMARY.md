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

Issue #24 needs replayable Ubuntu 26.04 privilege-prompt and feedback bytes, documented guest observations, and an offline test so #13 can exercise prompt detection.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The 13 required cases distinguish a genuine stock prompt from non-PTY outcomes and separate offline usability from guest provenance (`brief.md:7`, `brief.md:32–44`, `docs/design/adr/0015-sudo-handling-v2.md:80–83`). |
| C2 Reproduction (red pre-fix) | PASS | With the new test retained on the stashed base, all 18 cases collected and failed in the test body on the absent TOML, reproducing the data gap (`tests/test_sudo_pty_vectors.py:58–63`). |
| C3 Change | FAIL | #13 still has zero replay cases and no dated findings to consult. The sole patch entry is the test (`patch.diff:1–6`, `brief.md:6`). |
| C4 Verification (red→green) | FAIL | After stash pop the focused run still exited 1 with 18 missing-corpus failures at `tests/test_sudo_pty_vectors.py:59–61`. The wrapper itself returned 77 without running either leg (`gate-logs/C4-verify.log:7–10`). |
| C5 Causal adequacy | NEEDS-HUMAN | Arrange access to the pinned disposable guest for capture and independent observation — both libvirt connections were denied, and no guest evidence was supplied to establish what sudo-rs actually emitted (`brief.md:16`, `brief.md:50–52`, `targets/ubuntu-26.04/target.toml:31–33`). |
| T1 Structure | PASS | The offline test collects without a corpus or VM and reads the repository-relative file inside each test, keeping real privilege commands outside the host run (`tests/test_sudo_pty_vectors.py:21–22`, `tests/test_sudo_pty_vectors.py:124–125`, `tests/conftest.py:67–74`). |
| T2 Shape | PASS | The test-only diff leaves runtime trust boundaries unchanged. The path scanner found no security-relevant change (`patch.diff:1–6`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | FAIL | Both full runs had 18 failures, all in the new module on the missing TOML, with 8,463 passed and 2 skipped each (`gate-logs/T3-suite.log:136–171`, `gate-logs/T3-suite.log:201–202`, `gate-logs/T3-suite.log:329–364`, `gate-logs/T3-suite.log:394–395`). |
| T4 Contribution | N/A | The PR description is drafted later and the contribution audit reruns at publish (`gate-logs/T4-contribution.log:8–10`). The separate host docs checks passed on rerun (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the recorded prior-art result against upstream history and closed, unmerged PRs — the brief reports checking all three paths, but the single-commit snapshot cannot independently rule out earlier rejected work (`brief.md:19`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether #13 can rely on the captures only after matching every digest, replay range and outcome and witnessing both cold prompt cases — 0 of 13 required cases could be compared and neither spot check was witnessed (`brief.md:7`, `brief.md:50`). |

## Evidence and limits

- **Missing deliverables.** Neither the base nor the patch contains `targets/ubuntu-26.04/sudo-pty-vectors.toml` or `docs/research/sudo-rs-ubuntu-26.04.md`. The review bundle has no `manual-validation.md`. The restored test blob matches `413465b` in `patch.diff:3`. Both runs used `python3 -m pytest -q tests/test_sudo_pty_vectors.py`. Skipping on absence would defeat the required red leg.
- **Validator.** The independent lists match all 13 required and five supplemental IDs. In memory, the validator accepted a structural sample containing control bytes and trailing whitespace and rejected each individual required-ID omission and all 17 listed mutations (`tests/test_sudo_pty_vectors.py:25–46`, `tests/test_sudo_pty_vectors.py:66–73`, `tests/test_sudo_pty_vectors.py:155–172`). The shipped tests stop before mutation at line 178. This exercise establishes no guest bytes or green corpus run.
- **Host checks.** Local whole-suite collection stopped with 15 import errors, including missing `bashwalker` (`pyproject.toml:20`). T3 uses the two completed frozen runs and the independently reproduced focused failures. The docs rerun passed six tests, immutability, 94 relative links and 30 ADRs. Those checks do not establish that the required findings exist.
- **Prior art.** Path-filtered `git log --all` and `git ls-tree HEAD` returned no entries for the three deliverables. The target has one base commit and no remote. The only evidence for the upstream and closed-PR searches is the path-specific account in `brief.md:19`.

## Guest checks still owed

Read-only system and session libvirt queries both returned “Operation not permitted”. No host privilege command was run. On the clean Ubuntu 26.04 snapshot, use a password-required disposable account and a real PTY. Record the snapshot, date, locale, effective defaults, package versions and dummy password length only. Observe output only, discard any capture with echoed input, and keep the status separate from the byte stream (`brief.md:15`).

1. In the guest, run `sudo -k`, then `env -u SUDO_PROMPT sudo -v`. Witness a real stock PTY prompt and compare the exact prompt and feedback bytes with `sudo-default`.
2. Run `sudo -k` again, then `SUDO_PROMPT='[nl-shell sudo 0123456789abcdef] password: ' sudo -p '[option] password: ' -v`. Use the same distinct override strings as the capture when comparing bytes. Record which prompt appeared and compare with `sudo-option-over-env` and the precedence claim in `docs/design/adr/0015-sudo-handling-v2.md:29–34`.
3. For each shipped ID, decode the complete output hexdump by offset, recompute SHA-256, compare both recorded digests, and match the selected ranges in order to the replay bytes. Check non-prompt outcomes against status and routing evidence. Assess password and warm-cache observations against `.oss-scanner/threat_model.md:138–146`. Keep #24 open until #13 demonstrates use of the vectors (`brief.md:11`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 24, sudo PTY vectors

**Refuted: the patch does not meet the brief's success criterion.** It adds only the test file. The corpus, the findings document and the capture evidence are absent, and the red→green proof has no green leg.

## Findings

- NEEDS-HUMAN [human] — **The deliverable is missing, and another build round cannot supply it without the guest.** `tests/test_sudo_pty_vectors.py:22` points at `targets/ubuntu-26.04/sudo-pty-vectors.toml`. Neither that file nor `docs/research/sudo-rs-ubuntu-26.04.md` is in `patch.diff` or the target. #13 therefore gets no prompt bytes, and none of the 13 required observations is available. The test's own failure message (`tests/test_sudo_pty_vectors.py:60`) says the bytes must come from the reference guest. The brief says Plan could not reach a guest and that an operator must provide access. Decide whether to provide the disposable 26.04 snapshot or park the bundle. The builder must not fill the gap with invented bytes.
- NEEDS-HUMAN [human] — **The patch cannot be merged as it stands, and its red suite is not an environment fault.** `gate-logs/T3-suite.log` shows `18 failed, 8463 passed, 2 skipped` on the final attempt, and the same 18 failures on the attempt before. Every failure is in the new file, which calls `pytest.fail` when the corpus is absent (`tests/test_sudo_pty_vectors.py:60`). I reproduced 18 failures out of 18 without a corpus. The brief requires that failure, so the test-only patch and a green T3 are incompatible. Skipping or xfailing on a missing corpus would turn T3 green by removing the red leg, and should not be accepted as a fix.
- NEEDS-HUMAN [human] — **C4 is not evidence for this patch.** `gate-logs/C4-verify.log` exits 77 after 0.02 s with "no behavioral production change to revert (test-only or docs-only patch)", so neither leg ran. This contradicts the brief's statement that offline C4 can exercise its red leg without the VM. Once a corpus exists, confirm that C4 treats the TOML as the change to revert. I cannot see the gate script, so I do not know whether it will.

## Limits of the test, for sign-off once a corpus exists

- **A green result will say nothing about whether the observations are real.** I ran the test in my scratch directory against a fabricated corpus: all 13 required cases set to `pty-prompt`, each with `pty_hex = "41"` and an all-zero digest. All 18 tests passed. `problems()` (`tests/test_sudo_pty_vectors.py:76`) also accepts every case except `sudo-default` marked `unavailable`. This matches the brief, which says C4 proves usability and not guest origin, so it is not a builder defect. The digest recomputation, the byte comparison and the two repeated spot checks still have to be done by hand at Check.

## Attempted and not refuted

- **Validator logic:** with a synthetic, well-formed corpus, all 17 breakage cases (`tests/test_sudo_pty_vectors.py:177`) and the completeness test passed. The breakages are therefore detected, not failing only because the file is missing.
- **Malformed input:** a list-valued `id`, a missing `id` and a missing `capture_sha256` were each reported as problems without an exception.
- **Hex and digest checks:** these use `re.fullmatch` (`tests/test_sudo_pty_vectors.py:69`, `:107`), so the usual trailing-newline bypass does not apply.
- **Red leg:** the file collects without a corpus and fails in the test bodies, as the brief asks.

Not checked: any claim about real sudo-rs, `su`, `pkexec` or `doas` behaviour. The bundle contains no captures to check against.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: none.

No attacker-reachable input touched: the diff adds only an offline test for a currently absent corpus file; it changes no nl-shell runtime input path. No security finding.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Arrange access to the pinned disposable guest for capture and independent observation — both libvirt connections were denied, and no guest evidence was supplied to establish what sudo-rs actually emitted (`brief.md:16`, `brief.md:50–52`, `targets/ubuntu-26.04/target.toml:31–33`).
- [ ] T5 Judgment — Confirm the recorded prior-art result against upstream history and closed, unmerged PRs — the brief reports checking all three paths, but the single-commit snapshot cannot independently rule out earlier rejected work (`brief.md:19`).
- [ ] Validation — fitness-to-purpose — Decide whether #13 can rely on the captures only after matching every digest, replay range and outcome and witnessing both cold prompt cases — 0 of 13 required cases could be compared and neither spot check was witnessed (`brief.md:7`, `brief.md:50`).
- [ ] **The deliverable is missing, and another build round cannot supply it without the guest.** `tests/test_sudo_pty_vectors.py:22` points at `targets/ubuntu-26.04/sudo-pty-vectors.toml`. Neither that file nor `docs/research/sudo-rs-ubuntu-26.04.md` is in `patch.diff` or the target. #13 therefore gets no prompt bytes, and none of the 13 required observations is available. The test's own failure message (`tests/test_sudo_pty_vectors.py:60`) says the bytes must come from the reference guest. The brief says Plan could not reach a guest and that an operator must provide access. Decide whether to provide the disposable 26.04 snapshot or park the bundle. The builder must not fill the gap with invented bytes.
- [ ] **The patch cannot be merged as it stands, and its red suite is not an environment fault.** `gate-logs/T3-suite.log` shows `18 failed, 8463 passed, 2 skipped` on the final attempt, and the same 18 failures on the attempt before. Every failure is in the new file, which calls `pytest.fail` when the corpus is absent (`tests/test_sudo_pty_vectors.py:60`). I reproduced 18 failures out of 18 without a corpus. The brief requires that failure, so the test-only patch and a green T3 are incompatible. Skipping or xfailing on a missing corpus would turn T3 green by removing the red leg, and should not be accepted as a fix.
- [ ] **C4 is not evidence for this patch.** `gate-logs/C4-verify.log` exits 77 after 0.02 s with "no behavioral production change to revert (test-only or docs-only patch)", so neither leg ran. This contradicts the brief's statement that offline C4 can exercise its red leg without the VM. Once a corpus exists, confirm that C4 treats the TOML as the change to revert. I cannot see the gate script, so I do not know whether it will.
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix (pytest) unverifiable — no behavioral production change to revert (test-only or docs-only patch)
- [ ] T3 runtime: the whole nl-shell pytest suite on the patched worktree FAILED (gating) — T3 FAIL — nl-shell suite red (pytest exit 1)
- [ ] external dependency: reference VM (C7 slices: sudo, VM tests) — the Do sandbox cannot connect to libvirt, so none of the 13 required cases was captured; the corpus, the findings and manual-validation.md do not exist and the success criterion is unmet
- [ ] **The issue's "Done when" is only half covered, and the brief doesn't say whether the PR closes #24.** The thread says: "**Done when:** the findings are written down and M0.5's prompt detection is tested against them." The brief puts #13's detector out of scope (Scope, Ordering note), which is correct. But it never says the PR must *reference* #24 rather than *close* it. Without that, a `Closes #24` in the PR body would close a research issue whose second condition (detection tested against the findings) depends on #13. The planner should state the closing-keyword policy, or move the remaining half onto #13.
- [ ] **"Complete stable case IDs" can't be checked because the brief never lists the IDs.** The Test file line says to "Assert complete stable case IDs". Required observations 1–4 describe the cases in prose, and several of them can split into many cases: cold/warm on the same PTY and on a second PTY, after invalidation, stock vs modified expiry, su/pkexec terminal vs agent vs unavailable, doas baseline vs separate snapshot. Do will invent both the corpus and the expected ID set, so the C4 test checks the corpus against itself. Check can't spot a dropped case such as "`-p` with a different `SUDO_PROMPT`" unless the brief fixes the required ID list, or at least a minimum enumerated list. Without one, the Falsifiability claim "A required case missing from the capture … fails acceptance" has nothing to compare against.
- [ ] **The corpus schema and byte encoding aren't specified, even though #13 is the named consumer.** The success criterion says "#13 can consume the corpus without inventing strings". However, the brief gives no keys and no byte-encoding rule (TOML basic string with `\u001b`/`\r` escapes, hex, base64?). It also doesn't say how an "explicit outcome" for a non-PTY case is represented, e.g. `outcome = "no-pty-prompt"` vs `"agent"` vs `"unavailable"`. The precedent it mirrors documents its keys inline (`gate-vectors.toml:8-10`). Without a fixed schema, #13 may have to reshape the data, and "round-trippable" has no fixed meaning to test. The brief should require a key/encoding header comment in the TOML, as `gate-vectors.toml` has, and name the outcome vocabulary.
- [ ] **Provenance is self-attested, so the Check-side criterion depends on trust.** Falsifiability says "C4 proves the artifact is usable, not that the guest emitted it. Separately, Check compares decoded fixture bytes … with the dated guest evidence." Do writes both the bytes and the "dated guest evidence" (`docs/research/sudo-rs-ubuntu-26.04.md` or `manual-validation.md`), so the comparison can only find internal inconsistency, not fabrication. If provenance matters (the brief says "unverifiable provenance fails acceptance"), name a concrete artifact. Options include a raw `script(1)`/typescript capture or hexdump per case, a sha256 of it recorded in the TOML, and the guest image/snapshot ID plus `dpkg -l sudo-rs` output. Otherwise "unverifiable provenance" has no test.
- [ ] **There's no rule for when observations contradict facts already shipped in the repo, which risks a hidden second change.** `targets/ubuntu-26.04/target.toml:31-33` pins `[sudo] version = "0.2.13"` as "the version nl-shell's sudo handling was checked against". `docs/design/architecture/08-crosscutting-concepts.md:148` and `docs/plan.md:162` assert "`pwfeedback` on by default", and ADR-0015:29-34 asserts that `-p` overrides `SUDO_PROMPT` and that `doas` is not installed. If the guest's sudo-rs version differs, or an observation contradicts one of these, Do will be tempted to edit target.toml or the ADR or architecture docs "while we're here". The brief only covers the threat model ("record any discrepancy against the observations, not as a silent change to policy"). Extend that rule to target.toml, ADR-0015 (status `Proposed`, line 4) and the architecture docs: findings record the discrepancy and a follow-up issue is filed, with no edits in this bundle. Or explicitly allow the target.toml version bump.
- [ ] **The doas snapshot and the modified-timeout guest go beyond the issue, and "Difficulty: low" understates the work.** The thread asks for the "doas prompt format" and `timestamp_timeout` behaviour. The brief turns these into two extra guest configurations: "a separate snapshot with Ubuntu's doas package" and "expiry with an explicitly recorded short timeout in a separate guest configuration". It also adds second-PTY, invalidation and pkexec-agent variants. These are all defensible, but they make this a multi-snapshot VM characterization that depends on #22's guest (External dependencies), not a "low" data change. The brief also doesn't say which of these cases are *required* for acceptance and which are optional. It uses "if available" for doas, but the expiry and second-PTY cases have no such qualifier. Mark the optional cases explicitly so a missing doas package or graphical agent doesn't block sign-off.
- [ ] **The pwfeedback bytes can leak a credential property.** Required observation 3 asks for "the actual bytes it emits", but asterisk feedback encodes the password length. The brief says to use a throwaway account and never record keystrokes, which is adequate only if the throwaway password is also disposable and unrelated to anything else. State that, or require a fixed known dummy password length documented in the findings, so the corpus doesn't need sanitizing later.
- [ ] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] C5 Causal adequacy — Provide access to the pinned disposable guest for capture and independent checks — both libvirt connections were denied, so the default prompt and conflicting override remain unobserved by Check (`brief.md:16`, `brief.md:50-52`).
- [ ] T5 Judgment — Confirm the prior-art search covers the reviewed base — `brief.md:19` records path checks against merged history and closed-unmerged PRs, but the one-commit copy has no remote or PR records to verify earlier work independently.
- [ ] **The deliverable is missing, so there is no green leg.** `tests/test_sudo_pty_vectors.py:22` points at `targets/ubuntu-26.04/sudo-pty-vectors.toml`, which is absent from both `patch.diff` and the target. `docs/research/sudo-rs-ubuntu-26.04.md`, cited as existing evidence at `tests/test_sudo_pty_vectors.py:5`, is absent too.
- [ ] external dependency: reference VM (C7 slices: sudo, VM tests) — no guest was reachable from the Do sandbox, so none of the 13 required cases was captured; the corpus, the findings and manual-validation.md do not exist and the success criterion is unmet
- [ ] C1 Spec — Resolve which spec and architecture updates belong in the three-file plan. The target-file rule requires both, while the PTY spec delegates sudo prompts to ADR-0015 (`brief.md:14`, `brief.md:58`, `AGENTS.md:69-71`, `docs/design/specs/pty-protocol/v1.md:28-29`).
- [ ] C5 Causal adequacy — Arrange access to the disposable stock guest. Both read-only libvirt connections were denied, so there is no independent observation of the default prompt or override precedence to establish guest origin (`brief.md:16`, `brief.md:50-52`).
- [ ] T5 Judgment — Confirm the reported closed-unmerged PR file search covers all three paths before ruling out rejected work. Local history has no hits, and the bundle contains only the summary of the PR search (`brief.md:19`).
- [ ] None of the three deliverables exists: `targets/ubuntu-26.04/sudo-pty-vectors.toml:1`, `docs/research/sudo-rs-ubuntu-26.04.md:1` and `tests/test_sudo_pty_vectors.py:1` are all absent at `$PDCA_TARGET`. Running `python3 -m pytest -q tests/test_sudo_pty_vectors.py` there gives "file or directory not found". The success criterion is wholly unmet: 0 of 13 required case IDs are shipped, and the prompt strings that `docs/design/adr/0015-sudo-handling-v2.md:81-83` expects from #24 are still missing. Decision needed: confirm whether the builder can reach a disposable Ubuntu 26.04 guest before another rebuild. The brief says Plan could not confirm access and that an operator must provide it. A missing guest is the likely cause of the empty patch, but I cannot confirm that because `build-notes.md` is withheld. If the guest is unreachable, iterating cannot succeed honestly, since the brief forbids substituting prompt strings from documentation.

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
- Iteration delta (if iterating): The guest captures now exist. Read them in this bundle, although the role normally reads only the brief: `captures/` (first run), `captures-repeat/` (independent second run) and `captures-feedback/` (retake of `sudo-pwfeedback`), all under `results/issue_24/`. The bundle is read-only to you. - Write the corpus `targets/ubuntu-26.04/sudo-pty-vectors.toml` and the findings `docs/research/sudo-rs-ubuntu-26.04.md`. Keep the current test. No invented bytes, no skip or xfail. - Sources: use `captures/` for every case except `sudo-pwfeedback`. For that one use only `captures-feedback/`; the other two runs left out the correction and equal `sudo-default`. The three cache cases share the `sudo-cache` capture and its digest. - Outcomes and replay byte ranges: put them, with the digests, in the findings document, since you can't edit `manual-validation.md`. - Record as observed: custom prompts are wrapped, as in `[sudo: OPT: ] Password: `. `-p` wins over `SUDO_PROMPT`. With a configured helper, `-A` printed nothing on the PTY and the helper ran. Without one it failed with a message and exit 1. The warm cache did not prompt; `sudo -k` made it prompt again. In the feedback retake, two Backspaces and Ctrl-U erased the four wrong characters and the password was then accepted. - `pkexec` showed a terminal prompt, then failed with "No session for cookie". Record that and give no cause. Leave its diagnostics (process number, time) out of the replay bytes. - `doas` is not installed. `su` prompted, then failed. - Timeout: `captures/sudo-defaults.txt` sets no `timestamp_timeout` or `pwfeedback`, so built-in defaults apply. Don't state a measured expiry or timestamp scope. - Compared at sign-off: every digest and hexdump matches its file. The first two runs are identical for `sudo-default`, `sudo-option-over-env` and all other cases except `pkexec`, which differs only in a process number and a time. - Guest: VM `nl-shell-26.04`, snapshot `clean`, sudo-rs 0.2.13-0ubuntu1.3, account `sudotest` added to group `sudo`, captured over SSH, dummy password length 11. It was not confirmed whether `openssh-server` was installed for the capture or was already in the snapshot; say so in the findings.
- By / date: Eduard Ralph / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
