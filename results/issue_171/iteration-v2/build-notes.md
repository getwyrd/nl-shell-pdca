# Build notes: issue 171 / threat-model-teacher-client (iteration 2)

Docs-only: `.oss-scanner/threat_model.md`. No code or test changed, and no test is shipped
(brief: "Test file: none"). C4 therefore reports `PDCA-UNVERIFIABLE`, and the human judges
by reading. Target: `main` @ `2ea4d5e`.

## What changed since iteration 1

| Finding | What I did |
|---|---|
| "so the server cannot tell who is asking" promises anonymity | Removed. The sentence ends at "other credential". |
| The state block sentence was false for the first request of a `@@` loop | Confirmed in the code: `repl.py:484` sets `state = ""` and never reads `self._status`. The text now treats the proposal path and the `@@` loop separately. **This differs from brief point 3**, which gives one rule for both; the code decides. |
| C4: does the table support the prose? | Rows that had no test now say what I ran against the real client ("probe"), including bad certificates, a stalled handshake and a stalled send. The reviewer still can't see this file, so this item stays with the human. |

I also made four small corrections that no blocking finding asked for:
- `XDG_RUNTIME_DIR`: "every request fails" now applies only to a session that uses the
  default socket. With `--dev-teacher` and a usable URL, requests work without it.
- Error text: "no line of its own" is now "no line break", and the text says that a long
  line wraps, so server words can start a screen row.
- Byte limits: chunk framing is named with the status line and headers as not counted.
- The heading of the deadline entry now claims only what the deadline covers, the wait for
  a request.

## For the human at sign-off

1. **The code contradicts brief point 4 in one case, and the document says so.** Point 4
   says each piece of server text is cut to 200 characters. A declared `Content-Length` over
   the limit is not cut: `teacher_client.py:616-620` puts `response.length` into the error as
   a number. A 4300-digit length gave a 4349-character error. At 4301 digits Python refuses
   the conversion and `http.client` ignores the header. It is digits only, so no escape
   sequence and no line break. The module docstring (`:41-46`) says a long run cannot
   happen. The fix is out of scope here and **needs a follow-up issue**; I opened none.
2. **The suite is not green in my sandbox.** `run-suite.sh`: 8458 passed, 2 skipped, 5
   failed. The sandbox refuses `socket.socket(AF_UNIX)` (`PermissionError: [Errno 1]`), and
   the five are the tests that need a Unix socket:
   `test_teacher_client.py::test_unix_socket_request_sends_host_localhost`,
   `::test_repl_with_no_socket_says_the_server_is_not_running`,
   `::test_a_socket_path_with_a_newline_stays_on_one_line`,
   `test_teacher_endpoint.py::test_config_timeout_bounds_a_slow_server`,
   `::test_default_path_opens_no_tcp_connection`. In iteration 1 the T3 gate ran the same
   code outside this sandbox and all 8463 passed. T3 at Check has to show it again. Rows
   that rely on one of the five are marked †.
3. I did not read issues #169, #174 and #175. That they are open comes from the brief. I
   checked the behaviour behind #174 and #175 in the code and by probe.

## Evidence for each statement

`tc` = `src/nl_shell/teacher_client.py`, `T` = `tests/test_teacher_client.py`,
`E` = `tests/test_teacher_endpoint.py`. Other modules are in `src/nl_shell/`. "Doc" is the
line in the patched threat model. "Probe" is a run of the real client against a local
server; it is not a shipped test.

