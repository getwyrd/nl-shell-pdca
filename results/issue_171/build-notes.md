# Build notes: issue 171 / threat-model-teacher-client (iteration 4)

Docs-only: `.oss-scanner/threat_model.md`. No code or test changed, and no test is shipped
(brief: "Test file: none"). C4 therefore reports `PDCA-UNVERIFIABLE`, and the human judges
by reading. Target: `main` @ `2ea4d5e`.

I kept the iteration 3 patch and its claim table, as the sign-off asked. I read that patch and
its build notes, but none of its review files. The only text that changed is the entry
"A model server can't make the client take an unlimited body" (now lines 263-279).

## What changed since iteration 3

| Sign-off point | What I did |
|---|---|
| 1. The byte limits are false for a negative chunk size | The entry now says that "one byte more" and the 800 bytes hold for well-formed framing only. It names the negative chunk size and how much more can be taken, then what still holds. "Whatever length the server declares" is gone. |
| 2. The #175 limit is too broad | Replaced with the suggested wording, plus what "truncated" means here: a body shorter than its `Content-Length`. |

**How the negative chunk size works.** `http.client` parses the size with `int(line, 16)`, so
`-1` is accepted. `_read1_chunked` then calls `fp.read1` with that negative number, and
`read1` takes that as "a whole buffer". The size only gets more negative after that, so the
client's own request size (`tc:639`) has no effect for the rest of the answer.

Measured with the real client against a local server (Python 3.14.4, buffer 131072 bytes):

| Answer | Bytes taken | Result |
|---|---|---|
| 500, chunk size `-1`, 300000 bytes | 32715 from one `read1(800)` | error text still cut (230 characters in all) |
| 200, one 65536-byte chunk, then size `-1` | 195524; the last `read1(1)` returned 129988 | refused, `ResponseTooLarge` |
| 200, chunk size `-1` only, 300000 bytes | 127949 | refused, `ResponseTooLarge` |
| 200, chunk size `-1`, small valid completion | 107 | refused, `IncompleteRead` |
| 307, chunk size `-1` | 0 | refused, not followed |

How much one read returns depends on what is buffered at that moment, so these numbers differ
from the ones in the sign-off (131022 and 65476). The upper bound is the buffer size. The
client leaves its loop (`tc:637`) once it has reached its limit, so it can go over by at most
one buffer. The buffer is `io.DEFAULT_BUFFER_SIZE`; nl-shell supports Python 3.12 and later,
and that size depends on the version, so the text names 3.14.

Truncated 200 answers, for the #175 sentence:

| Answer | Result |
|---|---|
| 9000 declared, 100 sent, valid completion | **accepted** |
| the same with `{}` | refused, `BadResponse` |
| the same with the JSON cut off | refused, `BadResponse` |
| the same with `content` a number | refused, `BadResponse` |
| 99999999 declared, valid completion | refused, `ResponseTooLarge` |
| chunked and cut short, inside a chunk or before the last one | refused, `IncompleteRead` |

## For the human at sign-off

1. **Two code defects need their own issue. I opened none.**
   - The negative chunk size above. The sign-off already says it gets one.
   - A declared `Content-Length` over the limit is shown uncut: `tc:616-620` puts
     `response.length` into the error as a number. A 4300-digit length gave a 4349-character
     error. This contradicts brief point 4 (every piece is cut to 200 characters), so the
     document describes the exception. The module docstring (`tc:41-46`) says a long run
     cannot happen.
2. **The code also contradicts brief point 3 in one case.** Point 3 gives one rule for the
   state block, but each `@@` loop starts with an empty one, whatever ran before
   (`repl.py:484`). The document treats the two paths separately.
3. **The suite is not green in my sandbox, with or without the patch.** `run-suite.sh` gave
   8458 passed, 2 skipped, 5 failed both on the patched tree and with the patch reverted, with
   the same five tests failing. The log of the reverted run shows `PermissionError: [Errno 1]`
   in all five: the sandbox refuses `socket.socket(AF_UNIX)`. They are
   `test_teacher_client.py::test_unix_socket_request_sends_host_localhost`,
   `::test_repl_with_no_socket_says_the_server_is_not_running`,
   `::test_a_socket_path_with_a_newline_stays_on_one_line`,
   `test_teacher_endpoint.py::test_config_timeout_bounds_a_slow_server` and
   `::test_default_path_opens_no_tcp_connection`. **T3 at Check has to show the suite green.**
   Rows that rely on one of the five are marked †.
4. I did not read issues #169, #174 and #175. That they are open comes from the brief. I
   checked the behaviour behind #174 and #175 in the code and by probe.

## Evidence for each statement

`tc` = `src/nl_shell/teacher_client.py`, `T` = `tests/test_teacher_client.py`,
`E` = `tests/test_teacher_endpoint.py`. Other modules are in `src/nl_shell/`. "Doc" is the
line in the patched threat model. "Probe" is a run of the real client against a local
server; it is not a shipped test. I ran every probe named here again in this iteration.

