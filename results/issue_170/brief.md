# Brief — issue 170 / ctrl-c-cancels-model-request

> The Plan artifact (docs 02 §PLAN). Do reads ONLY this file. Line numbers are from `main` @ `91ff99f`.

- **Slug:** ctrl-c-cancels-model-request
- **Defect:** Pressing Ctrl-C while a model request is waiting ends the whole REPL instead of cancelling the request. `TeacherClient.complete` abandons the request and lets `KeyboardInterrupt` through on purpose; `Repl._propose` catches only `BackendError` (`src/nl_shell/repl.py:391-394`), and `Repl.run` guards only the line read (`:210-216`), not the reply (`:223`). A large `timeout_s` is allowed, so Ctrl-C is the only way out of a hung server. [Issue #170](https://github.com/getwyrd/nl-shell/issues/170).
- **Success criterion:** In `tests/test_teacher_client.py`, a real TCP fake server accepts the request and never answers, with a client timeout well above the test's own bound. SIGINT is sent to the process once the server has the request. The ordinary request is `show me the disk usage` and the follow-up is `list the files in this folder`; both route to the model even on a host with a program called `show`. Then: `Repl.run()` does not raise; the output holds exactly one line for that request, `Model request cancelled.`; the next input line is read and answered normally by a server that does answer; `run()` returns 0 at end of input. Within `BOUND_S` (2 s, `tests/test_teacher_client.py:39`) of the SIGINT, while the server is still up and well before the client timeout, two things have happened: the REPL has asked for the next line, and the server has read end of file or a reset on the first request's socket. The server's requests, in order, are exactly the first request and the follow-up, checked by their bodies, so a signal that lands on the follow-up cannot pass. The same holds for a staged request (`@ …`).
- **Falsifiability:** Red on `main` in the ordinary `.venv` pytest that `C4-verify` runs; no model, GPU or VM. Confirmed at Plan with a draft of this test: `KeyboardInterrupt` leaves `Repl.run()` after one read. The test must catch the escaping `KeyboardInterrupt` and turn it into `pytest.fail`; left alone it aborts the whole pytest run, and C4 would then see no failed test. Write the reply text as a literal in the test, not as an import of a new constant, so the red leg still imports.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Surfaces:** cli
- **Difficulty:** low
- **Scope:** A Ctrl-C that arrives while the REPL waits for a model proposal cancels that request and returns to the prompt. / out of scope: the `@@` agent loop, which already catches it, cleans up its credentials and replies "Agent loop did not complete." (`src/nl_shell/repl.py:453`) and must keep doing exactly that; `TeacherClient`, whose pass-through is intended; the "model unavailable" state of ADR-0018 §7 (#119); Ctrl-C while a command runs, which goes to the PTY.
- **Repro instruction:** Build a `Repl` with a `TeacherClient` pointed at a listener that accepts and never answers, feed `show me the disk usage` and `list the files in this folder`, and send SIGINT after the request arrives.
- **External dependencies:** none
- **Test file:** `tests/test_teacher_client.py` (extend it; C4 keeps modified `tests/test_*.py` files and reverts only production hunks)
- **Citations expected:** Do must cite path:line on the target branch for every change. Existing helpers to build on: the `serve` fixture and `Fake.stall` (`tests/test_teacher_client.py:58-70`, `:149`), `loaded_prompts` (`:704`) and `run_repl` (`:723`). `Fake.stall` only waits on an event and the handler closes its own side afterwards (`:68-69`, `:92-97`), so the test needs a server script that reads the client's socket to see it close.
- **Prior-art check (triage cycles):** By path `src/nl_shell/repl.py`: #151 (`b82d016`) added the request path and its sign-off deferred this; `7152ba0` (#270) handled Ctrl-C for the agent loop only. No open PR and no closed unmerged PR touches the file.
- **Disposition hint:** likely-fix

**Milestone:** M0 — REPL prototype (assigned by the maintainer, 2026-12-09). **ADRs:** ADR-0018. `docs/design/adr/0026-issue-priority-scheme.md:153` names this issue as its major/common example.

## Behaviour to keep

- A cancelled request leads to no gate call, no review and no command.
- `:context` after a cancel may show the cancelled request's input, because it was sent.
- Ctrl-C at the prompt still clears the line (`tests/test_repl.py:73`), and Ctrl-D still exits.
- The new reply must not say the server failed or is unavailable. ADR-0018 point 7 marks the model unavailable on a timeout, a connection error or a failed health check; a cancel is none of these.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a draft PR
MAY happen during the cycle. The PR MUST NOT be marked ready before sign-off accepts.

## Plan-review response

Plan-review response: findings 1 and 2 accepted (unambiguous requests with ordered bodies, a 2 s bound on both the next prompt and the closed socket). Confirmed at Plan: with a program named `show` on `PATH`, `show disk usage` routes to `COMMAND`, and both new lines route to `NATURAL_LANGUAGE`.
- Milestone: the brief stands. The triage comment is older; the maintainer (`eduralph`) put the issue on "M0 — REPL prototype", which is open, on 2026-12-09 (GitHub issue timeline). `notes.json` does not carry the milestone field.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — T2 Shape — Decide whether cancellation needs a threat-model amendment — the path check flagged the REPL, but existing rules already preserve turn status on cancellation and require gating before execution (`gate-logs/T2-threat-model.log:10`, `.oss-scanner/threat_model.md:199–205`).. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — `.oss-scanner/threat_model.md:206-207` says without qualification that Ctrl-C cancels the request and "its connection is closed". That is false for an `https://` endpoint that stalls in the TLS handshake. `context.wrap_socket` detaches the tracked socket, and the new TLS socket is adopted only after the handshake ends (`src/nl_shell/teacher_client.py:449-450`), so `_Exchange.abandon` has no live socket to shut down.. Deferred, not addressed here: 4 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
