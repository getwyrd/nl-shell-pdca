## Summary
**User impact:** If you press Ctrl-C while nl-shell is waiting for the model to answer, the whole session ends. With a model server that has hung, you lose your session just to stop waiting.

This PR makes Ctrl-C cancel only that request. nl-shell prints `Model request cancelled.` and asks for your next line.

Reported in [#170](https://github.com/getwyrd/nl-shell/issues/170).

## What to look at
The change in behavior is small and sits where the REPL waits for the model's proposal, in `src/nl_shell/repl.py`. The rest is a test and two short documentation notes.

To try it, point nl-shell at a model server that accepts requests but never answers, with a long timeout. Type `show me the disk usage`, then press Ctrl-C while it waits. You should get the cancel message and a new prompt. The same applies to a staged request (`@ …`).

Two limits:
- The prompt comes back at once, but some network work can outlive the cancel. During a stalled `https://` TLS handshake the connection stays open until the handshake ends or the request times out. A name lookup already running also finishes on its own. In both cases the request is never sent.
- This covers the wait for the model. A Ctrl-C that lands just after the answer arrives, while it is being read and checked, still ends the session as before.

## Root cause
The model client deliberately lets the keyboard interrupt through after abandoning the request. The REPL caught only server errors around that call, so the interrupt left the main loop and ended the program.

## Fix
- The REPL now catches the interrupt around the proposal request and returns the cancel message, before anything is parsed, assessed, reviewed or run. The message does not say that the server failed or is unavailable.
- The model client and the `@@` agent loop, which already handles Ctrl-C itself, are unchanged.
- The threat model and the runtime view now describe cancellation, including the limits above.

## Verification
- **Claim:** Ctrl-C during an ordinary or staged request cancels it, and the session continues.
  - **Checked:** `src/nl_shell/repl.py:394-399`: the interrupt is caught at the model call and returns before the proposal is parsed. The message is defined at `src/nl_shell/repl.py:45-47`.
  - **Test:** `test_ctrl_c_cancels_the_model_request_and_reads_on` (`tests/test_teacher_client.py:846-891`), run for both kinds of request. It uses a real TCP server and a real SIGINT. Both cases fail without the fix and pass with it.
- **Claim:** The prompt returns and the cancelled connection closes within 2 seconds, well before the 30-second client timeout.
  - **Checked:** the same test requires the next prompt and the server seeing the connection close within that bound. It also checks that the server received exactly the first request and then the follow-up, which is answered normally.
- **Claim:** The documentation matches the behavior.
  - **Checked:** `.oss-scanner/threat_model.md:205-210` and `docs/design/architecture/06-runtime-view.md:36-37`.
- **Whole suite:** 7791 passed, 2 skipped.

Fixes #170
