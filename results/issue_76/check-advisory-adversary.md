# Adversarial review — issue 76 / bounded-confirmed-agent-loop (iteration 5)

Scope: the iteration-4 asks were (a) admission cleanup or the opt-out warm warning and (b) a stale-approval test that also covers mutating steps. I also tried to break the rest of the diff. Evidence was gathered on a scratch copy of `$PDCA_TARGET`. The target's own `python3` lacks `bashwalker`, so I used the harness venv interpreter with `PYTHONPATH=src`. The bundle tests show 98 passed, which matches `gate-logs/C4-verify.log`. T3 shows 1505 passed and 1 skipped (`gate-logs/T3-suite.log`). The iteration-2 regression at `tests/test_turn_pipeline.py:151` is fixed: the run now expects "Agent execution unavailable." (`tests/test_turn_pipeline.py:179`).

## Refutation attempts (mutation testing through real `Repl.run()`)

- `src/nl_shell/repl.py:351`: I dropped the pre-run `still_current()` check, the one the human named. 2 tests fail: `test_approval_is_discarded_when_authority_is_no_longer_current[authority-read-only]` and `[authority-mutating]` (`tests/test_agent_loop.py:258-284`). The human asked that the test fail on a mutating SIMPLE step without this check, and it does. The `snapshot`, `session` and `degraded` cases are also caught by the `session is not self._session` / `not decision.eligible` checks, so the `authority` case is what pins this line. **Could not refute.**
- `src/nl_shell/repl.py:443`: I replaced the admission `if invalidate():` with `if True:`. 47 tests fail, because every trace now starts with `CLEANUP` before `MODEL`. **Could not refute.**
- `src/nl_shell/repl.py:445`: I forced `sudo_warm=False` under opt-out. 2 tests fail, covering the opt-out warm warning at admission and after a privileged step (`tests/test_agent_loop.py:324-365`). **Could not refute.**
- `src/nl_shell/repl.py:514`: I dropped the per-privileged-step `invalidate()`. 2 tests fail. **Could not refute.**
- `src/nl_shell/repl.py:514`: I tried to dodge the privileged classification, e.g. `sudo rm …` classed as destructive. It does not work: `privileged` has the highest `RANK` (`src/nl_shell/gate/parse.py:58-64`), and `_Tally.raise_to` only goes up (`src/nl_shell/gate/__init__.py:116-120`). Any `sudo` word in a compound command therefore yields `privileged`. **Could not refute.**
- Failure and interrupt paths in `src/nl_shell/repl.py:431-456`: `KeyboardInterrupt` in `cleanup.invalidate()` is caught as a cleanup failure. An interrupt or exception inside `_agent_steps` still runs the exit `invalidate()` in `finally`. A failed admission cleanup skips all model calls and still makes the exit request, which is what the human asked for. The final reply is printed before the `_AgentCleanupFailed` exit (`:453-455`), which fixes the iteration-1 lost-message finding. **Could not refute.**
- `src/nl_shell/agent.py:10-19`: the schema now reuses `proposal.SCHEMA` and only widens `kind` with `"stop"`. That removes the iteration-1 `oneOf`/`not`/`const` portability finding. Stop strictness still holds: only a JSON object that is exactly `{"kind":"stop"}` parses as `Stop`. Duplicate keys and extra keys fall through to `Rejected` (`agent.py:32-42`). **Could not refute.**

## Notes (no tag, not worth a rebuild)

- `src/nl_shell/repl.py:279` and `src/nl_shell/repl.py:321`: these `still_current()` checks have no test coverage. Removing either or both still leaves all 69 tests in `test_agent_loop.py` and `test_turn_pipeline.py` passing. `:279` is redundant with the loop-level check at `:493`, which runs immediately before `_review`. `:321` raises the class of an edited re-review to privileged when authority has gone stale. If that check were removed, the pre-run check at `:351` would still block the submission, so no unsafe submission is reachable. These are defence-in-depth branches without a dedicated test, not a defect.

## Verdict

I attempted to refute the admission cleanup, the opt-out warm warning, per-privileged-step cleanup, the stale-approval check on mutating steps, the cleanup-failure and interrupt paths, and stop-only strictness. **I could not refute any of them.** Every production line that iteration 4 asked for is pinned by at least one failing mutant, and the gates `check-gates.json` reports as passing (C4, T3) reproduce. I have no NEEDS-HUMAN findings for this diff.

<!-- pdca:leaf-complete -->
