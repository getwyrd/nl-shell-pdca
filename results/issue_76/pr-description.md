## Summary
**User impact:** Typing `@@` and a goal at the nl-shell prompt does nothing useful. You only get a placeholder saying the feature is reserved for later, so you can't give nl-shell a task that needs several shell steps.

This PR adds the multi-step agent loop behind `@@`, with its safety rules. The model suggests one step at a time and gets at most five steps per goal. You review and approve every step before it runs. Cached `sudo` credentials are cleared when the loop starts, after any step that used `sudo`, and when the loop ends. **The shipped CLI does not run the loop yet.** It still assesses commands only and has no cleanup adapter connected, so `@@<goal>` now gives a clear "Agent execution unavailable." reply. Connecting the live cleanup adapter (a fixed, logged `sudo -k` on the same session) and the CLI setup is a separate follow-up.

Reported in [#76](https://github.com/getwyrd/nl-shell/issues/76).

## What to look at
- **The loop itself:** a new agent mode in the REPL. It reuses the existing review and confirm flow for single proposals instead of forking it. Every step is checked by the policy gate again and needs your own "yes". This includes read-only steps, which run without a prompt elsewhere. If you edit a step, it is checked again and never keeps the earlier approval.
- **How the loop stops:** the model can only answer "stop", which ends the loop and grants nothing. A refusal or an unclear answer also ends it. So do a declined step, a failed or nonzero-exit step, Ctrl-C/EOF, any error, and the five-step limit. Between steps the model sees only the previous step's exit status, never its output.
- **Credentials:** a cleanup step tied to the session runs when the loop starts, after every privileged step, and when the loop ends. If you opt out with `sudo.keep_credentials`, every confirm warns that the command could gain root from cached credentials, starting with step one. If cleanup fails, you see that failure and the loop's final message, and the REPL stops with no shell fallback.
- **Policy basis:** this builds on **ADR-0004** (the human confirms anything mutating) and **ADR-0015** (sudo handling v2, point 6). **Both are still Proposed, not Accepted.** If either changes before acceptance, the new spec and tests here should be reviewed again.
- **Try it:** run `nl-shell` and type `@@list the files here` to get "Agent execution unavailable." Type a bare `@@` to see the usage line. The loop's behaviour is covered with recording stand-ins in `tests/test_agent_loop.py`: `pytest tests/test_agent_loop.py`.
- **Merge order:** this touches `src/nl_shell/repl.py` and `.oss-scanner/threat_model.md`, which #17, #20 and #139 also edit. Whichever lands second needs a rebase. None of them depends on another.

## Root cause
`@@` was reserved in the input grammar, but nothing implemented it, so the REPL answered with a fixed placeholder. There was also no response format that let the model say "done" without proposing a command, and no hook to clear session credentials during a model-driven sequence.

## Fix
- `src/nl_shell/agent.py` (new): the five-step limit, and the agent response schema, which is `proposal/v1` with `"stop"` added to `kind`. Its strict parser only turns the exact object `{"kind":"stop"}` into a stop. Duplicate keys, extra fields, arrays and any stop that carries a command are rejected.
- `src/nl_shell/repl.py`: `AgentCleanup` protocol and the `Repl(agent_cleanup=…, keep_credentials=…)` constructor inputs. `_agent` admits the loop and owns cleanup at start and exit. `_agent_steps` runs the bounded step loop. `_review` gains optional `still_current`, `on_run` and `sudo_warm` hooks, which the one-shot path leaves unused.
- `src/nl_shell/input_modes.py`: the placeholder reply becomes "Agent execution unavailable.", and the `@@` usage line drops its "arrives later" note.
- `docs/design/specs/agent-loop/v1.md` (new, draft) and its index row in `docs/design/specs/README.md`.
- `.oss-scanner/threat_model.md`: a paragraph that separates what the tests prove (when cleanup is *requested*) from what is still unwired (actual cache clearing).
- `src/nl_shell/cli.py` is unchanged. It still uses the assessment-only guard.

## Verification
These checks are on top of `main` at `da545f6f1f1407992a08887ce240090a94996dcc`. Paths ending in `(new)` are files added by this PR.

- **Claim:** an admitted loop submits at most five steps, and each one is freshly gated and explicitly approved. Later model requests carry only the previous step's exit status.
  - **Checked:** `src/nl_shell/repl.py:458–523` (`for step in range(agent.STEP_LIMIT)`, a fresh `_assess` and `staged=True` per step, status-only `state`).
  - **Test:** `tests/test_agent_loop.py:169` `test_five_fresh_approvals_use_only_current_loop_status_and_reset`.
- **Claim:** stop, refusal, a malformed reply, a failed step or stale authority submits nothing further.
  - **Checked:** `src/nl_shell/agent.py:32–42`, `src/nl_shell/repl.py:351` (authority is checked again just before submit).
  - **Tests:** `tests/test_agent_loop.py:216`, `:240`, `:260` (a stale approval for both read-only and mutating steps), `:287`.
- **Claim:** an edited step is reassessed and never inherits consent, including when it becomes read-only.
  - **Checked:** `src/nl_shell/repl.py:311–343`, `src/nl_shell/confirm.py:136–158` (the existing fail-closed path, unchanged).
  - **Test:** `tests/test_agent_loop.py:299`.
- **Claim:** cleanup is requested at admission, after each privileged step and on exit, always on the original session. With opt-out, a warning appears from step one, and a cleanup failure is visible and terminal.
  - **Checked:** `src/nl_shell/repl.py:404–456` (admission and `finally`), `:513–514` (per privileged step), `:218–222` (terminate on failure). Spec Requirement 5 is at `docs/design/specs/agent-loop/v1.md:64–75` (new).
  - **Tests:** `tests/test_agent_loop.py:325`, `:345`, `:367`, `:379`.
- **Claim:** a loop that isn't admitted requests neither the model nor cleanup. The shipped CLI says "Agent execution unavailable." without starting a shell or calling the model.
  - **Checked:** `src/nl_shell/cli.py:99–120` (unchanged, `_execution_authority` returns `None`).
  - **Tests:** `tests/test_agent_loop.py:404`, `:427`, `tests/test_turn_pipeline.py:179`, and `@@` expectations updated in `tests/test_input_modes.py`.
- **Fails before, passes after:** with the production changes reverted, 64 of the 98 tests in `tests/test_agent_loop.py` fail. With them applied, all 98 pass.
  - Mutation checks confirm that each credential and authority line above is covered by at least one test: dropping the start-of-loop cleanup, forcing the opt-out warning off, dropping per-privileged-step cleanup, or dropping the before-submit authority check each makes tests fail.
- **Full suite:** 1505 passed and 1 skipped with the patch applied.
- **Not proven here:** the tests prove when cleanup is *requested*, not that a real sudo cache is cleared. No live adapter exists yet. The model's response schema has also not been tried against a live backend. The parser enforces the stop-only rule regardless.

Fixes #76
