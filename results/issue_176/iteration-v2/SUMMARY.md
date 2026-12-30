# Result — issue 176 / mirror-until-done-record

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: While a command runs, its output is copied to the real terminal only until the end-of-output marker is seen (`src/nl_shell/session.py:498-500`, `:522-528`, `:533-536`). A command can read that marker from the shell's own `__nls_done` function and print it early. Everything it prints afterwards, prompts included, never reaches the user's terminal, while their keystrokes still go to the command. `mirror_dropped` stays False. [Issue #176](https://github.com/getwyrd/nl-shell/issues/176).
- Success criterion: In `tests/test_session_terminal.py`, with a real bash and the stand-in terminal, a command reads the marker with `declare -f __nls_done`, prints it, and goes on: (1) text printed after it reaches the stand-in terminal. (2) If the command then asks a question with `read -p` and waits, the question is on the terminal while the command is still waiting, before any answer is typed. (3) The same holds when the marker is printed twice, and when the extra text is read last: the test controls the reads so that the forged marker is consumed, then `D` and `E` are handled while the rest of the PTY is still unread. The extra text then appears on the terminal exactly once, without any text from the prompt hook. (4) For a command that does not print the marker, `CommandResult.output` is byte for byte what it is on `main`. (5) With a user `PROMPT_COMMAND` in `~/.bashrc` that prints a line but not the marker, neither that line nor the shell prompt reaches the terminal, for a command that prints the marker and for one that does not. (6) The session stays healthy and the next command's output is complete. In (1) to (3) `mirror_dropped` is False, since the terminal takes everything.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Which part of a command's PTY output is copied to the real terminal. In the same patch: pty-protocol v1 §6.2 gets the rule and the limits from "Which bytes are the command's"; the marker's definition in §1.3 (`docs/design/specs/pty-protocol/v1.md:231-234`) says that the marker bounds the capture and not the copy; §6.6 (`:618-628`), which bars bytes read after a done record from the screen, allows the command's own last bytes read between `D` and the end of the run; and architecture §8.4 (`docs/design/architecture/08-crosscutting-concepts.md:148-158`) says how far the copy goes, which `AGENTS.md` "Docs currency" requires. The threat model changes in two places (`.oss-scanner/threat_model.md`), worded as under "Threat model": the must-hold entry "Completion and exit codes can't be forged by output" (`:182`), and new Known gaps entries beside the §6 mirror entries (`:561-581`). / out of scope: any change to the records or the rcfile; making the marker unreadable or unforgeable; what the capture keeps after a forged marker (a separate gap, below); filtering the copied bytes (#163); forged fd-3 records (#135); runs without a terminal, whose results must not change.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (19 of 186 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/pty-protocol/v1.md src/nl_shell/session.
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review #176 to keep command output and interactive questions visible after a command prints the end marker, while keeping prompt-hook text off the terminal.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the prior decision on #157 still permits this scope. The brief records path-based review of both session files, merged work and the earlier deferral, but the disposable history has only one base commit and cannot establish the closed-work disposition (`brief.md:20`). |
| C2 Reproduction (red pre-fix) | PASS | With production stashed and the new tests retained, real Bash lost both LAST and the delayed AFTER. These behavioral failures establish the symptom independently of the two missing-constant errors (`tests/test_session_terminal.py:1703`, `gate-logs/C4-verify.log:52`, `gate-logs/C4-verify.log:350`). |
| C3 Change | NEEDS-HUMAN | Decide whether to accept a third limit on prompt isolation. A missing D on a still-open channel can expose the hook and prompt even when the hook prints no marker. The plan allows two limits and excludes forged control records (`brief.md:15`, `brief.md:32`, `docs/design/specs/pty-protocol/v1.md:565`). |
| C4 Verification (red→green) | PASS | My production-only stash and restore reproduced 19 failures out of 186 followed by 186 passes, including questions answered only after display and delayed reads through E (`gate-logs/C4-verify.log:14`, `gate-logs/C4-verify.log:811`, `tests/test_session_terminal.py:1715`, `tests/test_session_terminal.py:1763`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Account for stdout restored by the prompt hook. In three real Bash runs, AFTER disappeared with status 0 and `mirror_dropped=False` because fd 1 at E cannot establish where the earlier marker went (`src/nl_shell/session.py:216`, `src/nl_shell/session.py:1438`, `src/nl_shell/session.py:601`). |
| T1 Structure | PASS | The tests independently check the actual marker, the screen before input, raw capture with and without a terminal, and the next command, so a healthy exit alone cannot satisfy them (`tests/test_session_terminal.py:1675`, `tests/test_session_terminal.py:1681`, `tests/test_session_terminal.py:1714`, `tests/test_session_terminal.py:1917`). |
| T2 Shape | PASS | The changed protocol and session files have corresponding architecture and threat-model coverage, including silent capture loss (`gate-logs/T2-threat-model.log:10`, `docs/design/architecture/08-crosscutting-concepts.md:160`, `.oss-scanner/threat_model.md:182`, `.oss-scanner/threat_model.md:586`). |
| T3 Runtime | PASS | The frozen full suite reports 8,488 passes and two skips. Local full-suite collection lacks bashwalker, but all 186 terminal tests ran locally with real PTYs and the required host settings (`gate-logs/T3-suite.log:139`, `tests/test_gate_partial_evidence.py:9`, `brief.md:17`). |
| T4 Contribution | N/A | The PR description is drafted after Check and the contribution audit runs at publish. The separate host documentation checks passed locally and in the log (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Enforce the 50 ms cutoff for newly arriving bytes. With delayed reads, the final drain took bytes written at 60 and 90 ms that could belong to background output. The size test extends the deadline to five seconds (`src/nl_shell/session.py:1243`, `tests/test_session_terminal.py:1968`, `docs/design/specs/pty-protocol/v1.md:554`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the usual 10 ms delay per terminal command and possible unreported loss beyond the final read are acceptable for interactive use, especially when users rely on the last line of output (`docs/design/specs/pty-protocol/v1.md:553`, `docs/design/specs/pty-protocol/v1.md:569`). |

### Independent observations

**P2 · Missing marker after temporary redirection (C5).** I used the delayed-read helper at `tests/test_session_terminal.py:1729` with all PTY reads held until E. I extended the case at `tests/test_session_terminal.py:1862` with a visible prefix and a prompt hook that restores stdout from stderr before printing its line. Bash writes the real marker before running that hook (`src/nl_shell/session.py:216–225`). With normal stdout the screen showed both before and AFTER. With a persistent redirect the result flagged the loss. With restoration the screen showed only before in all three trials, the session stayed healthy and the loss went unreported. The bytes were already waiting on the PTY. Cover this case and ensure the result reports any command text the mirror cannot account for.

**P2 · Final read accepts later arrivals (T5).** On a real PTY I queued one byte, wrote three more at 30.1, 60.2 and 90.3 ms, and paused the reader for 35 ms after each of its first three reads. It returned all four bytes at 105.3 ms. Expiry only changes the select timeout to zero, so each subsequent poll can take new arrivals (`src/nl_shell/session.py:1241–1249`, `AGENTS.md:89–92`). Bound the final drain to data already available at expiry and test with a continuing writer. Separately, an idle read took 10.1 ms and a 264,000-byte stream left exactly 1,856 bytes unread, confirming the 256 KiB cap.

The local terminal run used ptyprocess 0.7.0, readable Bash syscall state, legacy TIOCSTI set to 0 and ptrace scope 1. I verified the restored six-file tree against the supplied patch. The documentation rerun passed six checker tests and immutability, with 94 working links and 30 indexed ADRs.
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 176, iteration 2

- NEEDS-HUMAN [impl] — **A command's text can still be lost with `mirror_dropped` False, in a case no listed limit covers** (`src/nl_shell/session.py:1429`, `:1457`, `:601`; `docs/design/specs/pty-protocol/v1.md:557`). `marked` is inferred only from bash's fds at `E`, but fd 1 being the terminal does not mean the marker arrived in a recognisable form.
  - Failing case: `t=$(declare -f __nls_done | grep -o '7700;[0-9a-f]*'); printf 'before\n'; printf '\033]%s\007' "$t"; stty olcuc; printf 'AFTER\n'`. `OLCUC` makes the PTY upper-case the hex token of the real marker, so `rfind(self.end)` never matches it. If `AFTER` is read once `D` is readable, it is held, taken for the hook's text and dropped. The fds are unchanged, so `marked` is True and the loss is not reported. The forged marker already set `_delimited`, so `_await_output_end` does not degrade the session either.
  - Evidence: a private `openpty` pair with `OLCUC` returned the marker upper-cased. Feeding those bytes to the real `_Output`, with `over=True` and `marked=True`, showed only `before`, with `delimited` True and `mirror_dropped` False. **Not reproduced end to end with bash**: my scenario run was blocked (see below). In a real run the loss depends on `AFTER` being read after `D`.
  - By reading only, the same inference fails if fd 1 is elsewhere when the marker is printed and is restored before `E`, for example by a trap or a `PROMPT_COMMAND` element.
  - Possible fix: decide `marked` from evidence that the real marker was read, or also require the PTY's output flags to match the baseline at `E`. Otherwise set `mirror_dropped`. Add a test, and correct the "Two exceptions" text in §6.2. This is the remaining part of the third finding carried forward from iteration 1.

## Attempted and not refuted

- **Red→green evidence.** I re-ran the green side for 25 selected tests in `tests/test_session_terminal.py`: all passed. I did not re-run the red side. The frozen `gate-logs/C4-verify.log` shows 19 of 186 failing without the fix and 186 passing with it. The end-to-end tests drive the real `Session.run` with a real bash. Two of the 19 (`test_held_text_is_bounded_and_a_cut_is_reported`, `test_the_last_read_of_a_run_stops_at_its_limit`) use names that exist only in the fix, so their red proves nothing about the defect; the other failures carry the proof.
- **256 KiB limit on the last read** (iteration 1, first finding). `src/nl_shell/session.py:1235` now passes the remaining size to each read. By reading, it cannot overshoot, and a test pins it.
- **Hook text shown after a broken control channel** (iteration 1, second finding). `lost` is passed as `over` at `src/nl_shell/session.py:1152`, and the spoiled and closed cases passed in my run.
- **Markers split across reads, and the cut in held text** (`src/nl_shell/session.py:563`). By reading, I found no input that hides the command's text or joins a false marker across the cut.

## Not run

- Auto mode denied my end-to-end script against a live session. Its cases were `stty olcuc`, a trap that restores fd 1 (using `kill -USR1 $$`) and a background job writing at the end of the run. I did not retry it. Those cases have no live result from me.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: command output (including forged end markers and background bytes); session state (`PROMPT_COMMAND` and shell fd redirects).

No finding. These inputs reach the PTY copy in `src/nl_shell/session.py:520` and `src/nl_shell/session.py:1140`; checked control-record handling, marker splitting, prompt-hook separation, output filtering, bounded tail reads, and the attacker-reachable tests in `tests/test_session_terminal.py`. The patch's tests cover forged markers, a waiting prompt, late PTY reads, hostile hooks, broken control records, and buffer limits; the frozen C4 and T3 gates passed. The remaining limits are recorded in the target threat model.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm the prior decision on #157 still permits this scope. The brief records path-based review of both session files, merged work and the earlier deferral, but the disposable history has only one base commit and cannot establish the closed-work disposition (`brief.md:20`).
- [ ] C3 Change — Decide whether to accept a third limit on prompt isolation. A missing D on a still-open channel can expose the hook and prompt even when the hook prints no marker. The plan allows two limits and excludes forged control records (`brief.md:15`, `brief.md:32`, `docs/design/specs/pty-protocol/v1.md:565`).
- [ ] C5 Causal adequacy — Account for stdout restored by the prompt hook. In three real Bash runs, AFTER disappeared with status 0 and `mirror_dropped=False` because fd 1 at E cannot establish where the earlier marker went (`src/nl_shell/session.py:216`, `src/nl_shell/session.py:1438`, `src/nl_shell/session.py:601`).
- [ ] T5 Judgment — Enforce the 50 ms cutoff for newly arriving bytes. With delayed reads, the final drain took bytes written at 60 and 90 ms that could belong to background output. The size test extends the deadline to five seconds (`src/nl_shell/session.py:1243`, `tests/test_session_terminal.py:1968`, `docs/design/specs/pty-protocol/v1.md:554`).
- [ ] Validation — fitness-to-purpose — Decide whether the usual 10 ms delay per terminal command and possible unreported loss beyond the final read are acceptable for interactive use, especially when users rely on the last line of output (`docs/design/specs/pty-protocol/v1.md:553`, `docs/design/specs/pty-protocol/v1.md:569`).
- [ ] **A command's text can still be lost with `mirror_dropped` False, in a case no listed limit covers** (`src/nl_shell/session.py:1429`, `:1457`, `:601`; `docs/design/specs/pty-protocol/v1.md:557`). `marked` is inferred only from bash's fds at `E`, but fd 1 being the terminal does not mean the marker arrived in a recognisable form.
- [ ] `brief.md:7–9,27–29` promises every command byte and no prompt-hook output, but `D` carries no PTY byte offset. Bash writes the real marker before `D`, then runs the user hook (`src/nl_shell/session.py:208–218`). With `D` already queued, the same PTY bytes `M X M` can mean a command printed `M X` before the real marker, or the real marker preceded a hook printing `X M`. Only the first case should display `X`. Specify how to distinguish these cases or explicitly bound the guarantee and flag any required protocol change.
- [ ] Case (3) does not force the ordering claimed in `brief.md:30`. Printing just before exit can put the entire tail in the first PTY read, which runs before control handling (`src/nl_shell/session.py:1040–1043,1412–1415`). A fix that still skips queued bytes at `E` could pass. Require a controlled read sequence with the forged marker already consumed, `D` and `E` processed while the tail remains unread, and an assertion that the tail appears exactly once without hook text (`src/nl_shell/session.py:1004–1016,1091–1096`).
- [ ] `brief.md:15` scopes the documentation change to §6.2. Reconcile the marker definition in `docs/design/specs/pty-protocol/v1.md:210–213` and the ban on directly displaying bytes read after done at lines 489–498 with the required late drain. Include §8.4 of `docs/design/architecture/08-crosscutting-concepts.md:137–146` in the same patch as required by `AGENTS.md:69–71`.
- [ ] `brief.md:23` asserts M0, but the only tracker comment says “Milestone left for the maintainer” (`notes.json`), and the supplied record has no milestone field. Mark M0 as unconfirmed or cite the maintainer’s assignment. `docs/design/adr/0026-issue-priority-scheme.md:119–121` reserves that decision for the maintainer.
- [ ] C1 Spec — Confirm that the path-based review covers closed or rejected alternatives that could affect the chosen output rule. `brief.md:20` lists both session files, merged work and the earlier #157 review, but the supplied history contains only one synthetic base commit and no PR refs or remote.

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Account for stdout restored by the prompt hook. In three real Bash runs, AFTER disappeared with status 0 and `mirror_dropped=False` because fd 1 at E cannot establish where the earlier marker went (`src/nl_shell/session.py:216`, `src/nl_shell/session.py:1438`, `src/nl_shell/session.py:601`).; T5 Judgment — Enforce the 50 ms cutoff for newly arriving bytes. With delayed reads, the final drain took bytes written at 60 and 90 ms that could belong to background output. The size test extends the deadline to five seconds (`src/nl_shell/session.py:1243`, `tests/test_session_terminal.py:1968`, `docs/design/specs/pty-protocol/v1.md:554`).; **A command's text can still be lost with `mirror_dropped` False, in a case no listed limit covers** (`src/nl_shell/session.py:1429`, `:1457`, `:601`; `docs/design/specs/pty-protocol/v1.md:557`). `marked` is inferred only from bash's fds at `E`, but fd 1 being the terminal does not mean the marker arrived in a recognisable form.. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
