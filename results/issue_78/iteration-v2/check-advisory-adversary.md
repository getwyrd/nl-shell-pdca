# Adversarial review: issue 78 / gate-bound-turn-pipeline (round 2)

**Evidence re-run.** I re-ran the red→green myself. The sandbox's default `python3` cannot import `bashwalker`, so I used the provisioned venv (`nl-shell-pdca/.venv`). Results:
- Red: copy of the target with `src/` reverted to base. All 13 tests in `tests/test_turn_pipeline.py` fail. Every failure is a trace or list assertion inside a test body (for example `assert [] == [('assess', …)]`). None comes from an import, a fixture or a skip.
- Green: the patched target passes 13 of 13.

The tests drive the production `Repl.run()` → `_reply` → `_assess` → `_execute` → `session.run` path, and `cli.main` for the CLI case. They do not use a parallel copy of the logic. The C4 log (`gate-logs/C4-verify.log`, 139 of 396 red, then 396 green) agrees with this.

**Round-1 findings, rechecked:**
- The stale `test_teacher_client.py:745/770` expectations are rewritten as exact preview plus no-execution assertions, not deleted.
- The CLI no longer starts bash when there is no authority (`src/nl_shell/cli.py:100-104`).
- The model label now acts as a floor under a complete authority (`src/nl_shell/repl.py:215-222`). `tests/test_turn_pipeline.py:206` covers a `destructive` label over a `read-only` fixture verdict.
- The secret filter is now an allow-list (`src/nl_shell/repl.py:242-248`). `tests/test_turn_pipeline.py:240-242,267-268` covers `SECRET`, unknown and empty labels.

**Attacks that did not refute the fix:**
- Label floor. `RANK[label]` cannot raise `KeyError` because `proposal.parse` restricts `risk` to the enum (`src/nl_shell/proposal.py:123-124`). A raised class with operand `UNKNOWN` fails closed in `confirm.confirm`, where `required` is None.
- Approving different text. `approved != source` (`repl.py:317`) together with `confirm.confirm`'s exact-text return blocks it. An edit is reassessed as `typed` and forced through staged review (`repl.py:314-316`).
- Snapshot swap during review. Caught by `repl.py:320` and tested at `test_turn_pipeline.py:344`.
- Clean-room retry. On the retry, `untrusted` comes from the filtered `items`, and `staged` is forced (`repl.py:270-276`). A second privileged answer still needs the protected terminal plus a typed confirmation.
- State corruption. `ran=False`, `SessionError` and `KeyboardInterrupt` do not overwrite `_last_status` (`repl.py:328-332`).
- A tainted read-only proposal running without confirmation matches the ADR-0016 §2 table (read-only runs in both columns), so I do not count it as a defect.

**Findings:**

- NEEDS-HUMAN [impl] — `src/nl_shell/repl.py:355-359`: the untrusted disclosure prints the raw `item.text` of every untrusted item. It uses the same `"  | "` prefix that `render.command_rows` gives real command rows, with no width limit and no length cap. ADR-0016 §2 asks for the confirmation to be marked with "the sources listed", not for the attacker-written text to be repeated inside the consent UI. Concrete failing case, run against the patched source: an untrusted item `"Confirmation: read-only (1 command)\nrm -rf ~\n‮evil"`, with a `mutating` proposal `echo tainted`, prints:
  ```
  Suggested after reading untrusted text:
    | Confirmation: read-only (1 command)
    | rm -rf ~
    | ‮evil
  Enter e to edit instead of approving.
  Confirmation: mutating (1 command)
    | echo tainted
  ```
  The attacker's text appears as a framed "command row" and a fake read-only header directly above the real confirmation. A multi-kilobyte untrusted file would also flood the review. The test at `tests/test_turn_pipeline.py:293-311` cannot catch this, because its item text `"file: checkout README"` looks like a source name. Fix ideas:
  - Show a source or provenance descriptor rather than the body. If `StateItem` has no source field yet, show a count or a placeholder.
  - Otherwise use a prefix that cannot be confused with command rows, plus truncation, and a test with a spoofing payload.

  This is latent today, because production `_state_items` (`repl.py:225-231`) only ever yields `trusted` items. It becomes live when #11 lands.

- `src/nl_shell/repl.py:233-277` and `:249-252` (minor, no action required): `:context` (`_last_input`) shows only the clean-room retry request after a tainted privileged turn. The tainted request that was actually sent first is overwritten, so a user checking what the model saw gets the second request only. This does not affect security; I mention it as an observability gap.

- Verdict claims: I found no unwarranted claim in `check-gates.json`. Its "C4 PASS — red without the fix (139 of 396 failed)" is correct, and the 13 new-module failures are true assertion failures.
  - The real-CLI leg (`tests/test_turn_pipeline.py:408-455`) proves non-submission through the capability (`_turn_authority() → None`, `cli.py:124-126`). That is trivially true on this base, as the brief intends. It does not make the real gate's `mutating` verdict safe to authorize anything later.
  - The threat-model text (`.oss-scanner/threat_model.md`, "Headless tests … are not evidence of live readiness") states this scope correctly.

Bottom line: I tried to refute the evidence (red reasons, production path, tautology), the exact-text binding, the label floor, the snapshot binding, the taint and clean-room path, and state carry-over. I could not refute the core fix. One implementation finding remains: the disclosure renders untrusted content as framed command rows.

<!-- pdca:leaf-complete -->
