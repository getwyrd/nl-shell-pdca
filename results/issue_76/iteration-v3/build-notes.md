# Build notes — issue #76

The patch is based on `origin/main` (`da545f6`), as specified in `brief.md:9` and
`docs/INTEGRATION.md:42–49` in the harness. It excludes the unrelated folded
integration commits present in the supplied test worktree. References below are
to target-branch anchors unless marked “patched” or “new.”

## Rationale and carry-forward

- Route nonempty `@@` at `src/nl_shell/repl.py:205–216`. Keep the longest-prefix
  parse intact and change the default reply and bare usage at
  `src/nl_shell/input_modes.py:30–64,100,128–165`, with corresponding assertions
  at `tests/test_input_modes.py:20,37,47,106–148`. The shipped CLI guard at
  `src/nl_shell/cli.py:99–120` is unchanged. The new regression exercises it
  using the seams at `tests/test_turn_pipeline.py:396–457`.
- Preflight checks for cleanup and its session binding before probing session
  state. Missing `pid` is also treated as unavailable. This fixes the
  iteration-2 failure at the boundary, without giving the old recorder a
  fake `pid` or admitting it. Its `@@` turn now explicitly asserts
  unavailability while keeping the existing model-count and submission
  checks (`tests/test_turn_pipeline.py:52–75,136–182`; patched
  `src/nl_shell/repl.py:403–426`; `brief.md:53–57`).
- The loop calls the existing staged review and gets a structured witnessed
  result back from it, rather than inferring a run from a reply string or the
  cached status. A per-attempt check pins the authority, session and snapshot
  before and after the model call, through edits and at the final submission
  boundary. This preserves the staged read-only approval and typed edit
  re-review, including the read-only edit refusal
  (`src/nl_shell/repl.py:218–322,330–361`;
  `src/nl_shell/confirm.py:136–158`;
  `docs/design/adr/0004-human-confirms-anything-mutating.md:16–23`).
  The initial request ignores `_state_items` (`src/nl_shell/repl.py:324–328`).
  After a successful witnessed run it sends only the result status. A
  nonzero status is a failure, reported without a follow-up request
  (patched `src/nl_shell/repl.py:449–490`; `brief.md:6,26–29`).
- The per-call schema adds just one enum member using the existing schema
  vocabulary (`src/nl_shell/backend.py:27–40`;
  `src/nl_shell/proposal.py:20–45`). Local parsing shares strict object
  decoding and the unchanged command checks
  (`src/nl_shell/proposal.py:85–148`; new `src/nl_shell/agent.py:14–47`).
  Exactly the single-key stop object ends the loop as advice. Mixed and
  duplicate fields are rejected locally without relying on unsupported
  compositional keywords or a live decoder (`brief.md:48–51`).
- After admission, one `finally` calls the originally captured capability
  unless trusted composition opts out. No arbitrary text or gate outcome
  can parameterize that request. Cleanup failure carries the final outcome to
  `run()`, which prints it before the cleanup warning, returns failure, and
  never reads another command. The new protocol has only the bound session
  property and the no-argument operation. No live invalidation adapter is
  installed (new `src/nl_shell/agent.py:50–56`; patched
  `src/nl_shell/repl.py:148–165,194–214,403–447`;
  `docs/design/adr/0015-sudo-handling-v2.md:62–69`;
  `docs/design/adr/0020-configuration-and-file-locations.md:37–44`).
- The draft spec and index extend the contract at
  `docs/design/specs/proposal/v1.md:24–28` and
  `docs/design/architecture/06-runtime-view.md:57–61`, using
  `docs/design/templates/spec.md:1–59`,
  `docs/design/specs/README.md:11–17` and
  `docs/design/adr/0027-proposal-and-spec-process.md:48–53`.
  The threat-model addition distinguishes recorded boundary calls from the
  unwired live credential policy at `.oss-scanner/threat_model.md:175–189,349–355`.

## Alternatives ruled out

A second review pipeline would duplicate the boundary in the 81-line base
`_review` (`src/nl_shell/repl.py:242–322`), including typed edits and stale
authority checks. The patch instead puts the existing review body in one
submission method and retains its ordinary reply wrapper. A copied proposal
validator would repeat about 45 lines (`src/nl_shell/proposal.py:104–148`),
including the hidden-character checks. Splitting the original validator
adds eight lines to that file and lets the stop contract share the same
decoder and validation path. Routing cleanup through the existing generic
submission would make housekeeping a command rather than a fixed capability
(`src/nl_shell/repl.py:312–322`; `brief.md:28–29`). It is outside this slice.

## Refuting the regression tests

