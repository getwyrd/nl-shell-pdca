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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (49 of 83 failed), green with it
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

**Task under review:** issue #76 (iteration 4). Replace the reserved `@@<goal>` reply with a bounded agent loop: at most 5 freshly gated, staged and explicitly approved steps; a strict stop-only response; status-only feedback. The loop requests session-bound credential cleanup after every witnessed privileged step and again at loop exit. With `keep_credentials`, later reviews show the cached-credentials warning instead. The shipped assessment-only CLI must still report "Agent execution unavailable" without starting a session or calling the model.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief's success criterion, falsifiability and scope are concrete, and the iteration-3 sign-off fixes the remaining contract: per-privileged-step invalidation plus exit invalidation, and `sudo_warm` under opt-out. The spec's Requirement 5 now states both (`docs/design/specs/agent-loop/v1.md:60`). |
| C2 Reproduction (red pre-fix) | PASS | Re-run independently in `$PDCA_TARGET`. With `repl.py` and `input_modes.py` reverted and `agent.py` removed, the bundle tests fail 49 of 83. That matches `gate-logs/C4-verify.log` ("red without the fix (49 of 83 failed)"). The 4 privileged-step tests are red on their own. |
| C3 Change | PASS | The diff stays within the brief's scope: `@@` dispatch (`src/nl_shell/repl.py:416`), the agent-only contract (`src/nl_shell/agent.py:11-42`), the draft spec, the index row and the threat-model paragraph (`.oss-scanner/threat_model.md:140`). It adds no real sudo adapter, no settings loading, and no change to proposal/v1 or the one-shot path. That matches the human's out-of-scope directive. |
| C4 Verification (red→green) | PASS | Re-run independently: 83 passed with the patch and 49 failed without it (uv env, Python 3.14). Mutation check: removing only the in-loop `if review.privileged:` block (`src/nl_shell/repl.py:498-502`) fails both `test_privileged_then_mutating_clears_or_warns_before_later_approval[False/True]` (`tests/test_agent_loop.py:292`) and the step-cleanup-failure case (`:337`). So the sign-off's "must fail on the current patch" requirement holds for both default and opt-out. |
| C5 Causal adequacy | PASS | This fixes the cause the sign-off named, not a symptom. The cache is now invalidated right after each witnessed privileged run and before the next model request or submission (`src/nl_shell/repl.py:498-502`), and the exit request is kept (`:513`). There is no capability probe or `hasattr`-style guard, so the symptom-guard smell-test does not fire. Two behaviours to note: after a failed per-step cleanup, the fixed exit request is sent once more (spec v1.md Requirement 5 requires this; it is not a generic shell fallback). `sudo_warm` is seeded only by privileged runs inside the loop, not by a cache left warm before the loop; the sign-off scoped the one-shot path out. |
| T1 Structure | PASS | The new agent-only contract is its own module (`src/nl_shell/agent.py`). The orchestration reuses the existing `_review` and confirm path rather than forking the gate, as the brief's Alternatives require. The spec follows the draft frontmatter and is indexed in `docs/design/specs/README.md`. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log`: security-relevant paths (`input_modes.py`, `repl.py`) were touched and the threat model was updated. The new paragraph (`.oss-scanner/threat_model.md:140-145`) states per-privileged-step plus exit invalidation, and says that only orchestration is tested and no live adapter exists. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: 1490 passed, 1 skipped, exit 0 on the patched worktree. The iteration-2 regression (`tests/test_turn_pipeline.py` `@@` turn crashing on `pid`) is resolved: the preflight checks are now inside a try block in `_agent`, and the test asserts "Agent execution unavailable." I did not re-run the 3-minute full suite; this verdict rests on the log. |
| T4 Contribution | PASS | `gate-logs/host-docs.log`: docs immutability OK, 0 broken links, ADR index 0 problems. The `T4-contribution` row is N/A, deferred by design (`pr-description.md` is not drafted yet); its audit re-runs at publish. The brief's prior-art check by affected path (origin/main `da545f6`, plus open and closed-unmerged PRs) is recorded, with no conflicting paths. |
| T5 Judgment | PASS | The implementation follows the design choices the human accepted at iteration 3 (staged read-only consent, status-only feedback, nonzero exit ends the loop, fail-closed catch-all with guaranteed cleanup, no live adapter). The tests use the recorder trace for ordering and assert mismatches outside the production catch-all (`tests/test_agent_loop.py` `Fixture.verify`), which addresses the iteration-1 finding. I found no remaining implementation defect. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decision owed: whether a loop that is proven only against recorders and stays unreachable from the shipped CLI (no live `sudo -k` adapter, no settings loading) counts as delivering #76, or should be merged as a draft-spec slice with the adapter tracked separately. This matters because ADR-0015 point 6 and ADR-0004, which the loop's safety rests on, are still Proposed. The PR must name them as non-ratified, and the threat model's priority component #7 (`.oss-scanner/threat_model.md:244`) stays unproven against a real sudo cache until the adapter lands. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 76 / bounded-confirmed-agent-loop (iteration 4)

