# Result — issue 176 / mirror-until-done-record

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: While a command runs, its output is copied to the real terminal only until the end-of-output marker is seen (`src/nl_shell/session.py:498-500`, `:522-528`, `:533-536`). A command can read that marker from the shell's own `__nls_done` function and print it early. Everything it prints afterwards, prompts included, never reaches the user's terminal, while their keystrokes still go to the command. The same loop also stops reading as soon as the run ends, so output still unread at that moment is lost when bash exits or is stopped, without any printed marker. [Issue #176](https://github.com/getwyrd/nl-shell/issues/176).
- Success criterion: In `tests/test_session_terminal.py`, with a real bash and the stand-in terminal: (1) A command reads the marker with `declare -f __nls_done`, prints it once or twice, and goes on: the text it prints after that reaches the terminal, both text read while it still runs and text printed right before it ends. (2) If it then asks a question with `read -p` and waits, the question is on the terminal before any answer is typed. (3) With the reads controlled so that the forged marker is consumed and `E` is handled while the rest of the PTY is unread, the rest appears exactly once, without text from the prompt hook. (4) A command that prints more than one PTY read holds (`seq 1 3000`) and then runs `exit` or `kill -STOP $$` has all of it on the terminal, with the reads held back until the run is ending. (5) With a `PROMPT_COMMAND` that prints a line, and nothing but the command and `__nls_done` printing the marker (limit 2), neither that line nor the shell prompt reaches the terminal, with and without a forged marker, also when PTY reads are late, when the command closes fd 3 or writes junk to it, and when the hook itself exits bash after the command closed fd 3. (6) For a command that does not print the marker, `CommandResult.output` is byte for byte what it is on `main`, and the last read adds nothing to it, also on a degraded run: with the PTY reads held back until `E` is handled, `printf 'TEXT\n'; PS0=` raises `SessionDegraded` with `result.output == b''`, as on `main`, while `TEXT` is on the terminal. (7) `mirror_dropped` is False in (1) to (3), and for `cd /` with `PROMPT_COMMAND='echo in $PWD'`. (8) After (1) to (3) the session is healthy and the next command's output is complete. (9) The last read keeps to its bounds, as "The last read" says.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Which part of a command's PTY output is copied to the real terminal, up to and including the end of the run. Docs in the same patch, as `AGENTS.md` "Docs currency" requires, are listed under "Docs". / out of scope: any change to the records or the rcfile; any new meaning of `mirror_dropped`; detecting or reporting text lost to the listed limits (#343); making the marker unreadable or unforgeable; what the capture keeps after a forged marker; the filter (#163); forged fd-3 records (#135); runs without a terminal, which must not change or get slower.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (29 of 202 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/pty-protocol/v1.md src/nl_shell/pty_prot
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Issue #176 aims to keep Bash questions visible after a command prints the end marker and recover queued terminal output when the shell exits or stops.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The criteria distinguish what users must see before answering from what the session may retain, with explicit bounds for late output (brief.md:7, docs/design/specs/pty-protocol/v1.md:545–561). |
| C2 Reproduction (red pre-fix) | PASS | With production changes stashed, the screen showed only `before` and the exit case lost all 3,000 lines. These are observable failures on real Bash (tests/test_session_terminal.py:1715, tests/test_session_terminal.py:1868, gate-logs/C4-verify.log:41, gate-logs/C4-verify.log:498). |
| C3 Change | NEEDS-HUMAN | Confirm whether merged or rejected work on the protocol tracker affects the decision to follow records after degradation (src/nl_shell/pty_protocol.py:224). The path search in brief.md:20 covers both session files only, and the disposable copy has one base commit and no remote. |
| C4 Verification (red→green) | PASS | My rerun reproduced the same 29 failures out of 202, then all 202 passed with the patch restored, including the question before input and the empty degraded capture (gate-logs/C4-verify.log:14, gate-logs/C4-verify.log:1003, tests/test_session_terminal.py:1726, tests/test_session_terminal.py:1821). |
| C5 Causal adequacy | PASS | A printed marker no longer silences a live question. Control records determine when to hold text, and the final read recovers queued output without extending capture (src/nl_shell/session.py:558–561, src/nl_shell/session.py:587–591, src/nl_shell/session.py:1142–1155). |
| T1 Structure | PASS | The terminal path retains filtering and bounded buffering. Runs without a terminal avoid the extra wait, and late reads respect both the remaining byte budget and deadline (src/nl_shell/session.py:1154, src/nl_shell/session.py:1240–1245, src/nl_shell/session_terminal.py:624). |
| T2 Shape | PASS | The threat model, architecture and protocol agree on the risk of missing final text and the distinction between display and capture (.oss-scanner/threat_model.md:574–597, docs/design/architecture/08-crosscutting-concepts.md:160–164, docs/design/specs/pty-protocol/v1.md:563–581, gate-logs/T2-threat-model.log:10). |
| T3 Runtime | PASS | The frozen run reports 8,504 passed, 2 skipped and 5 warnings (gate-logs/T3-suite.log:140). Local full collection lacked `bashwalker` (pyproject.toml:20). All 39 additional session checks passed locally with real PTYs and Linux process access (tests/test_session.py:60). |
| T4 Contribution | N/A | The PR description is drafted after Check and the required audit runs at publish (gate-logs/T4-contribution.log:10). The separate docs rerun passed all six checks, immutability, 94 links and the 30-ADR index (gate-logs/host-docs.log:18–23). |
| T5 Judgment | NEEDS-HUMAN [impl] | Make criterion 3 deterministic. Delaying the first PTY read by 550 ms let the test pass with `FORGED` and `AFTER` in one read and an empty final read. The 300 ms sleep can therefore mask loss after `E` (tests/test_session_terminal.py:1751–1756, tests/test_session_terminal.py:1779, brief.md:87). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to accept silent loss of final text after a printed marker followed by fd 3 closure or shell exit. These cases extend the prior sign-off and fall short of the issue’s display-or-report goal (brief.md:62, .oss-scanner/threat_model.md:587–591). |

**Timing evidence for T5.** In all four ordinary runs of the delayed-output test, the final read contained `AFTER`. With a single 550 ms pause before the first in-command `Session._read_pty` call, the healthy single-marker case passed while the tracker was still in `SENT` at the combined read. Have Bash wait for a bounded acknowledgement that the helper consumed `FORGED` before printing `AFTER`, then assert that `AFTER` remained unread until `E` (tests/test_session_terminal.py:1740–1764). This finding concerns test coverage. I observed no production failure in the patched runs.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversary: issue 176 (mirror-until-done-record)

**Could not refute the fix.** One documentation inaccuracy needs a change. The other bullets are notes.

## Finding

- NEEDS-HUMAN [impl] — `docs/design/specs/pty-protocol/v1.md:578` and `.oss-scanner/threat_model.md:592` say the hook's error output and the prompt can be shown when the command breaks the channel *and* moves fd 1. An intact channel is enough, and moving fd 1 is not the only trigger. I reproduced both cases on the patched tree with `PROMPT_COMMAND='echo HOOKOUT; echo HOOKERR >&2; sleep 0.1'` and no forged marker:
  - `exec >/dev/null` puts `HOOKERR` on the terminal.
  - `stty olcuc; echo hi` puts `HI`, `HOOKOUT`, `HOOKERR` and the prompt `$ ` on the terminal.

  Cause: until a marker is seen, `src/nl_shell/session.py:549` copies text even when `over` is true. The exception for a missing marker (`src/nl_shell/session.py:582`) covers only the last read. The base prints the same bytes, so this is not a regression and the code follows the brief's rule 1. The fix is wording: say that whenever no real marker arrives (fd 1 moved, or `stty olcuc`), hook text read before the last read is shown, and with `olcuc` the prompt too. `docs/design/specs/pty-protocol/v1.md:558` also wrongly gives "the command moved fd 1" as the only reason for a missing marker. Low severity (P3): extra text, not hidden text.

## Notes (no action required)

- `tests/test_session_terminal.py:1825` (`test_the_prompt_is_not_shown_when_the_real_marker_is_missing`) claims more than it shows. It passes because the PTY reads are held until `E`. With normal timing, the same command and a similar stderr hook do show the hook's text (see above). It does pin the last-read exception: removing that exception turns it red.
- `src/nl_shell/session.py:1201`: no test covers the control-channel check after the last read, which the brief's rule 4 requires. With `range(2)` changed to `range(0)`, all 202 tests in `tests/test_session_terminal.py` still pass. I found no real command that needs the check, because the check in the main loop normally gets there first. This is a coverage gap, not a shown defect.
- The C4 count of 29 red tests overstates the behavioural evidence. The tests that call `_read_tail` or the new `_Output.feed`/`finish` signatures (from `tests/test_session_terminal.py`, "the text held after a marker, and the last read of a run") fail on the base because that API does not exist there. The brief says criterion (9) tests new code. The tests for (1) to (4) drive `Session.run` with a real bash and are red for the right reason.

## Attempted to refute, could not

- **Evidence.** I re-ran 42 selected tests from the changed file on the patched tree: all green. I did not re-run the bundle's red leg; `gate-logs/C4-verify.log` shows it (29 failed, 173 passed). My own probe agrees: under CPU load, forged marker plus `seq 1 2000` plus a printing hook lost all output in 25 of 25 runs on the base and 0 of 25 on the patch. The 25 plain runs were exact on both.
- **Races under load** (two busy loops per CPU, 12 runs each, patched tree). `seq 1 3000; exit`, `seq 1 3000; kill -STOP $$`, and a forged marker before and after `seq 1 3000` followed by `LAST` were byte-exact. A forged marker with `exec 3>&-`, and junk on fd 3, never leaked the hook or the prompt.
- **Weak tests.** These mutants were all caught: no control check after a PTY read, only one check instead of two, no missing-marker exception, last read fed to the capture, no `_watch` (`src/nl_shell/pty_protocol.py`), no quiet wait. Two survived: the check after the last read (above), and leaving `_pending` out of the marker search in `finish`. The second ran only against the 42 selected tests.
- **Code reading.** I looked for a break in marker splitting, the hold limit, a marker before readline's end of the paste, moving the `E` handling out of `control()`, and runs without a terminal. I found none.

The test runs used the host's bash 5.3.9 and Python 3.14.4, not the gate's `.venv-bashwalker-0.3.0`.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: command output, including forged end markers; session state, including prompt hooks and control-channel disruption.

- No finding. Checked marker handling, PTY copying through the output filter, control-record ordering, prompt-hook separation, final-read bounds, and the patch's hostile-input tests. The documented residual limits are tracked known gaps.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Confirm whether merged or rejected work on the protocol tracker affects the decision to follow records after degradation (src/nl_shell/pty_protocol.py:224). The path search in brief.md:20 covers both session files only, and the disposable copy has one base commit and no remote.
- [ ] T5 Judgment — Make criterion 3 deterministic. Delaying the first PTY read by 550 ms let the test pass with `FORGED` and `AFTER` in one read and an empty final read. The 300 ms sleep can therefore mask loss after `E` (tests/test_session_terminal.py:1751–1756, tests/test_session_terminal.py:1779, brief.md:87).
- [ ] Validation — fitness-to-purpose — Decide whether to accept silent loss of final text after a printed marker followed by fd 3 closure or shell exit. These cases extend the prior sign-off and fall short of the issue’s display-or-report goal (brief.md:62, .oss-scanner/threat_model.md:587–591).
- [ ] `docs/design/specs/pty-protocol/v1.md:578` and `.oss-scanner/threat_model.md:592` say the hook's error output and the prompt can be shown when the command breaks the channel *and* moves fd 1. An intact channel is enough, and moving fd 1 is not the only trigger. I reproduced both cases on the patched tree with `PROMPT_COMMAND='echo HOOKOUT; echo HOOKERR >&2; sleep 0.1'` and no forged marker:
- [ ] The brief silently narrows #176’s “extra output reaches the stand-in terminal (or `mirror_dropped` is set).” Take the repro at `brief.md:16`, append `exec >/dev/null` after printing `AFTER`, and defer the read of `AFTER` until `D`. The real marker goes to fd 1 while `D` still goes to fd 3 (`src/nl_shell/session.py:215-218`). Rules at `brief.md:34,44,61-66` discard that text without a flag and forbid testing the exception. Get explicit acceptance for this narrower outcome or require delivery or a loss indication in this case.
- [ ] Criterion (5) and `brief.md:57,74` promise to suppress the hook and background bytes. Under the last-marker rule (`brief.md:44`), a delayed read containing the real marker, hook text, then a background job’s text and another marker releases both texts. The hook need never print a marker. Any attached writer shares this stream (`src/nl_shell/session.py:888-902`), and §6.6 prohibits direct display (`docs/design/specs/pty-protocol/v1.md:615-620`). Resolve this case in the rule and test it, or explicitly qualify both promises and the gap at `brief.md:64`.
- [ ] Criterion (6) lacks a stable byte baseline on degraded runs. A changed hook snapshot stores the snapshot but returns no `E` event (`src/nl_shell/pty_protocol.py:291-304`). Main then builds `SessionDegraded.result` from whatever PTY bytes it already read, skipping the wait for the marker (`src/nl_shell/session.py:1044-1051,1082-1087,1152`). Specify whether the last read at `brief.md:45` is mirror-only here. Pin the expected capture with PTY reads held back for a command that prints text and changes `PS0` (`tests/test_session.py:547-551`).
- [ ] Criterion (4) adds a separate defect. With no forged marker, `exit` and a stopped shell lose unread output through the degraded return path (`src/nl_shell/session.py:1082-1091,1116-1117,1447-1455`), independently of the early return in `_Output.feed` at `:498-500`. The tracker describes an adversarial marker print. Split out ordinary exit/stop recovery and the unconditional wait on every terminal run (`brief.md:45,51-57`), or justify why #176 requires that added latency even when the real marker has already been consumed.
- [ ] C1 Spec — Confirm that the path-based review covers closed or rejected alternatives that could affect the chosen output rule. `brief.md:20` lists both session files, merged work and the earlier #157 review, but the supplied history contains only one synthetic base commit and no PR refs or remote.
- [ ] `brief.md:7–9,27–29` promises every command byte and no prompt-hook output, but `D` carries no PTY byte offset. Bash writes the real marker before `D`, then runs the user hook (`src/nl_shell/session.py:208–218`). With `D` already queued, the same PTY bytes `M X M` can mean a command printed `M X` before the real marker, or the real marker preceded a hook printing `X M`. Only the first case should display `X`. Specify how to distinguish these cases or explicitly bound the guarantee and flag any required protocol change.
- [ ] Case (3) does not force the ordering claimed in `brief.md:30`. Printing just before exit can put the entire tail in the first PTY read, which runs before control handling (`src/nl_shell/session.py:1040–1043,1412–1415`). A fix that still skips queued bytes at `E` could pass. Require a controlled read sequence with the forged marker already consumed, `D` and `E` processed while the tail remains unread, and an assertion that the tail appears exactly once without hook text (`src/nl_shell/session.py:1004–1016,1091–1096`).
- [ ] `brief.md:15` scopes the documentation change to §6.2. Reconcile the marker definition in `docs/design/specs/pty-protocol/v1.md:210–213` and the ban on directly displaying bytes read after done at lines 489–498 with the required late drain. Include §8.4 of `docs/design/architecture/08-crosscutting-concepts.md:137–146` in the same patch as required by `AGENTS.md:69–71`.
- [ ] `brief.md:23` asserts M0, but the only tracker comment says “Milestone left for the maintainer” (`notes.json`), and the supplied record has no milestone field. Mark M0 as unconfirmed or cite the maintainer’s assignment. `docs/design/adr/0026-issue-priority-scheme.md:119–121` reserves that decision for the maintainer.
- [ ] C1 Spec — Confirm the prior decision on #157 still permits this scope. The brief records path-based review of both session files, merged work and the earlier deferral, but the disposable history has only one base commit and cannot establish the closed-work disposition (`brief.md:20`).
- [ ] C3 Change — Decide whether to accept a third limit on prompt isolation. A missing D on a still-open channel can expose the hook and prompt even when the hook prints no marker. The plan allows two limits and excludes forged control records (`brief.md:15`, `brief.md:32`, `docs/design/specs/pty-protocol/v1.md:565`).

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
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — T5 Judgment — Make criterion 3 deterministic. Delaying the first PTY read by 550 ms let the test pass with `FORGED` and `AFTER` in one read and an empty final read. The 300 ms sleep can therefore mask loss after `E` (tests/test_session_terminal.py:1751–1756, tests/test_session_terminal.py:1779, brief.md:87).; `docs/design/specs/pty-protocol/v1.md:578` and `.oss-scanner/threat_model.md:592` say the hook's error output and the prompt can be shown when the command breaks the channel *and* moves fd 1. An intact channel is enough, and moving fd 1 is not the only trigger. I reproduced both cases on the patched tree with `PROMPT_COMMAND='echo HOOKOUT; echo HOOKERR >&2; sleep 0.1'` and no forged marker:. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
