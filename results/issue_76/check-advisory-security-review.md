# Advisory security review — issue 76 / bounded-confirmed-agent-loop (iteration 5)

**Attacker-reachable inputs this diff touches:** the command model's output (threat model input #5, which covers the `@@` "goal reached"/stop verdict and every proposed step). The loop feeds it to `agent.parse`, `Repl._agent_steps` and `Repl._review`. The user's `@@<goal>` text and approvals are trusted. The only state fed back to the model is the control-channel exit status, which is also trusted (threat model lines 98–99). No command output, file names, env or history reach the loop's model input (`src/nl_shell/repl.py:478`, `:521-523`).

Rubric: `target/.oss-scanner/threat_model.md`, including its severity scale. AGENTS.md has no reviewer-deferral list. The human decisions from iterations 3–4 are settled and not re-raised here: staged read-only consent, status-only feedback, nonzero exit ends the loop, the fail-closed catch-all, and no live adapter.

## Findings

No finding. Here is what I checked and why each part holds:

- **A model stop cannot carry authority.** `src/nl_shell/agent.py:32-42`: `proposal.parse` runs first. Only a raw object that equals exactly `(("kind","stop"),)` becomes `Stop`, so duplicate keys and array forms do not match. Any mixed stop with a command, risk or reason stays `Rejected` and ends the loop at `src/nl_shell/repl.py:486-489`. Tests at `tests/test_agent_loop.py:201-219` pin each crafted variant (stop+command, stop+risk, duplicate `kind`, array, non-JSON) and check that the trace is only `[CLEANUP, MODEL, CLEANUP]`, with no gate call and no submission.
- **Every step gets a fresh confirm, and the step limit holds** (Medium class: "exceeds its step limit or skips a per-step confirm"). `for step in range(agent.STEP_LIMIT)` (`src/nl_shell/repl.py:473`) allows at most one `_review` → `session.run` per iteration. Every candidate goes through a fresh `_assess` and `staged=True` (`:499-507`), so a read-only proposal still needs `y` (`:292-301`). An edit is reclassified through `classify` (`:311-324`), and the decision that actually ran is what gets recorded (`decision = current`, `:343`; `on_run(result, decision)`, `:361-362`). Stale authority or a changed snapshot fails closed in three places: before review (`:279-280`), inside reclassification (`:318-322`), and before submit (`:346-352`). The tests cover the five-step cap and reset (`tests/test_agent_loop.py:169-198`), mutating stale approvals (`:260-284`, as asked at iteration 4) and an edit that reclassifies as read-only (`:299-320`).
- **A confirmed non-privileged step cannot use a warm sudo cache without a warning** (High class). This was the iteration-3/4 finding, and it is now closed for `@@`:
  - **Admission:** `invalidate()` runs before the first model call (`src/nl_shell/repl.py:445-449`).
  - **After a privileged step:** cleanup is requested after every witnessed run whose final gate class is `privileged`. This happens before the exit-status check and before the next model call (`:513-514`), so a privileged command that exits nonzero is still cleaned (`tests/test_agent_loop.py:367-376`).
  - **Exit:** cleanup is requested in `finally` (`:452-453`).
  - **Opt-out:** with `keep_credentials`, `sudo_warm=True` from step 1 (`:448`, `:506`). `confirm.py:130` then adds `SUDO_WARNING` for simple-confirm and destructive classes.
  - **Tests:** privileged→mutating, with and without opt-out (`tests/test_agent_loop.py:344-364`). They slice the output after the last `Confirmation:` and assert that `cache_at_submit` matches.
- **A cleanup failure gets no shell fallback.** A failed `invalidate` sets `cleanup_failed` (`src/nl_shell/repl.py:434-443`). The final reply is printed, then `_AgentCleanupFailed` → `return 1` ends `run()` (`:218-222`, `:455-457`). The test checks that a queued `\echo must not run` is never read (`tests/test_agent_loop.py:378-397`). One cosmetic note: after a failed request, the same bound capability is requested once more from `finally`, which is what the pinned `[CLEANUP, CLEANUP]` traces show. That is a second attempt at the same protected operation on the same session, not a generic `Session.run` fallback, so it is not a security issue.
- **Exceptions from model input.** A malformed or deep JSON payload is caught as `ValueError` or `RecursionError` in `agent.parse`. Any other collaborator exception, or a `KeyboardInterrupt`, is absorbed by the outer catch-all (`src/nl_shell/repl.py:450-451`), and cleanup still runs. I found no panic or hang that untrusted model output can reach.
- **Scope check on known gaps.** A step that gains root indirectly, such as `./build.sh` running sudo inside, is classed `mutating`, not `privileged`, so it triggers no per-step cleanup. This is the existing known gap ("The command layer … still stubs", and the failure-classifier limits). Every simple command in that class still needs a confirm, and with opt-out it also gets the warning. The patch does not make the gap worse.

## Gate evidence

- T3 full suite green: `gate-logs/T3-suite.log` reports "1505 passed, 1 skipped". The iteration-2 `@@` crash in `tests/test_turn_pipeline.py` no longer occurs.
- C4: red before the fix (64/98), green after.
- T2: the threat model was updated. Its new paragraph (`.oss-scanner/threat_model.md:140-145`) correctly limits the claim to when cleanup is *requested*, not whether a real cache is actually cleared.

**Verdict:** I found no security finding. The tests exercise the attacker-reachable model-output cases (crafted stop variants, the privileged→mutating sequence, stale authority), not just the friendly path.

<!-- pdca:leaf-complete -->
