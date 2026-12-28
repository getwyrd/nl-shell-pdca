# Result — issue 163 / filter-mirrored-output

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: Command output is copied to the user's real terminal byte for byte (`_Ownership.mirror`, `src/nl_shell/session_terminal.py:357-368`). Untrusted output, such as `cat` of a repository file, can write the clipboard (OSC 52), set the title, make the terminal type an answer into the session (terminal queries), or conceal text (SGR 8) that the capture still holds. [Issue #163](https://github.com/getwyrd/nl-shell/issues/163).
- Success criterion: In `tests/test_session_terminal.py`, output a real bash prints through `run(…, terminal=…)` reaches the stand-in terminal with everything in the "Removed" list below gone and everything in the "Kept" list unchanged, in each spelling listed. The same holds for the filter fed whole and one byte at a time. `CommandResult.output` is byte for byte what it is on the base this is built on, which already holds #164 (not on `main`, where a lone `0x9b` still switches capture). A prompt without a newline that is not inside an unfinished string still appears at once. The cases under "Limits that must hold" are tested too.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: What of a command's output may reach the real terminal. In the same patch: pty-protocol v1 §6.2 gets the rule and the two lists; the threat model's known gap (`:498-503`) and its open condition (`:518`) are updated, and where `:170-172` promises that printed text cannot "spoof nl-shell's own UI", what this filter does not stop (erasing, cursor movement, equal colours) stays listed as an open risk; architecture §8.4 says that full-screen programs run through the filter. / out of scope: showing background output (nothing prints it yet, but the filter must be usable for it, spec §6.6); `:history`; cursor movement and colours used to imitate nl-shell's own screen outside the alternate screen; text hidden by equal foreground and background colours; modes a program leaves switched on; turning on execution in the CLI (#266).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (82 of 155 failed), green with it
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

