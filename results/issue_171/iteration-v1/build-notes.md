# Build notes: issue 171 / threat-model-teacher-client

Docs-only: `.oss-scanner/threat_model.md`. No code or test changed, and no test is shipped
(brief: "Test file: none"), so C4 reports `PDCA-UNVERIFIABLE` and the human judges by
reading. Target: `main` @ `2ea4d5e`.

## For the human at sign-off

1. **The code contradicts brief point 4 in one case; the document says so.** Point 4 says
   each piece of server text is cut to 200 characters. A declared `Content-Length` over the
   limit is not: `teacher_client.py:616-620` formats `response.length` into the error as an
   integer. I ran the real client against a local server: 4300 nines gave a 4349-character
   `ResponseTooLarge` text. At 4400 digits Python refuses the conversion and `http.client`
   ignores the header. Digits only, so no escape sequence and no new line, but it is a long
   run on the screen, which the module docstring (`:41-46`) says cannot happen. Fixing it is
   out of scope here; **it needs a follow-up issue** (I opened none).
2. **The whole suite was not green where I ran it.** `run-suite.sh`: 8458 passed, 2 skipped,
   5 failed. My sandbox forbids `socket.socket(AF_UNIX)` (`PermissionError: [Errno 1]`), and
   the tests that open a Unix socket failed:
   `test_teacher_client.py::test_unix_socket_request_sends_host_localhost`,
   `::test_repl_with_no_socket_says_the_server_is_not_running`,
   `::test_a_socket_path_with_a_newline_stays_on_one_line`,
   `test_teacher_endpoint.py::test_config_timeout_bounds_a_slow_server`,
   `::test_default_path_opens_no_tcp_connection`. A rerun of the two files showed the same
   five, with that error. I did not see them pass, so the T3 gate at Check has to show it.
   Three rows below rely on them (marked †).
3. I could not read issues #169, #174 and #175 (`gh` has no login here). That they are open
   is taken from the brief; the behaviour behind #174 and #175 was checked in the code.

## Evidence for each statement

`tc` = `src/nl_shell/teacher_client.py`, `T` = `tests/test_teacher_client.py`,
`E` = `tests/test_teacher_endpoint.py`. "Doc" is the line in the patched threat model.