| Pt | Doc | Statement | Code | Test |
|---|---|---|---|---|
| 1 | 93-94 | the client checks neither owner nor mode, of socket or directory | `tc:423-428`, `tc:190-199` | no test |
| 1 | 94-95 | one client for the socket and the teacher | `tc:576-584`, `cli.py:84-91` | `T:221`, `T:250` † |
| 1 | 96-97 | status line, reason, headers, body and exception text are the server's | `tc:599-615`, `tc:150-153`, `tc:571` | `T:897`, `T:934` |
| 2 | 99 | `message.content` of a 200 goes to a strict parser | `tc:611`, `tc:650-662`; `repl.py:400`, `repl.py:499`, `reader.py:253` | `T:755`, `T:778`, `tests/test_agent_loop.py:201-220`, `tests/test_reader.py:169-175` |
| 2 | 100-102 | the proposal path shows the error | `repl.py:395-397`, `repl.py:75-81` | `T:897`, `T:956`, `T:820` |
| 2 | 102 | it is the shipped CLI's only path | the only `complete` calls are `repl.py:395`, `repl.py:496`, `reader.py:250`; the last two are ruled out below | see the next rows |
| 2 | 102-103 | the `@@` loop shows it and accepts a stop verdict | `repl.py:496-501`, `agent.py:32-42` | `tests/test_agent_loop.py:201-220` |
| 2 | 103-104 | the loop needs a session; the shipped CLI starts none | `repl.py:422-423`; `cli.py:99-104`, `cli.py:119-121` | `tests/test_turn_pipeline.py:397-459` (no session start: `:458`) |
| 2 | 104 | the reader drops it | `reader.py:249-252` | `tests/test_reader.py:178-187` |
| 2 | 105 | the reader is not wired in | `repl.py:15` imports only `StateItem`; nothing in `src/` calls `reader.diagnose` | no test |
| 3 | 113-114 | warning for `http://` to a host that is not loopback | `tc:259-264`, `tc:202-212` | `E:461`, `E:478`, `E:514` |
| 3 | 114-115 | `https://` checks certificate and host name | `tc:444-449` | `T:483-507` checks the settings only. Probe: untrusted certificate refused, trusted one with the wrong name refused, right one accepted |
| 3 | 115 | no API key or other credential | headers `tc:588-597`, body `tc:502-518`, user info refused `tc:172-173` | `T:221`, `T:243`, `T:559` |
| 3 | 116-117 | the server gets prompts, request and state | `prompts.py:205-213`, `prompts.py:89-109`, `tc:502-506` | `T:221-235`; user file: `tests/test_backend.py:257-274` |
| 3 | 118 | the state holds the last exit status at most | `repl.py:374-378`, `repl.py:530-533` | `tests/test_turn_pipeline.py:346-351`, `tests/test_agent_loop.py:194-198` |
| 3 | 118-119 | proposal path: empty until a command has run | `repl.py:376-378`, `repl.py:388-392`, set at `repl.py:369` | `tests/test_turn_pipeline.py:346-351` |
| 3 | 119-120 | each `@@` loop starts empty; later steps send the step before | `repl.py:484`, `repl.py:530-533` | `tests/test_agent_loop.py:195` (after a typed command with status 37), `:197`, `:198` |
| 3 | 120-121 | the shipped CLI runs no command | `cli.py:99-104`, `cli.py:119-121` | `tests/test_turn_pipeline.py:397-459` (`:451`, `:458`) |
| 3 | 121-122 | the richer state block is not built | `repl.py:374-378` is all there is | `tests/test_turn_pipeline.py:351` (no output bytes sent) |
| 4 | 253-256 | folded, cut to 200, then escaped; no escape sequence, no line break | `tc:77`, `tc:135-153`, `tc:606`, `tc:613` | `T:897`, `T:934` |
| 4 | 257-258 | the limit is per piece and before escaping | `tc:147`, `tc:606-615` | no test. Probe: 300 ESC in the reason and 300 BEL in the body gave 1626 characters |
| 4 | 258-259 | words can mislead; a long line wraps | `repl.py:231-232` prints the text without framing it | no test |
| 4 | 259-261 | an oversized `Content-Length` is not cut | `tc:616-620` | no test (`T:370` checks only the refusal). Probe: item 1 above |
| 5 | 262-265 | 200 body: limit, one byte more, declared length refused first | `tc:69`, `tc:616-621`, `tc:636-646` | `T:352`, `T:370`, `T:381`, `T:992`. Probe: 65536 accepted; 65537 taken, then refused; 0 taken when 65537 was declared |
| 5 | 265-266 | other bodies up to 800 bytes | `tc:611-615`, `tc:636-647` | `T:391`. Probe: 800 taken of 300000 |
| 5 | 266 | a 3xx body is not read | `tc:607-610` | `T:296` checks only the refusal. Probe: 0 taken, no wait on an open connection |
| 5 | 266-268 | status line, headers and chunk framing are not counted | `tc:599`, `tc:637-642` count only what `read1` returns | no test. Probe: 1.2 MB of chunk extensions around a 64-byte body was accepted |
| 6 | 271-274 | one deadline for lookup, connect, TLS, send and read | `tc:360-372`, `tc:385-392`, `tc:442-469`, `tc:540-550` | `T:438`, `T:445`, `T:456`, `T:471`, `T:632`, `T:647`, `T:674`, `E:526` †. TLS and send: no test; probe: both ended at the 0.5 s limit |
| 6 | 272 | default 10 s | `config.py:25`, `cli.py:89-91` | `E:245`, `E:587` |
| 6 | 274 | a late answer is refused | `tc:545-546` | `T:419` |
| 7 | 278-279 | TLS never falls back | `tc:442-451`, `tc:569-570` | `T:483-503` |
| 7 | 279-280 | no redirect is followed | `tc:607-610` | `T:296-310` |
| 7 | 280 | no proxy variable is read | `tc:415-469`: own sockets under `http.client` | no test. Probe: every proxy variable pointed at a dead port, request succeeded |
| 8 | 281-283 | without the flag, the default socket; a config URL is refused | `tc:229-236` | `E:319`, `E:330`, `E:505`, `E:605` † |
| 8 | 283-285 | no fallback for `XDG_RUNTIME_DIR` | `tc:197-198`, `tc:577-578` | `E:324`, `T:810` |
| 9 | 276-277 | #174: a stuck lookup leaves its thread | `tc:454`, `tc:538`; `abandon` (`tc:394-403`) only shuts sockets down | `T:632` shows that the call ends on time; the thread: no test. Probe: three stuck lookups, three live threads |
| 10 | 269-270 | #175: a short body with complete JSON is accepted | `tc:639-641`, `tc:653` | no test. Probe: 9000 bytes declared, 44 sent, answer accepted |
| check | 520-523 | no server started, socket not checked, client side built | nothing in `src/nl_shell` starts `llama-server`; `tc:423-428`; `tc:229-236` | `E:605` † for the client side |

