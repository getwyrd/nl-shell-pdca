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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (86 of 161 failed), green with it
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

Review #163’s filter for command output mirrored to the terminal, preserving raw capture, prompt timing and full-screen controls.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines observable terminal bytes, capture, queue limits and the exact exceptions for mode 2048 and retained reports (`brief.md:7`, `brief.md:47–55`, `brief.md:94–101`). |
| C2 Reproduction (red pre-fix) | PASS | With only production code stashed, real Bash delivered OSC 52 and conceal to the stand-in terminal. The original example failed on the first byte (`tests/test_session_terminal.py:1190–1197`, `gate-logs/C4-verify.log:29–37`). |
| C3 Change | NEEDS-HUMAN | Decide whether to rely on the recorded path history for `src/nl_shell/session_terminal.py` — triage found #102 and no closed unmerged PR, but the disposable target has one base commit and no remote to independently rule out rejected work (`brief.md:21`, `patch.diff:192`). |
| C4 Verification (red→green) | PASS | I reproduced 86 failures and 75 passes before restoring the fix, then 161 passes with the same tests. The real Bash cases checked both display and capture (`tests/test_session_terminal.py:1201–1216`, `gate-logs/C4-verify.log:14–16`, `gate-logs/C4-verify.log:3008–3010`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Enforce the documented 999 limit within colour groups and add regression cases — both spellings of `CSI 38;5;1000;8m` yielded `CSI 38;5;1000m` on the PTY, retaining a parameter §6.2 says must go (`src/nl_shell/session_terminal.py:235–248`, `docs/design/specs/pty-protocol/v1.md:510–515`). |
| T1 Structure | PASS | The filter runs before the first terminal write and has per-run state. Capture still receives the original input, so display changes cannot erase evidence from it (`src/nl_shell/session.py:523–527`, `src/nl_shell/session_terminal.py:493–498`, `src/nl_shell/session_terminal.py:624–625`). |
| T2 Shape | PASS | The protocol, architecture and threat model cover full-screen filtering, retained input reports and the stalled-write limit (`gate-logs/T2-threat-model.log:10`, `docs/design/architecture/08-crosscutting-concepts.md:139–147`, `docs/design/specs/pty-protocol/v1.md:548–559`, `.oss-scanner/threat_model.md:507–520`). |
| T3 Runtime | PASS | The frozen full suite recorded 7,921 passes, two skips and five forkpty warnings. My local full suite stopped at collection because this host lacks bashwalker, so the suite verdict relies on the gate (`pyproject.toml:20`, `gate-logs/T3-suite.log:122–133`). |
| T4 Contribution | N/A | The PR description is drafted after Check and the mandatory contribution audit runs at publish. The separate host documentation checks passed again locally (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18–23`). |
| T5 Judgment | PASS | Both spellings failed on the base and passed after restoration for rectangle attributes, title-stack queries and mixed mode 2048. The stall tests verify the actual prefix received after overflow (`tests/test_session_terminal.py:1047–1057`, `tests/test_session_terminal.py:1072–1075`, `tests/test_session_terminal.py:1593–1612`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether #78 can count the listed requests as sufficient coverage — retained focus, mouse and private cursor controls can still elicit input on some terminals, and the PTY records bytes without emulating replies (`.oss-scanner/threat_model.md:507–515`, `.oss-scanner/threat_model.md:545`, `tests/test_session_terminal.py:1123–1129`). |

**Independent checks**

- The restored target matched the complete patch. Bash ran with ptyprocess 0.7.0, readable child syscall state, `legacy_tiocsti=0` and `ptrace_scope=1`. The real session remained healthy (`brief.md:18`, `src/nl_shell/session.py:1152–1163`, `src/nl_shell/session.py:1387–1408`).
- Whole and bytewise feeds agreed with the PTY for ESC and UTF-8 C1. The filter reduced `CSI 31;8;1000m` to `CSI 31m`, yet retained 1000 in both indexed colour and `CSI 48;2;1000;0;0;8m`. The latter yielded `CSI 48;2;1000;0;0m`. Raw capture remained intact. This establishes a byte-contract discrepancy. The PTY does not render text, so visual effects remain untested (`src/nl_shell/session_terminal.py:217–251`).
- The host documentation rerun passed six checker tests and immutability, with zero broken links among 94 and zero index problems across 30 ADRs (`gate-logs/host-docs.log:18–23`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 163 / filter-mirrored-output

**Result: attempted to refute the evidence, the fix and the round-3 carry-forward; could not.** No finding needs a human or another build round. Two small documentation notes are at the end.

## Refutation attempts that failed

- **Red→green evidence** (`target/tests/test_session_terminal.py:979` on). I re-ran 53 of the 161 tests (selected with `-k`), with a real bash. Patched tree: 53 passed. Pre-fix source with the new test file: 20 failed, 33 passed. I did not re-run the other 108; for those I rely on `gate-logs/C4-verify.log` (86 of 161 red, no setup or collection errors).
- **"Red only because `OutputFilter` does not exist."** This is true of many of the 86, for example the 45 string-bound cases, which call the new class directly. It does not carry the proof: the issue's own example, both spellings of the end-to-end table, the split-write test and the partly-written-sequence tests use the existing API and fail on the bytes the terminal received.
- **Filter bypass** (`target/src/nl_shell/session_terminal.py:273-428`). I ran about 1.07 million random inputs through the filter and read the result with a separately written UTF-8 terminal parser. Each input was fed whole and in random 1 to 3 byte pieces, and again with random units dropped, as a full queue does. There were no whole/split differences, no string or CSI left open at the end, and no sequence from the "Removed" list. The 13 printed hits are my checker being too broad: they are forms such as `CSI > $ q` and `CSI > # q`, which are not the listed `CSI > q`.
- **Round-3 carry-forward.** `$r`, `$t`, `#S` and mode 2048 are in the code (`session_terminal.py:186-214`, `:254-270`), in spec §6.2 and in the tests in both spellings, including 2048 combined with other modes. The stall limit now says "a prefix of what was queued". The threat model's "is met" sentence (`target/.oss-scanner/threat_model.md:545`) names its remaining exception, `CSI ? … c`.
- **Queue cuts and stalls** (`session_terminal.py:627-639`). Sequences are queued whole or not at all, and later overflow never removes the rest of a partly written one. The leftover after a stall through teardown is the limit the brief accepts, and it is documented.
- **Slow input.** 1 MiB of random bytes takes about 0.15 s, 1 MiB of bare `ESC` about 0.7 s, and 150,000 conceal sequences about 0.3 s. I found no blow-up.

## Notes (no action required for sign-off)

- `target/docs/design/specs/pty-protocol/v1.md:512-516` says parameters over 999 and the tail after an unknown colour go "in a sequence with an 8". The code also does this when there is no 8, because `_conceals` counts any number over 999 (`session_terminal.py:221`): `ESC [31;1000m` becomes `ESC [31m`, and `ESC [1000;38;3;31m` is dropped whole. The behaviour was accepted at the last sign-off; only the wording is narrower than the code.
- `target/docs/design/specs/pty-protocol/v1.md:554` lists the kept sequences that can make a terminal send input as focus, mouse, locator and `CSI ? … c`. The list is not complete: `ESC [?2031h` (colour-scheme change reports) also passes unchanged. From my knowledge of that mode, not tested on a terminal, it reports on a later theme change, so it is the same kind of accepted limit as 1004.

## Not checked

- No real terminal emulator was used. What a terminal does with a kept sequence is judged from my parser model and general knowledge.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: command stdout/stderr, controlled by a program or by the author of a file the shell reads.

No finding. Command output reaches the PTY mirror in `src/nl_shell/session_terminal.py:618`; checked the filter's handling of control strings, terminal queries, conceal, split reads, queue cuts, and end-of-run flushing against the attacker-controlled cases in `tests/test_session_terminal.py`. The patched suite and red-before/green-after gate evidence pass.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C3 Change — Decide whether to rely on the recorded path history for `src/nl_shell/session_terminal.py` — triage found #102 and no closed unmerged PR, but the disposable target has one base commit and no remote to independently rule out rejected work (`brief.md:21`, `patch.diff:192`).
- [x] C5 Causal adequacy — Enforce the documented 999 limit within colour groups and add regression cases — both spellings of `CSI 38;5;1000;8m` yielded `CSI 38;5;1000m` on the PTY, retaining a parameter §6.2 says must go (`src/nl_shell/session_terminal.py:235–248`, `docs/design/specs/pty-protocol/v1.md:510–515`).
- [x] Validation — fitness-to-purpose — Decide whether #78 can count the listed requests as sufficient coverage — retained focus, mouse and private cursor controls can still elicit input on some terminals, and the PTY records bytes without emulating replies (`.oss-scanner/threat_model.md:507–515`, `.oss-scanner/threat_model.md:545`, `tests/test_session_terminal.py:1123–1129`).
- [x] Brief lines 7–9 promise that no output can “hide text,” but lines 16 and 43 exclude equal colours and preserve erasing. The stand-in records bytes without rendering them (`tests/test_session_terminal.py:59–78`). Scope the claim to the listed controls and SGR conceal, and retain the separate UI-spoofing risk when updating `.oss-scanner/threat_model.md:170–172`.
- [x] Brief lines 28 and 47 give opposite outcomes for a long OSC or DCS. Until a terminator arrives, a string that ends just beyond the bound looks identical to one that never ends. Returning to text at the bound exposes part of the former despite “whole.” Define the cutoff, which rule wins, and expected bytes for terminators just before and after it, including a prompt after an unfinished string (lines 7 and 42).
- [x] Brief lines 48–49 cover queue overflow and unfinished input but miss a complete sequence only partly written. `_write_mirror` removes the accepted prefix and `settle` discards the suffix on a stall (`src/nl_shell/session_terminal.py:383–394,403–417`). The prefix is already on the terminal, and §6.2 caps draining at one second (`docs/design/specs/pty-protocol/v1.md:474–478`). Specify the achievable guarantee for this case and require a forced short write followed by a stall through teardown.
- [x] Brief lines 3, 7 and 11–13 use incompatible capture baselines. #164 exists but is still PLANNED (`dependency-state.json:2–5`). Pinned main treats a lone raw CSI as a mode switch and expects only `AB` from the raw alternate-screen case (`src/nl_shell/session_terminal.py:69–70,79–85`, `tests/test_session_terminal.py:225–226`). Line 13 says #164 changes that interpretation. Compare capture against the base containing #164 so #163 cannot be required to undo its prerequisite.
- [x] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Confirm the prior-art conclusion for `src/nl_shell/session_terminal.py` — `brief.md:21` records merged #102 and no closed unmerged work by path, but the single local base commit and lack of PR history prevent independent confirmation.
- [x] C3 Change — Decide whether to allow exceptions to byte preservation — I observed underline colour `58;5;8` become `58:5:8` and `1000;31` become `31` without a conceal parameter, beyond the kept-SGR rule in `brief.md:40` (`src/nl_shell/session_terminal.py:217`, `src/nl_shell/session_terminal.py:237`).
- [x] **A kept private mode can make the terminal type into the session at once.** `src/nl_shell/session_terminal.py:186` has no entry for `CSI ? … h`, so `ESC [?2048h` (in-band resize reports) passes unchanged; I ran it through `OutputFilter`. Terminals that implement mode 2048 answer the set itself with `CSI 48;rows;cols;… t`. From memory that includes kitty, foot and ghostty; I tested no terminal. `printf '\033[?2048h'` would then have the effect the brief's invariant forbids ("make the terminal send input back"). Focus reporting (`?1004h`) and mouse modes also send input, but on a later user action. The brief explicitly keeps private modes, so the builder followed it. However, `.oss-scanner/threat_model.md:502` lists modes only as "stays on", and `:535` calls the terminal-query condition for #78 "met". Decide whether to remove 2048 or record it as a known limit.
- [x] **SGR 8 is filtered only in `CSI … m`.** `ESC [1;1;24;80;8$r` (DECCARA, change attributes in a rectangle) also takes SGR numbers and passes unchanged through `src/nl_shell/session_terminal.py:186`; I ran it. On a terminal whose DECCARA accepts 8, this conceals text already on the screen. I did not establish which terminals do, and the brief does not list the sequence. Either add it to the removed list or name it under "Not covered" in `docs/design/specs/pty-protocol/v1.md` §6.2.
- [x] **The patch departs from the brief's "Kept: everything that is not in the Removed list".** The spec documents each departure, but they need acceptance:
- [x] C1 Spec — Confirm the path history is still current before integration — `brief.md:21` records #102 and no closed unmerged work for `src/nl_shell/session_terminal.py`, but the disposable repository has one base commit and no remote to corroborate that search.
- [x] C3 Change — Decide whether to broaden the permitted changes to formatting — the PTY received `58:5:8` for underline colour `58;5;8` and lost `1000` from `1000;31`, despite the promise to preserve other SGR bytes (`brief.md:37–40`, `docs/design/specs/pty-protocol/v1.md:505–512`).
- [x] **Some kept private modes make the terminal send input by themselves.** `src/nl_shell/session_terminal.py:186` (`_REMOVED_CSI`) has no entry for modes, and I confirmed that `ESC [?2048h` and `ESC [?1004h` pass unchanged. On terminals that implement mode 2048 (in-band resize), setting it is specified to send a size report at once, so `cat` of a hostile file gets bytes typed into the session. Mode 1004 does the same on the next focus change. The brief keeps all private modes, but its invariant also says output cannot "make the terminal send input back". Decide whether to remove 2048 or to accept it. The threat model's new Known gaps entry mentions modes left on only as a spoofing risk, not as a source of input. I had no such terminal to test on.
- [x] **`CSI ? … c` is kept, and at least one terminal may answer it.** `src/nl_shell/session_terminal.py:187` treats it as Linux's cursor shape, and the `look-alikes` case at `tests/test_session_terminal.py:1103` pins `ESC [?0c` as kept. From memory of its source, suckless `st` ignores the `?` for final `c` and replies to `ESC [?0c` as to `ESC [0c`. I did not run `st`. The brief lists only the plain, `>` and `=` forms, so the builder followed it. Removing the form would cost the Linux console's cursor shape changes.
- [x] **The attribute-rectangle sequence can carry an 8.** `ESC [1;1;24;80;8$r` (DECCARA, which applies SGR attributes to an area) passes unchanged, because `_reveal` (`src/nl_shell/session_terminal.py:220`) runs only for final `m`. On a terminal that accepts 8 there, this conceals text already on screen. Standard DECCARA lists only 0, 1, 4, 5 and 7; I have not confirmed a terminal that accepts 8. Decide whether to filter it or list it under "Not covered" in pty-protocol v1 §6.2.
- [x] **`ESC k` removal goes beyond the brief and can hide visible text.** `src/nl_shell/session_terminal.py:179` treats `ESC k` as a string introducer. I confirmed that `ESC k rm -rf ~ ESC \` followed by `x` shows only `x`, and that a prompt after a bare `ESC k` is hidden until the 4096-byte bound or the end of the run. A terminal without this tmux/screen extension would show that text. The brief's "Removed" list does not name `ESC k`, and its "Kept" list is "everything that is not in the Removed list". The reason (a title change under tmux or screen) is sound and §6.2 documents it, so this is a scope decision, not a bug.
- [x] **An underline colour containing an 8 is rewritten, not kept unchanged.** `ESC [58;5;8m` arrives as `ESC [58:5:8m` (`src/nl_shell/session_terminal.py:240`, pinned at `tests/test_session_terminal.py:1062`). The brief says an 8 that belongs to a colour is not conceal and that everything else is kept unchanged, though its examples cover only 38 and 48. A terminal that accepts only the semicolon form would lose the underline colour. §6.2 documents the rewrite and its reason (terminals that do not know 58 would read the 8 as conceal). Accept or reject the deviation.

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
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- pty-protocol v1 §6.2: correct the wording on SGR parameters over 999 (kept inside colour groups; removed elsewhere even without an 8).