| Pt | Doc | Statement | Code | Test |
|---|---|---|---|---|
| 1 | 93-94 | the client checks neither owner nor mode, of socket or directory | `tc:423-428`, `tc:190-199` | no test |
| 1 | 94-95 | one client for the socket and the teacher | `tc:576-584`, `cli.py:84-91` | `T:221`, `T:250` † |
| 1 | 96-97 | status line, reason, headers, body and exception text are the server's | `tc:599-615`, `tc:150-153`, `tc:571` | `T:897`, `T:934` |
| 2 | 99 | `message.content` of a 200 goes to a strict parser | `tc:621-622`, `tc:650-662`; `repl.py:400`, `repl.py:499`, `reader.py:253` | `T:755`, `T:778`, `tests/test_agent_loop.py:201-220`, `tests/test_reader.py:169-175` |
| 2 | 100-102 | the proposal path shows the error | `repl.py:395-397`, `repl.py:75-81` | `T:897`, `T:956`, `T:820` |
| 2 | 102 | it is the shipped CLI's only path | the only `complete` calls are `repl.py:395`, `repl.py:496`, `reader.py:250`; the last two are ruled out below | `tests/test_agent_loop.py:427` for `@@`; reader: no test |
| 2 | 102-103 | the `@@` loop shows it and accepts a stop verdict | `repl.py:496-501`, `agent.py:32-42` | `tests/test_agent_loop.py:201-220` |
| 2 | 103-104 | the loop needs a session; the shipped CLI starts none | `repl.py:422-423`; `cli.py:99-104`, `cli.py:119-121` | `tests/test_agent_loop.py:427`, `tests/test_turn_pipeline.py:458` |
| 2 | 104 | the reader drops it | `reader.py:249-252` | `tests/test_reader.py:178-187` |
| 2 | 105 | the reader is not wired in | `repl.py:15` imports only `StateItem`; nothing in `src/` calls `reader.diagnose` | no test |
| 3 | 113-114 | warning for `http://` to a host that is not loopback | `tc:259-264`, `tc:202-212` | `E:461`, `E:478`, `E:514` |
| 3 | 114-115 | `https://` checks certificate and host name | `tc:444-449` | `T:483-507` checks the settings only. Probe: untrusted certificate and wrong name both refused in the handshake, before any request bytes; right one accepted |
| 3 | 115 | no API key or other credential | headers `tc:588-597`, body `tc:502-518`, user info refused `tc:172-173` | `T:221`, `T:243`, `T:559` |
| 3 | 116-117 | the server gets prompts, request and state | `prompts.py:205-213`, `prompts.py:89-109`, `tc:502-506` | `T:221-235`; user file: `tests/test_backend.py:257-274` |
| 3 | 118 | the state holds the last exit status at most | `repl.py:374-378`, `repl.py:530-533` | `tests/test_turn_pipeline.py:346-351`, `tests/test_agent_loop.py:194-198` |
| 3 | 118-119 | proposal path: empty until a command has run | `repl.py:376-378`, `repl.py:388-392`, set at `repl.py:369` | `tests/test_turn_pipeline.py:346-351` |
| 3 | 119-120 | each `@@` loop starts empty; later steps send the step before | `repl.py:484`, `repl.py:530-533` | `tests/test_agent_loop.py:195`, `:197`, `:198` |
| 3 | 120-121 | the shipped CLI runs no command | `cli.py:99-104`, `cli.py:119-121` | `tests/test_turn_pipeline.py:451`, `:458` |
| 3 | 121-122 | the richer state block is not built | `repl.py:374-378` is all there is | `tests/test_turn_pipeline.py:351` (no output bytes sent) |
| 4 | 253-256 | folded, cut to 200, then escaped; no escape sequence, no line break | `tc:77`, `tc:135-153`, `tc:606`, `tc:613` | `T:897`, `T:934` |
| 4 | 257-258 | the limit is per piece and before escaping | `tc:147`, `tc:606-615` | no test. Probe: 300 ESC in the reason and 300 BEL in the body gave 1626 characters |
| 4 | 258-259 | words can mislead; a long line wraps | `repl.py:231-232` prints the text without framing it | no test |
| 4 | 259-262 | the length in a refused `Content-Length` is not cut | `tc:616-620` | no test (`T:370` checks only the refusal). Probe: item 1 above |
| 5 | 263-265 | 200 body: accepted up to the limit, refused above it | `tc:69`, `tc:616-621`, `tc:636-646` | `T:352`, `T:370`, `T:381`, `T:992`. Probe: 65536 accepted, 65537 refused |
| 5 | 265, 271 | at most one byte more, for well-formed framing | `tc:636-639` | `T:352` shows that an endless body is stopped; the exact count: no test. Probe: 65537 taken of 300000, chunked and without a length |
| 5 | 265-266 | nothing is taken of a 3xx body | `tc:607-610` | `T:296` checks only the refusal. Probe: 0 taken, also with chunk size `-1` |
| 5 | 266-267, 271 | other bodies up to 800 bytes, for well-formed framing | `tc:611-615`, `tc:636-647` | `T:391`. Probe: 800 taken of 300000 |
| 5 | 267-268 | `http.client` can hold more in its buffer | `tc:599`, `tc:639` | no test. Probe: 65536 bytes read from the socket for a 307 |
| 5 | 268-270 | status line, headers and chunk framing are not counted | `tc:599`, `tc:637-642` count only what `read1` returns | no test. Probe: 860 kB of chunk extensions around a 43-byte body was accepted |
| 5 | 271-274 | **negative chunk size: a read can return up to a whole buffer; the client stops after the read that reaches its limit** | `tc:637-642`; `http.client` `_read_next_chunk_size`, `_read1_chunked` (standard library, 3.14.4) | no test. Probe: first table above |
| 5 | 274-276 | **an oversized 200 body is still refused, error text still cut** | `tc:643-646`, `tc:613`, `tc:147` | no test with a negative chunk size. Probe: first table above |
| 6 | 280-283 | one deadline for lookup, connect, TLS, send and read | `tc:360-372`, `tc:385-392`, `tc:442-469`, `tc:540-550` | `T:438`, `T:445`, `T:456`, `T:471`, `T:632`, `T:647`, `T:674`, `E:526` †. TLS and send: no test; probe: both ended at the 0.5 s limit |
| 6 | 281 | default 10 s | `config.py:25`, `cli.py:89-91` | `E:245`, `E:587` |
| 6 | 283 | a late answer is refused | `tc:545-546` | `T:419` |
| 7 | 287-288 | TLS never falls back | `tc:442-451`, `tc:569-570` | `T:483-503` |
| 7 | 288-289 | no redirect is followed | `tc:607-610` | `T:296-310` |
| 7 | 289 | no proxy variable is read | `tc:415-469`: own sockets under `http.client` | no test. Probe: every proxy variable pointed at a dead port, request succeeded |
| 8 | 290-292 | without the flag, the default socket; a config URL is refused | `tc:229-236` | `E:319`, `E:330`, `E:505`, `E:605` † |
| 8 | 292-294 | no fallback for `XDG_RUNTIME_DIR` | `tc:197-198`, `tc:577-578` | `E:324`, `T:810` |
| 9 | 285-286 | #174: a stuck lookup leaves its thread | `tc:454`, `tc:538`; `abandon` (`tc:394-403`) only shuts sockets down | `T:632` shows that the call ends on time; the thread: no test. Probe: three stuck lookups, three live threads |
| 10 | 277-279 | **#175: a truncated 200 can be accepted if it passes the size checks and is a valid completion** | `tc:616`, `tc:639-641`, `tc:650-662` | no test. Probe: second table above |
| check | 529-532 | no server started, socket not checked, client side built | nothing in `src/nl_shell` starts `llama-server`; `tc:423-428`; `tc:229-236` | `E:605` † for the client side |

