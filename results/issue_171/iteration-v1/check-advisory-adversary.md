# Adversarial review: issue 171, threat-model-teacher-client

One false statement was found. It is in a path the shipped CLI does not reach, and it overstates what is sent, so no safety property is overstated. I could not refute the other statements I tried.

## Findings

- NEEDS-HUMAN [impl] — `.oss-scanner/threat_model.md:117-118` says the state block "is empty until a command has run and then holds only the last exit status". That is false for the first request of every `@@` loop. `src/nl_shell/repl.py:484` starts each loop with `state = ""` and never reads `self._status`. Only later steps get a status (`src/nl_shell/repl.py:531`). **Failing case:** run a command, then start a new `@@ goal`; the first request carries an empty state block. `tests/test_agent_loop.py:198` pins this: after earlier runs, the new goal sends `"State=\nRequest=new goal"`. The sentence comes from brief point 3, but the brief also says the code decides. Fix: limit the sentence to the proposal path, or add that each `@@` loop starts empty.

## Notes (no action required)

- `.oss-scanner/threat_model.md:281-282`: "When `XDG_RUNTIME_DIR` is unset … every request fails" is true only when the default socket is the endpoint. With `--dev-teacher` and a usable URL, `select_endpoint` returns that URL whatever the runtime directory is, and requests work. "Without the flag" is in the previous sentence and does not clearly carry over. Adding "on the default socket" would settle it if the file is edited again.
- `.oss-scanner/threat_model.md:254`: "no line of its own" means no line break. A 200-character piece still wraps on an 80-column terminal, so server words can start a screen row. The brief asked for this wording, and the entry does say the text can mislead.
- For the `build-notes.md` table, which I was not given: a search of `tests/test_teacher*.py` finds no test that mentions a proxy variable, and none for the short-`Content-Length` case (#175). Those rows should say "no test". The certificate and host-name check is pinned only by the context's settings (`tests/test_teacher_client.py:506-507`), not by a rejected bad certificate.

## Attempted to refute; could not

I ran the real `TeacherClient` against a hostile local TCP server and read the code for the rest.

- **Uncut `Content-Length`:** a 4300-digit length gives a 4349-character error, as the document says. With 4301 digits the header is ignored and the body is accepted.
- **Short body (#175):** complete JSON under a larger declared length is accepted; truncated JSON is refused.
- **Deadline:** endless chunk trailers and endless `100 Continue` answers both ended at the 2 s limit I set.
- **Redirect:** a 302 on a connection held open failed at once, without waiting for a body.
- **Error text:** ESC, C1 and OSC 52 bytes and line feeds in the reason and body came out escaped, on one line. The error was 708 characters, which fits "per piece and before escaping".
- **By reading:** the 64 KiB and 800-byte limits, the 10 s default, no TLS fallback, the three callers, the missing socket owner/mode check, and the refusal of `teacher_url` without the flag all match the code.

## Evidence and gates

- There is no red→green proof to re-run. C4 is `unverifiable` because the patch changes only the document, as the brief predicted.
- I could not reproduce T3 here. `bashwalker` is not installed, so `tests/test_teacher_endpoint.py` does not import. In `tests/test_teacher_client.py` 65 tests passed and 19 failed: 18 on that missing module and one on a sandbox `PermissionError`. These are environment faults, not evidence against the patch. The frozen log `gate-logs/T3-suite.log` shows 8463 passed, 2 skipped.
- T2's pass says only "no security-relevant path touched", so it is no evidence that the new text is accurate.

<!-- pdca:leaf-complete -->