| Pt | Doc | Statement | Code | Test |
|---|---|---|---|---|
| 1 | 92-94 | the client does not check the socket's owner or mode | `tc:423-428` | no test |
| 1 | 94-96 | one client for the socket and the teacher | `tc:576-584`, `cli.py:84-91` | `T:221`, `T:250` † |
| 1 | 96-97 | status line, reason, headers, body and exception text are the server's | `tc:599-615`, `tc:150-153`, `tc:571` | `T:897`, `T:924-934` |
| 2 | 98 | `message.content` of a 200 goes to a strict parser | `tc:611`, `tc:650-662`; `repl.py:400`, `repl.py:499`, `reader.py:253` | `T:755`, `T:778`, `T:340` |
| 2 | 100-101 | the proposal path shows the error | `repl.py:395-397`, `repl.py:75-81` | `T:897`, `T:956`, `T:820` |
| 2 | 101-102 | the `@@` loop shows it and accepts a stop verdict | `repl.py:496-501`, `agent.py:32-42` | `tests/test_agent_loop.py:201-220` |
| 2 | 102-103 | the loop needs a session; the shipped CLI starts none | `repl.py:422-423`; `cli.py:99-104`, `cli.py:119-121` | `tests/test_turn_pipeline.py:397-459` (no session start `:458`, nothing submitted `:451`) |
| 2 | 103 | the reader drops it | `reader.py:249-252` | `tests/test_reader.py:178-187` |
| 2 | 104 | the reader is not wired in | `repl.py:15` imports only `StateItem`; nothing calls `reader.diagnose` | no test |
| 3 | 112-113 | warning for `http://` to a host that is not loopback | `tc:259-264`, `tc:202-212` | `E:461`, `E:478`, `E:514` |
| 3 | 113-114 | `https://` checks certificate and host name | `tc:444-449` | `T:483-507` checks the settings; no test presents a bad certificate |
| 3 | 114 | no API key or other credential | `tc:588-597`, `tc:172-173` | `T:221`, `T:243`, `T:559` |
| 3 | 115-117 | the server gets prompts, request and state | `prompts.py:205-213`, `prompts.py:89-109`, `tc:502-506` | `T:221-235`; user file: `tests/test_backend.py:257` |
| 3 | 117-118 | state is empty, then only the last exit status | `repl.py:374-378`, `repl.py:388-392`; loop: `repl.py:484`, `repl.py:530-533` | `tests/test_turn_pipeline.py:346-351`; loop: `tests/test_agent_loop.py:195-198` |
| 3 | 118-119 | the shipped CLI runs no command | `cli.py:99-104`, `cli.py:119-121` | `tests/test_turn_pipeline.py:397-459` (no session start `:458`, nothing submitted `:451`) |
| 4 | 251-254 | folded, cut to 200, then escaped | `tc:77`, `tc:140-153`, `tc:606`, `tc:613` | `T:897`, `T:934` |
| 4 | 255-257 | limit is per piece and before escaping | `tc:147`, `tc:606-615` | no test of the combined length; probe: 300 ESC in the reason and 300 BEL in the body gave 1626 characters |
| 4 | 257-259 | an oversized `Content-Length` is not cut | `tc:616-620` | no test of its length (`T:370` checks only the refusal); probe above |
| 5 | 260-263 | 200 body: cap, one byte more, declared length refused first | `tc:69`, `tc:616-621`, `tc:636-646` | `T:352`, `T:370`, `T:381`; "one byte" itself: no test |
| 5 | 263-264 | other bodies up to 800 bytes | `tc:611-615`, `tc:636-647` | `T:391` |
| 5 | 264 | a 3xx body is not read | `tc:607-610` | `T:296` checks the refusal; not reading: no test |
| 5 | 264-266 | status line and headers have only `http.client`'s limits | no cap in `tc:599` | no test |
| 6 | 269-273 | one deadline for lookup, connect, TLS, send and read | `tc:360-372`, `tc:385-392`, `tc:442-469`, `tc:540-550` | `T:438`, `T:445`, `T:456`, `T:471`, `T:632`, `T:647`, `T:674`, `E:526` †; a stalled TLS handshake or send: no test |
| 6 | 270 | default 10 s | `config.py:25` | `E:245` |
| 6 | 272 | a late answer is refused | `tc:545-546` | `T:419` |
| 7 | 276-277 | TLS never falls back | `tc:442-451`, `tc:569-570` | `T:483` (no plain request arrives) |
| 7 | 277-278 | no redirect is followed | `tc:607-610` | `T:296-310` |
| 7 | 278 | no proxy variable is read | `tc:415-469`: `http.client` and own sockets, no `urllib` opener | no test |
| 8 | 279-281 | without the flag, the default socket; config URL refused | `tc:229-236` | `E:319`, `E:330`, `E:505`, `E:605` † |
| 8 | 281-282 | no fallback for `XDG_RUNTIME_DIR` | `tc:197-198`, `tc:577-578` | `E:324`, `T:810` |
| 9 | 274-275 | #174: a stuck lookup leaves its thread | `tc:454`, `tc:538`; `abandon` (`tc:394-403`) only closes sockets | `T:632` shows the call ends on time; the thread: no test |
| 10 | 267-268 | #175: a short body with complete JSON is accepted | `tc:639-641`, `tc:653` | no test; probe: length 9000 declared, 42 bytes sent, answer accepted |
| check | 517-520 | server not started, socket not checked, client side built | no `llama-server` launch in `src/nl_shell`; `tc:423-428`, `tc:190-199` | `E:605` † for the client side |

## Choices

- **Item 8 no longer says "reachable by the same user only"** as a fact. That depends on the
  permissions of `$XDG_RUNTIME_DIR`, which nothing in nl-shell checks.
- **The model input includes the prompts**, the user's own `prompts.yaml` too. The brief
  named only the request and the state block; the code sends all three.
- **Byte limits are worded as body bytes the client takes.** `http.client` reads ahead
  through a buffer, so more can leave the kernel than the client takes.
- **ADR-0020 §3 is cited** for the endpoint rule, not ADR-0018 §5 (#169).
- **#174 and #175 sit in their bullets**, not under "Known gaps", as the brief asks.
- **No word-search test** was added; the brief rules it out.

## Checks

- `.github/docs-check/docs_links.py`: 0 broken. `adr_index.py`: 0 problems. Its own tests: OK.
- `scripts/docs_checks.py immutability` needs two commits and was not run; the patch touches
  no ADR, proposal or spec.
- `gitleaks` on the changed file: no leaks. `git diff --check`: clean. The full pre-commit
  hook was not run (nothing is committed here); there is no formatter for Markdown.

## The three test questions

- **(a) Genuine red?** No. There is no test, because the change is documentation only.
- **(b) Production path?** No shipped test. The cited tests and my probe use the real client.
- **(c) Fixture includes the fault?** Not applicable; the probe's server did send the
  oversized length, the short body and the control characters.