I focused on the iteration-3 security fix: per-privileged-step invalidation and `sudo_warm` under opt-out. I also re-checked the parts of the loop that earlier rounds refuted.

**Evidence.** I could not re-run the tests locally: collection fails with `ModuleNotFoundError: bashwalker`, which is an environment gap, not a defect. I relied on the frozen logs instead:
- `gate-logs/C4-verify.log:13` shows 83 passed with the fix.
- `gate-logs/C4-verify.log:1656` shows 49 of 83 failed without it. All 46 new agent-loop cases fail, plus the 3 updated input-mode and turn-pipeline expectations.
- `gate-logs/T3-suite.log` is green, so the iteration-2 regression in `tests/test_turn_pipeline.py:151` is fixed.

The new privileged tests drive the real `Repl.run()`, not a copy of it. `tests/test_agent_loop.py:819-845` would fail on the iteration-3 patch in both cases: with the default, no in-loop `CLEANUP` appears between the two submissions; with the opt-out, `warned before approval` comes out False.

## Findings

- NEEDS-HUMAN [human] — **A loop can start while the sudo cache is already warm, and its first model-proposed step gets neither a cleanup nor a warning.** At `src/nl_shell/repl.py:461`, `sudo_warm` always starts False. The loop requests no invalidation at admission (`src/nl_shell/repl.py:441-446`) or before step 1. Its first cleanup comes only after a privileged step *inside* the loop (`src/nl_shell/repl.py:499-503`).
  Concrete case: the user approves the one-shot `\sudo apt-get update`. The one-shot path never runs `sudo -k`, so the cache stays warm. The user then enters `@@build and install`. The model proposes `make install`, the gate classes it `mutating`, and it is confirmed with a plain `y` and no `SUDO_WARNING` (`src/nl_shell/confirm.py:130`). A `sudo` inside the Makefile then gains root without a password. This is the scenario the sign-off named ("a later model-proposed mutating step … can gain root through the warm cache with no warning").
  The human ruled the *one-shot* gap out of scope. But here the unwarned step is model-proposed inside `@@`, and a single invalidation request at admission would close it. That needs a scope decision, not a builder iteration.

- NEEDS-HUMAN [impl] — **The stale-authority checks on the non-read-only review path are untested.** `test_approval_is_discarded_when_authority_is_no_longer_current` (`tests/test_agent_loop.py:773-796`) only uses `assessment("read-only")` with the `STAGE` prompt, so it covers only the staged read-only branch (`src/nl_shell/repl.py:317-318`, `:383-389`).
  On the mutating, destructive and privileged path, nothing re-assesses on the first review (`first_review`, `src/nl_shell/repl.py:357-359`). Only the new `still_current` checks catch a snapshot change during the confirm prompt: `src/nl_shell/repl.py:355-356`, `:364` and `:387`.
  Concrete case: delete `or (still_current is not None and not still_current())` from `src/nl_shell/repl.py:387`. Then a `mutating` step whose snapshot advances while the user types `y` would still submit, and no test in the bundle goes red.
  Fix: parametrize the stale-authority test over a `mutating` (`SIMPLE`) step too, and assert no `submitted(FIRST)`.