## Choices

- **Item 8 says "meant to be" reachable by the same user only.** That depends on the
  permissions of `$XDG_RUNTIME_DIR`, which nl-shell does not check.
- **The model input includes the prompts**, the user's own `prompts.yaml` too. The brief
  names only the request and the state block; the code sends all three.
- **Limits count bytes the client takes.** `http.client` reads ahead through a buffer, so a
  little more can leave the kernel.
- **ADR-0020 §3 is cited** for the endpoint rule, not ADR-0018 §5 (#169).
- **#174 and #175 sit in their own entries**, not under "Known gaps", as the brief asks.
- **No word-search test**: the brief rules it out.

## Checks

- Host docs checks, run as the `host-docs` gate runs them: `docs-immutability: OK`,
  `docs_links` 0 broken, `adr_index` 0 problems, and their own 6 tests pass.
- `gitleaks` on the changed file: no leaks. `git diff --check`: clean. The full pre-commit
  hook was not run, because nothing is committed here. No formatter is configured for
  Markdown.

## The three test questions

- **(a) Genuine red?** No. There is no test, because the change is documentation only.
- **(b) Production path?** No shipped test. The cited tests and the probes drive the real
  client.
- **(c) Fixture includes the fault?** Not applicable to a shipped test. The probe servers did
  send the oversized length, the short body, the control characters and the bad certificates.
