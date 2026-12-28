# Build notes: issue 170, Ctrl-C cancels the model request (iteration 3)

Line numbers marked "base" are `main` @ `91ff99f`; the others are the patched tree.

## What changed

| Where | Change |
|---|---|
| `src/nl_shell/repl.py:391-394` (base), now `:398-399` | `_propose` catches `KeyboardInterrupt` around `backend.complete` and returns `Model request cancelled.` |
| `src/nl_shell/repl.py:44` (base), now `:45-47` | the new reply text, `REQUEST_CANCELLED` |
| `tests/test_teacher_client.py:848` | the new test, for an ordinary and a staged request |
| `tests/test_teacher_client.py:725`, `:840` | `run_repl` accepts a function as a line; the `default_sigint` fixture |
| `.oss-scanner/threat_model.md:205-210` | the cancel rule and its limits |
| `docs/design/architecture/06-runtime-view.md:36-37` | the cancel in the runtime view of a request |

`TeacherClient` and the `@@` loop are unchanged, as the brief asks. The catch sits next to
`except BackendError`, so it covers both kinds of request and the retry that drops untrusted
items. No gate call, review or command can follow, because the function returns before there
is a candidate.

## The carry-forward findings

**Round 1 (does the threat model need a change?).** Yes, a short one. The existing rules cover
turn status and gating, but none says what happens to the connection and the worker after a
cancel. That matters now, because the session goes on afterwards.

**Round 2 ("its connection is closed" is false in a TLS handshake).** The finding is right, and
I reproduced it: with a 4 s timeout, a cancelled `http://` request closed at once, but one
stalled in the `https://` handshake closed after 3.8 s. The text now states that exception.
I measured each claim in it:

| State at the cancel | Result |
|---|---|
| waiting for the answer, `http://` | peer reads end of file at once |
| TCP connect stuck on a full accept queue | worker gone after 0.005 s |
| TLS handshake stalled | prompt back at once, connection open until the deadline |
| TLS handshake completes 1 s after the cancel | connection closed, no request body sent |
| name lookup still running (lookup patched to take 1.5 s) | worker ends with the lookup, no connection opened |

I read the brief's summary of the two rounds, not `iteration-v1/` or `iteration-v2/`.

## Suggested follow-up issue (not filed)

The TLS gap is in `src/nl_shell/teacher_client.py:449-450` (base). It exists on `main` for the
timeout path too, but there the deadline has already passed. The brief puts `TeacherClient` out
of scope, so I documented it and did not fix it. The likely fix is about 3 lines, untested:

```diff
-            sock = context.wrap_socket(sock, server_hostname=self._target.host)
+            sock = context.wrap_socket(
+                sock, server_hostname=self._target.host, do_handshake_on_connect=False)
             self._exchange.adopt(sock)
+            sock.do_handshake()
```

`wrap_socket` handshakes by itself on a connected socket unless told not to. The fix needs its
own test and would remove the exception from the threat model. Until then, each cancel in a
stalled handshake leaves one worker thread until that request's deadline.

## Ruled out

- **Catching `KeyboardInterrupt` around `self._reply` in `Repl.run`** (`repl.py:223` base). Also
  2 lines, but it would say "Model request cancelled." for an interrupt in the gate or a review,
  where no request was cancelled.
- **Turning it into a `BackendError` in `TeacherClient`.** The pass-through is intended, and the
  reply would then blame the server.

A Ctrl-C in the very short time outside `complete` (building the prompt, or printing the reply)
still ends the session, as on `main`. The brief's scope is the wait for the proposal.

## Refuting the test

- **(a) Genuine red? Yes.** With the production change reverted by the project's
  `run-verify.sh`, both new cases fail with "Ctrl-C during a model request left Repl.run()".
- **(b) Production path? Yes.** The real `Repl.run()` and `TeacherClient`, a real TCP socket and
  a real SIGINT. Only the line reader is scripted.
- **(c) Fixture includes the fault? Yes.** The server takes the request and never answers; the
  client timeout is 30 s against a 2 s bound. As a mutation I removed `exchange.abandon()` from
  the client: both cases failed with "the cancelled request's connection stayed open".

I also ran the shipped CLI on a PTY and typed Ctrl-C: 8 of 8 runs (4 ordinary, 4 staged)
cancelled, closed the connection and then exited 0 on `:quit`. The terminal echoes `^C` in front
of the reply (`^CModel request cancelled.`).

## Test results, and what I could not run

- **My sandbox blocks `AF_UNIX` sockets (`EPERM`), so neither gate was fully green here.**
  Check has to confirm both.
- Full suite: 7786 passed, 2 skipped, 5 failed. The five fail the same way on the unpatched base:
  - `test_teacher_client.py`: `test_unix_socket_request_sends_host_localhost`,
    `test_repl_with_no_socket_says_the_server_is_not_running`,
    `test_a_socket_path_with_a_newline_stays_on_one_line`
  - `test_teacher_endpoint.py`: `test_config_timeout_bounds_a_slow_server`,
    `test_default_path_opens_no_tcp_connection`
- `run-verify.sh` as it stands reports C4 FAIL here, because of the first three. With those three
  deselected it reports C4 PASS: 81 passed with the fix, 2 of 81 failed without it.
- The new test passed 8 of 8 repeat runs.
- Docs checks (unit tests, links, ADR index) pass. I did not run the ADR immutability check; the
  patch touches no ADR.
- The repo configures no formatter or linter, only a secret guard. `gitleaks` finds nothing in
  the patch and `git diff --check` is clean. I did not run the `pre-commit` hooks themselves.