- Note, not gating: **the warning oracle checks all output so far, not step 2's confirm.** In `tests/test_agent_loop.py:828`, `confirm.SUDO_WARNING in f.out.getvalue()` would also be true if the warning had been printed anywhere earlier in the turn. Today `confirm` never prints it for `privileged` (`src/nl_shell/confirm.py:130`), so the test is sound as written. Slicing the output to the text after the last `Confirmation:` would make it robust.

## Attacks that did not succeed

- **Edit that introduces `sudo`.** `privileged` comes from the final `decision = current` after re-assessment (`src/nl_shell/repl.py:376`, `:403`), so the edited step is the one that counts.
- **`sudo` hidden inside another class.** `RANK["privileged"]` is the highest rank (`src/nl_shell/gate/parse.py:58-64`), so it is never masked by `destructive`.
- **Privileged step that ends badly.** If it exits nonzero, it gets a step cleanup and then the exit cleanup (tested at `:848-861`). If it doesn't run, or submission raises (`SessionError`/degraded), the loop ends and the exit cleanup in `finally` (`src/nl_shell/repl.py:514-516`) still runs.
- **Step-cleanup failure.** The final reply is preserved, the exit request is still made, and the REPL exits 1 with no further submissions (`:864-880`).
- **Opt-out.** It skips both cleanup requests and warns only for the classes ADR-0015 point 6 names (`docs/design/adr/0015-sudo-handling-v2.md:67-69`).
- **Unavailable path.** The preflight ordering no longer touches `pid` before checking the cleanup capability (`src/nl_shell/repl.py:424-431`).

On the per-step fix the human requested, I could not find a refutation. The open items are the pre-loop warm-cache gap (a scope decision) and one test gap the builder can fix.
<!-- pdca:leaf-complete -->

