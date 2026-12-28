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

Issue #170 asks that Ctrl-C cancel a pending ordinary or staged (`@`) model request, close its connection and return to the prompt within two seconds so the next request can succeed.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The two-second deadline covers both prompt recovery and server-observed disconnect. Ordered request bodies distinguish a successful retry from an interrupt on the wrong turn (`brief.md:7`). |
| C2 Reproduction (red pre-fix) | PASS | Both request modes lost the session after one read while the client was waiting. Pytest recorded two failures and completed the other 82 tests (`gate-logs/C4-verify.log:96–98`, `:216`, `:296–298`, `:416–423`). |
| C3 Change | PASS | Ordinary and staged proposals share the affected wait. Prompt editing, command submission and agent cleanup retain separate interrupt handling (`src/nl_shell/repl.py:217–219`, `:236–246`, `:363–366`, `:394–401`, `:454–464`). |
| C4 Verification (red→green) | PASS | The frozen run went from two targeted failures to 84 passes. Both cases require one cancellation, a timely prompt and socket close, the ordered follow-up and a clean exit (`gate-logs/C4-verify.log:10–15`, `:420–424`, `tests/test_teacher_client.py:905–915`). |
| C5 Causal adequacy | PASS | The client already shuts down an interrupted exchange. Handling the escaping interrupt at the proposal wait lets the loop resume before any cancelled response can reach assessment or review (`src/nl_shell/teacher_client.py:394–403`, `:538–550`, `src/nl_shell/repl.py:394–405`). |
| T1 Structure | PASS | The regression exercises both entry paths through the existing TCP fixture and restores the prior SIGINT handler after each case, keeping the signal change local to the test (`tests/test_teacher_client.py:152–168`, `:837–849`). |
| T2 Shape | PASS | The threat model now explicitly covers connection closure and exclusion of cancelled output from the gate, review and bash. This resolves the prior round’s documentation concern (`.oss-scanner/threat_model.md:205–207`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen suite recorded 7,791 passes, two skips and five forkpty deprecation warnings, with no failures (`gate-logs/T3-suite.log:120–131`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution audit runs again at publish (`gate-logs/T4-contribution.log:8–10`). The separate host documentation checks passed locally and in `gate-logs/host-docs.log:18–23`. |
| T5 Judgment | NEEDS-HUMAN | Confirm whether merged or rejected work on `tests/test_teacher_client.py` and `.oss-scanner/threat_model.md` affects this approach. The prior-art record covers only `src/nl_shell/repl.py` (`brief.md:17`), and the single-commit target cannot settle the other paths. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether “Model request cancelled.” and an immediate return to the prompt give users enough feedback in both modes, given that the sent request can remain visible in `:context` (`brief.md:24–27`, `src/nl_shell/repl.py:47`, `:393–401`). |

### Independent checks

- I stashed only the production fix, ran the two regression cases, restored the fix and repeated them. Both attempts and full-suite collection stopped on missing `bashwalker` (`pyproject.toml:20`). This sandbox also denied TCP socket creation. The C4 and T3 counts above come from the frozen logs. The restored diff matched `patch.diff` byte for byte.
- I ran the base and patched `Repl` class in isolation with real SIGINT and `TeacherClient.complete`, substituting an in-memory wait for HTTP. In both modes the base propagated the interrupt after one read. Both patched runs abandoned the exchange, printed one cancellation line, answered a follow-up clarification and returned 0 at EOF. The TCP disconnect and gate assertions are supported by the frozen pytest run (`tests/test_teacher_client.py:856–871`, `:905–915`).
- The host documentation rerun passed all six checker tests, the immutability check, 94 relative links and 30 ADR index entries. The target’s changed paths matched the threat-model gate evidence (`gate-logs/T2-threat-model.log:10`).
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 170

One finding, on the accuracy of the new threat-model text. I could not refute the fix for the brief's stated case (a hung plain-HTTP server).

- NEEDS-HUMAN [impl] — `.oss-scanner/threat_model.md:206-207` says without qualification that Ctrl-C cancels the request and "its connection is closed". That is false for an `https://` endpoint that stalls in the TLS handshake. `context.wrap_socket` detaches the tracked socket, and the new TLS socket is adopted only after the handshake ends (`src/nl_shell/teacher_client.py:449-450`), so `_Exchange.abandon` has no live socket to shut down.
  - **Reproduced on the patched source:** the listener accepted TCP, read the ClientHello and never replied, with `timeout_s=8`. After SIGINT the prompt came back and `Model request cancelled.` was printed at once, but the server saw the connection close only 7.65 s later, at the client's deadline. The same probe over `http://` closed at once.
  - **Effect:** with a large `timeout_s`, which is the brief's motivating case, the connection and its worker thread stay alive for that whole time, once per cancel.
  - **Fix within this diff:** narrow the sentence, for example "the client abandons it, and nothing from it reaches the gate, the review or bash". The "nothing reaches the gate" half holds. The client behaviour is older than this patch and `TeacherClient` is out of scope in the brief, so it belongs in a follow-up issue. The T2 gate pass shows only that the file was touched, not that the text is right.

## Attempted, could not refute

- **Red to green evidence** (`tests/test_teacher_client.py:834-915`): I re-ran the new test six times on each side, in copies of the target. Both parameters failed every time with the old `repl.py` and passed every time with the patch. The red comes from the escaping `KeyboardInterrupt`, as `gate-logs/C4-verify.log` also shows.
- **Production path:** the test drives the real `Repl.run`, `TeacherClient` and a TCP socket. The gate spy calls through to the real classifier. Ordered request bodies stop a signal that lands on the follow-up from passing.
- **Repeated Ctrl-C** (`src/nl_shell/repl.py:398-401`): 1,500 cancels, each with a second SIGINT 0 to 30 ms after the first. None ended the REPL. This is sampling, not proof that no window exists.
- **Agent loop:** the new `except` is only in `_propose`, so the `@@` path keeps its own handler and reply (`src/nl_shell/repl.py:460`).

## Limits of this run

- I used Python 3.13 in a scratch environment and ran only `tests/test_teacher_client.py`, not the whole suite. For that I rely on `gate-logs/T3-suite.log` (7791 passed, 2 skipped).
- Tests here that use a Unix socket fail with `PermissionError`, because this sandbox forbids such sockets. That is an environment fault, not a finding; I tested cancelling over TCP only, not over the default Unix socket.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: none.

No attacker-reachable input touched: the changed REPL branch handles the user's Ctrl-C before model output is parsed or sent to the gate; the patch does not change processing of model responses or other untrusted text. No finding.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Confirm whether merged or rejected work on `tests/test_teacher_client.py` and `.oss-scanner/threat_model.md` affects this approach. The prior-art record covers only `src/nl_shell/repl.py` (`brief.md:17`), and the single-commit target cannot settle the other paths.
- [ ] Validation — fitness-to-purpose — Decide whether “Model request cancelled.” and an immediate return to the prompt give users enough feedback in both modes, given that the sent request can remain visible in `:context` (`brief.md:24–27`, `src/nl_shell/repl.py:47`, `:393–401`).
- [ ] `.oss-scanner/threat_model.md:206-207` says without qualification that Ctrl-C cancels the request and "its connection is closed". That is false for an `https://` endpoint that stalls in the TLS handshake. `context.wrap_socket` detaches the tracked socket, and the new TLS socket is adopted only after the handshake ends (`src/nl_shell/teacher_client.py:449-450`), so `_Exchange.abandon` has no live socket to shut down.
- [ ] The repro can bypass the model. If `show` is on the host’s PATH, the three-word `show disk usage` in `brief.md:13` routes to command review (`src/nl_shell/router.py:122-124,132-147`, `src/nl_shell/repl.py:234-237`). Pytest preserves the host PATH (`tests/conftest.py:74`). Use unambiguous English such as `show me the disk usage` for the ordinary request and a distinct, equally unambiguous follow-up. Check the two POST bodies in order so a signal on the follow-up cannot count as cancelling the first request.
- [ ] “Far less than the client timeout” and “the server sees the connection close” (`brief.md:7`) leave room to count a late timeout as abandonment. `Fake.stall` only waits on an event, and the handler closes its own connection when the script returns (`tests/test_teacher_client.py:68-69,92-97`). Require both the next prompt read and peer EOF or reset on the first socket within `BOUND_S` (2 seconds, `tests/test_teacher_client.py:36-39`) of SIGINT, before server teardown and well before the client deadline.
- [ ] `brief.md:20` presents M0 as assigned. The triage comment says “Milestone left for the maintainer,” and `notes.json` contains no milestone field. ADR-0026 reserves assignment to the maintainer (`sources/design/adr/0026-issue-priority-scheme.md:119-120`). Mark M0 as unconfirmed unless the planner can cite a later assignment.
- [ ] C1 Spec — Confirm whether merged or rejected work on `tests/test_teacher_client.py` affects the regression criteria — the brief records both history checks only for `src/nl_shell/repl.py`, and the local snapshot has one commit and no PR history (`brief.md:7`, `brief.md:17`).
- [ ] `src/nl_shell/repl.py:402` and `:405` (P3, scope decision): the new `except` covers only `backend.complete`. A Ctrl-C that lands just after the answer arrives still ends the REPL, because parsing and gate classification run unguarded under `Repl.run` (`src/nl_shell/repl.py:226`).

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — `.oss-scanner/threat_model.md:206-207` says without qualification that Ctrl-C cancels the request and "its connection is closed". That is false for an `https://` endpoint that stalls in the TLS handshake. `context.wrap_socket` detaches the tracked socket, and the new TLS socket is adopted only after the handshake ends (`src/nl_shell/teacher_client.py:449-450`), so `_Exchange.abandon` has no live socket to shut down.. Deferred, not addressed here: 4 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 3 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
