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
- T2 security-relevant change also updates the threat model: unverifiable — security-relevant paths changed without a threat-model update: src/nl_shell/repl.py — decide at sign-off whether .oss-sc
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Issue #170 asks that Ctrl-C cancel a pending ordinary or staged model request, close its connection and leave the REPL ready for the next line.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm whether merged or rejected work on `tests/test_teacher_client.py` affects the regression criteria — the brief records both history checks only for `src/nl_shell/repl.py`, and the local snapshot has one commit and no PR history (`brief.md:7`, `brief.md:17`). |
| C2 Reproduction (red pre-fix) | PASS | Both request modes lost the session after one read while waiting for the client, matching the reported symptom in the frozen TCP run and my independent SIGINT probe (`gate-logs/C4-verify.log:96`, `gate-logs/C4-verify.log:216`, `gate-logs/C4-verify.log:416`). |
| C3 Change | PASS | Ordinary and staged proposals share the affected wait, while prompt clearing, command submission and agent cleanup retain separate interrupt handling (`src/nl_shell/repl.py:217`, `:240–246`, `:365`, `:395–401`, `:460–464`). |
| C4 Verification (red→green) | PASS | The frozen TCP run shows only the two cancellation cases failing without the fix and all 84 passing with it, including both two-second bounds (`gate-logs/C4-verify.log:13–15`, `gate-logs/C4-verify.log:420–424`, `tests/test_teacher_client.py:908–910`). |
| C5 Causal adequacy | PASS | The client already abandons an interrupted exchange. Handling the escaping interrupt at the proposal wait preserves the session and prevents the cancelled turn reaching assessment or review (`src/nl_shell/teacher_client.py:548–550`, `src/nl_shell/repl.py:394–405`). |
| T1 Structure | PASS | Both cases signal only after the server reads the body and restore the prior signal handler, keeping the regression independent of a live model and other tests (`tests/test_teacher_client.py:85–98`, `:837–845`, `:856–871`). |
| T2 Shape | NEEDS-HUMAN | Decide whether cancellation needs a threat-model amendment — the path check flagged the REPL, but existing rules already preserve turn status on cancellation and require gating before execution (`gate-logs/T2-threat-model.log:10`, `.oss-scanner/threat_model.md:199–205`). |
| T3 Runtime | PASS | The frozen suite recorded 7,791 passes, two skips and five forkpty warnings. All 48 REPL tests passed locally, including prompt Ctrl-C (`gate-logs/T3-suite.log:120–131`, `tests/test_repl.py:73–76`). |
| T4 Contribution | N/A | The PR description is drafted after Check and the required contribution audit runs at publish. The separate docs checks passed again locally, including six tests, immutability, 94 links and 30 ADRs (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18–23`). |
| T5 Judgment | PASS | Ordered request bodies, exact output and the sole gate call for the follow-up distinguish successful recovery from a misplaced signal, timeout or lost request (`tests/test_teacher_client.py:895–915`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that one “Model request cancelled.” line and an immediately usable prompt give enough feedback in both modes, even though the sent input can remain visible in `:context` (`brief.md:24–27`, `src/nl_shell/repl.py:393–401`). |

**Independent replay.** The sandbox denied TCP socket creation and Unix socket traffic. I stashed only the production fix and sent real SIGINT during `TeacherClient.complete` with a stalled in-memory substitute for the HTTP exchange. Both modes raised after one read. After restoring the fix, both returned to the prompt in under 1 ms, displayed the follow-up proposal and exited with status 0 at EOF. Socket closure is supported by the frozen TCP run alone. The restored target diff matched `patch.diff` byte for byte.
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 170, ctrl-c-cancels-model-request

**Verdict: not refuted within the brief's scope.** One narrow residual window is noted for the human.

- NEEDS-HUMAN [human] — `src/nl_shell/repl.py:402` and `:405` (P3, scope decision): the new `except` covers only `backend.complete`. A Ctrl-C that lands just after the answer arrives still ends the REPL, because parsing and gate classification run unguarded under `Repl.run` (`src/nl_shell/repl.py:226`).
  - **Failing case:** the server answers the session's first request, and SIGINT arrives about 1 ms later. `KeyboardInterrupt` left `Repl.run()` in 40 of 40 trials at each delay from 1 to 2 ms, inside the policy gate's first-use rule loading (`rules.py:_decode`).
  - **Size of the window:** in one measurement, about 34 ms for the first proposal in a process and 0.6 ms for the second.
  - **Why it is not an `[impl]` finding:** the brief limits scope to a Ctrl-C "while the REPL waits for a model proposal", so the patch meets it. The window also predates the patch. Decide whether a follow-up issue is wanted; it need not block this fix.

## Attempted and could not refute

- **Red→green evidence** (`tests/test_teacher_client.py:846`): re-run in a scratch environment. With `repl.py` from the base commit, both parametrized cases fail; with the patch, both pass. They passed in 25 of 25 repeat runs. The frozen C4 log agrees: 2 of 84 failed without the fix, for the intended reason (`KeyboardInterrupt` after 1 read).
- **Unrelated local failures:** three other tests in that file failed both with and without the fix here, because my sandbox forbids Unix sockets (`PermissionError`). They pass in the frozen C4 and T3 logs, so they are not evidence against the patch.
- **Production path:** the test uses the real `Repl.run`, the real `TeacherClient` and a real TCP socket. It checks that the server sees the connection close, both request bodies in order, and that only the follow-up's command reaches the gate.
- **Real terminal:** I ran `nl_shell.cli.main` on a PTY with `--dev-teacher` pointed at a server that never answers, and typed Ctrl-C. The request was cancelled, the server saw end of file within a few milliseconds, `:status` then worked and Ctrl-D exited. prompt_toolkit's own signal handling does not defeat the fix. The terminal's echo puts `^C` directly before the reply (`^CModel request cancelled.`); this is cosmetic.
- **Impatient double Ctrl-C** against a hung server: 210 trials with gaps from 0 to 50 ms, none escaped. The signals came from a thread in the same process, so this does not sample every interleaving.
- **Agent loop** (`src/nl_shell/repl.py:460`): it calls the backend itself, not through `_propose`, so its "Agent loop did not complete." reply and credential cleanup are unchanged (by reading).
- **T2 threat-model row (unverifiable):** I found no new input, trust boundary or execution path in the diff. The cancel returns before parsing, the gate and review, and the reply is a fixed string. The final call stays with sign-off.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: local model socket or dev teacher response timing and model proposal, controlled by the model process or LAN peer in dev mode.

No finding. A stalled response reaches `src/nl_shell/repl.py:395-402`; Ctrl-C returns fixed text before proposal parsing, classification, or execution. Checked that the new ordinary and staged tests hold the server open, require socket closure and a next prompt within 2 seconds, and assert the cancelled request never reaches the gate.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm whether merged or rejected work on `tests/test_teacher_client.py` affects the regression criteria — the brief records both history checks only for `src/nl_shell/repl.py`, and the local snapshot has one commit and no PR history (`brief.md:7`, `brief.md:17`).
- [ ] T2 Shape — Decide whether cancellation needs a threat-model amendment — the path check flagged the REPL, but existing rules already preserve turn status on cancellation and require gating before execution (`gate-logs/T2-threat-model.log:10`, `.oss-scanner/threat_model.md:199–205`).
- [ ] Validation — fitness-to-purpose — Confirm that one “Model request cancelled.” line and an immediately usable prompt give enough feedback in both modes, even though the sent input can remain visible in `:context` (`brief.md:24–27`, `src/nl_shell/repl.py:393–401`).
- [ ] `src/nl_shell/repl.py:402` and `:405` (P3, scope decision): the new `except` covers only `backend.complete`. A Ctrl-C that lands just after the answer arrives still ends the REPL, because parsing and gate classification run unguarded under `Repl.run` (`src/nl_shell/repl.py:226`).
- [ ] T2 security-relevant change also updates the threat model unverifiable — security-relevant paths changed without a threat-model update: src/nl_shell/repl.py — decide at sign-off whether .oss-sc
- [ ] The repro can bypass the model. If `show` is on the host’s PATH, the three-word `show disk usage` in `brief.md:13` routes to command review (`src/nl_shell/router.py:122-124,132-147`, `src/nl_shell/repl.py:234-237`). Pytest preserves the host PATH (`tests/conftest.py:74`). Use unambiguous English such as `show me the disk usage` for the ordinary request and a distinct, equally unambiguous follow-up. Check the two POST bodies in order so a signal on the follow-up cannot count as cancelling the first request.
- [ ] “Far less than the client timeout” and “the server sees the connection close” (`brief.md:7`) leave room to count a late timeout as abandonment. `Fake.stall` only waits on an event, and the handler closes its own connection when the script returns (`tests/test_teacher_client.py:68-69,92-97`). Require both the next prompt read and peer EOF or reset on the first socket within `BOUND_S` (2 seconds, `tests/test_teacher_client.py:36-39`) of SIGINT, before server teardown and well before the client deadline.
- [ ] `brief.md:20` presents M0 as assigned. The triage comment says “Milestone left for the maintainer,” and `notes.json` contains no milestone field. ADR-0026 reserves assignment to the maintainer (`sources/design/adr/0026-issue-priority-scheme.md:119-120`). Mark M0 as unconfirmed unless the planner can cite a later assignment.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — T2 Shape — Decide whether cancellation needs a threat-model amendment — the path check flagged the REPL, but existing rules already preserve turn status on cancellation and require gating before execution (`gate-logs/T2-threat-model.log:10`, `.oss-scanner/threat_model.md:199–205`).. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 3 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
