# Build notes — issue 76

The patch is against `getwyrd/nl-shell@main` (`da545f6`). I assembled it from an index loaded from that exact ref and verified that it also reverses cleanly from the supplied folded worktree (`f8bfcca`). The index, objects written while assembling it, and runner scratch live inside `PDCA_WORKTREE`. The real index, primary checkout, and remote were not changed.

## Target anchors and rationale

References in the middle column are on the target branch. Added paths and patch locations are in the last column.

| Slice | Target anchor | Change and reason |
| --- | --- | --- |
| Dispatch and assessment-only composition | `src/nl_shell/input_modes.py:30–64,96–104,128–165`, `src/nl_shell/repl.py:185–216`, `src/nl_shell/cli.py:99–120` | `src/nl_shell/input_modes.py:100,133–138` and `src/nl_shell/repl.py:202–240` route only nonempty goals and distinguish usage from unavailability. No change to CLI authority or session startup. `tests/test_input_modes.py:20,37,47` updates the expectations exercised at target `tests/test_input_modes.py:106–148`. |
| One exact-source authorization and consent per candidate | `src/nl_shell/repl.py:218–322,351–361`, `src/nl_shell/confirm.py:136–158`, `docs/design/adr/0004-human-confirms-anything-mutating.md:16–23` | `src/nl_shell/repl.py:266–375,462–493` exposes the recorded result from the same review path for ordinary and agent calls. The agent pins the original session, authority and current step snapshot before and after the model call, during review and before submission. Each review begins staged, and edits still get a fresh decision requiring the appropriate response. Read-only edits from the class-based confirmation path still fail closed. |
| Bound and status-only advancement | `src/nl_shell/repl.py:315–345`, `src/nl_shell/session.py:437–448`, `docs/design/architecture/06-runtime-view.md:57–61` | `src/nl_shell/repl.py:471–503` starts with empty state for each goal and advances only on a witnessed successful command. A witnessed nonzero exit is treated as a failed step, surfaced and not replanned. For a successor, the previous command result supplies both the new snapshot and the one trusted status item. No inherited ordinary status or PTY text is used. |
| Schema and strict stop | `src/nl_shell/backend.py:27–40`, `src/nl_shell/proposal.py:20–45,96–148`, `docs/design/specs/proposal/v1.md:24–28` | `src/nl_shell/agent.py:8–45` adds a per-call decoder hint with the same flat schema shape and one additional kind. No `oneOf`, `not`, `const` or `maxProperties`. Proposal responses still go through `proposal.parse`. Its rejection can become a stop only if a JSON decode preserving all key-value pairs produces exactly the one required pair. That lets JSON-equivalent escaped keys work without collapsing a duplicate. |
| Cleanup lifecycle | `src/nl_shell/repl.py:132–158,185–200`, `src/nl_shell/session.py:690–706,816–839,933–936`, `docs/design/adr/0015-sudo-handling-v2.md:62–69`, `docs/design/adr/0020-configuration-and-file-locations.md:37–44` | `src/nl_shell/repl.py:98–108,153–172,217–222,416–448` checks the cleanup binding even with opt-out. It captures the no-argument method once and calls it on admitted exits unless opted out. A caught cleanup failure is recorded inside `finally`, then both the turn reason and cleanup failure are reported before the REPL returns 1. No generic retry or real sudo adapter. |
| Contract and threat model | `docs/design/templates/spec.md:1–59`, `docs/design/adr/0027-proposal-and-spec-process.md:48–53`, `docs/design/specs/README.md:11–17`, `.oss-scanner/threat_model.md:77–79,221–232` | `docs/design/specs/agent-loop/v1.md:1–89`, `docs/design/specs/README.md:16` and `.oss-scanner/threat_model.md:80,239–248` distinguish the draft contract and recorder evidence from a live cache invalidation. The referenced ADRs are Proposed, not a claim of ratification. |
| Recorder and CLI regression | `tests/test_turn_pipeline.py:52–119,396–457`, `src/nl_shell/repl.py:185–216`, `src/nl_shell/cli.py:99–120` | `tests/test_agent_loop.py:35–152,155–459` scripts reviews, records exact prompts even when incorrect, and asserts traces after the production call returns. It uses real `cli.main` with only the terminal, backend and startup seams replaced. Any test of the new constructor keywords first checks the real behavior reached using the existing entry point. |

## Alternatives ruled out

