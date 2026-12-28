# Adversarial review: issue 170

One finding, on the accuracy of the new threat-model text. I could not refute the fix for the brief's stated case (a hung plain-HTTP server).

- NEEDS-HUMAN [impl] — `.oss-scanner/threat_model.md:206-207` says without qualification that Ctrl-C cancels the request and "its connection is closed". That is false for an `https://` endpoint that stalls in the TLS handshake. `context.wrap_socket` detaches the tracked socket, and the new TLS socket is adopted only after the handshake ends (`src/nl_shell/teacher_client.py:449-450`), so `_Exchange.abandon` has no live socket to shut down.
  - **Reproduced on the patched source:** the listener accepted TCP, read the ClientHello and never replied, with `timeout_s=8`. After SIGINT the prompt came back and `Model request cancelled.` was printed at once, but the server saw the connection close only 7.65 s later, at the client's deadline. The same probe over `http://` closed at once.
  - **Effect:** with a large `timeout_s`, which is the brief's motivating case, the connection and its worker thread stay alive for that whole time, once per cancel.
  - **Fix within this diff:** narrow the sentence, for example "the client abandons it, and nothing from it reaches the gate, the review or bash". The "nothing reaches the gate" half holds. The client behaviour is older than this patch and `TeacherClient` is out of scope in the brief, so it belongs in a follow-up issue. The T2 gate pass shows only that the file was touched, not that the text is right.

## Attempted, could not refute

- **Red to green evidence** (`tests/test_teacher_client.py:834-915`): I re-ran the new test six times on each side, in copies of the target. Both parameters failed every time with the old `repl.py` and passed every time with the patch. The red comes from the escaping `KeyboardInterrupt`, as `gate-logs/C4-verify.log` also shows.
- **Production path:** the test drives the real `Repl.run`, `TeacherClient` and a TCP socket. The gate spy calls through to the real classifier. Ordered request bodies stop a signal that lands on the follow-up from passing.
- **Repeated Ctrl-C** (`src/nl_shell/repl.py:398-401`): 1,500 cancels, each with a second SIGINT 0 to 30 ms after the first. None ended the REPL. This is sampling, not proof that no window exists.
- **Agent loop:** the new `except` is only in `_propose`, so the `@@` path keeps its own handler and reply (`src/nl_shell/repl.py:460`).

## Limits of this run

- I used Python 3.13 in a scratch environment and ran only `tests/test_teacher_client.py`, not the whole suite. For that I rely on `gate-logs/T3-suite.log` (7791 passed, 2 skipped).
- Tests here that use a Unix socket fail with `PermissionError`, because this sandbox forbids such sockets. That is an environment fault, not a finding; I tested cancelling over TCP only, not over the default Unix socket.

<!-- pdca:leaf-complete -->
