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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (20 of 76 failed), green with it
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

Issue #163 filters command output on its way to the terminal while preserving raw capture, prompt timing, colours and full-screen controls.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the prior-art conclusion for `src/nl_shell/session_terminal.py` — `brief.md:21` records merged #102 and no closed unmerged work by path, but the single local base commit and lack of PR history prevent independent confirmation. |
| C2 Reproduction (red pre-fix) | PASS | With only production stashed, real Bash sent OSC 52 to the stand-in terminal before the visible text, failing the public API assertion at `tests/test_session_terminal.py:1093` as in `gate-logs/C4-verify.log:30`. |
| C3 Change | NEEDS-HUMAN | Decide whether to allow exceptions to byte preservation — I observed underline colour `58;5;8` become `58:5:8` and `1000;31` become `31` without a conceal parameter, beyond the kept-SGR rule in `brief.md:40` (`src/nl_shell/session_terminal.py:217`, `src/nl_shell/session_terminal.py:237`). |
| C4 Verification (red→green) | PASS | The same 76 tests went from 20 failures to 76 passes after stash pop, including unchanged raw capture and prompt delivery during execution (`tests/test_session_terminal.py:1094`, `tests/test_session_terminal.py:1184`, `gate-logs/C4-verify.log:13`, `gate-logs/C4-verify.log:556`). |
| C5 Causal adequacy | PASS | The unfiltered copy was the exposure point. Filtering before queue admission protects even resumed output, while capture still receives the original input (`src/nl_shell/session.py:525`, `src/nl_shell/session_terminal.py:597`, `tests/test_session_terminal.py:1251`). |
| T1 Structure | PASS | Each run owns its pending sequence and bounded queue, so unfinished controls cannot consume the next command’s prompt (`src/nl_shell/session_terminal.py:466`, `src/nl_shell/session_terminal.py:645`, `tests/test_session_terminal.py:1164`). |
| T2 Shape | PASS | The protocol, architecture and threat model agree on full-screen filtering and disclose remaining spoofing and stall risks (`docs/design/specs/pty-protocol/v1.md:489`, `docs/design/architecture/08-crosscutting-concepts.md:141`, `.oss-scanner/threat_model.md:502`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen full suite reports 7,836 passed, 2 skipped and 5 warnings (`gate-logs/T3-suite.log:130`). Missing `bashwalker` blocked local full-suite collection (`tests/test_gate_partial_evidence.py:9`), while all 76 terminal tests ran locally. |
| T4 Contribution | N/A | The PR description is drafted after Check and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). The separate host documentation checks passed again (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Add the missing UTF-8 C1 variants to the shared test cases — printing, private status and several other requests have only ESC coverage, so regressions in the second spelling could pass both test paths (`brief.md:7`, `brief.md:33`, `tests/test_session_terminal.py:1008–1023`, `tests/test_session_terminal.py:1123`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the final-stall prefix guarantee applies after earlier queue losses — I observed a gap when the queue overflowed, drained, then stalled mid-colour. Requiring a prefix of all filtered output conflicts with resuming after loss (`brief.md:52–53`, `docs/design/specs/pty-protocol/v1.md:533–539`). |

### Independent checks

- The disposable target matched `patch.diff` byte for byte after restoration. Real Bash ran through `ptyprocess` 0.7.0 with the default process checks, readable syscall state, `legacy_tiocsti=0` and `ptrace_scope=1` (`tests/test_session_terminal.py:141`, `src/nl_shell/session.py:730`, `src/nl_shell/session.py:1152`).
- I exercised 11 additional C1 variants in memory through the Bash PTY test and all four filter chunk sizes. All five test invocations passed. The variants covered tertiary device attributes, private status, mode state, terminal parameters, version, keyboard, checksum, printing, colour, cursor and modes (`tests/test_session_terminal.py:1099`, `tests/test_session_terminal.py:1121`).
- Using the one-page pipe at `tests/test_session_terminal.py:1187`, I filled the pipe and 1 MiB queue, submitted four more text bytes, drained both, then sent 4,094 text bytes and a colour sequence. The terminal retained the first two sequence bytes. Settlement took 0.25 s and set `mirror_dropped`. The received bytes formed a prefix only after excluding the four previously dropped bytes (`src/nl_shell/session_terminal.py:605`, `src/nl_shell/session_terminal.py:654`).
- The documentation rerun passed six checker tests and immutability, with zero broken links among 94 and zero ADR index problems across 30 ADRs (`gate-logs/host-docs.log:18–23`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 163

**Verdict: the filter's core claims were not refuted.** Two sequences on the "Kept" side weaken the stated invariant, and the patch departs from the brief's lists in a few places. All three are scope decisions.

## Findings

- NEEDS-HUMAN [human] — **A kept private mode can make the terminal type into the session at once.** `src/nl_shell/session_terminal.py:186` has no entry for `CSI ? … h`, so `ESC [?2048h` (in-band resize reports) passes unchanged; I ran it through `OutputFilter`. Terminals that implement mode 2048 answer the set itself with `CSI 48;rows;cols;… t`. From memory that includes kitty, foot and ghostty; I tested no terminal. `printf '\033[?2048h'` would then have the effect the brief's invariant forbids ("make the terminal send input back"). Focus reporting (`?1004h`) and mouse modes also send input, but on a later user action. The brief explicitly keeps private modes, so the builder followed it. However, `.oss-scanner/threat_model.md:502` lists modes only as "stays on", and `:535` calls the terminal-query condition for #78 "met". Decide whether to remove 2048 or record it as a known limit.
- NEEDS-HUMAN [human] — **SGR 8 is filtered only in `CSI … m`.** `ESC [1;1;24;80;8$r` (DECCARA, change attributes in a rectangle) also takes SGR numbers and passes unchanged through `src/nl_shell/session_terminal.py:186`; I ran it. On a terminal whose DECCARA accepts 8, this conceals text already on the screen. I did not establish which terminals do, and the brief does not list the sequence. Either add it to the removed list or name it under "Not covered" in `docs/design/specs/pty-protocol/v1.md` §6.2.
- NEEDS-HUMAN [human] — **The patch departs from the brief's "Kept: everything that is not in the Removed list".** The spec documents each departure, but they need acceptance:
  - `ESC k` is treated as a string (`src/nl_shell/session_terminal.py:179`). `ESC k`, then `hello [nl-shell sudo ab] password: `, with no terminator, shows nothing. The brief accepts that loss only for OSC, DCS, SOS, PM and APC. The reason given is that tmux and screen use `ESC k` to set a title.
  - `ESC [58;5;8m` is rewritten to `ESC [58:5:8m` (`src/nl_shell/session_terminal.py:220`), although an 8 that belongs to a colour is not conceal. A terminal that reads only the semicolon form loses the underline colour.
  - Further requests are removed, such as `CSI ? … m`, `CSI ? … S` and `CSI … $ w`, as is `ESC % @`. These serve the invariant, and I found no harm from them.

## Attempted, could not refute

- **Red to green evidence.** `gate-logs/C4-verify.log` shows 20 of 76 tests failing before the fix. Seven of those are only `AttributeError: … no attribute 'OutputFilter'`, which is weak evidence. The other 13 fail on behaviour through the existing API, including the issue's repro with a real bash and `6n` joining a cut `ESC [3`. The four stalled-terminal tests (`test_a_terminal_stalled_inside_a_sequence_until_the_end`) also pass before the fix, so they describe the known limit and do not prove the fix.
- **Green leg.** I re-ran the 32 matching tests of `tests/test_session_terminal.py` on the patched target: all passed. I did not re-run the red leg or the full suite; for those I relied on the gate logs.
- **Splits, joins and dropped units.** I fuzzed 400,000 random inputs built from introducers, C1 bytes, broken UTF-8, controls and SGR parts. The result was the same whole, byte by byte and in random pieces. Filtering the output again changed nothing. No sequence from my check pattern (string introducers, `ESC Z`, ENQ, and CSI ending in `c`, `n`, `t`, `i` or `x`) survived, even after dropping random units as a full queue does. Conceal and the requests with an intermediate byte were outside that pattern.
- **The 4096-byte bound.** By reading, I checked the arithmetic for `ESC` or `C2` held at a read boundary and for control characters inside the introducer. I found no off-by-one.
- **End of a run.** `finish` runs before the result is built, and again harmlessly from `end()`. A new filter is made for each run, so nothing carries over.
- **Cost of hostile input.** In 4096-byte reads, the slowest case (only `ESC` bytes) ran at about 1.3 MB/s, and a held sequence fed one byte at a time stayed cheap. I found no stall.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: command output (stdout and stderr, including attacker-controlled file contents printed by commands).

No finding. Command output reaches the new mirror filter at `src/nl_shell/session_terminal.py:597`; checked control-string and terminal-query removal, conceal handling, split reads, queue drops and partial writes against the patch's tests. The frozen C4 gate reports 76 passing tests with the fix, and an additional 50,000 chunk-boundary comparisons matched.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm the prior-art conclusion for `src/nl_shell/session_terminal.py` — `brief.md:21` records merged #102 and no closed unmerged work by path, but the single local base commit and lack of PR history prevent independent confirmation.
- [ ] C3 Change — Decide whether to allow exceptions to byte preservation — I observed underline colour `58;5;8` become `58:5:8` and `1000;31` become `31` without a conceal parameter, beyond the kept-SGR rule in `brief.md:40` (`src/nl_shell/session_terminal.py:217`, `src/nl_shell/session_terminal.py:237`).
- [ ] T5 Judgment — Add the missing UTF-8 C1 variants to the shared test cases — printing, private status and several other requests have only ESC coverage, so regressions in the second spelling could pass both test paths (`brief.md:7`, `brief.md:33`, `tests/test_session_terminal.py:1008–1023`, `tests/test_session_terminal.py:1123`).
- [ ] Validation — fitness-to-purpose — Decide whether the final-stall prefix guarantee applies after earlier queue losses — I observed a gap when the queue overflowed, drained, then stalled mid-colour. Requiring a prefix of all filtered output conflicts with resuming after loss (`brief.md:52–53`, `docs/design/specs/pty-protocol/v1.md:533–539`).
- [ ] **A kept private mode can make the terminal type into the session at once.** `src/nl_shell/session_terminal.py:186` has no entry for `CSI ? … h`, so `ESC [?2048h` (in-band resize reports) passes unchanged; I ran it through `OutputFilter`. Terminals that implement mode 2048 answer the set itself with `CSI 48;rows;cols;… t`. From memory that includes kitty, foot and ghostty; I tested no terminal. `printf '\033[?2048h'` would then have the effect the brief's invariant forbids ("make the terminal send input back"). Focus reporting (`?1004h`) and mouse modes also send input, but on a later user action. The brief explicitly keeps private modes, so the builder followed it. However, `.oss-scanner/threat_model.md:502` lists modes only as "stays on", and `:535` calls the terminal-query condition for #78 "met". Decide whether to remove 2048 or record it as a known limit.
- [ ] **SGR 8 is filtered only in `CSI … m`.** `ESC [1;1;24;80;8$r` (DECCARA, change attributes in a rectangle) also takes SGR numbers and passes unchanged through `src/nl_shell/session_terminal.py:186`; I ran it. On a terminal whose DECCARA accepts 8, this conceals text already on the screen. I did not establish which terminals do, and the brief does not list the sequence. Either add it to the removed list or name it under "Not covered" in `docs/design/specs/pty-protocol/v1.md` §6.2.
- [ ] **The patch departs from the brief's "Kept: everything that is not in the Removed list".** The spec documents each departure, but they need acceptance:
- [ ] Brief lines 7–9 promise that no output can “hide text,” but lines 16 and 43 exclude equal colours and preserve erasing. The stand-in records bytes without rendering them (`tests/test_session_terminal.py:59–78`). Scope the claim to the listed controls and SGR conceal, and retain the separate UI-spoofing risk when updating `.oss-scanner/threat_model.md:170–172`.
- [ ] Brief lines 28 and 47 give opposite outcomes for a long OSC or DCS. Until a terminator arrives, a string that ends just beyond the bound looks identical to one that never ends. Returning to text at the bound exposes part of the former despite “whole.” Define the cutoff, which rule wins, and expected bytes for terminators just before and after it, including a prompt after an unfinished string (lines 7 and 42).
- [ ] Brief lines 48–49 cover queue overflow and unfinished input but miss a complete sequence only partly written. `_write_mirror` removes the accepted prefix and `settle` discards the suffix on a stall (`src/nl_shell/session_terminal.py:383–394,403–417`). The prefix is already on the terminal, and §6.2 caps draining at one second (`docs/design/specs/pty-protocol/v1.md:474–478`). Specify the achievable guarantee for this case and require a forced short write followed by a stall through teardown.
- [ ] Brief lines 3, 7 and 11–13 use incompatible capture baselines. #164 exists but is still PLANNED (`dependency-state.json:2–5`). Pinned main treats a lone raw CSI as a mode switch and expects only `AB` from the raw alternate-screen case (`src/nl_shell/session_terminal.py:69–70,79–85`, `tests/test_session_terminal.py:225–226`). Line 13 says #164 changes that interpretation. Compare capture against the base containing #164 so #163 cannot be required to undo its prerequisite.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — T5 Judgment — Add the missing UTF-8 C1 variants to the shared test cases — printing, private status and several other requests have only ESC coverage, so regressions in the second spelling could pass both test paths (`brief.md:7`, `brief.md:33`, `tests/test_session_terminal.py:1008–1023`, `tests/test_session_terminal.py:1123`).. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
