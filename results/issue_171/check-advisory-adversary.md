# Adversarial review: issue 171, iteration 4

**Attempted to refute the patch; could not.** No statement in the diff was shown false. There is no red→green proof to re-run: the patch is docs-only, and exit 77 (`gate-logs/C4-verify.log`) is what the brief predicts. I compared the prose with the code instead, and ran the real `TeacherClient` against hostile loopback servers on Python 3.14.4.

## Attempts that failed to break it

- **Negative chunk size** (`.oss-scanner/threat_model.md:271-276`, `src/nl_shell/teacher_client.py:637-642`): holds. On a 500, `read1(800)` returned 65,486 bytes. After 65,536 body bytes, `read1(1)` returned 129,988. No read exceeded 131,072 bytes, the 200 body was still refused, and the error excerpt was still cut to 200 characters.
- **#175 truncation limit** (`.oss-scanner/threat_model.md:277-279`): holds. A valid completion with `Content-Length: 5000` was accepted at 45 bytes. A short `{}` gave `BadResponse`, and a declared 70,000 gave `ResponseTooLarge` before any body read. A chunked body cut short was refused, so limiting the sentence to `Content-Length` is right.
- **Body limits** (`.oss-scanner/threat_model.md:263-267`): hold. A body of 65,536 bytes was accepted and one of 65,537 refused. A 302 body was not read, and a well-formed 500 body stopped at 800 bytes.
- **Uncut length in an error** (`.oss-scanner/threat_model.md:259-262`, `src/nl_shell/teacher_client.py:616-620`): holds. A 4,300-digit length was shown in full. A 4,301-digit one is ignored by `http.client`, and the prose does not claim it is refused.
- **Terminal escapes** (`.oss-scanner/threat_model.md:253-258`): hold. ESC, OSC and newlines in the reason, the body and a malformed status line all came out escaped or folded. The error was 717 characters long, which matches "per piece and before escaping".
- **State block** (`.oss-scanner/threat_model.md:118-121`): matches `src/nl_shell/repl.py:374-378`, `:484` and `:530-533`. The iteration 1 error about `@@` loops is gone.
- **Callers, endpoint choice, TLS, deadline** (`.oss-scanner/threat_model.md:97-105`, `:280-294`): match `src/nl_shell/repl.py:395-399` and `:497-501`, `src/nl_shell/cli.py:99-104`, and `src/nl_shell/teacher_client.py:445-449`, `:541-546` and `:607-610`. These were checked by reading only.

## For the human

- NEEDS-HUMAN [human] — Confirm that an issue exists for the negative-chunk-size defect. `.oss-scanner/threat_model.md:271-276` documents it as a standing limit with no issue number, while the two limits beside it cite #175 and #174. The iteration 3 sign-off said it "gets its own issue", and I cannot see whether one was filed. If it was, adding its number here would keep the entry traceable. The cause is `src/nl_shell/teacher_client.py:639`, which trusts `read1(n)` to return at most `n` bytes.

## What I could not check

- The claim table in `build-notes.md` is part of the success criterion and is withheld from this review. I cannot say whether it is complete or whether it has the negative-chunk row that sign-off asked for.
- I could not re-run the whole suite: `bashwalker` is not installed here, and the sandbox blocks Unix sockets. A partial run of `tests/test_teacher_client.py` gave 65 passed and 19 failed, and I did not trace each failure. `tests/test_teacher_endpoint.py` failed at import on `bashwalker`. The frozen log shows the full suite green, with 8,463 passed and 2 skipped (`gate-logs/T3-suite.log:139`). I do not count this against the patch, which changes no code.

<!-- pdca:leaf-complete -->
