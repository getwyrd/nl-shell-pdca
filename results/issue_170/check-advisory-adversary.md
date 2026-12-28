# Adversarial review: issue 170, ctrl-c-cancels-model-request

**Result: I tried to refute the evidence, the fix and the new documentation claims, and could not.** No NEEDS-HUMAN findings.

I ran everything on copies of the target (Python 3.13.17, pinned parser versions). The target itself was not changed.

- **Red→green holds.** `tests/test_teacher_client.py:848`: with only `src/nl_shell/repl.py` reverted, both parameters fail at the `pytest.fail` for an escaped `KeyboardInterrupt`. With the fix both pass, and passed 25 times out of 25 when repeated. The test goes through the real `Repl.run`, `TeacherClient.complete`, a TCP socket and a process SIGINT, with no mock. This agrees with `gate-logs/C4-verify.log` (2 of 84 failed, then 84 passed).
- **Three failures in my runs come from my sandbox, not the patch.** Three Unix-socket tests in the same file failed with `PermissionError: Operation not permitted`, with and without the fix, because my sandbox refuses Unix sockets. They pass in the C4 gate log. I therefore did not test cancellation over a Unix socket myself.
- **The test can fail for the right reason.** I replaced `exchange.abandon()` in `TeacherClient.complete` with `pass`. Both parameters then failed, so the closed-connection assertion (`tests/test_teacher_client.py:848`) does check the socket and not only the reply text.
- **The TLS exception in `.oss-scanner/threat_model.md:205-210` is accurate (iteration 2's finding).** With an `https://` server that stalls in the handshake and `timeout_s=4`, the prompt came back in about 0.1 ms and the server saw end of file after 3.8 s, at the request's deadline.
- **"One exception" does not miss a hanging TCP connect.** With a full listen backlog, so that `connect` blocks, the worker ended within about 0.1 ms of the cancel for both `http` and `https`. The name-lookup sentence I checked only by reading `_TcpConnection._open`, not by running it.
- **Second Ctrl-C: a crash exists, but I do not count it against this patch.** `src/nl_shell/repl.py:398` catches only `KeyboardInterrupt`. Two SIGINTs sent back to back with no gap made `threading.Event.wait` raise `RuntimeError('release unlocked lock')`, which left `Repl.run()` in 3 of 60 runs. With gaps of 10 µs, 100 µs, 1 ms, 10 ms and 30 ms it was 0 of 60 each, so a person at a keyboard is very unlikely to hit it. The race is in the standard library's wait, reached through `TeacherClient`, which the brief puts out of scope.
- **Scope and kept behaviour, by reading.** The new handler wraps only `self._backend.complete` (`src/nl_shell/repl.py:395-399`) and returns before `proposal.parse`, the gate and the review. It also covers the retry without untrusted items, which uses the same loop. The `@@` agent loop has its own handler and is unchanged. The reply does not say the server failed.

<!-- pdca:leaf-complete -->
