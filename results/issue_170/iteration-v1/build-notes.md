# Build notes: issue 170, Ctrl-C cancels a model request

Lines marked "base" are `main` @ `91ff99f`; the others are the patched tree.

## Change

- `src/nl_shell/repl.py:391-394` (base): `Repl._propose` caught only `BackendError`. It now
  also catches `KeyboardInterrupt` around `self._backend.complete(messages)` and returns
  `REQUEST_CANCELLED` (patched `:398-401`). Ordinary and `@` requests share this call, and
  so does the second request sent when a privileged proposal drops its untrusted items.
- `src/nl_shell/repl.py:44` (base): new constant after `SERVER_UNUSABLE`, "Model request
  cancelled." It does not mention the server (ADR-0018 point 7).
- `tests/test_teacher_client.py`: `Fake.sockets` (`:65`, filled at `:95`) gives a server
  script the client's connection; `sigint_raises` (`:838`); the new test (`:846`), run as
  `ordinary` and `staged`.

`TeacherClient` is unchanged: its `finally` already calls `exchange.abandon()`, which
shuts the socket down before the interrupt reaches the REPL. The `@@` loop is unchanged.

## Ruled out

- Catching in `Repl.run` around `self._say(self._reply(text))` (base `:223`): also about 3
  lines, but it would cover gate, review and command execution too, and report "Model
  request cancelled." for an interrupt that hit something else.
- Turning the interrupt into a `BackendError` in `TeacherClient`: the brief puts it out of
  scope, and it would change the `@@` reply.

## Limit

Only the wait for the model is guarded. A second Ctrl-C landing in the instant between
the first being handled and the next prompt still ends the REPL, as it can on `main`.

## Results (project scripts `run-verify.sh` and `run-suite.sh`)

**C4 and T3 did not pass in my sandbox. Neither gate has been seen green.** The sandbox
refuses `AF_UNIX` sockets (`PermissionError: [Errno 1]`), so existing Unix-socket tests
fail, and `run-verify.sh` stops at its green leg before reaching its own red leg.

| Tree | Script | Result |
|---|---|---|
| fix applied | `run-verify.sh`, 6 runs | 81 passed, 3 failed (Unix socket); both new cases pass |
| production hunk reverted by hand | `run-verify.sh` | 5 failed: the same 3 and both new cases |
| fix applied | `run-suite.sh` | 7786 passed, 5 failed |
| base, no patch | `run-suite.sh` | 7784 passed, the same 5 failed |

The 5 are `test_unix_socket_request_sends_host_localhost`,
`test_repl_with_no_socket_says_the_server_is_not_running` and
`test_a_socket_path_with_a_newline_stays_on_one_line` in `test_teacher_client.py`, and
`test_config_timeout_bounds_a_slow_server` and `test_default_path_opens_no_tcp_connection`
in `test_teacher_endpoint.py`. Check's own gate runs must confirm them where Unix sockets
are allowed.

## Refuting the test

- **(a) Genuine red? Yes.** With the production hunk reverted, both cases fail with
  "Ctrl-C during a model request ended the REPL after 1 read(s)".
- **(b) Production path? Yes.** Real `Repl.run()`, real `TeacherClient`, real TCP and a real
  SIGINT to the process. The only wrapper is a spy on `gate.classify` that calls through.
- **(c) Fixture includes the fault? Yes.** The server never answers the first request, the
  client timeout is 60 s, and SIGINT is sent only once the server has the whole request.
  The fake's own 10 s socket timeout is also above the 2 s bound and does not count as a
  close. With the socket shutdown in `_Exchange.abandon`
  temporarily removed, both cases fail, so the closed-socket check binds too (restored).

## Commit readiness

The target's hooks are gitleaks and a machine-local-file check; there is no formatter.
gitleaks run over the patch finds nothing. The full pre-commit hook was not run, since
nothing is committed here. No spec or architecture doc describes this behaviour, so no
docs change.
