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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (13 of 178 failed), green with it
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

Issue #176 asks that a command printing the session’s end marker cannot hide later output or a live question while the terminal still forwards input.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm that the path-based review covers closed or rejected alternatives that could affect the chosen output rule. `brief.md:20` lists both session files, merged work and the earlier #157 review, but the supplied history contains only one synthetic base commit and no PR refs or remote. |
| C2 Reproduction (red pre-fix) | PASS | With production changes stashed, 10 of 12 selected cases failed. The stand-in missed both LAST and the delayed AFTER for one and two printed markers (`tests/test_session_terminal.py:1701`, `tests/test_session_terminal.py:1778`). |
| C3 Change | PASS | The scope preserves ordinary capture with and without a terminal, and keeps the separate early-capture limitation explicit (`tests/test_session_terminal.py:1861`, `.oss-scanner/threat_model.md:581`, `brief.md:15`). |
| C4 Verification (red→green) | PASS | After stash pop all 178 terminal tests passed locally, including the question that must appear before the answer is sent (`tests/test_session_terminal.py:1713`). The frozen full-file runs show 13 failures before and 178 passes after (`gate-logs/C4-verify.log:666`, `gate-logs/C4-verify.log:14`). |
| C5 Causal adequacy | PASS | A printed marker alone can no longer silence a waiting command. Checking for D after each read also distinguishes ordinary hook output, and a later marker releases delayed command text through the filter (`src/nl_shell/session.py:1127`, `src/nl_shell/session.py:568`, `src/nl_shell/session_terminal.py:624`). |
| T1 Structure | PASS | The real Bash tests verify the marker itself, exact screen contents, and a complete next command, so missing, duplicated or leaked lines are observable (`tests/test_session_terminal.py:1676`, `tests/test_session_terminal.py:1779`, `tests/test_session_terminal.py:1684`). |
| T2 Shape | PASS | The protocol, architecture and threat model all distinguish screen output from capture and identify the remaining limits (`docs/design/specs/pty-protocol/v1.md:537`, `docs/design/architecture/08-crosscutting-concepts.md:160`, `.oss-scanner/threat_model.md:574`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen run reports 8,480 passed and 2 skipped (`gate-logs/T3-suite.log:139`). Local full-suite collection lacked bashwalker. All 178 terminal tests and 11 related session cases passed here. |
| T4 Contribution | N/A | The PR description is drafted after Check. The mandatory publish gate will audit both contribution artifacts (`gate-logs/T4-contribution.log:10`). The separate host docs checks passed on rerun (`gate-logs/host-docs.log:18`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Enforce the 256 KiB tail limit on the final read. A real PTY supplied 264,000 bytes, consuming 1,856 bytes beyond the documented cutoff that can include background output (`src/nl_shell/session.py:1215`, `src/nl_shell/session.py:1535`, `docs/design/specs/pty-protocol/v1.md:552`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether showing live questions justifies the usual 10 ms extra wait per terminal command, given that very late text can still disappear silently and a hook printing the marker can expose its own text (`docs/design/specs/pty-protocol/v1.md:551`, `.oss-scanner/threat_model.md:574`). |

### Tail limit and regression coverage

I drove `Session._read_tail` with an `os.openpty()` master and a writer sending 3,000-byte chunks on the slave every 0.1 ms. The call handed 264,000 bytes to `feed_tail`. With 4,095-byte writes it handed over 266,175 bytes. The budget is 262,144 bytes (`src/nl_shell/session.py:357`). The loop checks the size before reading, then appends the entire chunk (`src/nl_shell/session.py:1219`–`1222`). The excess has already left the PTY by the time the buffer is processed.

Limit the underlying read to the remaining allowance. Add a test with an uneven final chunk that checks both the total consumed and the bytes left unread. The existing assertion at `tests/test_session_terminal.py:1890` checks only the retained buffer. Clarify that the tail budget applies to the extra drain, since the separate wait for a first marker runs before it (`src/nl_shell/session.py:1140`, `src/nl_shell/session.py:1194`).

### Evidence checks

- The local run used ptyprocess 0.7.0 and real Bash. The host allowed the child syscall check, with legacy TIOCSTI set to 0 and ptrace scope set to 1 (`brief.md:17`, `src/nl_shell/session.py:794`, `src/nl_shell/session.py:813`, `src/nl_shell/session.py:1277`).
- One frozen pre-fix failure was the absent new constant (`gate-logs/C4-verify.log:639`). The independent behavioral failures establish the reproduction without relying on it.
- Six documentation checker tests passed. Immutability passed, 94 links had no breaks, and 30 ADRs had no index problems (`gate-logs/host-docs.log:21`). The restored target diff matched `patch.diff` byte for byte.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 176

Two refutations reproduced against real bash 5.3.9. Both runs delay `Session._read_pty` by 0.15 s, the same injection the patch's own test uses (`tests/test_session_terminal.py:1800`). Neither showed up without the delay, so these are races, not everyday failures.

- NEEDS-HUMAN [impl] — **Regression: prompt-hook text and the shell prompt reach the terminal for a command that prints no marker, if the control channel breaks before `D` is accepted** (`src/nl_shell/session.py:1130`, `:568`). `feed(chunk, done is not None)` treats "no `D` parsed" as "the command is still running". That is wrong when `control()` has just degraded the tracker or seen EOF: `done` stays None for good, so everything after the *real* marker in that chunk is mirrored at once.
  - Setup: `~/.bashrc` has `PROMPT_COMMAND='echo HOOK-TEXT'`.
  - `printf 'mine\n'; echo junk >&3`: the base shows `mine`; the patch shows `mine`, `HOOK-TEXT`, `ESC[?2004h$ `.
  - `printf 'mine\n'; exec 3>&-`: the base shows `mine`; the patch also shows `HOOK-TEXT`, repeated `bash: 3: Bad file descriptor` lines and the prompt.
  - This breaks success criterion (5) and the statement in `docs/design/specs/pty-protocol/v1.md` §6.2 that what follows the last marker is dropped. It is not among the listed limits. The late-read test covers only healthy sessions.
  - Suggested fix: once the tracker is degraded or the channel is closed, treat the chunk as "D may have been written" (hold it, show only up to the last marker). Add the `>&3` and `3>&-` cases to the late-read test.
- NEEDS-HUMAN [impl] — **Command text can still be lost with `mirror_dropped` False, in a case no listed limit covers** (`src/nl_shell/session.py:566-587`, `:1144`). Held text is dropped as the hook's when no later marker arrives, but a command can keep the real marker off the PTY.
  - Case: print the marker, then `exec >/dev/null; printf 'AFTER\n' >&2`. With late reads the terminal shows nothing in 4 of 4 runs, and the result carried by `SessionDegraded` has `mirror_dropped` False. Without the delay `AFTER` is shown.
  - The bytes were read in time, so the "delivered after the last bounded read" limit in §6.2 and in `.oss-scanner/threat_model.md` does not describe this. The session does degrade (fd 1 changed), which limits the harm.
  - Suggested fix: set `mirror_dropped` when held text is discarded and the session degraded on the fd check, or list the case as a limit in both files.

Attempted and could not refute:

- **Red to green.** The frozen log shows 13 of 178 failing without the production change and 178 passing with it. I re-ran the 26 tests selected by `marker or end_record or hook or held` on the patched target: all pass. On the base, my own probe also loses text printed after a forged marker. The tests drive the real `Session.run` with a real bash. One of the 13 reds, `test_held_text_is_bounded_and_a_cut_is_reported`, is only an `AttributeError` on the new `_TAIL_LIMIT`, so it proves nothing about the defect; the other 12 do not depend on it.
- **Markers split across reads**, including a real marker split across the moment `D` becomes readable: by reading the code, the fragment is dropped or matched correctly.
- **`exit` with late reads:** same terminal output as the base.
- **Handling `D` before feeding the chunk:** `_Ownership.stop` ends only input forwarding, so the copy and the capture are unaffected.
- **Cost of the last read:** about 73 ms per `true` command against 62 ms on the base, one run of 40 commands each. This fits the documented 10 ms quiet wait.

I did not re-run the full suite or the C4 red leg; for those I rely on the frozen logs.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: command stdout/stderr (including forged end markers), and session-state prompt-hook output controlled by `~/.bashrc` or earlier confirmed commands.

- No finding — these inputs reach the PTY copy in `src/nl_shell/session.py:518` and `src/nl_shell/session.py:1123`. Checked marker handling before and after `D`, delayed PTY reads after `E`, the bounded tail, and passage through the terminal output filter. The added tests exercise forged markers, a waiting question prompt, delayed reads, and prompt-hook text; the frozen C4 and T3 gates pass.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm that the path-based review covers closed or rejected alternatives that could affect the chosen output rule. `brief.md:20` lists both session files, merged work and the earlier #157 review, but the supplied history contains only one synthetic base commit and no PR refs or remote.
- [ ] T5 Judgment — Enforce the 256 KiB tail limit on the final read. A real PTY supplied 264,000 bytes, consuming 1,856 bytes beyond the documented cutoff that can include background output (`src/nl_shell/session.py:1215`, `src/nl_shell/session.py:1535`, `docs/design/specs/pty-protocol/v1.md:552`).
- [ ] Validation — fitness-to-purpose — Decide whether showing live questions justifies the usual 10 ms extra wait per terminal command, given that very late text can still disappear silently and a hook printing the marker can expose its own text (`docs/design/specs/pty-protocol/v1.md:551`, `.oss-scanner/threat_model.md:574`).
- [ ] **Regression: prompt-hook text and the shell prompt reach the terminal for a command that prints no marker, if the control channel breaks before `D` is accepted** (`src/nl_shell/session.py:1130`, `:568`). `feed(chunk, done is not None)` treats "no `D` parsed" as "the command is still running". That is wrong when `control()` has just degraded the tracker or seen EOF: `done` stays None for good, so everything after the *real* marker in that chunk is mirrored at once.
- [ ] **Command text can still be lost with `mirror_dropped` False, in a case no listed limit covers** (`src/nl_shell/session.py:566-587`, `:1144`). Held text is dropped as the hook's when no later marker arrives, but a command can keep the real marker off the PTY.
- [ ] `brief.md:7–9,27–29` promises every command byte and no prompt-hook output, but `D` carries no PTY byte offset. Bash writes the real marker before `D`, then runs the user hook (`src/nl_shell/session.py:208–218`). With `D` already queued, the same PTY bytes `M X M` can mean a command printed `M X` before the real marker, or the real marker preceded a hook printing `X M`. Only the first case should display `X`. Specify how to distinguish these cases or explicitly bound the guarantee and flag any required protocol change.
- [ ] Case (3) does not force the ordering claimed in `brief.md:30`. Printing just before exit can put the entire tail in the first PTY read, which runs before control handling (`src/nl_shell/session.py:1040–1043,1412–1415`). A fix that still skips queued bytes at `E` could pass. Require a controlled read sequence with the forged marker already consumed, `D` and `E` processed while the tail remains unread, and an assertion that the tail appears exactly once without hook text (`src/nl_shell/session.py:1004–1016,1091–1096`).
- [ ] `brief.md:15` scopes the documentation change to §6.2. Reconcile the marker definition in `docs/design/specs/pty-protocol/v1.md:210–213` and the ban on directly displaying bytes read after done at lines 489–498 with the required late drain. Include §8.4 of `docs/design/architecture/08-crosscutting-concepts.md:137–146` in the same patch as required by `AGENTS.md:69–71`.
- [ ] `brief.md:23` asserts M0, but the only tracker comment says “Milestone left for the maintainer” (`notes.json`), and the supplied record has no milestone field. Mark M0 as unconfirmed or cite the maintainer’s assignment. `docs/design/adr/0026-issue-priority-scheme.md:119–121` reserves that decision for the maintainer.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — T5 Judgment — Enforce the 256 KiB tail limit on the final read. A real PTY supplied 264,000 bytes, consuming 1,856 bytes beyond the documented cutoff that can include background output (`src/nl_shell/session.py:1215`, `src/nl_shell/session.py:1535`, `docs/design/specs/pty-protocol/v1.md:552`).; **Regression: prompt-hook text and the shell prompt reach the terminal for a command that prints no marker, if the control channel breaks before `D` is accepted** (`src/nl_shell/session.py:1130`, `:568`). `feed(chunk, done is not None)` treats "no `D` parsed" as "the command is still running". That is wrong when `control()` has just degraded the tracker or seen EOF: `done` stays None for good, so everything after the *real* marker in that chunk is mirrored at once.; **Command text can still be lost with `mirror_dropped` False, in a case no listed limit covers** (`src/nl_shell/session.py:566-587`, `:1144`). Held text is dropped as the hook's when no later marker arrives, but a command can keep the real marker off the PTY.. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
