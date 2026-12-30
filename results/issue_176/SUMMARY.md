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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (30 of 203 failed), green with it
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

Issue #176 asks nl-shell to keep questions visible after a command prints the end marker and recover unread output when Bash exits or stops.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines what must be visible before a user replies, which bytes may be lost at completion, and what the capture must retain (`brief.md:7`, `brief.md:42–54`). |
| C2 Reproduction (red pre-fix) | PASS | With production changes stashed, real Bash showed only `before` and omitted `AFTER`. The exit and stop cases also lost lines before 3000 (`tests/test_session_terminal.py:1731`, `tests/test_session_terminal.py:1900`, `gate-logs/C4-verify.log:527`, `gate-logs/C4-verify.log:554`). |
| C3 Change | NEEDS-HUMAN | Confirm whether merged or rejected work on `src/nl_shell/pty_protocol.py:224` affects the decision to follow records after degradation. The path search in `brief.md:20` covers only the two session modules, and this target has one base commit. |
| C4 Verification (red→green) | PASS | My rollback reproduced the same 30 failures among 203 tests. Restoring the patch gave 203 passes, including visible questions and complete output after exit or stop (`gate-logs/C4-verify.log:14`, `gate-logs/C4-verify.log:1062`). |
| C5 Causal adequacy | PASS | A printed marker can no longer silence a question while input is forwarded. The direct repro showed `before` and `AFTER` on screen while the capture still held only `before` (`src/nl_shell/session.py:551–561`, `src/nl_shell/session.py:1133–1144`, `tests/test_session_terminal.py:1742–1754`). |
| T1 Structure | PASS | Late bytes still pass through the terminal filter, cannot extend the result, and incur no final wait on runs without a terminal (`src/nl_shell/session.py:587–599`, `src/nl_shell/session.py:1154–1155`, `src/nl_shell/session_terminal.py:618–625`). |
| T2 Shape | PASS | The spec, architecture and threat model agree on when capture and display end. Both documented intact-channel cases exposed hook output in my rerun (`docs/design/specs/pty-protocol/v1.md:579–584`, `docs/design/architecture/08-crosscutting-concepts.md:160–165`, `.oss-scanner/threat_model.md:592–597`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | All 214 session tests and 203 terminal tests passed locally. Missing `bashwalker` prevented a local full-suite run. The frozen suite ran with 8,505 passes, 2 skips and 5 warnings (`gate-logs/T3-suite.log:130–141`). |
| T4 Contribution | N/A | The PR description is drafted after Check, so the contribution audit runs at publish (`gate-logs/T4-contribution.log:10`). The separate host docs gate passed on rerun (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | PASS | With the first PTY read delayed by 550 ms, all four healthy and degraded cases put `AFTER` exactly once in the final read and left `FORGED` out of it. The prior timing ambiguity is resolved (`tests/test_session_terminal.py:1798–1815`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether #176 can close with silent loss after a printed marker and `exit` or fd 3 closure. Suppressing indistinguishable hook text can hide a command’s final message without setting `mirror_dropped` (`brief.md:62`, `docs/design/specs/pty-protocol/v1.md:574–578`). |

**Independent checks**

- Bash 5.3.9 ran on real PTYs with ptyprocess 0.7.0. The session read live child syscall state with ptrace scope 1 and legacy TIOCSTI disabled (`brief.md:17`, `src/nl_shell/session.py:1300–1306`, `src/nl_shell/session.py:1537–1551`).
- With PTY reads delayed until Bash exited, I saw only `BEFORE` both when the command printed a marker and `AFTER` before exiting and when the command closed fd 3 and the hook printed `AFTER` before exiting. Both runs degraded on channel closure without `D` (`brief.md:44`).
- With `D` present and the marker missing, redirecting stdout showed `HOOKERR`. Uppercasing terminal output with `stty olcuc` showed `HOOKOUT`, `HOOKERR` and the prompt. Both outcomes also occurred on the base (`.oss-scanner/threat_model.md:592–597`).
- Across 6,000 varied PTY splits and final reads, command text appeared once, hook text stayed off screen and the last read never changed capture. The deadline and size tests passed (`tests/test_session_terminal.py:2189`, `tests/test_session_terminal.py:2243`).
- All six docs checker tests passed. Immutability passed, all 94 links resolved and the index covered 30 ADRs without errors (`gate-logs/host-docs.log:18–23`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 176, mirror-until-done-record

One concrete case breaks the literal wording of criterion (5). I could not refute the red→green evidence.

## Findings

- NEEDS-HUMAN [human] — **Junk on fd 3 without a newline still puts the prompt hook's text on the terminal. `main` hides it.** `src/nl_shell/session.py:1142`, `src/nl_shell/pty_protocol.py:241`.
  - Case: `PROMPT_COMMAND='echo HOOK-TEXT'`, command `printf 'mine\n'; printf 'Z ' >&3`. No forged marker, no background job.
  - Result on the patched tree with a real bash 5.3: the terminal shows `mine\r\nHOOK-TEXT\r\n`. On the base source it shows `mine\r\n`. Both then raise `SessionDegraded` ("'H' arrived out of order").
  - Cause: the junk joins the next record into `Z D 1 0 0`. That is a well-formed record of an unknown type, so it is ignored. `D` is lost, but `command_over` stays False until `H` arrives, and the hook's text read before that is copied at once.
  - `sleep 0.3 & printf 'mine\n'; exec 3>&-` has the same effect: the hook's text, bash's "Bad file descriptor" errors and the prompt are shown. `main` shows none of them.
  - Why a human must decide: the brief contradicts itself. Criterion (5) says the hook's line stays hidden "also when the command closes fd 3 or writes junk to it". Limit 3 accepts extra text whenever a command keeps `D` from arriving. If limit 3 wins, no code change is needed, but criterion (5) is not met as written. The documented limit (`docs/design/specs/pty-protocol/v1.md:571`, `.oss-scanner/threat_model.md:583`) names only the background-job example and "about 1 s later"; the `Z ` case needs no job and degrades as soon as `H` arrives. The leaked text is extra, filtered text, not hidden output.

- **C4's green does not cover that case.** `tests/test_session_terminal.py:2021` tests junk only as `echo junk >&3`, which is newline-terminated and malformed, so the channel counts as broken at once. It also always delays the PTY reads until bash is at its prompt or gone. With reads delayed like that, the `Z ` case passes too; it fails only with normal timing. This is a consequence of the finding above, not a separate item.

- **Minor test gap, no action required.** Changing the second `range(2)` (`src/nl_shell/session.py:1201`, in `_finish_copy`) to `range(1)` fails none of the 61 tests I selected. No selected test has both unread records and a closed channel at the last read. I found no wrong behaviour there.

## Attempted and not refuted

- **Red→green.** `gate-logs/C4-verify.log` shows 30 of 203 failing without the fix and 203 passing with it. I did not re-run the full red leg. I re-ran 39 of the new and related tests on the patched tree and they pass. The end-to-end tests drive the real `Session.run` with a real bash. Several of the 30 red tests call helpers that do not exist on `main` (`_read_tail`, the new `_Output.feed` signature), so they are red by construction; the end-to-end tests for criteria (1) to (4) are red too.
- **Can the tests fail?** I broke the fix in 12 ways (control check after a read, `command_over` on a closed channel, following records after degrading, the capture guard, the hold limit, last versus first marker, the 10/50 ms wait, and others). 11 were caught; the exception is the gap above.
- **Carry-forward, criterion (3) determinism.** The sleep is gone. `tests/test_session_terminal.py:1787` prints `AFTER` only once `FORGED` is on the terminal, and asserts that nothing past `FORGED` was read before `E`.
- **Carry-forward, documentation.** `docs/design/specs/pty-protocol/v1.md` §6.2 and the threat model now say that an intact channel is enough for the hook's text to show when no marker arrives.
- **Load.** 43 selected tests passed 4 times out of 4 with 24 busy loops on 16 CPUs.
- **Other inputs.** An `EXIT` trap with `exit`, unfinished input (`if`, an open quote), and output ending in a lone ESC gave the same terminal text and result as the base source. Malformed junk without a newline (`printf junk >&3`, `printf 'D 1' >&3`) and a complete unknown record (`printf 'Z\n' >&3`) do not leak the hook's text.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: command output (including background and prompt-hook output) and session state that changes the prompt hook or control channel.

No finding. These inputs reach the PTY copy and control-record boundary; checked forged and split markers, output read after `D`/`E`, degraded or closed control channels, hook output, and the tail read's byte and time limits. The patch's tests exercise those attacker-reachable cases, including a forged marker followed by an interactive prompt.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C3 Change — Confirm whether merged or rejected work on `src/nl_shell/pty_protocol.py:224` affects the decision to follow records after degradation. The path search in `brief.md:20` covers only the two session modules, and this target has one base commit.
- [x] Validation — fitness-to-purpose — Decide whether #176 can close with silent loss after a printed marker and `exit` or fd 3 closure. Suppressing indistinguishable hook text can hide a command’s final message without setting `mirror_dropped` (`brief.md:62`, `docs/design/specs/pty-protocol/v1.md:574–578`).
- [x] **Junk on fd 3 without a newline still puts the prompt hook's text on the terminal. `main` hides it.** `src/nl_shell/session.py:1142`, `src/nl_shell/pty_protocol.py:241`.
- [x] The brief silently narrows #176’s “extra output reaches the stand-in terminal (or `mirror_dropped` is set).” Take the repro at `brief.md:16`, append `exec >/dev/null` after printing `AFTER`, and defer the read of `AFTER` until `D`. The real marker goes to fd 1 while `D` still goes to fd 3 (`src/nl_shell/session.py:215-218`). Rules at `brief.md:34,44,61-66` discard that text without a flag and forbid testing the exception. Get explicit acceptance for this narrower outcome or require delivery or a loss indication in this case.
- [x] Criterion (5) and `brief.md:57,74` promise to suppress the hook and background bytes. Under the last-marker rule (`brief.md:44`), a delayed read containing the real marker, hook text, then a background job’s text and another marker releases both texts. The hook need never print a marker. Any attached writer shares this stream (`src/nl_shell/session.py:888-902`), and §6.6 prohibits direct display (`docs/design/specs/pty-protocol/v1.md:615-620`). Resolve this case in the rule and test it, or explicitly qualify both promises and the gap at `brief.md:64`.
- [x] Criterion (6) lacks a stable byte baseline on degraded runs. A changed hook snapshot stores the snapshot but returns no `E` event (`src/nl_shell/pty_protocol.py:291-304`). Main then builds `SessionDegraded.result` from whatever PTY bytes it already read, skipping the wait for the marker (`src/nl_shell/session.py:1044-1051,1082-1087,1152`). Specify whether the last read at `brief.md:45` is mirror-only here. Pin the expected capture with PTY reads held back for a command that prints text and changes `PS0` (`tests/test_session.py:547-551`).
- [x] Criterion (4) adds a separate defect. With no forged marker, `exit` and a stopped shell lose unread output through the degraded return path (`src/nl_shell/session.py:1082-1091,1116-1117,1447-1455`), independently of the early return in `_Output.feed` at `:498-500`. The tracker describes an adversarial marker print. Split out ordinary exit/stop recovery and the unconditional wait on every terminal run (`brief.md:45,51-57`), or justify why #176 requires that added latency even when the real marker has already been consumed.
- [x] C1 Spec — Confirm that the path-based review covers closed or rejected alternatives that could affect the chosen output rule. `brief.md:20` lists both session files, merged work and the earlier #157 review, but the supplied history contains only one synthetic base commit and no PR refs or remote.
- [x] `brief.md:7–9,27–29` promises every command byte and no prompt-hook output, but `D` carries no PTY byte offset. Bash writes the real marker before `D`, then runs the user hook (`src/nl_shell/session.py:208–218`). With `D` already queued, the same PTY bytes `M X M` can mean a command printed `M X` before the real marker, or the real marker preceded a hook printing `X M`. Only the first case should display `X`. Specify how to distinguish these cases or explicitly bound the guarantee and flag any required protocol change.
- [x] Case (3) does not force the ordering claimed in `brief.md:30`. Printing just before exit can put the entire tail in the first PTY read, which runs before control handling (`src/nl_shell/session.py:1040–1043,1412–1415`). A fix that still skips queued bytes at `E` could pass. Require a controlled read sequence with the forged marker already consumed, `D` and `E` processed while the tail remains unread, and an assertion that the tail appears exactly once without hook text (`src/nl_shell/session.py:1004–1016,1091–1096`).
- [x] `brief.md:15` scopes the documentation change to §6.2. Reconcile the marker definition in `docs/design/specs/pty-protocol/v1.md:210–213` and the ban on directly displaying bytes read after done at lines 489–498 with the required late drain. Include §8.4 of `docs/design/architecture/08-crosscutting-concepts.md:137–146` in the same patch as required by `AGENTS.md:69–71`.
- [x] `brief.md:23` asserts M0, but the only tracker comment says “Milestone left for the maintainer” (`notes.json`), and the supplied record has no milestone field. Mark M0 as unconfirmed or cite the maintainer’s assignment. `docs/design/adr/0026-issue-priority-scheme.md:119–121` reserves that decision for the maintainer.
- [x] C1 Spec — Confirm the prior decision on #157 still permits this scope. The brief records path-based review of both session files, merged work and the earlier deferral, but the disposable history has only one base commit and cannot establish the closed-work disposition (`brief.md:20`).
- [x] C3 Change — Decide whether to accept a third limit on prompt isolation. A missing D on a still-open channel can expose the hook and prompt even when the hook prints no marker. The plan allows two limits and excludes forged control records (`brief.md:15`, `brief.md:32`, `docs/design/specs/pty-protocol/v1.md:565`).
- [x] C3 Change — Confirm whether merged or rejected work on the protocol tracker affects the decision to follow records after degradation (src/nl_shell/pty_protocol.py:224). The path search in brief.md:20 covers both session files only, and the disposable copy has one base commit and no remote.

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
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- File an issue: a command that writes an unfinished record to fd 3 (`printf 'Z ' >&3`) gets the prompt hook's text shown on the terminal; `main` hides it (3 of 3 runs at sign-off). Swallowing `D` this way needs no background job, so also correct the "about 1 s later" limit in pty-protocol v1 §6.2 and the threat model, and add a test with normal read timing. The other accepted gaps are in #343.
