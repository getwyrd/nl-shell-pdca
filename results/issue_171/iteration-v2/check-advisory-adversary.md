# Adversarial review: issue 171 / threat-model-teacher-client

One statement in the patch is false as written. The other refutation attempts failed. There is no red→green proof to refute, because the patch is docs-only.

- NEEDS-HUMAN [impl] — `.oss-scanner/threat_model.md:264-265` says "a larger declared length is refused before the body is read". The code does not always do that. The check at `src/nl_shell/teacher_client.py:616` tests `response.length`, which `http.client` sets to `None` in two cases where the server did declare an over-limit length. I ran both against the real `TeacherClient`:
  - `Content-Length: 999999` with `Transfer-Encoding: chunked` and a small valid body: **accepted**, content returned.
  - `Content-Length:` followed by 4301 nines and a small valid body: **accepted**, content returned.

  Severity is low (P3). The byte cap still holds: the 4301-digit header with a 70000-byte body was refused by the read loop (`src/nl_shell/teacher_client.py:637-646`). This is an error in the prose, not a hole in the client, but the brief requires each behaviour statement to match the code. Fix: limit the clause, e.g. "a larger length is refused before the body is read when `http.client` reports one (not for a chunked answer or an unparseable length); the byte limit applies either way".

- NEEDS-HUMAN [human] — No gate can confirm this patch. `C4-verify` exited 77 because the patch ships no test (`gate-logs/C4-verify.log`), and the T3 pass (8463 passed, 2 skipped) shows only that no code broke, not that the prose at `.oss-scanner/threat_model.md:92-105`, `:112-122`, `:253-285` and `:520-523` is true. The brief's claim-to-test table is in `build-notes.md`, which is withheld from this review, so I have not checked that it exists or is correct. Someone has to read it at sign-off.

## Carry-forward findings

- Both prose defects from round 1 are fixed. The claim that the server cannot tell who is asking is gone, and `.oss-scanner/threat_model.md:118-120` now says every `@@` loop starts with an empty state block. That matches `src/nl_shell/repl.py:484` and `:531`, and `tests/test_agent_loop.py:198`.

## Attempted to refute; could not

Items marked "run" were tried against the real client over loopback HTTP. The rest were checked by reading the source.

- **Escaping and the 200-character cut** (run): escape sequences in a 101 and a 302 reason phrase and in a malformed status line all came back escaped. 900 control characters in both the reason and the body gave a 1626-character line, which fits "per piece and before escaping" (`src/nl_shell/teacher_client.py:196-203`).
- **The uncut `Content-Length` value** (run): 4300 digits gave a 4349-character error, as the patch says.
- **#175, short body** (run): a body cut short of `Content-Length: 500` was accepted when it was complete JSON, as the patch says.
- **800-byte error body, unread 3xx body**: match `src/nl_shell/teacher_client.py:607-612`.
- **One deadline, late answer refused**: matches `src/nl_shell/teacher_client.py:540-550`.
- **TLS checks, no fallback, no proxy**: match `src/nl_shell/teacher_client.py:442-451`.
- **Endpoint choice and no fallback path**: match `select_endpoint` and `default_socket` in `src/nl_shell/teacher_client.py`.
- **Callers**: the shipped CLI starts no session (`src/nl_shell/cli.py:99-104`, `:119-121`), and the reader drops the error text (`src/nl_shell/reader.py:251-252`).

## Limits of this review

- I could not re-run the whole suite: `bashwalker` is not installed here. `tests/test_teacher_endpoint.py` and `tests/test_agent_loop.py` did not collect. `tests/test_teacher_client.py` with `tests/test_reader.py` gave 122 passed and 19 failed; 18 of the failures are the missing `bashwalker` module and one is a `PermissionError` from this sandbox. None is evidence against the patch. For the full suite I rely on the frozen T3 log.
- I did not run a TLS handshake or a hanging name lookup.

<!-- pdca:leaf-complete -->