Issue #163 asks nl-shell to filter command output on its way to the terminal while preserving raw capture, prompt timing and permitted formatting across split reads and short writes.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the path history is still current before integration — `brief.md:21` records #102 and no closed unmerged work for `src/nl_shell/session_terminal.py`, but the disposable repository has one base commit and no remote to corroborate that search. |
| C2 Reproduction (red pre-fix) | PASS | With production stashed, the real Bash PTY showed the clipboard sequence before the expected text. Private status and printing also reached it in both spellings (`tests/test_session_terminal.py:1169`, `gate-logs/C4-verify.log:32`, `gate-logs/C4-verify.log:78`, `gate-logs/C4-verify.log:101`, `gate-logs/C4-verify.log:174`, `gate-logs/C4-verify.log:197`). |
| C3 Change | NEEDS-HUMAN | Decide whether to broaden the permitted changes to formatting — the PTY received `58:5:8` for underline colour `58;5;8` and lost `1000` from `1000;31`, despite the promise to preserve other SGR bytes (`brief.md:37–40`, `docs/design/specs/pty-protocol/v1.md:505–512`). |
| C4 Verification (red→green) | PASS | The independent run of the same 155 tests went from 82 failed and 73 passed to 155 passed after stash pop. The failing test names matched the frozen run (`gate-logs/C4-verify.log:14–16`, `gate-logs/C4-verify.log:2880–2882`). |
| C5 Causal adequacy | PASS | The check runs before any mirror write while capture receives the original bytes. Queue exhaustion and forced partial writes exercised the two places where a kept sequence could be cut (`src/nl_shell/session.py:523–527`, `src/nl_shell/session_terminal.py:591–612`, `tests/test_session_terminal.py:1436–1469`, `tests/test_session_terminal.py:1516–1549`). |
| T1 Structure | PASS | Both the real Bash test and the split-input test now exercise all 67 shared cases in both spellings, including private status and printing. All 2,124 additional two-part splits matched the tables (`tests/test_session_terminal.py:1026`, `tests/test_session_terminal.py:1049–1050`, `tests/test_session_terminal.py:1119–1135`, `tests/test_session_terminal.py:1175–1201`). |
| T2 Shape | PASS | The protocol, architecture and threat model cover full-screen filtering and residual display risks. The changed paths match the scanner evidence (`docs/design/specs/pty-protocol/v1.md:489–492`, `docs/design/architecture/08-crosscutting-concepts.md:141–147`, `.oss-scanner/threat_model.md:502–513`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen full suite reports 7,915 passed, 2 skipped and 5 warnings. Local full-suite collection lacked `bashwalker`, while the terminal suite exercised real Bash and PTYs here (`gate-logs/T3-suite.log:121–132`, `pyproject.toml:20`, `tests/test_session_terminal.py:1176–1190`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution audit runs at publish (`gate-logs/T4-contribution.log:10`). The separate host documentation checks passed again (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve the carriage return inside the OSC introducer and correct the expected bytes — losing it changes the column where the following text appears, contrary to §6.2’s rule for controls inside escapes (`src/nl_shell/session_terminal.py:369–372`, `tests/test_session_terminal.py:1085`, `docs/design/specs/pty-protocol/v1.md:517–522`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether unanswered terminal queries, visible tails after 4,096 bytes and a possible partial escape after a terminal stall are acceptable for interactive use — these can affect drawing and the next prompt (`docs/design/specs/pty-protocol/v1.md:526–544`, `.oss-scanner/threat_model.md:506–510`). |

### Evidence for sign-off

- **P2 — carriage return in an escape introducer.** I printed the existing test vector through Bash. In escaped byte notation, `\x1b\r]0;t\x07a` produced `a` on the PTY. The comparable `\x1b\r[6na` produced `\ra`. Whole and bytewise feeds agreed. The CR occurs before the closing byte of the introducer. The string branch returns before the normal handling of embedded controls at `src/nl_shell/session_terminal.py:396–400`. Keep that CR while continuing to discard the string body and terminator. The shared test should expect `\ra`.
- **Scope.** The extra removals also cover the tmux title string, additional requests and changes away from UTF-8 (`docs/design/specs/pty-protocol/v1.md:496–512`). The compatibility choice matters even for colour alone. The PTY preserved `38;5;8` exactly and rewrote `58;5;8`, as the new expectation at `tests/test_session_terminal.py:1061–1063` requires. Both captures preserved the original bytes and neither set `mirror_dropped`.
- **Environment.** I used Bash 5.3.9 and ptyprocess 0.7.0. The live session could read its Bash child's syscall and remained healthy with `legacy_tiocsti=0` and `ptrace_scope=1` (`brief.md:18`, `src/nl_shell/session.py:625–634`, `src/nl_shell/session.py:730–737`, `src/nl_shell/session.py:1152–1158`). The host documentation rerun passed six tests, immutability, 94 relative links and the index of 30 ADRs. The restored five-file tree matched the patch exactly.
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversary review: issue 163 / filter-mirrored-output

**Verdict:** I could not refute the fix within the brief's lists. The red→green proof holds. Three gaps between the brief's "Removed"/"Kept" lists and its invariant need a human decision.

## Attempts that failed to refute

- **Red→green evidence holds.** I re-ran `tests/test_session_terminal.py` on the target: 155 passed. On the unpatched base with the new test file, I ran a 22-test subset of the #163 tests, and 11 failed. The end-to-end tests fail there on the bytes themselves (for example `b'\x1b[36n|end'` instead of `b'6n|end'`), through a real bash and `Session.run`, so they exercise the production path. In the gate's "82 of 155 failed" (`gate-logs/C4-verify.log`), many failures are only `AttributeError: … no attribute 'OutputFilter'`. The count overstates the evidence, but the end-to-end reds are enough.
- **The round 1 finding is fixed.** `_spelled` (`tests/test_session_terminal.py`) derives the C1 spelling of every `_REMOVED` and `_KEPT` entry, and asserts that no `ESC` is left. Both the end-to-end and the split tests use it.
- **Splits and re-joining.** I fuzzed `OutputFilter` with 60,000 random inputs built from introducers, C1 bytes, ENQ, CAN, broken UTF-8 and runs around the 4096 bound. Split and whole feeds always gave the same result, and filtering the output again never changed it, so no removed sequence was assembled from the pieces.
- **Queue and end of run.** I read `_queue`, `settle` and `end` (`src/nl_shell/session_terminal.py`) for a cut that lets later text complete a sequence, and for state carried into the next run. I found neither.

## Findings

- NEEDS-HUMAN [human] — **Some kept private modes make the terminal send input by themselves.** `src/nl_shell/session_terminal.py:186` (`_REMOVED_CSI`) has no entry for modes, and I confirmed that `ESC [?2048h` and `ESC [?1004h` pass unchanged. On terminals that implement mode 2048 (in-band resize), setting it is specified to send a size report at once, so `cat` of a hostile file gets bytes typed into the session. Mode 1004 does the same on the next focus change. The brief keeps all private modes, but its invariant also says output cannot "make the terminal send input back". Decide whether to remove 2048 or to accept it. The threat model's new Known gaps entry mentions modes left on only as a spoofing risk, not as a source of input. I had no such terminal to test on.
- NEEDS-HUMAN [human] — **`CSI ? … c` is kept, and at least one terminal may answer it.** `src/nl_shell/session_terminal.py:187` treats it as Linux's cursor shape, and the `look-alikes` case at `tests/test_session_terminal.py:1103` pins `ESC [?0c` as kept. From memory of its source, suckless `st` ignores the `?` for final `c` and replies to `ESC [?0c` as to `ESC [0c`. I did not run `st`. The brief lists only the plain, `>` and `=` forms, so the builder followed it. Removing the form would cost the Linux console's cursor shape changes.
- NEEDS-HUMAN [human] — **The attribute-rectangle sequence can carry an 8.** `ESC [1;1;24;80;8$r` (DECCARA, which applies SGR attributes to an area) passes unchanged, because `_reveal` (`src/nl_shell/session_terminal.py:220`) runs only for final `m`. On a terminal that accepts 8 there, this conceals text already on screen. Standard DECCARA lists only 0, 1, 4, 5 and 7; I have not confirmed a terminal that accepts 8. Decide whether to filter it or list it under "Not covered" in pty-protocol v1 §6.2.
- NEEDS-HUMAN [human] — **`ESC k` removal goes beyond the brief and can hide visible text.** `src/nl_shell/session_terminal.py:179` treats `ESC k` as a string introducer. I confirmed that `ESC k rm -rf ~ ESC \` followed by `x` shows only `x`, and that a prompt after a bare `ESC k` is hidden until the 4096-byte bound or the end of the run. A terminal without this tmux/screen extension would show that text. The brief's "Removed" list does not name `ESC k`, and its "Kept" list is "everything that is not in the Removed list". The reason (a title change under tmux or screen) is sound and §6.2 documents it, so this is a scope decision, not a bug.
- NEEDS-HUMAN [human] — **An underline colour containing an 8 is rewritten, not kept unchanged.** `ESC [58;5;8m` arrives as `ESC [58:5:8m` (`src/nl_shell/session_terminal.py:240`, pinned at `tests/test_session_terminal.py:1062`). The brief says an 8 that belongs to a colour is not conceal and that everything else is kept unchanged, though its examples cover only 38 and 48. A terminal that accepts only the semicolon form would lose the underline colour. §6.2 documents the rewrite and its reason (terminals that do not know 58 would read the 8 as conceal). Accept or reject the deviation.

## Limits of this review

- I tested the filter's bytes, not how real terminal emulators react to them. Claims above about specific terminals are marked where I could not check them.
- I did not re-run the full suite; `gate-logs/T3-suite.log` reports 7915 passed, 2 skipped.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable input touched: command stdout and stderr, controlled by text in files, repositories, and commands the shell runs.

No finding. Command output reaches `OutputFilter` before the terminal mirror (`src/nl_shell/session_terminal.py:592`); I checked control strings, terminal queries, SGR conceal, split input, queue overflow, and end-of-run handling against the patch's real-bash and bytewise tests. The documented stalled-terminal prefix and UTF-8 assumption remain known gaps, not regressions from this diff.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm the path history is still current before integration — `brief.md:21` records #102 and no closed unmerged work for `src/nl_shell/session_terminal.py`, but the disposable repository has one base commit and no remote to corroborate that search.
- [ ] C3 Change — Decide whether to broaden the permitted changes to formatting — the PTY received `58:5:8` for underline colour `58;5;8` and lost `1000` from `1000;31`, despite the promise to preserve other SGR bytes (`brief.md:37–40`, `docs/design/specs/pty-protocol/v1.md:505–512`).
- [ ] T5 Judgment — Preserve the carriage return inside the OSC introducer and correct the expected bytes — losing it changes the column where the following text appears, contrary to §6.2’s rule for controls inside escapes (`src/nl_shell/session_terminal.py:369–372`, `tests/test_session_terminal.py:1085`, `docs/design/specs/pty-protocol/v1.md:517–522`).
- [ ] Validation — fitness-to-purpose — Decide whether unanswered terminal queries, visible tails after 4,096 bytes and a possible partial escape after a terminal stall are acceptable for interactive use — these can affect drawing and the next prompt (`docs/design/specs/pty-protocol/v1.md:526–544`, `.oss-scanner/threat_model.md:506–510`).
- [ ] **Some kept private modes make the terminal send input by themselves.** `src/nl_shell/session_terminal.py:186` (`_REMOVED_CSI`) has no entry for modes, and I confirmed that `ESC [?2048h` and `ESC [?1004h` pass unchanged. On terminals that implement mode 2048 (in-band resize), setting it is specified to send a size report at once, so `cat` of a hostile file gets bytes typed into the session. Mode 1004 does the same on the next focus change. The brief keeps all private modes, but its invariant also says output cannot "make the terminal send input back". Decide whether to remove 2048 or to accept it. The threat model's new Known gaps entry mentions modes left on only as a spoofing risk, not as a source of input. I had no such terminal to test on.
- [ ] **`CSI ? … c` is kept, and at least one terminal may answer it.** `src/nl_shell/session_terminal.py:187` treats it as Linux's cursor shape, and the `look-alikes` case at `tests/test_session_terminal.py:1103` pins `ESC [?0c` as kept. From memory of its source, suckless `st` ignores the `?` for final `c` and replies to `ESC [?0c` as to `ESC [0c`. I did not run `st`. The brief lists only the plain, `>` and `=` forms, so the builder followed it. Removing the form would cost the Linux console's cursor shape changes.
- [ ] **The attribute-rectangle sequence can carry an 8.** `ESC [1;1;24;80;8$r` (DECCARA, which applies SGR attributes to an area) passes unchanged, because `_reveal` (`src/nl_shell/session_terminal.py:220`) runs only for final `m`. On a terminal that accepts 8 there, this conceals text already on screen. Standard DECCARA lists only 0, 1, 4, 5 and 7; I have not confirmed a terminal that accepts 8. Decide whether to filter it or list it under "Not covered" in pty-protocol v1 §6.2.
- [ ] **`ESC k` removal goes beyond the brief and can hide visible text.** `src/nl_shell/session_terminal.py:179` treats `ESC k` as a string introducer. I confirmed that `ESC k rm -rf ~ ESC \` followed by `x` shows only `x`, and that a prompt after a bare `ESC k` is hidden until the 4096-byte bound or the end of the run. A terminal without this tmux/screen extension would show that text. The brief's "Removed" list does not name `ESC k`, and its "Kept" list is "everything that is not in the Removed list". The reason (a title change under tmux or screen) is sound and §6.2 documents it, so this is a scope decision, not a bug.
- [ ] **An underline colour containing an 8 is rewritten, not kept unchanged.** `ESC [58;5;8m` arrives as `ESC [58:5:8m` (`src/nl_shell/session_terminal.py:240`, pinned at `tests/test_session_terminal.py:1062`). The brief says an 8 that belongs to a colour is not conceal and that everything else is kept unchanged, though its examples cover only 38 and 48. A terminal that accepts only the semicolon form would lose the underline colour. §6.2 documents the rewrite and its reason (terminals that do not know 58 would read the 8 as conceal). Accept or reject the deviation.
- [ ] Brief lines 7–9 promise that no output can “hide text,” but lines 16 and 43 exclude equal colours and preserve erasing. The stand-in records bytes without rendering them (`tests/test_session_terminal.py:59–78`). Scope the claim to the listed controls and SGR conceal, and retain the separate UI-spoofing risk when updating `.oss-scanner/threat_model.md:170–172`.
- [ ] Brief lines 28 and 47 give opposite outcomes for a long OSC or DCS. Until a terminator arrives, a string that ends just beyond the bound looks identical to one that never ends. Returning to text at the bound exposes part of the former despite “whole.” Define the cutoff, which rule wins, and expected bytes for terminators just before and after it, including a prompt after an unfinished string (lines 7 and 42).
- [ ] Brief lines 48–49 cover queue overflow and unfinished input but miss a complete sequence only partly written. `_write_mirror` removes the accepted prefix and `settle` discards the suffix on a stall (`src/nl_shell/session_terminal.py:383–394,403–417`). The prefix is already on the terminal, and §6.2 caps draining at one second (`docs/design/specs/pty-protocol/v1.md:474–478`). Specify the achievable guarantee for this case and require a forced short write followed by a stall through teardown.
- [ ] Brief lines 3, 7 and 11–13 use incompatible capture baselines. #164 exists but is still PLANNED (`dependency-state.json:2–5`). Pinned main treats a lone raw CSI as a mode switch and expects only `AB` from the raw alternate-screen case (`src/nl_shell/session_terminal.py:69–70,79–85`, `tests/test_session_terminal.py:225–226`). Line 13 says #164 changes that interpretation. Compare capture against the base containing #164 so #163 cannot be required to undo its prerequisite.
- [ ] C1 Spec — Confirm the prior-art conclusion for `src/nl_shell/session_terminal.py` — `brief.md:21` records merged #102 and no closed unmerged work by path, but the single local base commit and lack of PR history prevent independent confirmation.
- [ ] C3 Change — Decide whether to allow exceptions to byte preservation — I observed underline colour `58;5;8` become `58:5:8` and `1000;31` become `31` without a conceal parameter, beyond the kept-SGR rule in `brief.md:40` (`src/nl_shell/session_terminal.py:217`, `src/nl_shell/session_terminal.py:237`).
- [ ] **A kept private mode can make the terminal type into the session at once.** `src/nl_shell/session_terminal.py:186` has no entry for `CSI ? … h`, so `ESC [?2048h` (in-band resize reports) passes unchanged; I ran it through `OutputFilter`. Terminals that implement mode 2048 answer the set itself with `CSI 48;rows;cols;… t`. From memory that includes kitty, foot and ghostty; I tested no terminal. `printf '\033[?2048h'` would then have the effect the brief's invariant forbids ("make the terminal send input back"). Focus reporting (`?1004h`) and mouse modes also send input, but on a later user action. The brief explicitly keeps private modes, so the builder followed it. However, `.oss-scanner/threat_model.md:502` lists modes only as "stays on", and `:535` calls the terminal-query condition for #78 "met". Decide whether to remove 2048 or record it as a known limit.
- [ ] **SGR 8 is filtered only in `CSI … m`.** `ESC [1;1;24;80;8$r` (DECCARA, change attributes in a rectangle) also takes SGR numbers and passes unchanged through `src/nl_shell/session_terminal.py:186`; I ran it. On a terminal whose DECCARA accepts 8, this conceals text already on the screen. I did not establish which terminals do, and the brief does not list the sequence. Either add it to the removed list or name it under "Not covered" in `docs/design/specs/pty-protocol/v1.md` §6.2.
- [ ] **The patch departs from the brief's "Kept: everything that is not in the Removed list".** The spec documents each departure, but they need acceptance:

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — T5 Judgment — Preserve the carriage return inside the OSC introducer and correct the expected bytes — losing it changes the column where the following text appears, contrary to §6.2’s rule for controls inside escapes (`src/nl_shell/session_terminal.py:369–372`, `tests/test_session_terminal.py:1085`, `docs/design/specs/pty-protocol/v1.md:517–522`).. Deferred, not addressed here: 11 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
