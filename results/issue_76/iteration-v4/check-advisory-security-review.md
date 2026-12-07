# Security review (advisory): issue 76 / bounded-confirmed-agent-loop, iteration 4

**Attacker-reachable inputs this diff touches:** model output (threat model "Where untrusted input enters" item 5). That covers each `@@` candidate's command text and risk label, plus the new stop verdict that item 5 names explicitly. Session state (item 4) also matters, through the snapshot/pid/degraded checks. The `@@` goal text is typed by the user, so it is trusted. Command output (item 1) is **not** sent: the loop sends only the control-channel exit status, and the trusted list treats that status as trusted.

## Findings

No finding at or above Low on this diff. Details of what I checked:

- **Iteration-3 sign-off fix (warm sudo cache inside the loop).** The High entry was "confirmed non-privileged command gains root through a warm sudo cache without the warning". It is closed for the `@@` loop.
  - `src/nl_shell/repl.py:372` derives `privileged` from the *final* decision (`decision = current` after any edit). An edit or a raised risk label therefore drives the per-step cleanup, not the model's first proposal.
  - When a witnessed privileged step has run, `src/nl_shell/repl.py:497-503` requests `cleanup.invalidate()` before the next `current()` check, model request or submission.
  - With `keep_credentials`, that code sets `sudo_warm=True`. `confirm.py:130-131` applies the warning to mutating, session-altering and destructive classes. It also applies it on every re-review after an edit, because the flag is evaluated inside the `while True` loop.
  - A per-step cleanup failure returns at once and still makes the exit request (`repl.py:513-518`). `run()` then exits 1 with the final reply visible, and no generic fallback exists.
  - `test_privileged_then_mutating_clears_or_warns_before_later_approval` pins both branches. It checks the order of events through `Repl.run()`, including a `CLEANUP` between the two submissions and `SUDO_WARNING` being present before the step-2 reply is read.
- **Stop verdict (model-controlled).** `src/nl_shell/agent.py:34-41` returns `Stop.END` only after `proposal.parse` has already rejected the response. It also requires the parse to be exactly `(("kind","stop"),)`.
  - A stop that carries `command`/`risk`/`reason`, a duplicate key, or an array form is rejected and ends the loop. The parametrized test covers all of these.
  - `RecursionError` from deeply nested JSON is caught, so model output cannot hang or crash the loop here.
  - A stop can only end the loop and never reaches `_review` or `session.run`.
- **Step cap and per-step confirm** (Medium class). `range(agent.STEP_LIMIT)` is fixed at 5. Each candidate gets a fresh `_assess` and `staged=True`, and read-only needs an explicit `y` (`repl.py:332-347`). An edit is reassessed, and if it reclassifies as read-only it falls through to `confirm`'s fail-closed `return None` (`confirm.py:136-137`). Tests cover the cap, a sixth step after a reset, gate rejection, decline/EOF/interrupt, and edits to read-only or destructive.
- **Authority currency / what runs equals what was confirmed.** `still_current` is checked before review, inside `classify`, and again just before `session.run` (`repl.py:317-318, 355-366, 383-389`). A change to the snapshot, session, authority, pid or degraded state after approval discards that approval (tested for all five).
- **Taint / clean-room.** The loop prompt holds only the goal and the `trusted` exit-status item, with no `_state_items`, foreground/background bytes or history, and `untrusted=()`. So no tainted privileged proposal can be shown without re-derivation. The test asserts that `FOREGROUND`/`BACKGROUND` bytes are absent from every request.
- **Secrets.** The cleanup capability takes no arguments, and no credential, argv or model text reaches it. Nothing new is logged.
- **Shipped CLI.** It has no `agent_cleanup` composition, so `@@goal` returns "Agent execution unavailable." without `Session.start` or a backend call (tested through `cli.main`). The iteration-2 `AttributeError` on a pid-less session is gone: the null checks come before `live()`, and T3 is green (`gate-logs/T3-suite.log`: 1490 passed).

## Notes (informational, not findings)

- If a one-shot privileged command ran *before* `@@` is entered, the cache may still be warm at loop admission. The loop's `sudo_warm` starts `False` (`src/nl_shell/repl.py:461`), so the first mutating loop step would carry no warning. With `keep_credentials` set, a cache warmed inside the loop also leaks into later one-shot turns without a warning. Both are the pre-existing one-shot gap, which the iteration-3 sign-off explicitly put out of scope. Neither is introduced by this diff. Neither is reachable today either: the shipped CLI admits no loop and has no live adapter. Flagged only so the future live-wiring issue starts from a known-cold cache, for example with an admission-time invalidation.
- One test gap, not a security finding: no test covers a mutating proposal that the user *edits* into a privileged command and then runs. Per-step cleanup in that case relies on the `decision = current` reassignment at `repl.py:376`. By inspection the code is correct, and the edit comes from the trusted user, not the attacker.

<!-- pdca:leaf-complete -->
