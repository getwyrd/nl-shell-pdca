# Result — issue 170 / ctrl-c-cancels-model-request

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: Pressing Ctrl-C while a model request is waiting ends the whole REPL instead of cancelling the request. `TeacherClient.complete` abandons the request and lets `KeyboardInterrupt` through on purpose; `Repl._propose` catches only `BackendError` (`src/nl_shell/repl.py:391-394`), and `Repl.run` guards only the line read (`:210-216`), not the reply (`:223`). A large `timeout_s` is allowed, so Ctrl-C is the only way out of a hung server. [Issue #170](https://github.com/getwyrd/nl-shell/issues/170).
- Success criterion: In `tests/test_teacher_client.py`, a real TCP fake server accepts the request and never answers, with a client timeout well above the test's own bound. SIGINT is sent to the process once the server has the request. The ordinary request is `show me the disk usage` and the follow-up is `list the files in this folder`; both route to the model even on a host with a program called `show`. Then: `Repl.run()` does not raise; the output holds exactly one line for that request, `Model request cancelled.`; the next input line is read and answered normally by a server that does answer; `run()` returns 0 at end of input. Within `BOUND_S` (2 s, `tests/test_teacher_client.py:39`) of the SIGINT, while the server is still up and well before the client timeout, two things have happened: the REPL has asked for the next line, and the server has read end of file or a reset on the first request's socket. The server's requests, in order, are exactly the first request and the follow-up, checked by their bodies, so a signal that lands on the follow-up cannot pass. The same holds for a staged request (`@ …`).
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: A Ctrl-C that arrives while the REPL waits for a model proposal cancels that request and returns to the prompt. / out of scope: the `@@` agent loop, which already catches it, cleans up its credentials and replies "Agent loop did not complete." (`src/nl_shell/repl.py:453`) and must keep doing exactly that; `TeacherClient`, whose pass-through is intended; the "model unavailable" state of ADR-0018 §7 (#119); Ctrl-C while a command runs, which goes to the PTY.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (2 of 84 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: src/nl_shell/repl.py
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Issue #170 should let Ctrl-C cancel an ordinary or staged (`@`) model request and return to the prompt without ending the REPL.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Both routes have observable success criteria. The next prompt and first socket closure must occur within two seconds of SIGINT, followed by a distinct answered request and clean EOF (`brief.md:7–8`). |
| C2 Reproduction (red pre-fix) | PASS | Both pre-fix traces show the interrupt escaping the client wait through `Repl.run()`, and both tests report that specific failure (`gate-logs/C4-verify.log:67–78,125,174,225–235,283,332`). |
| C3 Change | PASS | Ordinary and staged proposals share the affected wait. Line editing, command submission and agent cleanup retain separate interrupt handling (`src/nl_shell/repl.py:217–219,238–246,365,394–400,452–462`). |
| C4 Verification (red→green) | PASS | The TCP gate recorded only the two cancellation cases failing without the fix and all 84 passing with it, with no collection or setup errors (`gate-logs/C4-verify.log:10–15,336–340`). Local TCP creation was denied on both legs (`tests/test_teacher_client.py:163`). |
| C5 Causal adequacy | PASS | The client already abandons an interrupted exchange. Handling the interrupt at the proposal wait lets the loop resume before parsing, assessment or review, without treating cancellation as server failure (`src/nl_shell/teacher_client.py:540–550`, `src/nl_shell/repl.py:394–403,413`). |
| T1 Structure | PASS | The server records the body before signalling. The next read requires peer EOF or reset before sending the follow-up, and ordered bodies and exact output rule out cancelling the wrong turn (`tests/test_teacher_client.py:85–96,735–745,855–891`). |
| T2 Shape | PASS | The runtime view and threat model agree on cancellation before gating. The revised TLS and DNS caveats match when the client can take ownership of a socket and stop a send (`docs/design/architecture/06-runtime-view.md:36–37`, `.oss-scanner/threat_model.md:205–210`, `src/nl_shell/teacher_client.py:377–383,442–464,586–588`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The patched suite recorded 7,791 passes, two skips and five PTY deprecation warnings (`gate-logs/T3-suite.log:120–131`). Locally 25 client tests passed, but missing `bashwalker` prevented REPL suite collection (`src/nl_shell/gate/rules.py:16`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The mandatory publish gate will audit the contribution artifacts (`gate-logs/T4-contribution.log:10`). The separate host docs checks passed on rerun (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN | Confirm that merged and closed or rejected work on the affected paths leaves #170 open to this fix. The brief records that search for `src/nl_shell/repl.py` only, and the single-commit copy has no PR history to settle prior decisions on the other paths (`brief.md:17`, `patch.diff:1,18,32,55`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether immediate prompt recovery and “Model request cancelled.” meet user expectations when a pending lookup or TLS handshake can continue after cancellation (`src/nl_shell/repl.py:47`, `.oss-scanner/threat_model.md:205–210`). |

### Independent checks

- I stashed only the production fix, ran both new cases, restored the stash and repeated them. Both runs stopped at loopback socket creation with `PermissionError` before the REPL ran. The restored diff matched `patch.diff` byte for byte. The TCP verdict rests on the captured gate run.
- For a separate signal check, I loaded the unchanged REPL class definitions from each revision in isolation because the gate dependency was missing. I sent real SIGINT while an audit hook held the client at name lookup. Both routes escaped after one read before the fix. With the fix, both printed exactly one cancellation line, read again and returned 0 at EOF in about 31 ms. This check did not exercise TCP closure or an answered follow-up.
- With executable files named `show` and `list` on PATH, the router classified both test requests as natural language and the shorter “show disk usage” as a command (`src/nl_shell/router.py:140–147`, `tests/test_teacher_client.py:851`).
- The changed paths include both the REPL and threat model. The six docs checker tests and immutability check passed, with zero broken links across 94 links and zero index problems across 30 ADRs.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 170, ctrl-c-cancels-model-request

**Result: I tried to refute the evidence, the fix and the new documentation claims, and could not.** No NEEDS-HUMAN findings.

I ran everything on copies of the target (Python 3.13.17, pinned parser versions). The target itself was not changed.

- **Red→green holds.** `tests/test_teacher_client.py:848`: with only `src/nl_shell/repl.py` reverted, both parameters fail at the `pytest.fail` for an escaped `KeyboardInterrupt`. With the fix both pass, and passed 25 times out of 25 when repeated. The test goes through the real `Repl.run`, `TeacherClient.complete`, a TCP socket and a process SIGINT, with no mock. This agrees with `gate-logs/C4-verify.log` (2 of 84 failed, then 84 passed).
- **Three failures in my runs come from my sandbox, not the patch.** Three Unix-socket tests in the same file failed with `PermissionError: Operation not permitted`, with and without the fix, because my sandbox refuses Unix sockets. They pass in the C4 gate log. I therefore did not test cancellation over a Unix socket myself.
- **The test can fail for the right reason.** I replaced `exchange.abandon()` in `TeacherClient.complete` with `pass`. Both parameters then failed, so the closed-connection assertion (`tests/test_teacher_client.py:848`) does check the socket and not only the reply text.
- **The TLS exception in `.oss-scanner/threat_model.md:205-210` is accurate (iteration 2's finding).** With an `https://` server that stalls in the handshake and `timeout_s=4`, the prompt came back in about 0.1 ms and the server saw end of file after 3.8 s, at the request's deadline.
- **"One exception" does not miss a hanging TCP connect.** With a full listen backlog, so that `connect` blocks, the worker ended within about 0.1 ms of the cancel for both `http` and `https`. The name-lookup sentence I checked only by reading `_TcpConnection._open`, not by running it.
- **Second Ctrl-C: a crash exists, but I do not count it against this patch.** `src/nl_shell/repl.py:398` catches only `KeyboardInterrupt`. Two SIGINTs sent back to back with no gap made `threading.Event.wait` raise `RuntimeError('release unlocked lock')`, which left `Repl.run()` in 3 of 60 runs. With gaps of 10 µs, 100 µs, 1 ms, 10 ms and 30 ms it was 0 of 60 each, so a person at a keyboard is very unlikely to hit it. The race is in the standard library's wait, reached through `TeacherClient`, which the brief puts out of scope.
- **Scope and kept behaviour, by reading.** The new handler wraps only `self._backend.complete` (`src/nl_shell/repl.py:395-399`) and returns before `proposal.parse`, the gate and the review. It also covers the retry without untrusted items, which uses the same loop. The `@@` agent loop has its own handler and is unchanged. The reply does not say the server failed.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs this diff touches: none.

No attacker-reachable input touched. The changed branch at `src/nl_shell/repl.py:398` handles the user's Ctrl-C while waiting for a proposal; it returns before parsing model output, assessing it, reviewing it, or running a command. The new ordinary and staged request tests check that cancellation returns to the prompt and the first request's socket closes. No security finding.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Confirm that merged and closed or rejected work on the affected paths leaves #170 open to this fix. The brief records that search for `src/nl_shell/repl.py` only, and the single-commit copy has no PR history to settle prior decisions on the other paths (`brief.md:17`, `patch.diff:1,18,32,55`).
- [x] Validation — fitness-to-purpose — Decide whether immediate prompt recovery and “Model request cancelled.” meet user expectations when a pending lookup or TLS handshake can continue after cancellation (`src/nl_shell/repl.py:47`, `.oss-scanner/threat_model.md:205–210`).
- [x] The repro can bypass the model. If `show` is on the host’s PATH, the three-word `show disk usage` in `brief.md:13` routes to command review (`src/nl_shell/router.py:122-124,132-147`, `src/nl_shell/repl.py:234-237`). Pytest preserves the host PATH (`tests/conftest.py:74`). Use unambiguous English such as `show me the disk usage` for the ordinary request and a distinct, equally unambiguous follow-up. Check the two POST bodies in order so a signal on the follow-up cannot count as cancelling the first request.
- [x] “Far less than the client timeout” and “the server sees the connection close” (`brief.md:7`) leave room to count a late timeout as abandonment. `Fake.stall` only waits on an event, and the handler closes its own connection when the script returns (`tests/test_teacher_client.py:68-69,92-97`). Require both the next prompt read and peer EOF or reset on the first socket within `BOUND_S` (2 seconds, `tests/test_teacher_client.py:36-39`) of SIGINT, before server teardown and well before the client deadline.
- [x] `brief.md:20` presents M0 as assigned. The triage comment says “Milestone left for the maintainer,” and `notes.json` contains no milestone field. ADR-0026 reserves assignment to the maintainer (`sources/design/adr/0026-issue-priority-scheme.md:119-120`). Mark M0 as unconfirmed unless the planner can cite a later assignment.
- [x] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Confirm whether merged or rejected work on `tests/test_teacher_client.py` affects the regression criteria — the brief records both history checks only for `src/nl_shell/repl.py`, and the local snapshot has one commit and no PR history (`brief.md:7`, `brief.md:17`).
- [x] `src/nl_shell/repl.py:402` and `:405` (P3, scope decision): the new `except` covers only `backend.complete`. A Ctrl-C that lands just after the answer arrives still ends the REPL, because parsing and gate classification run unguarded under `Repl.run` (`src/nl_shell/repl.py:226`).
- [x] T5 Judgment — Confirm whether merged or rejected work on `tests/test_teacher_client.py` and `.oss-scanner/threat_model.md` affects this approach. The prior-art record covers only `src/nl_shell/repl.py` (`brief.md:17`), and the single-commit target cannot settle the other paths.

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
- Plan advisory: 3 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up to file: Ctrl-C just after the model answers (during parsing/gate classification) still ends the REPL (`src/nl_shell/repl.py`, `Repl.run`).