### Advisory — security-review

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

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] Validation — fitness-to-purpose — Decision owed: whether a loop that is proven only against recorders and stays unreachable from the shipped CLI (no live `sudo -k` adapter, no settings loading) counts as delivering #76, or should be merged as a draft-spec slice with the adapter tracked separately. This matters because ADR-0015 point 6 and ADR-0004, which the loop's safety rests on, are still Proposed. The PR must name them as non-ratified, and the threat model's priority component #7 (`.oss-scanner/threat_model.md:244`) stays unproven against a real sudo cache until the adapter lands.
- [ ] **A loop can start while the sudo cache is already warm, and its first model-proposed step gets neither a cleanup nor a warning.** At `src/nl_shell/repl.py:461`, `sudo_warm` always starts False. The loop requests no invalidation at admission (`src/nl_shell/repl.py:441-446`) or before step 1. Its first cleanup comes only after a privileged step *inside* the loop (`src/nl_shell/repl.py:499-503`). Concrete case: the user approves the one-shot `\sudo apt-get update`. The one-shot path never runs `sudo -k`, so the cache stays warm. The user then enters `@@build and install`. The model proposes `make install`, the gate classes it `mutating`, and it is confirmed with a plain `y` and no `SUDO_WARNING` (`src/nl_shell/confirm.py:130`). A `sudo` inside the Makefile then gains root without a password. This is the scenario the sign-off named ("a later model-proposed mutating step … can gain root through the warm cache with no warning"). The human ruled the *one-shot* gap out of scope. But here the unwarned step is model-proposed inside `@@`, and a single invalidation request at admission would close it. That needs a scope decision, not a builder iteration.
- [ ] **The stale-authority checks on the non-read-only review path are untested.** `test_approval_is_discarded_when_authority_is_no_longer_current` (`tests/test_agent_loop.py:773-796`) only uses `assessment("read-only")` with the `STAGE` prompt, so it covers only the staged read-only branch (`src/nl_shell/repl.py:317-318`, `:383-389`). On the mutating, destructive and privileged path, nothing re-assesses on the first review (`first_review`, `src/nl_shell/repl.py:357-359`). Only the new `still_current` checks catch a snapshot change during the confirm prompt: `src/nl_shell/repl.py:355-356`, `:364` and `:387`. Concrete case: delete `or (still_current is not None and not still_current())` from `src/nl_shell/repl.py:387`. Then a `mutating` step whose snapshot advances while the user types `y` would still submit, and no test in the bundle goes red. Fix: parametrize the stale-authority test over a `mutating` (`SIMPLE`) step too, and assert no `submitted(FIRST)`.
- [ ] external dependency: loopback-listener — sandbox denies the real localhost socket used by baseline reader integration tests, so whole-suite T3 green cannot be established here
- [ ] **The "protected, session-owned" invalidation boundary does not exist in the target, so the brief has to invent a new security interface without describing it.** Design says to "request the fixed `sudo -k` housekeeping operation once through the protected, session-owned boundary". The target has no such capability:
- [ ] **The success criterion contradicts ADR-0015 point 6 on `keep_credentials`.** The criterion says "each started loop requests one fixed credential invalidation bound to that session on every exit". ADR-0015 says nl-shell runs `sudo -k` "when an `@@` loop ends. The user MAY keep the cache open with `sudo.keep_credentials = true`" (`sources/design/adr/0015-sudo-handling-v2.md:62–66`; also `06-runtime-view.md:47–50`). The brief cites exactly these lines as its invariant and then defers the policy ("Keep `sudo.keep_credentials` policy … with the sudo implementation"). As written, the test will require an unconditional invalidation, and the sudo work will later have to break that. Either the criterion says "unless keep_credentials" (and the stub covers that case), or the brief states openly that it departs from the ADR.
- [ ] **The brief uses three different conditions for when invalidation fires, so the trace assertion has no fixed target.**
- [ ] **The brief makes read-only steps require consent, which goes beyond ADR-0004 and the issue. A human should accept this explicitly.** The brief says "even staged read-only steps require affirmative consent". ADR-0004 says "We will run only read-only commands without asking" (`0004:18`). The issue's done-when only requires that "no step runs unconfirmed when the class requires a confirm", and `08-crosscutting-concepts.md:87` says "each step uses the level of its own class". The stricter rule is defensible: it mirrors the staged `@` path at `repl.py:261–274`. But it is a policy decision the brief makes without saying so, and the criterion ("every submitted step is … explicitly approved") locks it in.
- [ ] **"Observe" is cut down to the exit status, and the issue's taint concern goes unaddressed.** The issue says "Run → observe → propose the next step … The model's 'goal reached' verdict is made under taint". The brief limits the observation to the control-channel exit status and puts raw output out of scope. That makes the model nearly blind to what each step produced. The issue's done-when is still met, but a human should confirm this is the intended M0.6b behavior and not a stub of it. Two related points:
- [ ] **The scope covers four deliverables, which is wide for one bundle rated difficulty "high".**
- [ ] **The feature cannot be reached in production on this base, so the only shipped-visible change is the reply text.** `_execution_authority` always returns `None` (`cli.py:118–120`), so the shipped `@@` gets the new "unavailable" reply and nothing else. The brief admits this. The criterion has no assertion pinning that CLI-path reply text, and it does not say that `tests/test_input_modes.py`'s `AGENT_RESERVED`/`USAGE[Mode.AGENT]` expectations change (`input_modes.py:100,133–134`). Add both, so the one behavior that ships is gated.
- [ ] **The dependencies cannot be verified.** The `Conflicts with: 20, 139` and "#12/#13 supply complete execution" claims cannot be checked: no `dependency-state.json` is present and the thread does not mention them. The issue body points to #66 for `sudo -k`. The brief says #66 "is the merged ADR, not a live sudo executor", which agrees with `0015:81–83` (#13 implements points 1–4). Also, ADR-0004 and ADR-0015, which the invariant cites, both have `status: Proposed`, not Accepted (`0004:4`, `0015:4`). A human should confirm they are binding enough to encode in tests.
- [ ] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] T5 Judgment — Decide whether to accept `agent.SCHEMA` (`src/nl_shell/agent.py:156-180`) without ever sending it to a real endpoint. It relies on `oneOf`/`not`/`const`/`maxProperties`, and `teacher_client.py:508-511` sends schemas with `"strict": True`. Many constrained-decoding backends reject or ignore these keywords, so the first live `@@` could fail with a backend error. Safe-side note: `agent.parse` enforces the contract on its own regardless of the schema. Smaller points: (a) `configure()` in `tests/test_agent_loop.py:568-573` injects `_agent_cleanup`/`_keep_credentials` through private attributes so the C4 red leg still collects. Only `test_trusted_optout_…` (`:803-818`) uses the real constructor, which couples most tests to internals. (b) The broad `except Exception` at `repl.py:440` turns programming errors into "Agent loop did not complete." That fails closed, but it hides bugs.
- [ ] Unrated: production can't reach it, and the brief scopes it out. `src/nl_shell/repl.py:426-436` with `docs/design/specs/agent-loop/v1.md` Requirement 5. **Input:** model output (item 5) choosing the order of steps. **Problem:** inside one loop, credentials are invalidated only at loop exit, and `_review_result` never passes `sudo_warm` to `confirm.confirm`. Proposed ADR-0015 point 6 (`docs/design/adr/0015-sudo-handling-v2.md:62-69`) and the threat model's "What must hold" (`.oss-scanner/threat_model.md:136-139`) require `sudo -k` after *every* privileged command, plus the cached-credentials warning. Without it, a loop that runs step 1 `sudo apt-get update` (privileged, confirmed) and then step 2 `make install` (mutating, confirmed with a plain `y`) would let step 2 gain root through the warm cache with no warning. The threat model rates that **High** ("a confirmed non-privileged command gains root through a warm sudo cache without the cached-credentials warning"). The gap already exists for ordinary REPL turns, since nothing in `src/` runs `sudo -k` or sets `sudo_warm`. But a model-driven loop is where a privileged step followed by a mutating one becomes the normal sequence, and the new spec only states the exit-time request. **To decide:** should the agent-loop spec, or the future adapter's contract, require per-privileged-step invalidation (or `sudo_warm` propagation) inside the loop before live wiring, so the draft spec doesn't read as complete on credential lifetime? **To show it:** a recorder test where step 1 is classed `privileged` and step 2 `mutating`, asserting either a cleanup request between the two submissions or `SUDO_WARNING` in the step-2 confirm. Both fail on this patch.
- [ ] external dependency: ipv4-loopback — the sandbox denies socket creation needed by the full T3 suite, on both pristine and patched main, so a green whole-suite result needs a runner that permits loopback sockets.
- [ ] external dependency: loopback TCP socket permission — sandbox blocks the existing reader integration test at tests/test_reader.py:291, so the full T3 suite cannot be verified here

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
- Iteration delta (if iterating): Human sign-off (iteration 4): the per-privileged-step cleanup / sudo_warm fix is ACCEPTED. Keep every design choice accepted at iteration 3 unchanged (staged consent for read-only steps, exit-status-only feedback, nonzero exit ends the loop, fail-closed catch-all with guaranteed cleanup, no production cleanup factory or live adapter). Make only these two changes: - Clear on loop start. A loop can begin while the sudo cache is already warm, e.g. after a one-shot `\sudo …`. `sudo_warm` starts False (`src/nl_shell/repl.py:461`), so the first model-proposed mutating step gets no cleanup and no warning. At loop admission, before the first model request, request the bound cleanup capability once unless `keep_credentials` opts out. With `keep_credentials=true`, start the loop with `sudo_warm=True` so later reviews show the cached-credentials warning. A failure follows the existing visible, terminate, no-fallback path, and the exit request still happens. Add recorder tests through `Repl.run()`: (default) a CLEANUP comes before the first model request and before the first submission; (opt-out) no admission cleanup, and SUDO_WARNING appears in the step-1 confirm of a mutating step. Slice the output to the text after the last `Confirmation:`, not the whole output buffer. Update spec Requirement 5 and the threat-model paragraph to state admission + per-privileged-step + exit invalidation. The one-shot REPL path stays out of scope. - Test stale approvals on mutating steps. `test_approval_is_discarded_when_authority_is_no_longer_current` (`tests/test_agent_loop.py:773-796`) covers only the staged read-only branch. Parametrize it over a `mutating` (SIMPLE confirm) step too, and assert no `submitted(FIRST)`. It must fail if `or (still_current is not None and not still_current())` is removed from `src/nl_shell/repl.py:387`.
- By / date: Eduard Ralph / 2026-12-06

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
