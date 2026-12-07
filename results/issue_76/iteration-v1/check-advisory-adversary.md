# Adversarial review: issue #76, bounded confirmed agent loop

**Evidence re-run.** At `$PDCA_TARGET` I ran a scratch copy of `tests/test_agent_loop.py`, using the harness venv's interpreter with `PYTHONPATH=target/src`: 46 passed. That matches the C4 gate-log result, where 48 of 75 tests went red with the production change reverted and all went green with it. The tests drive the real `Repl.run()` and `_agent_loop` and the real `cli.main`. Only the session, authority and backend seams are recorders, so this is not a parallel re-implementation. I also changed the production code to see whether the tests notice:
- Removing the new pre-submit `still_current()` check at `src/nl_shell/repl.py:364` is caught, but only by the `[lost authority]` case. For a changed snapshot, `Decision.eligible` (`repl.py:123-137`) already catches it before that check is reached.

## Findings

- NEEDS-HUMAN [impl] — The production catch-all at `src/nl_shell/repl.py:442` (`except Exception: return "Agent loop did not complete."`) also catches the test's own reader assertions at `tests/test_agent_loop.py:88` and `:91`. In 6 of the 15 cases of `test_failed_step_prevents_further_steps_and_cleans_original_session`, a wrong review prompt still passes:
  - Concrete failing case: I changed `(STAGE, reply)` at `tests/test_agent_loop.py:236` to `("WRONG PROMPT: ", reply)`. The `denial`, `changed snapshot`, `lost authority`, `replaced session`, `review interrupt` and `EOF` cases still passed. They passed because the `AssertionError` turned into the generic exit, and that exit leaves the same `model, gate, review, cleanup` trace.
  - So those cases do not prove why the loop stopped. In the wrong-prompt run, the `lose_authority` and `change_snapshot` callbacks never ran at all.
  - The only check on output is `"5-step" not in out` (`:246`).
  - Fix: assert the expected exit message for each reason (`Declined`, `authority unavailable`, and so on). Or have `scripted()` record mismatches in a list that the test checks after `run()`, instead of raising inside the loop.
- NEEDS-HUMAN [human] — The loop can't make progress across steps. Each later request contains only the goal plus `"Last command exit status: 0"` (`src/nl_shell/repl.py:434`). Because a nonzero status ends the loop, that status is always 0, so it carries no information. The spec also excludes "prior model candidates" (`docs/design/specs/agent-loop/v1.md:62-63`), which shuts out even the exact text the user approved and ran.
  - Concrete case: `test_five_fresh_approvals...` shows the same `echo step` proposed and run five times. Nothing in the input lets the model know step 1 already happened.
  - The brief asks a human to confirm the "status-only" choice. It does not mention leaving out the user-approved command history, so a human should decide whether this delivers the goal "propose successive steps".
- NEEDS-HUMAN [impl] — The agent schema at `src/nl_shell/agent.py:25-36` uses `oneOf`, `not`, `const` and `maxProperties`. `proposal.SCHEMA` (`src/nl_shell/proposal.py:20-45`) avoids all of these, and `teacher_client.py:4-5` says the target servers are llama.cpp `llama-server` and vLLM.
  - These features are poorly supported by llama.cpp's grammar conversion. It may drop or loosen the constraints, or (less likely) reject the request outright, which would give a `BackendError` for every goal.
  - This is not a safety hole, because `agent.parse` is strict on its own. But constrained decoding is not proven, and no test sends this schema through `TeacherClient.request_body`.
  - Suggested fix: use a flat schema like `proposal.SCHEMA` with `"stop"` added to the `kind` enum, and let the strict parser enforce the branches. This is unverified against a live server (none is wired), so the risk is provisional.
- NEEDS-HUMAN [impl] — When cleanup fails, the user loses the loop's final message. `raise _AgentCleanupFailed` inside `finally` (`src/nl_shell/repl.py:449`) replaces the pending `return`. The user sees only "Agent credential cleanup failed", not why the loop ended.
  - Concrete case: the last submission raises `SessionError`, so "Command submission did not complete." is returned, then cleanup fails. The user never learns whether that last step ran.
  - `test_cleanup_failure_ends_repl...` (`tests/test_agent_loop.py`) checks only the trace and the exit code.
  - Fix: show the pending result before raising.
- The broad `except Exception` at `src/nl_shell/repl.py:442` also hides real bugs as "Agent loop did not complete." with no log or traceback. The brief does allow "error" as an exit, so this is a note, not a refutation. The test-masking problem above is the concrete harm.

**Attacks that did not refute the fix:**
- **Exceeding the 5-step cap:** the trace pins exactly 5 model/submit pairs and no 6th request.
- **Stop-only parsing:** duplicate keys, mixed objects, arrays of pairs, unicode-escaped `"stop"` and deep nesting all fail to yield a command. A `RecursionError` is caught.
- **Read-only bypass:** read-only candidates take the staged `y` prompt (`repl.py:306-316`). An edit that reclassifies to read-only fails closed.
- **Cleanup on a swapped session:** `cleanup` is captured at admission, and the `replaced session` case shows the other recorder untouched.
- **Preflight leaks:** with each admission input missing, there is no completion and no cleanup, even with the opt-out set.
- **CLI path:** `Session.start` is never called and the model gets no input.

I could not refute the core guarantee: no step runs without a fresh gate decision and a fresh approval, and no step inherits authority from an earlier one. The findings above are about how much the tests prove and about fitness for purpose.

<!-- pdca:leaf-complete -->