1. **Genuine red — yes.** With the production patch installed, the configured
   C4 runner executed 97 tests, all passing. It then actually reversed the
   production hunks with all three test files still present. The same 97
   tests ran, 63 failed and 34 passed, with no collection or setup errors.
   The cap case received the base's reserved reply instead of a loop and the
   shipped CLI case received the reserved reply instead of unavailability.
   The runner restored the patch afterward. See `docs/INTEGRATION.md:57–63`
   in the harness, `src/nl_shell/input_modes.py:100,133–140` on main and new
   `tests/test_agent_loop.py:131–157,380–407`.
2. **Production path — yes.** The tests invoke `Repl.run()` and `cli.main()`.
   They replace the external read, model, protected session, and cleanup
   boundaries only. In particular, reader mismatches append the attempted
   prompt and the expected prompt before raising EOF, then the test asserts
   the trace and unused script entries *after* `Repl.run()` returns. The
   catch-all therefore cannot make a wrong prompt pass. Authority inputs
   are checked outside the callback as well (new
   `tests/test_agent_loop.py:27–121,211–259,380–407`;
   `tests/test_turn_pipeline.py:52–119,396–457`; `brief.md:48–51`).
3. **Fixture includes the fault — yes.** The second slot really receives
   refusal, malformed stop, backend exceptions, rejection, changed snapshot,
   replaced session or lost authority, no-run, nonzero status, and submission
   exceptions across the cases. A third response is queued so early
   termination cannot pass merely by running out of input. The cleanup
   failures fire after a witnessed run with another goal and a typed command
   still pending, and the test checks that cleanup is attempted only once and
   the REPL reads neither. The absent capability case uses the original
   recorder with no `pid`, and the CLI case has a configured recording backend
   whose call list must stay empty (new
   `tests/test_agent_loop.py:159–259,302–341,361–407`; base
   `tests/test_turn_pipeline.py:52–75,145–152`;
   `src/nl_shell/cli.py:89–120`).

The target’s installed pre-commit hook ran on all ten changed files staged in
an isolated worktree-local index. Both the diff and staged-blob checks passed,
and the machine-local-files hook found no applicable files. The target does
not configure a formatter in that hook. `git diff --check` also passed
(`.pre-commit-config.yaml:1–9,14–38`).

I repeated C4 on an archived copy of exact target main inside the harness
worktree. Applying and reversing the shipped patch there produced the same
97 green / 63 red result. I also changed only the second candidate's
staged prompt in that copy, ran the 17 step-failure cases through the
configured runner, then reverted the mutation. Fourteen failed as expected.
In particular, the read-EOF case still printed the expected decline but
failed the external prompt assertion (new `tests/test_agent_loop.py:83–121,
211–259`; base `src/nl_shell/repl.py:261–274`).

The existing reader integration test fails under the patched worktree and
independently on untouched target main. Both runs fail creating the local
TCP socket with `PermissionError: [Errno 1] Operation not permitted`, before
the client is exercised (`tests/test_reader.py:287–301`). The recorder-based
issue criterion does not require socket access.

NEEDS-HUMAN external dependency: ipv4-loopback — the sandbox denies AF_INET sockets, blocking the unchanged reader integration test and a fully green T3 run

```toml
[[doctor.checks]]
id    = "ipv4-loopback"
cmd   = """python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); s.listen(); c = socket.create_connection(s.getsockname(), timeout=1); c.close(); s.close()'"""
hint  = "Run T3 in a worker that permits local IPv4 TCP listener and client sockets."
level = "MISSING"
```

The full T3 run finished with 1,451 passed, 52 failed and 2 skipped. The
existing turn-pipeline test from iteration 2 passed. All failures were
in the reader and teacher integration test files. The longer in-worktree
temporary path caused three Unix socket path-length errors. Repeating those
three files with a shorter in-worktree temporary path removed the length
errors and exposed socket permission errors instead. That focused runner
reported the exact same 52 failing test IDs on both untouched main and the
patched worktree. No suite checks were disabled in the full run
(`docs/INTEGRATION.md:57–63`; `tests/test_reader.py:287–301`;
`tests/test_teacher_client.py:248–253,792–800`;
`tests/test_teacher_endpoint.py:521–529,600–610`).

NEEDS-HUMAN external dependency: unix-domain-sockets — the sandbox denies socket operations such as SO_REUSEADDR on local Unix sockets, blocking the unchanged teacher integration tests and a fully green T3 run

```toml
[[doctor.checks]]
id    = "unix-domain-sockets"
cmd   = """python3 -c 'import os, socket, tempfile; d = tempfile.TemporaryDirectory(dir="."); p = os.path.relpath(os.path.join(d.name, "test.sock")); s = socket.socket(socket.AF_UNIX); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(p); s.listen(); c = socket.socket(socket.AF_UNIX); c.settimeout(1); c.connect(p); c.close(); s.close(); d.cleanup()'"""
hint  = "Run T3 in a worker permitting filesystem Unix sockets and use a short writable temporary path."
level = "MISSING"
```
