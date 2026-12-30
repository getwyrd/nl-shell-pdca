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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (18 of 18 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: unverifiable — security-relevant paths changed without a threat-model update: targets/ubuntu-26.04/sudo-pty-vectors.toml — decide at si
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review #24’s Ubuntu 26.04 privilege-prompt corpus and offline tests as replay input for #13’s password-prompt detector.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The 13 required cases distinguish prompt bytes, helper routing and silence. The latest instructions limit cache evidence to observed behavior and leave detector integration to #13 (`brief.md:32-44`, `brief.md:78-85`, `docs/design/adr/0015-sudo-handling-v2.md:80-83`). |
| C2 Reproduction (red pre-fix) | PASS | With the production changes stashed and the test retained, all 18 tests collected and failed inside the loader on the missing corpus (`tests/test_sudo_pty_vectors.py:58-63`, `gate-logs/C4-verify.log:72-74`). |
| C3 Change | NEEDS-HUMAN | Confirm merged and closed-unmerged prior work for the additional architecture path — the brief records both searches for the three new paths only, and the disposable copy has one base commit and no remote (`brief.md:19`, `docs/design/architecture/05-building-block-view.md:68-70`). |
| C4 Verification (red→green) | PASS | After stash pop the same 18 tests passed, including rejection of malformed hex and incompatible outcomes. I also confirmed that deleting any one of the 13 required IDs fails validation (`tests/test_sudo_pty_vectors.py:89-120`, `tests/test_sudo_pty_vectors.py:155-182`, `gate-logs/C4-verify.log:10-18`). |
| C5 Causal adequacy | PASS | The missing replay data explains the red result. Decoding now distinguishes the wrapped session prompt, option precedence, correction erases and a silent warm cache without adding a runtime guard (`targets/ubuntu-26.04/sudo-pty-vectors.toml:35-54`, `targets/ubuntu-26.04/sudo-pty-vectors.toml:68-94`). |
| T1 Structure | PASS | The test reads the target file inside the test run and uses an independent ID list. It needs no live privilege command or VM exemption (`tests/test_sudo_pty_vectors.py:21-63`, `tests/conftest.py:67-74`). |
| T2 Shape | NEEDS-HUMAN | Confirm at sign-off that the threat model can stand unchanged — the path check flagged the TOML, but only the test reads it and the existing password and cache rules still apply (`gate-logs/T2-threat-model.log:10`, `src/nl_shell/targets.py:4-6`, `.oss-scanner/threat_model.md:138-146`). |
| T3 Runtime | PASS | The frozen run reports 8,481 passed, 2 skipped and 5 warnings. My full-suite rerun stopped at collection because this environment lacks the pinned bashwalker dependency (`gate-logs/T3-suite.log:129-140`, `pyproject.toml:20`). |
| T4 Contribution | N/A | The PR description is drafted after Check and the contribution audit runs at publish. I separately reproduced the six passing docs tests, immutability check, 95 valid links and 30 clean ADR entries (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18-23`). |
| T5 Judgment | NEEDS-HUMAN | Reconcile the original hexdumps and witness the two stock cases before relying on guest provenance — the captures were absent here and libvirt was inaccessible. Resolve the echoed identity choice against the no-echo requirement (`brief.md:15-16`, `brief.md:50`, `docs/research/sudo-rs-ubuntu-26.04.md:120-121`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the observed prompts and single-PTY cache sequence suffice for #13 given unmeasured expiry and scope. Keep #24 open until detector tests consume the vectors (`brief.md:11`, `brief.md:83`, `docs/research/sudo-rs-ubuntu-26.04.md:68-71`). |

### Evidence for sign-off

All 13 outcomes, digest references and replay lengths agree across the TOML and the findings (`docs/research/sudo-rs-ubuntu-26.04.md:27-39`, `docs/research/sudo-rs-ubuntu-26.04.md:80-92`). The following checks establish internal consistency only.

- SHA-256 matched directly for the five whole replays (default, environment, option, conflicting overrides and corrected feedback) and both documented empty outputs (configured askpass and absent doas).
- Reconstructing the documented diagnostic lines and cache markers with CRLF reproduced the digests for unconfigured askpass, su and the three shared cache entries. The 219-byte cache sequence placed both 77-byte prompts at the reported offsets, 0x09 and 0x86.
- The pkexec replay decodes to `Password: ` followed by CRLF. Its 674-byte source and the 12-byte slice at 0x127 remain unverified. The replay excludes the echoed `2`, which the findings identify as an account selection (`docs/research/sudo-rs-ubuntu-26.04.md:91-100`).

### Guest checks still owed

The supplied workspace contained neither the capture directories nor `manual-validation.md`. The system libvirt socket refused access and the session connection could not acquire its lock. The prior comparison in `brief.md:84` is the only supplied account of the repeat.

1. In the evidence bundle, decode each offset hexdump, hash the full output and compare the selected ranges and statuses with the findings. Use the feedback retake and the single shared cache file. Check the helper invocation signal and doas package result separately from their empty output.
2. On the disposable `nl-shell-26.04` clean guest as `sudotest`, use an output-only PTY with the 11-character disposable password. Run `sudo -k` before each separate capture. Run `env -u SUDO_PROMPT sudo true` and then, after resetting, `SUDO_PROMPT='ENV: ' sudo -p 'OPT: ' true`. Expect exit 0 and respectively 77 and 70 bytes, with the second prompt showing only the wrapped option. Compare every byte with `targets/ubuntu-26.04/sudo-pty-vectors.toml:29-33` and `targets/ubuntu-26.04/sudo-pty-vectors.toml:49-54`. Discard and repeat any capture that echoes input.
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 24

**Verdict: could not refute the corpus.** One evidence check needs the captures, which I was not given. The other points are advisory and do not call for a rebuild.

## Needs a human

- NEEDS-HUMAN [human] — `targets/ubuntu-26.04/sudo-pty-vectors.toml:105-108`, `:58-60`, `:112-114`: three cases cannot be confirmed from the patch, and no gate checks them.
  - `pkexec-baseline`: the 674-byte capture is not reconstructable from the corpus and findings. Confirm that `captures/pkexec-baseline.out` has the stated digest and holds `50617373776f72643a200d0a` at offset `0x127`.
  - `sudo-askpass-configured` and `doas-baseline`: both carry the digest of zero bytes, which says nothing about the outcome. Confirm that the helper-run signal and the `dpkg-query` absence are in the bundle evidence.
  - The sign-off notes say the digests and hexdumps match their files, but that comparison predates this corpus and its chosen byte range.

## Advisory, no action required to accept

- `tests/test_sudo_pty_vectors.py:76-121`: C4 and T3 green say nothing about whether the bytes are right. I changed the parsed corpus in memory and `problems()` returned `[]` each time:
  - `sudo-default` bytes replaced with `[sudo] password for me: `
  - `sudo-env` bytes replaced with `X`
  - `su-baseline` bytes replaced with `id\r\n`
  - every case except `sudo-default` set to `unavailable`

  The brief says C4 proves usability, not origin, and sign-off said to keep the current test, so this is not a contract breach. A cheap later improvement: for the five nonempty whole-capture cases, assert that the SHA-256 of `pty_hex` equals `capture_sha256`.
- `gate-logs/C4-verify.log`: "18 of 18 failed" is one signal, not 18. Every red failure is the same missing-file message from `load_corpus()`. That is the red leg the brief asked for. The 17 breakage cases show their value only in the green leg.
- `docs/research/sudo-rs-ubuntu-26.04.md:51-61`: the quoted `pkexec` text appears to leave out control bytes without saying so. As printed, with CRLF line ends, the text before `Password: ` is 284 bytes, but the stated offset `0x127` is 295. The missing 11 bytes would fit a colour sequence and its reset (`ESC[1;31m` and `ESC[0m`); that is my inference, not something I saw in the capture. The replay bytes are unaffected. A note such as "colour codes omitted" would settle it if the capture confirms it.
- T2 is `unverifiable`: I found no threat-model change that this patch needs. The file is read only by its test and moves no trust boundary. The findings leave the wrapped-prompt mismatch with ADR-0015 as a follow-up, as the brief requires.

## Attempted and could not refute

- **Digests against bytes:** I recomputed 12 of the 13 case digests from the corpus and findings alone.
  - The five nonempty whole-capture cases and the two empty captures match directly.
  - `sudo-cache` (three cases, 219 bytes), `su-baseline` (40) and `sudo-askpass-unconfigured` (52) match once the documented marker, exit and diagnostic lines are added. This also confirms the cache offsets `0x09` and `0x86`, and that the warm run wrote nothing.
  - This rules out transcription errors in those cases. It does not prove guest origin.
- **Red to green:** I re-ran the new test file with the patch: 18 passed. I did not re-run the red leg; the frozen C4 log shows 18 body failures and no collection errors.
- **Password exposure:** the reconstructed captures contain only `*` and erase sequences where the password was typed. I could not check the `pkexec` capture for this.
- **Document comparisons:** the cited lines I checked in ADR-0015, `06-runtime-view.md`, `08-crosscutting-concepts.md`, `docs/plan.md`, `target.toml` and the threat model exist and say what the findings claim.
- **Docs currency:** `docs/design/architecture/05-building-block-view.md:68-70` is updated in the same patch, and the T3 suite, which includes the architecture tests, is green.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: none.

no attacker-reachable input touched — the diff adds fixed guest-capture data, documentation, and an offline corpus test; no runtime path consumes the new corpus or changes handling of live shell output.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C3 Change — Confirm merged and closed-unmerged prior work for the additional architecture path — the brief records both searches for the three new paths only, and the disposable copy has one base commit and no remote (`brief.md:19`, `docs/design/architecture/05-building-block-view.md:68-70`).
- [x] T2 Shape — Confirm at sign-off that the threat model can stand unchanged — the path check flagged the TOML, but only the test reads it and the existing password and cache rules still apply (`gate-logs/T2-threat-model.log:10`, `src/nl_shell/targets.py:4-6`, `.oss-scanner/threat_model.md:138-146`).
- [x] T5 Judgment — Reconcile the original hexdumps and witness the two stock cases before relying on guest provenance — the captures were absent here and libvirt was inaccessible. Resolve the echoed identity choice against the no-echo requirement (`brief.md:15-16`, `brief.md:50`, `docs/research/sudo-rs-ubuntu-26.04.md:120-121`).
- [x] Validation — fitness-to-purpose — Decide whether the observed prompts and single-PTY cache sequence suffice for #13 given unmeasured expiry and scope. Keep #24 open until detector tests consume the vectors (`brief.md:11`, `brief.md:83`, `docs/research/sudo-rs-ubuntu-26.04.md:68-71`).
- [x] `targets/ubuntu-26.04/sudo-pty-vectors.toml:105-108`, `:58-60`, `:112-114`: three cases cannot be confirmed from the patch, and no gate checks them.
- [x] T2 security-relevant change also updates the threat model unverifiable — security-relevant paths changed without a threat-model update: targets/ubuntu-26.04/sudo-pty-vectors.toml — decide at si
- [x] **The issue's "Done when" is only half covered, and the brief doesn't say whether the PR closes #24.** The thread says: "**Done when:** the findings are written down and M0.5's prompt detection is tested against them." The brief puts #13's detector out of scope (Scope, Ordering note), which is correct. But it never says the PR must *reference* #24 rather than *close* it. Without that, a `Closes #24` in the PR body would close a research issue whose second condition (detection tested against the findings) depends on #13. The planner should state the closing-keyword policy, or move the remaining half onto #13.
- [x] **"Complete stable case IDs" can't be checked because the brief never lists the IDs.** The Test file line says to "Assert complete stable case IDs". Required observations 1–4 describe the cases in prose, and several of them can split into many cases: cold/warm on the same PTY and on a second PTY, after invalidation, stock vs modified expiry, su/pkexec terminal vs agent vs unavailable, doas baseline vs separate snapshot. Do will invent both the corpus and the expected ID set, so the C4 test checks the corpus against itself. Check can't spot a dropped case such as "`-p` with a different `SUDO_PROMPT`" unless the brief fixes the required ID list, or at least a minimum enumerated list. Without one, the Falsifiability claim "A required case missing from the capture … fails acceptance" has nothing to compare against.
- [x] **The corpus schema and byte encoding aren't specified, even though #13 is the named consumer.** The success criterion says "#13 can consume the corpus without inventing strings". However, the brief gives no keys and no byte-encoding rule (TOML basic string with `\u001b`/`\r` escapes, hex, base64?). It also doesn't say how an "explicit outcome" for a non-PTY case is represented, e.g. `outcome = "no-pty-prompt"` vs `"agent"` vs `"unavailable"`. The precedent it mirrors documents its keys inline (`gate-vectors.toml:8-10`). Without a fixed schema, #13 may have to reshape the data, and "round-trippable" has no fixed meaning to test. The brief should require a key/encoding header comment in the TOML, as `gate-vectors.toml` has, and name the outcome vocabulary.
- [x] **Provenance is self-attested, so the Check-side criterion depends on trust.** Falsifiability says "C4 proves the artifact is usable, not that the guest emitted it. Separately, Check compares decoded fixture bytes … with the dated guest evidence." Do writes both the bytes and the "dated guest evidence" (`docs/research/sudo-rs-ubuntu-26.04.md` or `manual-validation.md`), so the comparison can only find internal inconsistency, not fabrication. If provenance matters (the brief says "unverifiable provenance fails acceptance"), name a concrete artifact. Options include a raw `script(1)`/typescript capture or hexdump per case, a sha256 of it recorded in the TOML, and the guest image/snapshot ID plus `dpkg -l sudo-rs` output. Otherwise "unverifiable provenance" has no test.
- [x] **There's no rule for when observations contradict facts already shipped in the repo, which risks a hidden second change.** `targets/ubuntu-26.04/target.toml:31-33` pins `[sudo] version = "0.2.13"` as "the version nl-shell's sudo handling was checked against". `docs/design/architecture/08-crosscutting-concepts.md:148` and `docs/plan.md:162` assert "`pwfeedback` on by default", and ADR-0015:29-34 asserts that `-p` overrides `SUDO_PROMPT` and that `doas` is not installed. If the guest's sudo-rs version differs, or an observation contradicts one of these, Do will be tempted to edit target.toml or the ADR or architecture docs "while we're here". The brief only covers the threat model ("record any discrepancy against the observations, not as a silent change to policy"). Extend that rule to target.toml, ADR-0015 (status `Proposed`, line 4) and the architecture docs: findings record the discrepancy and a follow-up issue is filed, with no edits in this bundle. Or explicitly allow the target.toml version bump.
- [x] **The doas snapshot and the modified-timeout guest go beyond the issue, and "Difficulty: low" understates the work.** The thread asks for the "doas prompt format" and `timestamp_timeout` behaviour. The brief turns these into two extra guest configurations: "a separate snapshot with Ubuntu's doas package" and "expiry with an explicitly recorded short timeout in a separate guest configuration". It also adds second-PTY, invalidation and pkexec-agent variants. These are all defensible, but they make this a multi-snapshot VM characterization that depends on #22's guest (External dependencies), not a "low" data change. The brief also doesn't say which of these cases are *required* for acceptance and which are optional. It uses "if available" for doas, but the expiry and second-PTY cases have no such qualifier. Mark the optional cases explicitly so a missing doas package or graphical agent doesn't block sign-off.
- [x] **The pwfeedback bytes can leak a credential property.** Required observation 3 asks for "the actual bytes it emits", but asterisk feedback encodes the password length. The brief says to use a throwaway account and never record keystrokes, which is adequate only if the throwaway password is also disposable and unrelated to anything else. State that, or require a fixed known dummy password length documented in the findings, so the corpus doesn't need sanitizing later.
- [x] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C5 Causal adequacy — Provide access to the pinned disposable guest for capture and independent checks — both libvirt connections were denied, so the default prompt and conflicting override remain unobserved by Check (`brief.md:16`, `brief.md:50-52`).
- [x] T5 Judgment — Confirm the prior-art search covers the reviewed base — `brief.md:19` records path checks against merged history and closed-unmerged PRs, but the one-commit copy has no remote or PR records to verify earlier work independently.
- [x] **The deliverable is missing, so there is no green leg.** `tests/test_sudo_pty_vectors.py:22` points at `targets/ubuntu-26.04/sudo-pty-vectors.toml`, which is absent from both `patch.diff` and the target. `docs/research/sudo-rs-ubuntu-26.04.md`, cited as existing evidence at `tests/test_sudo_pty_vectors.py:5`, is absent too.
- [x] external dependency: reference VM (C7 slices: sudo, VM tests) — no guest was reachable from the Do sandbox, so none of the 13 required cases was captured; the corpus, the findings and manual-validation.md do not exist and the success criterion is unmet
- [x] C1 Spec — Resolve which spec and architecture updates belong in the three-file plan. The target-file rule requires both, while the PTY spec delegates sudo prompts to ADR-0015 (`brief.md:14`, `brief.md:58`, `AGENTS.md:69-71`, `docs/design/specs/pty-protocol/v1.md:28-29`).
- [x] C5 Causal adequacy — Arrange access to the disposable stock guest. Both read-only libvirt connections were denied, so there is no independent observation of the default prompt or override precedence to establish guest origin (`brief.md:16`, `brief.md:50-52`).
- [x] T5 Judgment — Confirm the reported closed-unmerged PR file search covers all three paths before ruling out rejected work. Local history has no hits, and the bundle contains only the summary of the PR search (`brief.md:19`).
- [x] None of the three deliverables exists: `targets/ubuntu-26.04/sudo-pty-vectors.toml:1`, `docs/research/sudo-rs-ubuntu-26.04.md:1` and `tests/test_sudo_pty_vectors.py:1` are all absent at `$PDCA_TARGET`. Running `python3 -m pytest -q tests/test_sudo_pty_vectors.py` there gives "file or directory not found". The success criterion is wholly unmet: 0 of 13 required case IDs are shipped, and the prompt strings that `docs/design/adr/0015-sudo-handling-v2.md:81-83` expects from #24 are still missing. Decision needed: confirm whether the builder can reach a disposable Ubuntu 26.04 guest before another rebuild. The brief says Plan could not confirm access and that an operator must provide it. A missing guest is the likely cause of the empty patch, but I cannot confirm that because `build-notes.md` is withheld. If the guest is unreachable, iterating cannot succeed honestly, since the brief forbids substituting prompt strings from documentation.
- [x] external dependency: reference VM (C7 slices: sudo, VM tests) — the Do sandbox cannot connect to libvirt, so none of the 13 required cases was captured; the corpus, the findings and manual-validation.md do not exist and the success criterion is unmet
- [x] same-wave conflict: issue_24's change conflicts with issue_198's, accepted in its own wave, in docs/design/architecture/05-building-block-view.md — not accepted, so it is not published. Either declare `Conflicts with: 198` in its brief and iterate-plan it (`pdca signoff 24 --iterate-plan`, or in its sign-off session): the next `pdca flow` run re-plans it, so start that run once issue_198's change is on your base; or tick this row and accept it again to publish it anyway, and the fold holds one of them out of its line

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
- By / date: Eduard Ralph / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up for #13: sudo-rs wraps a custom prompt as `[sudo: <value>] Password: `; ADR-0015 (`:41-48`) and the runtime view (`06-runtime-view.md:45-46`) describe it as printed unchanged. Correct them before the detector is built.
- Follow-up for #13: prompt-line removal must cover sudo-rs's backspace-space-backspace erase sequences, not only the asterisks (ADR-0015 `:52-55`, `06-runtime-view.md:50-51`).
- Docs fix: the quoted `pkexec` text in `docs/research/sudo-rs-ubuntu-26.04.md` leaves out 11 bytes of colour codes without saying so; add a note.
