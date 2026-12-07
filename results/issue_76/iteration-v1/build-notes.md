# Build notes — issue 76

Target `getwyrd/nl-shell@main`, `da545f6f1f1407992a08887ce240090a94996dcc`.
The harness worktree is stacked. The diff was staged separately against `main`
and checked and applied to an archive of that exact commit inside the worktree.
The issue 20 stack changes are not in the artifact. There was no carry-forward
block in the brief.

## Rationale and target citations

The fixes below cite the target branch. Newly added test paths in the verification
notes refer to the patch, since they do not yet exist on `main`.

| Change | Target anchor and rationale |
| --- | --- |
| Dispatch nonempty `@@` and preserve bare usage | `src/nl_shell/input_modes.py:30–64,100,128–165` already defines longest-prefix grammar and fallback replies. `src/nl_shell/repl.py:205–216` owns the nonempty staged route. `tests/test_input_modes.py:19,34,44,106–148` pins the new replies alongside the existing dispatch cases. |
| Bound the loop and isolate its model contract in `agent.py` | `docs/design/architecture/06-runtime-view.md:57–61` calls for gate/confirm/observe iterations. `docs/design/specs/proposal/v1.md:24–28` excludes this protocol. The new response schema uses the per-call override at `src/nl_shell/backend.py:27–40`. It reuses `src/nl_shell/proposal.py:96–148` for pre-existing variants and separately accepts only a singleton stop object, with no fields that could grant authority. |
| Share review rather than reimplement it | `src/nl_shell/repl.py:218–240,242–322` already binds exact source and snapshot, stages read-only, reclassifies edits and submits only the reviewed text. The agent adds admission and per-attempt freshness checks around that path. In particular it cannot edit into read-only using inherited consent (`src/nl_shell/confirm.py:136–137,150–158`). Proposed ADR-0004 explicitly requires a confirmation per agent step (`docs/design/adr/0004-human-confirms-anything-mutating.md:16–23`). |
| Observe only a witnessed loop result | `src/nl_shell/repl.py:315–328` distinguishes a witnessed run from submission errors and no-run, but its ordinary status survives across turns. The loop starts with empty state and carries only the returned control-channel status, not the shared previous-turn field or the normal request's untrusted-state retry (`src/nl_shell/repl.py:330–361`, `src/nl_shell/prompts.py:198–213`, `src/nl_shell/session.py:437–448`). I treated a nonzero exit as a failure that ends the goal, consistent with the brief's stop-on-failure criterion and `docs/design/architecture/06-runtime-view.md:52–61`. |
| Bind cleanup once and surface failure | `src/nl_shell/session.py:690–705,816–839,930–936` distinguishes a started session, degradation and snapshot; `src/nl_shell/repl.py:132–158,185–203` owns injected collaborators and the REPL exit. Proposed ADR-0015 requires cleanup on loop exit, and Proposed ADR-0020 defaults to invalidation (`docs/design/adr/0015-sudo-handling-v2.md:62–69`, `docs/design/adr/0020-configuration-and-file-locations.md:37–44`). The REPL captures an identity-bound capability on admission and requests one no-argument cleanup in its exit path. Failure returns a nonzero REPL exit and does not fall back to submission. The shipped guard and owner-managed close stay unchanged (`src/nl_shell/cli.py:99–120`). |
| Add the draft spec and update the threat model | `docs/design/adr/0027-proposal-and-spec-process.md:48–54`, `docs/design/templates/spec.md:1–58` and `docs/design/specs/README.md:11–17` govern draft shape and index. `.oss-scanner/threat_model.md:77–79,126–129,175–189,222–229` distinguish untrusted stop output, credential-policy intent, and assessment-only behavior. The update separates recorder-proved orchestration from the absent live cleanup adapter. |

