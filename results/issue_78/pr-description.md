## Summary
**User impact:** In the shell today, nothing you type or accept actually goes through a safety check. Typed commands return a "not yet" placeholder. Commands the model suggests are only displayed. The safety pieces that should stand between you and bash (the policy check, the "are you sure?" prompt and the shell session) exist but are not connected. So there is no point at which "this command was checked and approved" leads to "this exact command runs."

This PR connects them. Every turn (a typed command, a forced `\cmd`, a plain-language request or a staged `@` request) goes through one path: check the exact text, ask for approval when needed, and run only what was approved. The shipped shell still runs nothing on this base. Execution stays switched off until the remaining safety checks land, and typed commands now say so explicitly.

Reported in [#78](https://github.com/getwyrd/nl-shell/issues/78).

## What to look at
- **The crux:** the turn loop in the REPL now sends every command candidate through a single review step, then a single hand-off to the session. There is exactly one place where a command can be submitted. It refuses unless the approval covers the exact text that was checked, against the same session state.
- **What the shipped shell does now:** start it and type `\echo hi`. You get `Command not submitted: execution authority unavailable.` instead of the old placeholder. An `@` request still previews the proposal, and nothing runs.
- **How to try the full path:** `python3 -m pytest -q tests/test_turn_pipeline.py`. The tests drive the real REPL and the real CLI entry point with the real parser, confirmation prompt and prompt builder. A test-only execution grant and a recording stand-in for the bash session let them show which command would have run.
- **Docs:** the threat model is updated for the new boundary. A scoped design draft, `docs/design/proposals/draft/0002-gate-bound-turn-pipeline.md`, records the turn contract. No accepted ADR or spec is edited.

## Root cause
The typed and forced routes in `Repl._reply` returned a fixed placeholder, and `_propose` ended at a preview (`src/nl_shell/repl.py:144–175` on `main`). `cli.main` started only the input loop, with no session or gate wiring (`src/nl_shell/cli.py:82–100`). The gate and the exact-text confirmation (#258) existed, but no turn ever called them before execution.

## Fix
- **One review and submission boundary** (`src/nl_shell/repl.py:218–322`, patched):
  - **Assessment:** `_assess` runs the gate on the exact source with its origin and current session snapshot. A model risk label can only raise the class (`repl.py:232`).
  - **Review:** `_review` handles staged read-only consent and the class-based `confirm.confirm`. An edit is reassessed as typed input and must match the text that is finally approved (`repl.py:284–291,310`).
  - **Re-check before submission:** session identity, snapshot freshness and the privileged-terminal requirement are checked again just before the single `session.run` call (`repl.py:312–316`).
- **Execution needs authority, not a label.** A new internal `Authority` collaborator turns an assessment into permission to submit. The shipped CLI's `_execution_authority` returns `None` (`src/nl_shell/cli.py:118–120`, patched). In that case the CLI does not start bash at all (`cli.py:99–104`), and every turn ends at "authority unavailable". No gate reason, risk label, setting or `y` reply can turn an incomplete assessment into permission.
- **Untrusted input** (`repl.py:330–361`, patched):
  - **What goes to the model:** only the canonical `trusted`, `local-reference` and `untrusted` state items. Secret, unknown and non-canonical labels are dropped before rendering (`repl.py:338`).
  - **Tainted privileged proposals:** a privileged proposal made after reading untrusted items is discarded without preview. It is requested once more using only trusted and local-reference items (`repl.py:352–360`).
  - **Other tainted proposals:** their confirmation names the untrusted sources by position, not by content (`repl.py:276–279`).
- **Turn state:** only a result that actually ran updates the exit status supplied to the next request. Command output and background output are never forwarded (`repl.py:319–328`).
- **Existing tests** that asserted the old placeholder or preview-only behaviour are updated in place, not deleted: `tests/test_teacher_client.py`, `tests/test_backend.py`, `tests/test_charsafety.py`, `tests/test_input_modes.py` and `tests/test_repl.py`.

**Out of scope, for the live-enablement follow-up.** These are not reachable while authority is `None`:
- **No output display:** non-privileged commands are submitted without a terminal, so output is not shown to the user.
- **Warm-sudo warning:** the warning is not passed to the confirmation.
- **Silent read-only runs:** routed read-only proposals would run without being displayed.
- **Threat-model preconditions:** the requirements recorded at `.oss-scanner/threat_model.md:335` (#145, #147–#150 and the output filter) still have to be met before authority is wired. Related issues: #197, #198/#192, #11, #13 and #75.

## Verification
- **Claim:** every origin reaches the session only with the exact text that was checked for that origin and session, plus any approval that text requires. An edit does not inherit the original approval.
  - **Checked:** `src/nl_shell/repl.py:242–322` (patched): one `session.run` call site, guarded by `approved != decision.source` and `decision.eligible`.
  - **Test:** `tests/test_turn_pipeline.py:136` (`test_origins_gate_exact_text_and_edits_do_not_inherit_approval`).
- **Claim:** the destructive stub `rm -rf ~` needs its own explicit approval. Default, `no` and a plain `y` submit nothing, and a model label cannot stand in for that approval.
  - **Checked:** `src/nl_shell/confirm.py:96–108,136–158` on `main`.
  - **Tests:** `tests/test_turn_pipeline.py:183` and `:200`.
- **Claim:** a privileged proposal made from untrusted input is never shown or submitted. The single retry omits untrusted items, keeps trusted and local-reference ones, and never sends secrets. The replacement is checked and confirmed on its own.
  - **Checked:** `src/nl_shell/repl.py:330–361` (patched) and `src/nl_shell/prompts.py:198–213` on `main`.
  - **Test:** `tests/test_turn_pipeline.py:217`.
- **Claim:** the untrusted-source notice cannot be used to spoof the confirmation. A long multi-line payload with bidi controls and a fake confirmation header reaches the model but never appears in the review.
  - **Checked:** `src/nl_shell/repl.py:276–279` (patched).
  - **Test:** `tests/test_turn_pipeline.py:276`.
- **Claim:** only a completed run supplies status to the next request. Declined, not-run and failed submissions leave the previous status in place, and output canaries are never sent.
  - **Checked:** `src/nl_shell/repl.py:316–328` (patched) and `src/nl_shell/session.py:436–458,834–857` on `main`.
  - **Test:** `tests/test_turn_pipeline.py:313`.
- **Claim:** a missing or changed snapshot, or a privileged command with no protected terminal, cannot submit.
  - **Checked:** `src/nl_shell/repl.py:99–126` (patched, `Decision.current` and `Decision.eligible`).
  - **Test:** `tests/test_turn_pipeline.py:353`.
- **Claim:** the shipped CLI submits nothing even when the real gate calls the command `mutating` and the user answers `y`. The same CLI with a complete test authority submits exactly once.
  - **Checked:** `src/nl_shell/cli.py:99–120` (patched), and `src/nl_shell/gate/__init__.py:147–156,194–210` and `src/nl_shell/gate/rules.py:26–28` on `main`.
  - **Test:** `tests/test_turn_pipeline.py:396`. Both legs use the same session recorder.
- **Regression proof:**
  - **Red without the fix:** with the production and docs changes reverted and the new tests kept, all eight tests in `tests/test_turn_pipeline.py` fail on their trace assertions.
  - **Green with the fix:** with the change applied, they pass.
  - **Full suite:** green with the change in an environment that allows local sockets. The existing teacher-transport tests need loopback/Unix sockets.

Fixes #78
