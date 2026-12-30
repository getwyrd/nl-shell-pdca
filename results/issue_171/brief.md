# Brief — issue 171 / threat-model-teacher-client

> The Plan artifact (docs 02 §PLAN). Do reads ONLY this file. Line numbers are from `main` @ `2ea4d5e`.

- **Slug:** threat-model-teacher-client
- **Defect:** #151 added a network client (`src/nl_shell/teacher_client.py`) and #152 the choice of its endpoint, but `.oss-scanner/threat_model.md` still describes neither as built. Item 11 (`:102-104`) says only that the dev teacher endpoint is "plaintext and unauthenticated on the LAN unless tunnelled", although the client also speaks `https://` with certificate checks. Nowhere does it say that server text reaches the user's terminal in error lines, what bounds a response in size and time, or which text must never get through. The file's own rule is that it "should describe what the code does today" (`:7-8`). Reviewers rate patches against it, so a change that weakens one of these properties has nothing to fail against ([issue #171](https://github.com/getwyrd/nl-shell/issues/171)).
- **Success criterion:** `.oss-scanner/threat_model.md` states each point under "Points to cover", in the section named there. Each statement about behaviour matches the code on `main`, and `build-notes.md` has a table that gives, for each one, the `path:line` that implements it and the existing test that pins it, or "no test". The host docs checks pass and the whole suite stays green.
- **Falsifiability:** This is a docs-only change, so **no gate can turn red on it**: `C4-verify` reports `PDCA-UNVERIFIABLE` (exit 77), which goes to SUMMARY §6, and the human judges by reading (INTEGRATION §4). The criterion can still fail, by comparison: on `main` a search of the threat model for `MAX_RESPONSE_BYTES` or `certificate` finds nothing, and it says nothing about an HTTP redirect (its "redirect" lines are about shell redirection). Compare point 7 with the 3xx refusal at `src/nl_shell/teacher_client.py:607-610` and its test at `tests/test_teacher_client.py:296-310`. A statement fails when its cited code or test does not show it. Do not add a test that only looks for words in the document to get a C4 result.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Conflicts with:** 206, 339
- **Ordering note:** No dependency. #206 and #339 also edit `.oss-scanner/threat_model.md`, in its gate section. #286 and #287 do not touch it.
- **Surfaces:** data
- **Difficulty:** low
- **Scope:** What the threat model says about the model client and the choice of its endpoint, as built. / out of scope: any change to code or tests; fixing #174, #175 or #169, which are only named as open; what reviewers are told not to report ("Known gaps"); the M2 data pipeline's use of the teacher (#274); the model server itself, which nl-shell does not start yet (ADR-0018); severity levels.
- **Repro instruction:** Read `.oss-scanner/threat_model.md:92-104`, `:109-110` and `:225-233` against the docstring of `src/nl_shell/teacher_client.py:1-49`.
- **External dependencies:** none
- **Test file:** none (docs-only). The evidence is the table in `build-notes.md`, which cites existing tests in `tests/test_teacher_client.py` and `tests/test_teacher_endpoint.py`.
- **Citations expected:** Do must cite path:line on the target branch for every statement, in `build-notes.md`. Keep line numbers out of the threat model itself; name files, constants and issues there, as it does now.
- **Prior-art check (triage cycles):** By path `.oss-scanner/threat_model.md`: `a3e2ac7` (#170) added the Ctrl-C bullet (`:225-233`), which covers cancelling and part of the deadline, and no other commit adds the client's properties. By path `src/nl_shell/teacher_client.py`: `b82d016` (#151) and `e523109`; `5f97ee4` (#152) wired it. No open PR; the only closed unmerged PR (#227) touches a workflow file.
- **Disposition hint:** likely-fix

**Milestone:** M0 — REPL prototype. **ADRs:** ADR-0003, ADR-0018, ADR-0020.

## Points to cover

**"Where untrusted input enters", items 8 and 11**

1. The same client talks to the local socket and to a dev teacher. All of its input is server-controlled: the status line, the reason phrase, the body, and exception text that quotes them.
2. Two different paths follow. A 200 body gives `message.content`, which is model output (item 5) and goes to a strict parser. Everything else can only become the text of a backend error, and what happens to that depends on the caller. Keep the callers apart:
   - the proposal path of the REPL shows it as an error line on the user's terminal (`src/nl_shell/repl.py:395-400`). This is the only path the shipped CLI has;
   - the agent loop shows it too and also accepts a stop verdict (`:422-423`, `:496-501`), but it needs a session, and the shipped CLI starts none (`src/nl_shell/cli.py:99-104`, `:119-121`);
   - the reader drops the text and gives "no diagnosis" (`tests/test_reader.py:178-187`). It is not wired into the REPL yet.
3. Item 11's "plaintext … unless tunnelled": `http://` is plaintext and gives a start-up warning when the host is not loopback; `https://` checks the certificate and the host name. The client sends no API key and no other credential. Both cases send the user's request. Item 11 says that "the state block is sent to it"; say what that is today: it is empty until a command has run and then holds only the last exit status (`src/nl_shell/repl.py:367-392`, `tests/test_turn_pipeline.py:346-351`), and the shipped CLI runs no command. The richer state block at `:22-25` is the design; do not present it as built.

**"What must hold"**

4. Each piece of server text in an error (the reason phrase, the body excerpt, the text of an exception) is folded to one line, cut to 200 characters (`EXCERPT_CHARS`) and only then has its hidden characters escaped. So the limit is per piece and before escaping: a line can hold a reason and a body excerpt, and escapes make it longer. The text carries no terminal escape sequence and no line of its own. It can still hold misleading words within that line.
5. The bytes read are a separate limit. A successful body is accepted up to `max_response_bytes` (default `MAX_RESPONSE_BYTES`, 64 KiB) and refused above it; the client reads at most one byte more, to notice that. An error body is read up to 800 bytes (`EXCERPT_CHARS * 4`), and the body of a 3xx answer is not read (`src/nl_shell/teacher_client.py:603-645`).
6. One deadline (`model.timeout_s`) covers the lookup, connecting, TLS, sending and reading. A server that hangs or sends slowly cannot hold the REPL past it, and an answer after it is refused. Refer to the Ctrl-C bullet for its exceptions and do not repeat them.
7. TLS never falls back to plain HTTP, no redirect is followed, and no proxy variable is read.
8. Without `--dev-teacher` for that session, only the default socket is used. A URL in `config.toml`, a loopback one included, is refused with a message. With no usable `XDG_RUNTIME_DIR` there is no fallback path.

**Limits of these properties, next to points 5 and 6 and not under "Known gaps"**

That section tells reviewers "do not report these on their own". Changing what they report is not part of this issue.

9. #174 (limits point 6): a name lookup that never returns leaves its thread behind, so threads can pile up although every call ends on time.
10. #175 (limits point 5): a body cut short of its `Content-Length` is accepted when the bytes received are complete JSON.

## Check before writing

- The bullet "The command model and the reader have no network; the model server listens only on a `0600` Unix socket" (`:467-468`) describes the design. nl-shell does not start a server yet, and the client does not check the mode or owner of the socket. Say what holds today, or that this part is planned.
- ADR-0018 §5 is looser than ADR-0020 §3 about loopback URLs (#169). The code follows ADR-0020; cite that one.
- If the code contradicts a point above, the code decides. Describe what it does and name the difference in the build notes. Do not change the code here.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a draft PR
MAY happen during the cycle. The PR MUST NOT be marked ready before sign-off accepts.

Plan-review response: All five findings were accepted and the brief was changed: what is sent, the separate callers, the units of the limits, the redirect baseline, and #174/#175 outside "Known gaps".

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — C4 Verification (red→green) — Decide whether the source comparison and required claim-to-test table substantiate the prose — the docs-only gate exited 77, and the table is withheld from this review (`gate-logs/C4-verify.log:7-10`, `brief.md:7-8`).; T5 Judgment — Remove the assurance that the server cannot tell who is asking — the absence of client credentials gives no anonymity guarantee, and identifying request text reaches the server verbatim (`.oss-scanner/threat_model.md:114-117`, `src/nl_shell/prompts.py:198-202`, `src/nl_shell/teacher_client.py:502-506`).; `.oss-scanner/threat_model.md:117-118` says the state block "is empty until a command has run and then holds only the last exit status". That is false for the first request of every `@@` loop. `src/nl_shell/repl.py:484` starts each loop with `state = ""` and never reads `self._status`. Only later steps get a status (`src/nl_shell/repl.py:531`). **Failing case:** run a command, then start a new `@@ goal`; the first request carries an empty state block. `tests/test_agent_loop.py:198` pins this: after earlier runs, the new goal sends `"State=\nRequest=new goal"`. The sentence comes from brief point 3, but the brief also says the code decides. Fix: limit the sentence to the proposal path, or add that each `@@` loop starts empty.. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — C4 Verification (red→green) — Decide whether the claim-by-claim source and test references in the withheld build notes support sign-off. The comparison reproduced the documentation gap, but exit 77 means no test establishes the prose’s accuracy (`brief.md:7-8`, `gate-logs/C4-verify.log:7-10`).; `.oss-scanner/threat_model.md:264-265` says "a larger declared length is refused before the body is read". The code does not always do that. The check at `src/nl_shell/teacher_client.py:616` tests `response.length`, which `http.client` sets to `None` in two cases where the server did declare an over-limit length. I ran both against the real `TeacherClient`:. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 3 — carry-forward (from the previous attempt)
- Sign-off rationale: Keep the iteration 3 patch and its claim table. Correct two statements in the "A model server can't make the client take an unlimited body" entry of `.oss-scanner/threat_model.md`; change no code or tests. 1. The byte limits ("at most one byte more ... whatever length the server declares", and "up to 800 bytes" of an error body) are false for a hostile server. `http.client` accepts a negative chunk size, and `read1(n)` then returns whatever is buffered: `read1(800)` on a 500 with chunk size `-1` returned 131,022 bytes, and `read1(1)` after 65,536 body bytes returned 65,476 (Python 3.14.4). Say that the limits hold for well-formed framing, and that a negative chunk size can make one read return up to a read buffer more. Still true, and worth keeping: an oversized 200 body is refused, and error text is cut to 200 characters. Add the case to the claim table in `build-notes.md`. The code defect gets its own issue. 2. The #175 limit is too broad: complete JSON alone is not enough. A short `{}` body is refused as `BadResponse`, and a recognized declared length over the cap as `ResponseTooLarge`. Suggested wording: "A truncated 200 response can still be accepted if it passes the size checks and the bytes received form a valid chat completion (#175)."
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Keep the iteration 3 patch and its claim table. Correct two statements in the "A model server can't make the client take an unlimited body" entry of `.oss-scanner/threat_model.md`; change no code or tests.

  1. The byte limits ("at most one byte more ... whatever length the server declares", and "up to 800 bytes" of an error body) are false for a hostile server. `http.client` accepts a negative chunk size, and `read1(n)` then returns whatever is buffered: `read1(800)` on a 500 with chunk size `-1` returned 131,022 bytes, and `read1(1)` after 65,536 body bytes returned 65,476 (Python 3.14.4). Say that the limits hold for well-formed framing, and that a negative chunk size can make one read return up to a read buffer more. Still true, and worth keeping: an oversized 200 body is refused, and error text is cut to 200 characters. Add the case to the claim table in `build-notes.md`. The code defect gets its own issue.

  2. The #175 limit is too broad: complete JSON alone is not enough. A short `{}` body is refused as `BadResponse`, and a recognized declared length over the cap as `ResponseTooLarge`. Suggested wording: "A truncated 200 response can still be accepted if it passes the size checks and the bytes received form a valid chat completion (#175)."
- Full previous attempt preserved in `iteration-v3/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
