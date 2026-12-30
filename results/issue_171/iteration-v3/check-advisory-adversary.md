# Adversarial review: issue 171, threat-model-teacher-client

- NEEDS-HUMAN [impl] — `.oss-scanner/threat_model.md:263-270` gives exact byte limits that a hostile server can exceed. It says the client "takes at most one byte more, to notice that, whatever length the server declares", and takes "up to 800 bytes" of an error body. **Failing case:** a chunked answer with a negative chunk size. `http.client` parses the size line with `int(line, 16)`, so `-1` is accepted, and `read1(n)` then returns whatever is buffered instead of at most `n` bytes. `_read` (`src/nl_shell/teacher_client.py:628-645`) appends the chunk without checking its length. I ran the real `TeacherClient` over loopback TCP on Python 3.14.4 and counted what `response.read1` returned:
  - `500` with `Transfer-Encoding: chunked`, then `-1\r\n` and 300,000 bytes: one `read1(800)` returned **65,486** bytes, not 800 at most.
  - `200` with a valid 65,536-byte chunk, then `-1\r\n` and more data: `read1(1)` returned **95,172** bytes, so the client took **160,708** bytes, not 65,537.

  These are bytes taken from `http.client`, so the sentence about its read buffer does not cover them. The broader claims survive: the 200 body was still refused, the error text was still cut to 200 characters, and each over-read returned less than one read buffer (131,072 bytes on this Python). Suggested fix, in prose only because code is out of scope: say the limits hold for well-formed framing, and that a negative chunk size can make one read return up to a read buffer more. Record the difference in the build notes. The code defect itself needs a follow-up issue, not a fix here.

## Attempted and could not refute

- **Terminal safety** (`.oss-scanner/threat_model.md:253-262`): ESC, C1, OSC, line separators, bidi and zero-width characters in the reason or body, and ESC in a bad status line, all came back escaped or folded into one line. The uncut `Content-Length` exception is real: 4,300 digits gave a 4,349-character error.
- **Other size cases**: a declared over-limit length took 0 body bytes, an over-limit body with positive chunks or no declared length took 65,537, and a 3xx took 0.
- **Deadline** (`:273-279`): a dripped body and a stalled error body both failed at 1.0 s with a 1 s timeout. DNS and TLS stalls were checked by reading only.
- **State block** (`:117-122`): matches `src/nl_shell/repl.py:374-378` and `:484`, including the empty start of each `@@` loop. The iteration 1 finding is fixed.
- **Callers, endpoint choice and missing `XDG_RUNTIME_DIR`** (`:92-105`, `:280-287`): match `src/nl_shell/cli.py:84-104`, `src/nl_shell/reader.py:249-252` and `select_endpoint`.

## Evidence and its limits

- There is no red→green proof to re-run: the patch changes only documentation and `C4-verify` exited 77, as the brief predicts. The green suite (`gate-logs/T3-suite.log`) says nothing about whether the prose is accurate.
- The claim-to-test table is in the withheld build notes, so I did not check it.
- My sandbox blocks Unix sockets, so the probes used the `http://` endpoint. Response handling is shared by both transports. Some probes ended in a connection reset because my test server closed early; I draw no conclusion from those, and did not re-confirm the #175 short-body claim at run time.

<!-- pdca:leaf-complete -->
