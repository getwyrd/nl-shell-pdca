# Result — issue 164 / altscreen-ignore-lone-9b

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The capture filter reads a lone byte `0x9b` (one that is not part of a UTF-8 character) as the 8-bit CSI. UTF-8 terminals decode that byte as U+FFFD and do nothing. So output can fake a reset: capture resumes while the real terminal is still on the alternate screen. On `main`, `_AltScreen` fed `b"\x1b[?1049hS"` then `b"A\x9b?1049lLEAK"` returns `b"LEAK"` with `mode=None`. [Issue #164](https://github.com/getwyrd/nl-shell/issues/164).
- Success criterion: In `tests/test_session_terminal.py`, for each input fed whole and one byte at a time: (1) after `ESC [?1049h`, a `?1049l` introduced by a lone `0x9b` leaves the mode at 1049 and captures nothing, for a `0x9b` after ASCII, after a finished UTF-8 character (`C3 A9 9B`), after `F5` and after `C0`; a following real `ESC [?1049l` then resumes capture. (2) On the main screen a lone `0x9b` before `?47h` does not stop capture, and all its bytes are kept in the capture unchanged. None is held back: `filter(b"A\x9b?47")`, `filter(b"A\x9b?")` and `filter(b"A\x9b")` each return their whole input from that call, before any `flush()`. (3) `C2 9B` (U+009B in UTF-8) still works as CSI for set and reset, also when split between reads. (4) `C3 9B`, `D1 9B` and `E2 80 9B` stay plain text.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: What the alternate-screen capture filter accepts as the 8-bit CSI. In the same patch, correct pty-protocol v1 §6.2 (the spec is a draft, so v1 changes in place) (`docs/design/specs/pty-protocol/v1.md:464-473`), which today requires the lone byte to count ("alone, or as U+009B, C2 9B"), and the module comments that say the same (`src/nl_shell/session_terminal.py:62-70`, `:79-82`). State both costs in §6.2, for a non-UTF-8 terminal that does act on a raw `0x9b`: it can enter the alternate screen without capture stopping, which adds untrusted text to an already untrusted capture; and it can leave a screen entered with `ESC [?47h` by a raw `9B ?47l`, so capture stays paused and later main-screen output is missing from it. Add the UTF-8 assumption to the capture rule in architecture §8.4 (`docs/design/architecture/08-crosscutting-concepts.md:139-141`), which `AGENTS.md` "Docs currency" requires. / out of scope: a reset lost because the mirror queue is full; how `C2 9B` is treated; filtering what is copied to the terminal (#163); any other terminal mode.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (17 of 50 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: unverifiable — security-relevant paths changed without a threat-model update: docs/design/specs/pty-protocol/v1.md src/nl_shell/session
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Issue #164 asks that a lone `0x9b` neither change alternate-screen capture nor delay main-screen text, while genuine CSI sequences still work across reads.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The criteria distinguish premature capture, lost text and delayed bytes, and preserve UTF-8 U+009B across reads (brief.md:7–9, docs/design/specs/pty-protocol/v1.md:466–474). |
| C2 Reproduction (red pre-fix) | PASS | With only production code stashed, the fake reset returned `b'LEAK'` and cleared mode 1049. All three unfinished inputs returned only `b'A'` (tests/test_session_terminal.py:250–266, gate-logs/C4-verify.log:119–120,345–383). |
| C3 Change | PASS | The four affected files stay within capture, tests and documentation. Both legacy-terminal costs are explicit and the mirror check still covers `HIDDEN8` (docs/design/specs/pty-protocol/v1.md:474–478, docs/design/architecture/08-crosscutting-concepts.md:139–143, tests/test_session_terminal.py:205–215). |
| C4 Verification (red→green) | PASS | My rerun went from 17 failures and 33 passes to 50 passes after restoring the fix. The same input kept mode 1049 and returned no bytes until the matching reset (tests/test_session_terminal.py:251–255, gate-logs/C4-verify.log:10–15,402–404). |
| C5 Causal adequacy | PASS | Both complete controls and unfinished prefixes require a valid introducer, eliminating the false transition and the delay at their source. All 63,240 additional single-split cases passed across the three modes (src/nl_shell/session_terminal.py:70–84,111–130). |
| T1 Structure | PASS | Whole and bytewise tests check mode, recovery and exact output. Per-call checks catch buffering that a final flush would conceal (tests/test_session_terminal.py:219–235,242–278). |
| T2 Shape | NEEDS-HUMAN | Decide whether to qualify the threat model’s alternate-screen claim with the UTF-8 assumption. Command output remains untrusted, but raw-C1 terminals can expose alternate-screen text to capture (.oss-scanner/threat_model.md:65–68,528–532, gate-logs/T2-threat-model.log:10). |
| T3 Runtime | PASS | The frozen suite reports 7,810 passes, two skips and five warnings. Local collection stopped at missing `bashwalker`, but the affected PTY suite ran in full (gate-logs/T3-suite.log:120–131, src/nl_shell/gate/rules.py:16, tests/test_session_terminal.py:175–216). |
| T4 Contribution | N/A | The PR description is drafted after Check and the mandatory publish gate audits both artifacts then. The separate docs rerun passed six tests, immutability, 94 links and 30 ADRs (gate-logs/T4-contribution.log:10, gate-logs/host-docs.log:18–23). |
| T5 Judgment | NEEDS-HUMAN | Confirm that reversing the deliberate raw-byte behavior from #102 is consistent with prior decisions. The brief records merged and closed work by source path, but the supplied history has one base commit and no PR refs to independently verify rejected alternatives (brief.md:20, patch.diff:24–30). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether UTF-8 is the right support boundary. A legacy terminal acting on raw CSI can add alternate-screen output to capture or leave later main-screen output missing (docs/design/specs/pty-protocol/v1.md:471–478). |

**Independent runtime evidence**

A real Bash session using ptyprocess 0.7.0 and an openpty pair mirrored `MAIN\x1b[?1049hSA\x9b?1049lLEAK\x1b[?1049lBACK\r\n` and captured only `MAINBACK\n`. The session stayed healthy and dropped no mirror bytes. The host had `legacy_tiocsti=0` and `ptrace_scope=1`. The session used its normal procfs checks (src/nl_shell/session.py:730–762,1148–1179). The PTY shows which bytes reached the terminal. No graphical display was available to observe rendering.

The additional cases covered every possible byte immediately before `9B` except `C2`, every single cut in each stream, both valid CSI forms and all three screen modes. The dedicated tests cover `C2 9B` itself (tests/test_session_terminal.py:227–235,272–278).
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 164, altscreen-ignore-lone-9b

I could not refute the fix. There are no `[impl]` findings and one item for the human.

- NEEDS-HUMAN [human] — `docs/design/specs/pty-protocol/v1.md:471-478`: gate T2 is `unverifiable` because the patch adds a trust assumption (the real terminal decodes UTF-8) without touching `.oss-scanner/threat_model.md`. The two costs on a non-UTF-8 terminal are recorded only in §6.2: `9B ?47h` enters the alternate screen with capture still on, and `9B ?47l` leaves one with capture still paused. Decide whether they also belong in the threat model. My view: not required for this patch, because it adds no input, moves no trust boundary, and the text that gets in is already untrusted.
- Attempted to refute the evidence; could not. I ran `tests/test_session_terminal.py` myself. With the fix, 50 passed. With only `src/nl_shell/session_terminal.py` put back to its pre-fix version, 17 failed and 33 passed, the same counts as `gate-logs/C4-verify.log`. The new unit tests call the production `_AltScreen` (`tests/test_session_terminal.py:238-278`), and the changed end-to-end test also goes red. The brief's repro returns `b"LEAK"` with `mode=None` before the fix, and `b""` with mode 1049 after it.
- Attempted to find a breaking input; could not. I fed 200,000 random sequences to `_AltScreen` (`src/nl_shell/session_terminal.py:97-134`), mixing real and lone CSIs, unfinished UTF-8 lead bytes, `F5`, `C2` and partial sequences. I compared the final mode with a check that first decodes the bytes as UTF-8 with replacement, and compared whole input with randomly split input. There were 0 mismatches in mode or captured bytes. The pre-fix filter got the mode wrong on 23,452 of the same inputs, so the comparison can detect this defect. It uses Python's decoder as the model of a terminal; I did not test real terminal emulators.
- Attempted to refute the removal of the look-back code (`src/nl_shell/session_terminal.py:70-75`); could not. The claim that `C2 9B` is U+009B whatever precedes it held in the same run, including after unfinished `E2`, `E2 80` and `F0 9F 98`. No reference to `_c1_csi_at` or `_before` is left in `src` or `tests`.
- Attempted to find a scope or docs gap; could not. Only the two expectations the brief names were changed, §6.2 states both costs, and architecture §8.4 (`docs/design/architecture/08-crosscutting-concepts.md:141-143`) has the UTF-8 assumption. A search of `src` and `docs` found no remaining text that says a lone `0x9b` counts as CSI.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: command stdout/stderr bytes, which a text-only attacker can supply through files or command output.

No finding. Command output reaches the alternate-screen capture filter at `src/nl_shell/session_terminal.py:71-130`; I checked lone `0x9b`, UTF-8 `C2 9B`, malformed prefixes, and whole versus split reads. The patch's tests cover those attacker-controlled cases, and the frozen C4/T3 gate evidence passes. The documented non-UTF-8 terminal behavior does not add a finding under this patch's stated UTF-8 assumption.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T2 Shape — Decide whether to qualify the threat model’s alternate-screen claim with the UTF-8 assumption. Command output remains untrusted, but raw-C1 terminals can expose alternate-screen text to capture (.oss-scanner/threat_model.md:65–68,528–532, gate-logs/T2-threat-model.log:10).
- [ ] T5 Judgment — Confirm that reversing the deliberate raw-byte behavior from #102 is consistent with prior decisions. The brief records merged and closed work by source path, but the supplied history has one base commit and no PR refs to independently verify rejected alternatives (brief.md:20, patch.diff:24–30).
- [ ] Validation — fitness-to-purpose — Decide whether UTF-8 is the right support boundary. A legacy terminal acting on raw CSI can add alternate-screen output to capture or leave later main-screen output missing (docs/design/specs/pty-protocol/v1.md:471–478).
- [ ] `docs/design/specs/pty-protocol/v1.md:471-478`: gate T2 is `unverifiable` because the patch adds a trust assumption (the real terminal decodes UTF-8) without touching `.oss-scanner/threat_model.md`. The two costs on a non-UTF-8 terminal are recorded only in §6.2: `9B ?47h` enters the alternate screen with capture still on, and `9B ?47l` leaves one with capture still paused. Decide whether they also belong in the threat model. My view: not required for this patch, because it adds no input, moves no trust boundary, and the text that gets in is already untrusted.
- [ ] T2 security-relevant change also updates the threat model unverifiable — security-relevant paths changed without a threat-model update: docs/design/specs/pty-protocol/v1.md src/nl_shell/session
- [ ] Narrow the invariant in `brief.md:9` to which bytes can change `_AltScreen.mode`. The real terminal can still disagree. `src/nl_shell/session.py:523-527` passes the full input to capture even when the mirror drops a reset for lack of queue space (`src/nl_shell/session_terminal.py:363-367`). The test terminal only records bytes (`tests/test_session_terminal.py:59-78`).
- [ ] `brief.md:7` tests completed sequences and can miss a fix that leaves raw CSI prefixes buffered. On main, `filter(b"A\x9b?47")` returns only `b"A"`. If input is forwarded before the next read, the held bytes disappear from capture (`src/nl_shell/session_terminal.py:158-168,425-434`). Require this main-screen call to return the entire input before `flush()`.
- [ ] `brief.md:15` says the non-UTF-8 tradeoff “only adds more untrusted text.” A raw-C1 terminal can also enter mode 47 via `ESC [?47h` and exit via raw `9B ?47l`. Ignoring that reset leaves capture paused and loses subsequent main-screen output (`src/nl_shell/session_terminal.py:149-164`). Document both consequences in §6.2.
- [ ] `brief.md:15` omits the architecture update required alongside a PTY spec change by `AGENTS.md:69-71`. Include the UTF-8 assumption in the existing capture rule at `docs/design/architecture/08-crosscutting-concepts.md:139-141`.
- [ ] `brief.md:23` asserts M0, but the only triage comment says “Milestone left for the maintainer.” `notes.json` supplies no milestone field. Cite a confirmed assignment or mark M0 unverified, since target `AGENTS.md:19-21` requires an issue on the open milestone.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — T2 Shape — Decide whether to qualify the threat model’s alternate-screen claim with the UTF-8 assumption. Command output remains untrusted, but raw-C1 terminals can expose alternate-screen text to capture (.oss-scanner/threat_model.md:65–68,528–532, gate-logs/T2-threat-model.log:10).. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