I ruled out reusing ordinary previous-turn state, accepting an act-and-stop reply,
and using a generic shell submission for cleanup. They would violate isolation,
give model output an ambiguous execution path, or erase the protected cleanup
boundary respectively. I also ruled out a second review implementation because
it would make the model and typed routes enforce separate exact-source and edit
invariants. These are behavioral exclusions, not cost comparisons. The relevant
existing boundaries are `src/nl_shell/repl.py:242–361`,
`src/nl_shell/proposal.py:116–148` and Proposed ADR-0015 at
`docs/design/adr/0015-sudo-handling-v2.md:62–69`.

## Forced refutation and commit readiness

- **(a) Genuine red — yes.** The configured C4 wrapper ran on exact `main` plus
  the final patch, reverted the production hunks with the tests in place and ran
  them again. Green: 75 passed. Red: 48 failed and 27 passed, with zero setup or
  collection errors. On red the admitted-goal test observes no loop trace and the
  CLI prints the reserved response instead of unavailability. C4 restored the
  patch afterward (`pdca.toml:1287–1293`, `docs/INTEGRATION.md:59–61,96–99`;
  `tests/test_agent_loop.py:125,380` in the patch).
- **(b) Production path — yes.** The test enters the real `Repl.run()` and the
  unchanged assessment-only `cli.main()`. It replaces only external
  collaborators through the recorder pattern at `tests/test_turn_pipeline.py:52–119,396–457`.
  It does not duplicate dispatch, parsing, review, cap or cleanup control flow
  (`src/nl_shell/repl.py:185–216,242–322`, `src/nl_shell/cli.py:99–120`).
- **(c) Fixture includes the fault — yes.** The identical candidate is ready
  after each successful step, the fixture has previous ordinary exit status 37
  and includes untrusted PTY bytes, the stale snapshot, authority loss, replaced
  cleanup capability, no-run/errors and the throwing cleanup callback occur at
  the actual orchestration seams. Mixed and duplicate stop objects travel over
  the same backend as valid candidates, and the CLI's backend and session-start
  seams record any accidental calls. This proves a fixed cleanup **request** and
  its ordering, not real cache invalidation
  (`tests/test_agent_loop.py:31–91,125–179,194–282,365–403` in the patch;
  target seams `src/nl_shell/repl.py:218–240,310–345`,
  `src/nl_shell/cli.py:89–120`).
- **Commit readiness.** The target's active pre-commit hook ran over the scoped
  staged patch. Both Gitleaks passes succeeded, and the machine-local-file hook
  had no matching files. The target config has no formatter hook
  (`.pre-commit-config.yaml:14–40`). The final staged patch also passed
  `git diff --check` and the target's documentation link check
  (`pdca.toml:1324`).
- **Compatibility.** Running the configured suite runner with the agent,
  input-mode and existing turn-pipeline tests selected gave 83 passes. The
  existing mixed-mode trace includes an agent goal on a session without a
  cleanup capability (`tests/test_turn_pipeline.py:136–180`). That exercise
  caught an initial preflight ordering problem. The final patch rejects missing
  capabilities before consulting live-session properties and preserves the
  original mixed-mode trace.

## Whole-suite environment

The focused proof needs no runtime service. The broader configured T3 suite
cannot be green in this sandbox: pristine `main` and patched `main` both hit
`PermissionError: [Errno 1] Operation not permitted` at the IPv4 loopback server
in `tests/test_reader.py:287–292`. This is not a CLI endpoint dependency of the
feature. The full T3 run is separate from the C4 result
(`docs/INTEGRATION.md:59–64`, `pdca.toml:1292–1293`).

NEEDS-HUMAN external dependency: ipv4-loopback — the sandbox denies socket creation needed by the full T3 suite, on both pristine and patched main, so a green whole-suite result needs a runner that permits loopback sockets.

```toml
[[doctor.checks]]
id    = "ipv4-loopback"
cmd   = "python3 -c 'import socket; s = socket.socket(); s.bind((\"127.0.0.1\", 0)); s.close()'"
hint  = "Run T3 in a worker that permits binding an IPv4 loopback socket."
level = "MISSING"
```
