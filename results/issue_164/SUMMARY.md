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
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/pty-protocol/v1.md src/nl_shell/session_
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review #164 — prevent a lone `0x9b` from starting or ending alternate-screen capture suppression on UTF-8 terminals while preserving encoded CSI across reads.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The criteria distinguish a false reset, a false set and delayed main-screen bytes, with positive controls for encoded CSI and a matching reset (`brief.md:7–9`, `docs/design/specs/pty-protocol/v1.md:466–478`). |
| C2 Reproduction (red pre-fix) | PASS | With production stashed, the exact replay returned `b'LEAK'` and cleared mode 1049. All three incomplete inputs returned only `b'A'` (`brief.md:16`, `tests/test_session_terminal.py:252–269`). |
| C3 Change | PASS | The five changed paths match the capture rule, its tests and the requested documentation, including the prior threat-model finding. Mirroring and queue handling stay outside the change (`brief.md:15,43`, `patch.diff:1,31,46,69,170`). |
| C4 Verification (red→green) | PASS | I reran the same 50 tests with production stashed and restored. The 17 failures and 33 passes became 50 passes. The replay stayed in mode 1049 until the real reset returned `BACK` (`gate-logs/C4-verify.log:10–15,385–404`, `tests/test_session_terminal.py:250–255`). |
| C5 Causal adequacy | PASS | Both complete controls and buffered prefixes require a valid introducer. A lone byte can neither change mode nor delay output, and a split `C2 9B` still works. No capability probe is involved (`src/nl_shell/session_terminal.py:70–84,111–130`). |
| T1 Structure | PASS | Only the filter calls the simplified tail helper, no removed helper remains in use, and pending input retains its 4,096-byte bound (`src/nl_shell/session_terminal.py:76–84,124–134`). |
| T2 Shape | PASS | The threat model now limits the capture claim to UTF-8 and records both raw-C1 outcomes. Extra captured text remains untrusted, consistent with the spec and architecture (`.oss-scanner/threat_model.md:65–68,504–510,535–539`, `docs/design/architecture/08-crosscutting-concepts.md:139–143`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen full suite reports 7,810 passed, 2 skipped and 5 warnings. Local suite collection lacked `bashwalker`, but the real Bash/PTY terminal tests ran successfully here (`gate-logs/T3-suite.log:120–131`, `src/nl_shell/gate/rules.py:16`, `tests/test_session_terminal.py:175–216`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution audit runs at publish. The separate host docs checks passed on rerun (`gate-logs/T4-contribution.log:8–10`, `gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether to accept the recorded prior-art check — the brief reports deliberate earlier behavior in #102 and no closed unmerged PR touching the source path, but the single-commit snapshot cannot independently establish whether earlier work rejected this tradeoff (`brief.md:20`, `src/nl_shell/session_terminal.py:62–74`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the UTF-8 assumption fits supported terminals — a terminal acting on raw C1 can expose alternate-screen text to capture or leave later main-screen output missing (`docs/design/specs/pty-protocol/v1.md:471–478`). |

### Independent checks

- The restored target matched `patch.diff` byte for byte. I checked every byte immediately before `9B` for set and reset of modes 47, 1047 and 1049, splitting each input at every boundary. All 17,408 checks passed. Only `C2` made that byte a CSI. The tests also check immediate return before flushing and continued mirroring of `HIDDEN8` (`tests/test_session_terminal.py:205–215,263–278`).
- The host had `ptyprocess` 0.7.0, readable child Bash `/proc/<pid>/syscall`, `legacy_tiocsti=0` and `ptrace_scope=1`. The PTY test completed without session degradation (`brief.md:17`, `src/nl_shell/session.py:625–634`, `tests/test_session_terminal.py:216`).
- All six docs checker tests passed, immutability passed, 94 relative links had no breaks and 30 ADRs had no index problems (`gate-logs/host-docs.log:18–23`).
- Path history for all five files returned only the synthetic base `19497dc` for `91ff99f`. Neither historical object named in `brief.md:20` was present, and the snapshot has no remote or PR records.

### Terminal check for sign-off

The PTY stand-in records bytes (`tests/test_session_terminal.py:3–6`). GTK could not open a display here, and the sandbox denied the offscreen display socket. In Bash on a supported UTF-8 terminal, run the following. During the pause, the alternate screen should still show `LEAK`. After the real reset, the original screen should show `MAIN` and `BACK` without `LEAK`. The patched filter captured only `BACK` after entering the alternate screen.

```bash
printf 'MAIN\n\033[?1049hSA\233?1049lLEAK\n'
sleep 2
printf '\033[?1049lBACK\n'
```

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 164 / altscreen-ignore-lone-9b

**Verdict: I tried to refute the red→green evidence and the fix, and could not. No NEEDS-HUMAN findings.**

- **Evidence: not refuted.** I re-ran `tests/test_session_terminal.py` myself. With the pre-fix `src/nl_shell/session_terminal.py` in a scratch copy, 17 failed and 33 passed. With the patch, 50 passed. This matches `gate-logs/C4-verify.log`. The red failures in the log that I read are assertion failures on the defect, not import errors. The tests call the production `_AltScreen` (`tests/test_session_terminal.py:243-278`), and the `HIDDEN8` case goes through a real `Session.run` (`tests/test_session_terminal.py:189`, `:206`). I did not re-run the full suite; for that I rely on `gate-logs/T3-suite.log`.
- **Recogniser: not refuted.** I compared `_AltScreen` (`src/nl_shell/session_terminal.py:71-81`, `:96-130`) with an independent model: decode as UTF-8 with replacement, then parse `ESC [` and U+009B. Over 300,000 random inputs there were no mismatches in the final mode, and none between whole and split captures (reads of 1 to 3 bytes). The inputs mixed lone `9B`, `C2 9B`, cut-off 2-, 3- and 4-byte characters, `F5`, `C0`, cut-off `ESC [` and mode lists. In particular, `C2 9B` after a cut-off lead byte (`E2 C2 9B`) counts as CSI in both. This model is Python's decoder, not a real terminal.
- **Test strength: not refuted.** Fixing only the main pattern and leaving the lone `9B` in the hold-back pattern would still fail `tests/test_session_terminal.py:263-269`. The two changed expectations (`:206`, `:228`) are the two that the brief allows.
- **Note, no action asked: output may be able to break the UTF-8 assumption itself.** `ESC % @` asks a terminal to leave UTF-8 mode, and the mirror is unfiltered. `_AltScreen().filter(b"\x1b%@\x9b?1049hALT\x9b?1049l")` returns the whole input with `mode=None`, so on a terminal that honours the switch, `ALT` is drawn on the alternate screen and captured. I confirmed the filter result, but did not test a real terminal. The effect is the first cost already stated at `docs/design/specs/pty-protocol/v1.md:474-476`, and filtering the mirror is #163, which the brief puts out of scope. It may be worth adding as a case to #163.
- **Docs: not refuted.** The spec (`docs/design/specs/pty-protocol/v1.md:470-478`), architecture §8.4 (`docs/design/architecture/08-crosscutting-concepts.md:141-143`), the threat model (`.oss-scanner/threat_model.md:504-510`, `:538-540`) and the module comment (`src/nl_shell/session_terminal.py:62-70`) agree with the code. The threat-model qualification that iteration 1 asked for is there. A search of the tree found no remaining text that says a lone `0x9b` counts as CSI.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable input touched: command output (stdout/stderr bytes, which a text-only attacker can supply through files or program output).

No findings. Command output reaches the alternate-screen capture filter at `src/nl_shell/session_terminal.py:71-84,106-134`. Checked lone `0x9b`, UTF-8 `C2 9B`, split sequences, and capture resumption against the changed tests at `tests/test_session_terminal.py:219-278`; the frozen C4 evidence shows those tests fail before the fix and pass after it, and T3 reports the full suite passing.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Decide whether to accept the recorded prior-art check — the brief reports deliberate earlier behavior in #102 and no closed unmerged PR touching the source path, but the single-commit snapshot cannot independently establish whether earlier work rejected this tradeoff (`brief.md:20`, `src/nl_shell/session_terminal.py:62–74`).
- [x] Validation — fitness-to-purpose — Confirm the UTF-8 assumption fits supported terminals — a terminal acting on raw C1 can expose alternate-screen text to capture or leave later main-screen output missing (`docs/design/specs/pty-protocol/v1.md:471–478`).
- [x] Narrow the invariant in `brief.md:9` to which bytes can change `_AltScreen.mode`. The real terminal can still disagree. `src/nl_shell/session.py:523-527` passes the full input to capture even when the mirror drops a reset for lack of queue space (`src/nl_shell/session_terminal.py:363-367`). The test terminal only records bytes (`tests/test_session_terminal.py:59-78`).
- [x] `brief.md:7` tests completed sequences and can miss a fix that leaves raw CSI prefixes buffered. On main, `filter(b"A\x9b?47")` returns only `b"A"`. If input is forwarded before the next read, the held bytes disappear from capture (`src/nl_shell/session_terminal.py:158-168,425-434`). Require this main-screen call to return the entire input before `flush()`.
- [x] `brief.md:15` says the non-UTF-8 tradeoff “only adds more untrusted text.” A raw-C1 terminal can also enter mode 47 via `ESC [?47h` and exit via raw `9B ?47l`. Ignoring that reset leaves capture paused and loses subsequent main-screen output (`src/nl_shell/session_terminal.py:149-164`). Document both consequences in §6.2.
- [x] `brief.md:15` omits the architecture update required alongside a PTY spec change by `AGENTS.md:69-71`. Include the UTF-8 assumption in the existing capture rule at `docs/design/architecture/08-crosscutting-concepts.md:139-141`.
- [x] `brief.md:23` asserts M0, but the only triage comment says “Milestone left for the maintainer.” `notes.json` supplies no milestone field. Cite a confirmed assignment or mark M0 unverified, since target `AGENTS.md:19-21` requires an issue on the open milestone.
- [x] T5 Judgment — Confirm that reversing the deliberate raw-byte behavior from #102 is consistent with prior decisions. The brief records merged and closed work by source path, but the supplied history has one base commit and no PR refs to independently verify rejected alternatives (brief.md:20, patch.diff:24–30).
- [x] `docs/design/specs/pty-protocol/v1.md:471-478`: gate T2 is `unverifiable` because the patch adds a trust assumption (the real terminal decodes UTF-8) without touching `.oss-scanner/threat_model.md`. The two costs on a non-UTF-8 terminal are recorded only in §6.2: `9B ?47h` enters the alternate screen with capture still on, and `9B ?47l` leaves one with capture still paused. Decide whether they also belong in the threat model. My view: not required for this patch, because it adds no input, moves no trust boundary, and the text that gets in is already untrusted.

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
- By / date: Eduard Ralph / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