- Do not fork the gate and review path. A separate copy would have to reproduce the 81-line review and submission block in target `src/nl_shell/repl.py:242–322`, including edit reclassification and snapshot guards. Keeping one implementation restores the invariant without two independent authority paths.
- Do not reuse the previous-turn state helper or compare display strings to decide whether to continue. Target `src/nl_shell/repl.py:324–328` reads session-wide status, and `:315–322` renders status only after a witnessed run. The shared boundary now returns that control record for the agent to use directly. There is no separate branch that pretends captured text has been scrubbed.
- Do not rely on a server to enforce variant exclusivity or on the model to stop and act simultaneously. The flat decoder hint follows target `src/nl_shell/proposal.py:20–45`; the local stop check establishes exactness independent of server schema support. No live endpoint was used or required by this brief.
- Do not assert approval prompts from inside a scripted callback, where generic production error handling could turn a bad prompt into the expected error. The callback records the actual prompt and an explicit unexpected-review event before raising EOF, and the test checks that trace externally (`tests/test_agent_loop.py:110–131,268–312`).
- Do not raise a replacement exception from cleanup's `finally`. Saving the failure there and reporting both outcomes after exit preserves the completed turn reply and still ends the REPL (`src/nl_shell/repl.py:217–222,434–448`, `tests/test_agent_loop.py:411–434`).

## Refutation and verification

- **(a) Genuine red — yes.** The configured C4 runner (`pdca.toml:1292`) reverts production hunks while leaving tests installed. It ran 93 tests in both legs: 66 behavioral failures reverted, 93 passes applied, no setup or collection errors. With production reverted, the five-step test sees the reservation instead of the loop and the shipped CLI test sees that same reservation instead of execution unavailable. The admitted-loop fixture calls the existing `Repl` constructor on both legs (`tests/test_agent_loop.py:90–108,155–207,437–459`; target `src/nl_shell/repl.py:132–158,185–216`).
- **(b) Production path — yes.** The ordinary staged turn, agent turns and edits go through `Repl.run`, real dispatch, proposal/stop parsing, the shared production decision/review machinery and the real confirmation UI read path. The CLI test calls the real assessment-only branch without injecting execution authority. Replaced collaborators are the completeness provider and protected session at the submission boundary, model transport, terminal input and observable cleanup capability (`tests/test_agent_loop.py:35–142,316–359,437–459`; target `src/nl_shell/repl.py:205–216,242–322,330–361`, `src/nl_shell/cli.py:99–120`).
- **(c) Fixture contains the fault — yes.** The tests send actual malformed stop/command combinations, queue valid successor candidates after failures, deny or interrupt the real prompt, change the snapshot identity and authority during the turn, and make the recorder's run raise, report no-run or return nonzero. One case swaps both the live session and the cleanup attribute at review time and verifies the callback goes to the original. Another makes cleanup raise after stop, decline, error or cap, and queues a later attempted command to show its input was never read (`tests/test_agent_loop.py:228–312,341–359,411–434`; target `tests/test_turn_pipeline.py:52–119`). Cap coverage also starts with a successful ordinary turn and checks that the first request of both later goals has no status (`tests/test_agent_loop.py:155–217`; target `src/nl_shell/repl.py:324–345`).
- **Carry-forward mutation check.** I temporarily changed the real staged prompt at `src/nl_shell/repl.py:30` and ran the C4 wrapper with only the approval-EOF fault selected. The test produced the same visible decline it normally expects, but failed on the recorded `unexpected review` event (expected the real staged prompt, got the mutated prompt). After restoring the source, the full C4 rerun returned the red/green counts above (`tests/test_agent_loop.py:118–127,268–312`).
- **Commit hook.** The actual managed `git hook run pre-commit` ran against the staged patch in a worktree-local index. The machine-local filename rule had no matching paths, and both gitleaks checks passed. The target's hook configuration has no formatter (`.pre-commit-config.yaml:14–38`). `git diff --cached --check` passed against `main`.

The protected callback is the recorder's cleanup oracle. This evidence does not establish that a real cache was invalidated (`docs/design/adr/0015-sudo-handling-v2.md:62–69`, `docs/design/specs/agent-loop/v1.md:76–89`).

### Full-suite boundary

The configured T3 runner (`pdca.toml:1293`) could not go green here. Its
first-failure rerun reached 994 passes and 1 skip before the unchanged
`tests/test_reader.py:291` failed creating a loopback TCP server with
`PermissionError: [Errno 1] Operation not permitted`. I reran that same test
through the T3 wrapper with the production hunks reverted and got the same
failure at the same line. The agent regression has no such dependency.

NEEDS-HUMAN external dependency: loopback TCP socket permission — sandbox blocks the existing reader integration test at tests/test_reader.py:291, so the full T3 suite cannot be verified here

```toml
[[doctor.checks]]
id    = "loopback TCP socket permission"
cmd   = "python3 -c 'import socket; s = socket.socket(); s.bind((\"127.0.0.1\", 0))'"
hint  = "Run the T3 suite in an environment that allows binding an ephemeral TCP port on loopback."
level = "MISSING"
```
