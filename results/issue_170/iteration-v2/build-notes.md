# Build notes: issue 170, Ctrl-C cancels a model request (iteration 2)

"Base" is `main` @ `91ff99f`. Other line numbers are the patched tree.

## The carried-forward finding: does this need a threat-model change?

**Decision: yes, two lines** (`.oss-scanner/threat_model.md:206-207`).

- No new input and no moved trust boundary. The rule that cancellations leave the
  turn status unchanged (base `:199-201`) already covers this case and is untouched.
- The file says each change that lands code updates it to describe the code (base `:5-7`),
  and nothing in it said what Ctrl-C does to a waiting model request.
- The lines sit under "Model output is never piped into the shell without going through
  the gate" (`:205`). They say the connection is closed and nothing from the request
  reaches the gate, the review or bash. The new test checks the closed connection and the
  gate; in the code, review and bash come only after the gate.

Touching this file also turns the advisory T2 path check from "unverifiable" to passed.
That check only sees that the file changed, so please judge the wording. The hunk can be
dropped without affecting the fix.

## Change

- `src/nl_shell/repl.py:391-394` (base): `Repl._propose` caught only `BackendError`. It now
  also catches `KeyboardInterrupt` from `self._backend.complete(messages)` and returns
  `REQUEST_CANCELLED` (`:398-401`). Ordinary and `@` requests share this call.
- `src/nl_shell/repl.py:45-47`: the new reply, "Model request cancelled." It says nothing
  about the server (ADR-0018 point 7).
- `tests/test_teacher_client.py`: `Fake.sockets` (`:65`, filled at `:95`) lets a server
  script see the client hang up; `sigint_raises` (`:838`); the new test (`:846`), run as
  `ordinary` and `staged`.

The code and test are the same as in iteration 1; the finding did not concern them. I read
that attempt's patch, notes and T2 log, but not its reviews or `deferred-findings.json`.

`TeacherClient` and the `@@` loop are unchanged. On Ctrl-C the client already shuts its
socket down before the interrupt reaches the REPL.

## Ruled out

- Catching in `Repl.run` around `self._say(self._reply(text))` (base `:223`): the same size
  (an `except` and a reply), but it would also cover the gate, review and command
  execution, and report "Model request cancelled." for an interrupt that hit those.
- Raising a `BackendError` from `TeacherClient` instead: out of scope in the brief, and it
  would change the `@@` reply.

## Limit

Only the wait for the model is guarded. A second Ctrl-C in the instant between the first
being handled and the next prompt still ends the REPL, as it can on base.

## Results

**Neither gate script has passed in full in my sandbox.** It refuses `AF_UNIX` sockets
(`PermissionError: [Errno 1]`), which breaks five existing tests. The same five fail on
base with the whole patch reversed. Check must confirm both gates where Unix sockets work.

| Run | Result |
|---|---|
| `run-verify.sh`, unmodified | stops at the green leg: 81 passed, 3 failed (Unix socket) |
| `run-verify.sh`, those 3 deselected through `PYTEST_ADDOPTS` | C4 PASS: green with the fix, 2 of 81 failed without it |
| `run-verify.sh`, new test only, 5 runs | C4 PASS each time |
| `run-suite.sh`, unmodified | 7786 passed, 2 skipped, 5 failed (the five below) |
| `check-threat-model-touch.sh` | passed |

The five: `test_unix_socket_request_sends_host_localhost`,
`test_repl_with_no_socket_says_the_server_is_not_running` and
`test_a_socket_path_with_a_newline_stays_on_one_line` in `test_teacher_client.py`;
`test_config_timeout_bounds_a_slow_server` and `test_default_path_opens_no_tcp_connection`
in `test_teacher_endpoint.py`.

## Refuting the test

- **(a) Genuine red? Yes.** With the production hunk reverted by `run-verify.sh`, both
  cases fail with "Ctrl-C during a model request ended the REPL after 1 read(s)".
- **(b) Production path? Yes.** Real `Repl.run()`, real `TeacherClient`, real TCP, a real
  SIGINT to the process. The one wrapper is a spy on `gate.classify` that calls through.
- **(c) Fixture includes the fault? Yes.** The server never answers the first request, the
  client timeout is 60 s, and SIGINT goes out only once the server has the whole request.
  With the socket shutdown in `_Exchange.abandon` temporarily removed, both cases fail, so
  the closed-connection check binds too (change restored).

## Commit readiness

The target's hooks are gitleaks and a machine-local-file check; it has no formatter.
gitleaks finds nothing in the patch, and no machine-local file is in it. I did not run the
full pre-commit hook, because nothing is committed here. No spec or architecture doc
describes this behaviour, so none changes.