## Choices

- **The two limits stay in the entry they limit**, not under "Known gaps", as the brief asks
  for #174 and #175. A reviewer who checks the byte limits meets the exception there.
- **The negative chunk size has no issue number in the text**, because none exists yet.
- **Item 8 says "meant to be" reachable by the same user only.** That depends on the
  permissions of `$XDG_RUNTIME_DIR`, which nl-shell does not check.
- **The model input includes the prompts**, the user's own `prompts.yaml` too. The brief
  names only the request and the state block; the code sends all three.
- **ADR-0020 §3 is cited** for the endpoint rule, not ADR-0018 §5 (#169).
- **No word-search test**: the brief rules it out.

## Checks

- Host docs checks, with the `host-docs` gate's commands (temporary index inside the
  worktree): `docs-immutability: OK`, `docs_links` 0 broken, `adr_index` 0 problems, and
  their own 6 tests pass.
- `patch.diff` applies to `2ea4d5e` and touches one file.
- `gitleaks` on the changed file: no leaks. `git diff --check`: clean. The full pre-commit
  hook was not run, because nothing is committed here. No formatter is configured for
  Markdown.
- The worktree holds an untracked `.pdca-probe/` directory: a log, a temporary index and
  throwaway TLS keys for the certificate probe. It is not in the patch.

## The three test questions

- **(a) Genuine red?** No. There is no test, because the change is documentation only. By
  comparison: the base file has no line with `MAX_RESPONSE_BYTES`, `certificate` or
  `chunk size`.
- **(b) Production path?** No shipped test. The cited tests and the probes drive the real
  client.
- **(c) Fixture includes the fault?** Not applicable to a shipped test. The probe servers did
  send the negative chunk sizes, the oversized and malformed lengths, the short bodies, the
  control characters and the bad certificates.
