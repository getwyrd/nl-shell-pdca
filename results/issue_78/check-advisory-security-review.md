# Security review (advisory): issue 78 / gate-bound-turn-pipeline

**Attacker-reachable inputs this diff touches:**
- **Model output (threat model item 5):** the parsed `proposal.Command` text and its `risk` label, which reach `gate.classify` and the preview at `src/nl_shell/repl.py:341-362`.
- **Command output, read through prompt state (items 1–3):** this reaches the code only through the `_state_items` seam at `src/nl_shell/repl.py:324-328`. In production that seam yields only the trusted control-channel exit status, so untrusted items are fixture-only on this base.
- **Typed input:** the user's own and trusted, but it now goes through `_assess` and `_review`.

The shipped CLI cannot submit anything. `cli._execution_authority` returns `None` (`src/nl_shell/cli.py:110-112`), so `Session.start()` is never called (`cli.py:93-96`). Every eligible-or-not check in `_review` ends at `AUTHORITY_UNAVAILABLE`, because `decision.session is None` (`src/nl_shell/repl.py:253-259`). With a stock CLI, an attacker can at most influence what is displayed, and that display is unchanged from `main` apart from the header wording.

## Findings

No finding at any severity on the threat model's scale.

## What I checked (inputs → sinks)

- **No submission without authority:**
  - **Shipped CLI:** `_assess` falls back to a session-less `Decision` when there is no session, no snapshot or no authority (`repl.py:221-240`). The same happens when the authority raises (`repl.py:226-228`). That `Decision` is never eligible (`repl.py:120-126`), and `session.run` is reached only after a second check of session identity, snapshot identity and degradation (`repl.py:310-316`).
  - **The real CLI case:** `test_shipped_cli_assesses_but_only_complete_authority_can_submit` (`tests/test_turn_pipeline.py:396`) runs real `cli.main` with real `gate.classify`. Its counterpart leg is a fixture authority. The test covers the case where the gate says `mutating` and the user answers `y`.
- **The model label is only a floor:**
  - **Code:** under an authority, `RANK[label] > RANK[cls]` raises the class (`repl.py:232-235`). Labels outside `RANK` cannot lower it, and `proposal.RISKS` is enum-validated anyway. A class outside `RANK` counts as rejected (`repl.py:106-109`). This closes the round-1 finding (`rm -rf ~` labelled `destructive`, authority says `read-only`, ran with no confirm).
  - **Test:** `test_model_label_can_raise_fixture_read_only_but_not_approve_it` (`tests/test_turn_pipeline.py:200`) covers the hostile direction. `y` is refused, and only the literal operand submits.
- **Exact text is bound to the decision:**
  - **Approval and current state:** `confirm.confirm` returns the exact source. `_review` checks `approved != decision.source` against the *re-assessed* `current` (`repl.py:310`), and the `classify` closure returns a rejected `privileged` result if the source changed or the decision is no longer current (`repl.py:284-291`).
  - **Edits:** an edit is re-assessed as `typed` with `label=None` (`confirm.py:153-155`). An edit that lands on read-only gets `None` from confirm, so it is declined. That fails closed.
  - **The `edit` keyword:** it is suppressed when the required operand is literally `edit` (`repl.py:294-297`). Typing it then approves the operand instead of opening the editor, which is the intended reading.
- **Taint and clean-room:**
  - **Discard and retry:** a tainted `privileged` candidate (after the label floor) is discarded before display. Exactly one retry follows, built from `CLEAN_LABELS` only, and that retry cannot loop again (`repl.py:352-360`).
  - **Rejected or not current:** a tainted candidate that is rejected, or whose authority is not current, ends the turn with nothing previewed (`repl.py:353-356`).
  - **Disclosure:** non-privileged tainted reviews list sources by position, not content (`repl.py:276-279`). This closes the round-2 spoofed-consent finding. `tests/test_turn_pipeline.py:276` uses an RLO plus a fake `Confirmation: read-only` payload and asserts that neither appears.
- **Secret and unknown labels:**
  - **Code:** the allow-list `PROMPT_LABELS` keeps only `trusted`, `local-reference` and `untrusted`, and it is applied before rendering (`repl.py:338`). This closes the round-1 `StateItem("SECRET", …)` fail-open. `json.dumps` with its default `ensure_ascii` also escapes control and bidi characters in state text before it reaches the model.
  - **Test:** `tests/test_turn_pipeline.py:223-273` covers `secret`, `SECRET`, unknown and empty labels in every outbound request, including the clean-room retry.
- **Turn-result state:**
  - **What updates it:** only a result with `ran=True` updates `_status`, and only the integer status is rendered (`repl.py:316-328`). Neither foreground nor background bytes are read into state.
  - **Failure paths:** `SessionTimeout` and `SessionDegraded` are subclasses of `SessionError` (`src/nl_shell/session.py:410-428`), so they are caught without replacing the status.
- **Display:**
  - **Previews and escaping:** previews go through `render.command_rows`, and staged read-only uses `ascii_only=True`. Every reply goes through `render.escape` (`repl.py:202-203`).
  - **Width:** `shutil.get_terminal_size().columns` is no longer clamped to `max(8, …)`, but `DisplayTooNarrow` is caught on every path (`repl.py:257-258, 267-268`, `confirm.py:126-128`).
- **Resource use:** each proposal now also goes through `gate.classify`, which has an 8 KiB cap, a walk budget and never raises. There is no new unbounded loop, because the clean-room retry runs at most once.

## Notes for whoever enables live execution (not findings on this base; brief §Ordering note)

These are reachable only once `_execution_authority` returns a non-`None` value.

- **Warm sudo cache:** `_review` never passes `sudo_warm` to `confirm.confirm` (`repl.py:299-308`). `Authorization` has no field for it either (`repl.py:80-89`). Once authority is wired, a mutating or destructive confirm would therefore lack the warm-sudo-cache warning (a High item in the threat model). The brief scopes sudo cache controls out (#13), but the follow-up must add this.
- **Unconfirmed routed read-only:** routed natural-language read-only proposals run unconfirmed without the command being shown first (`repl.py:262-263`). The threat model allows this ("read-only → runs"). It does mean the user's only protection is the allowlist and live-session check, which are still stubs (#198/#192).
- **Output not mirrored:** non-privileged submissions pass `terminal=None` (`repl.py:316`), so command output is never mirrored to the user. Threat model line 335 (the §6 mirror filter, #145–#150) still gates live enablement. This patch respects that only because the shipped authority is `None`, and nothing in code enforces the precondition.

The gate logs show C4 passing (134 of 391 red before the fix, green after it), T3 passing (the suite is green, which resolves the round-1 stale `test_teacher_client.py` expectations), and T2 touched and updated in substance. Nothing in the gate evidence contradicts the above.

No NEEDS-HUMAN items from this lens.

<!-- pdca:leaf-complete -->
