# Result — issue 76 / bounded-confirmed-agent-loop

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: Let `@@<goal>` propose successive local shell steps while giving the user control of every submission, limiting the loop and closing its session credential scope on exit.
- Success criterion: With a recording backend and protected-session stand-in, an admitted `@@` loop submits at most five freshly gated, explicitly approved steps; stop, refusal or failure submits no further step. Every admitted loop requests one fixed cleanup on its original session on exit unless trusted settings opt to keep credentials. The shipped assessment-only CLI reports agent execution unavailable without starting a session or requesting a model completion.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: `@@` dispatch, bounded loop and stop-only contract, class-appropriate staged review, current-loop status, a narrow injected cleanup interface with lifecycle tests, a draft agent-loop spec and index entry, and the threat-model distinction between stub-proven orchestration and the absent live adapter. Out of scope: implementing real sudo/cache cleanup, settings loading or warnings, wiring complete live policy authority, raw PTY output, new capture/scrub policy, live model tests, or auto-approval.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (64 of 98 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: src/nl_shell/input_modes.py src/nl_shell/repl.py
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

**Task under review:** issue #76 (iteration 5). Turn the reserved `@@<goal>` into a bounded agent loop (at most 5 steps, each freshly gated and explicitly approved, status-only feedback, stop-only model exit) that requests bound credential cleanup when the loop is admitted, after each privileged step and on exit. The shipped assessment-only CLI must report "Agent execution unavailable." Iteration 4's sign-off asked for two changes: cleanup at admission (or a `sudo_warm` warning on opt-out), and a stale-approval test for mutating steps.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a falsifiable recorder-based oracle and scope. It records the prior-art check by affected path (brief.md:17). The iteration-4 asks (brief.md:74) are concrete, and the patch addresses each of them. Nothing is left for the human to decide on the spec. |
| C2 Reproduction (red pre-fix) | PASS | No gate is configured, so I re-ran it myself in `$PDCA_TARGET`. With only `src/nl_shell/repl.py` and `src/nl_shell/input_modes.py` reverted to HEAD, the bundle fails 64 of 98, the same as `gate-logs/C4-verify.log`. `test_shipped_cli_agent_is_unavailable_without_session_or_model` (tests/test_agent_loop.py:427) is among the failures. |
| C3 Change | PASS | The production change is confined to `repl.py` (`_agent` / `_agent_steps` at src/nl_shell/repl.py:404–523, plus `still_current`/`on_run`/`sudo_warm` hooks in `_review`), the new `agent.py`, and a one-line reply/usage edit in `input_modes.py`. `cli.py` is untouched, so the shipped CLI has no cleanup capability and stays unavailable. Spec, index and threat-model edits are in scope per brief.md:12. |
| C4 Verification (red→green) | PASS | I re-ran it myself: 98 of 98 pass with the patch, and 64 of 98 fail with the production hunks reverted. This matches `gate-logs/C4-verify.log`. My mutation probes confirm both iteration-4 asks are pinned. (1) Dropping admission cleanup (repl.py:443 `if invalidate():` → `if True:`) fails 47 tests. (2) Forcing `sudo_warm=False` (repl.py:445) fails both opt-out `[True]` cases (test_agent_loop.py:325, :345). (3) Dropping per-privileged-step cleanup (repl.py:514) fails 4 tests. (4) Dropping the submission-time `still_current` check (repl.py:351) fails the `authority-mutating` and `authority-read-only` cases of test_agent_loop.py:260, which is the "must fail if removed" condition from sign-off. |
| C5 Causal adequacy | PASS | Admission cleanup runs before the first `backend.complete` and is not skipped when `keep_credentials` is false (repl.py:443). Opt-out starts the loop with `sudo_warm=True` (repl.py:445), which closes the gap of a cache left warm by a one-shot `\sudo`. Symptom-guard check: `getattr(session, "pid", None)` (repl.py:418) is a liveness predicate on a real `Session.pid` property (session.py:817, None when the process is dead). It is not a guard against a load-time side effect, so it does not trigger the check. |
| T1 Structure | PASS | No gate is configured. The loop reuses the existing `_assess` / `_review` route instead of forking it. The function-local imports at repl.py:469–470 follow the existing precedent at repl.py:374–375. The new `agent.py` is 42 lines and only extends `proposal.SCHEMA` (shallow copy; the original is not mutated). |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log`: security-relevant `repl.py` and `input_modes.py` are touched, and `.oss-scanner/threat_model.md` is updated. The new paragraph states admission, per-privileged-step and exit invalidation, and says plainly that only the request is tested, not real cache clearing. That is what sign-off asked for. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: 1505 passed, 1 skipped. I re-ran the full suite in `$PDCA_TARGET` with the patch applied and got the identical result (1505 passed, 1 skipped, 185 s). The iteration-2 regression at `tests/test_turn_pipeline.py` is fixed: it now asserts the unavailable reply. |
| T4 Contribution | PASS | `gate-logs/host-docs.log`: immutability OK, 0 broken links out of 89, ADR index 30/0 problems; the new spec and index row are clean. The separate `T4-contribution` row is `deferred` and counts as N/A here: `pr-description.md` is drafted after Check, and that gate re-runs at publish. |
| T5 Judgment | PASS | The tests drive the real `Repl.run()` and `cli.main`, and the iteration-1 issue of the catch-all swallowing test assertions is avoided by recording `unexpected` and asserting outside the loop. A minor note, not blocking: the earlier `still_current` checks at repl.py:279 and :321 are defence-in-depth and no test fails when either is removed, because the pre-review check at repl.py:493 and the submission check at :351 already cover them. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | The human must decide whether to ship an `@@` loop that is proven only against a recorder and is unreachable from the shipped CLI (always "Agent execution unavailable"; no cleanup adapter or `sudo -k` is wired). This means no real credential cache is ever shown to be cleared. The PR must also name the still-Proposed ADR-0004 and ADR-0015 it relies on. Accept this as the M0.6b orchestration slice only if live wiring is tracked separately. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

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

### Advisory — security-review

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

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Validation — fitness-to-purpose — The human must decide whether to ship an `@@` loop that is proven only against a recorder and is unreachable from the shipped CLI (always "Agent execution unavailable"; no cleanup adapter or `sudo -k` is wired). This means no real credential cache is ever shown to be cleared. The PR must also name the still-Proposed ADR-0004 and ADR-0015 it relies on. Accept this as the M0.6b orchestration slice only if live wiring is tracked separately.
- [x] external dependency: loopback-tcp — sandbox denies AF_INET sockets before the existing reader integration test can start its HTTP server; a green whole-suite T3 run remains unverified
- [x] **The "protected, session-owned" invalidation boundary does not exist in the target, so the brief has to invent a new security interface without describing it.** Design says to "request the fixed `sudo -k` housekeeping operation once through the protected, session-owned boundary". The target has no such capability:
- [x] **The success criterion contradicts ADR-0015 point 6 on `keep_credentials`.** The criterion says "each started loop requests one fixed credential invalidation bound to that session on every exit". ADR-0015 says nl-shell runs `sudo -k` "when an `@@` loop ends. The user MAY keep the cache open with `sudo.keep_credentials = true`" (`sources/design/adr/0015-sudo-handling-v2.md:62–66`; also `06-runtime-view.md:47–50`). The brief cites exactly these lines as its invariant and then defers the policy ("Keep `sudo.keep_credentials` policy … with the sudo implementation"). As written, the test will require an unconditional invalidation, and the sudo work will later have to break that. Either the criterion says "unless keep_credentials" (and the stub covers that case), or the brief states openly that it departs from the ADR.
- [x] **The brief uses three different conditions for when invalidation fires, so the trace assertion has no fixed target.**
- [x] **The brief makes read-only steps require consent, which goes beyond ADR-0004 and the issue. A human should accept this explicitly.** The brief says "even staged read-only steps require affirmative consent". ADR-0004 says "We will run only read-only commands without asking" (`0004:18`). The issue's done-when only requires that "no step runs unconfirmed when the class requires a confirm", and `08-crosscutting-concepts.md:87` says "each step uses the level of its own class". The stricter rule is defensible: it mirrors the staged `@` path at `repl.py:261–274`. But it is a policy decision the brief makes without saying so, and the criterion ("every submitted step is … explicitly approved") locks it in.
- [x] **"Observe" is cut down to the exit status, and the issue's taint concern goes unaddressed.** The issue says "Run → observe → propose the next step … The model's 'goal reached' verdict is made under taint". The brief limits the observation to the control-channel exit status and puts raw output out of scope. That makes the model nearly blind to what each step produced. The issue's done-when is still met, but a human should confirm this is the intended M0.6b behavior and not a stub of it. Two related points:
- [x] **The scope covers four deliverables, which is wide for one bundle rated difficulty "high".**
- [x] **The feature cannot be reached in production on this base, so the only shipped-visible change is the reply text.** `_execution_authority` always returns `None` (`cli.py:118–120`), so the shipped `@@` gets the new "unavailable" reply and nothing else. The brief admits this. The criterion has no assertion pinning that CLI-path reply text, and it does not say that `tests/test_input_modes.py`'s `AGENT_RESERVED`/`USAGE[Mode.AGENT]` expectations change (`input_modes.py:100,133–134`). Add both, so the one behavior that ships is gated.
- [x] **The dependencies cannot be verified.** The `Conflicts with: 20, 139` and "#12/#13 supply complete execution" claims cannot be checked: no `dependency-state.json` is present and the thread does not mention them. The issue body points to #66 for `sudo -k`. The brief says #66 "is the merged ADR, not a live sudo executor", which agrees with `0015:81–83` (#13 implements points 1–4). Also, ADR-0004 and ADR-0015, which the invariant cites, both have `status: Proposed`, not Accepted (`0004:4`, `0015:4`). A human should confirm they are binding enough to encode in tests.
- [x] size backstop — this slice is behaving oversized: 4 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] T5 Judgment — Decide whether to accept `agent.SCHEMA` (`src/nl_shell/agent.py:156-180`) without ever sending it to a real endpoint. It relies on `oneOf`/`not`/`const`/`maxProperties`, and `teacher_client.py:508-511` sends schemas with `"strict": True`. Many constrained-decoding backends reject or ignore these keywords, so the first live `@@` could fail with a backend error. Safe-side note: `agent.parse` enforces the contract on its own regardless of the schema. Smaller points: (a) `configure()` in `tests/test_agent_loop.py:568-573` injects `_agent_cleanup`/`_keep_credentials` through private attributes so the C4 red leg still collects. Only `test_trusted_optout_…` (`:803-818`) uses the real constructor, which couples most tests to internals. (b) The broad `except Exception` at `repl.py:440` turns programming errors into "Agent loop did not complete." That fails closed, but it hides bugs.
- [x] Unrated: production can't reach it, and the brief scopes it out. `src/nl_shell/repl.py:426-436` with `docs/design/specs/agent-loop/v1.md` Requirement 5. **Input:** model output (item 5) choosing the order of steps. **Problem:** inside one loop, credentials are invalidated only at loop exit, and `_review_result` never passes `sudo_warm` to `confirm.confirm`. Proposed ADR-0015 point 6 (`docs/design/adr/0015-sudo-handling-v2.md:62-69`) and the threat model's "What must hold" (`.oss-scanner/threat_model.md:136-139`) require `sudo -k` after *every* privileged command, plus the cached-credentials warning. Without it, a loop that runs step 1 `sudo apt-get update` (privileged, confirmed) and then step 2 `make install` (mutating, confirmed with a plain `y`) would let step 2 gain root through the warm cache with no warning. The threat model rates that **High** ("a confirmed non-privileged command gains root through a warm sudo cache without the cached-credentials warning"). The gap already exists for ordinary REPL turns, since nothing in `src/` runs `sudo -k` or sets `sudo_warm`. But a model-driven loop is where a privileged step followed by a mutating one becomes the normal sequence, and the new spec only states the exit-time request. **To decide:** should the agent-loop spec, or the future adapter's contract, require per-privileged-step invalidation (or `sudo_warm` propagation) inside the loop before live wiring, so the draft spec doesn't read as complete on credential lifetime? **To show it:** a recorder test where step 1 is classed `privileged` and step 2 `mutating`, asserting either a cleanup request between the two submissions or `SUDO_WARNING` in the step-2 confirm. Both fail on this patch.
- [x] external dependency: ipv4-loopback — the sandbox denies socket creation needed by the full T3 suite, on both pristine and patched main, so a green whole-suite result needs a runner that permits loopback sockets.
- [x] external dependency: loopback TCP socket permission — sandbox blocks the existing reader integration test at tests/test_reader.py:291, so the full T3 suite cannot be verified here

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-06

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (issue_76): wire the live `@@` cleanup adapter (fixed `sudo -k` on the bound session) and its CLI composition; until then the shipped CLI only says "Agent execution unavailable".
- Follow-up (issue_76): PR must name the still-Proposed ADR-0004/ADR-0015; revisit the agent-loop tests if either changes before acceptance; mind rebase order with #17/#20/#139 (shared REPL/threat-model files).
- Follow-up (issue_76): `tests/test_agent_loop.py` — configure via the `Repl(agent_cleanup=…, keep_credentials=…)` constructor instead of private `_agent_cleanup`/`_keep_credentials`; consider narrowing the `_agent` catch-all `except Exception`.
- Act (issue_76): size backstop fired (4 rounds, 4 deliverables) but the slice converged after human-directed security rounds — review whether the backstop should discount those rounds.
