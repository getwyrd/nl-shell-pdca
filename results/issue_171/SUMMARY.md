# Result — issue 171 / threat-model-teacher-client

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: #151 added a network client (`src/nl_shell/teacher_client.py`) and #152 the choice of its endpoint, but `.oss-scanner/threat_model.md` still describes neither as built. Item 11 (`:102-104`) says only that the dev teacher endpoint is "plaintext and unauthenticated on the LAN unless tunnelled", although the client also speaks `https://` with certificate checks. Nowhere does it say that server text reaches the user's terminal in error lines, what bounds a response in size and time, or which text must never get through. The file's own rule is that it "should describe what the code does today" (`:7-8`). Reviewers rate patches against it, so a change that weakens one of these properties has nothing to fail against ([issue #171](https://github.com/getwyrd/nl-shell/issues/171)).
- Success criterion: `.oss-scanner/threat_model.md` states each point under "Points to cover", in the section named there. Each statement about behaviour matches the code on `main`, and `build-notes.md` has a table that gives, for each one, the `path:line` that implements it and the existing test that pins it, or "no test". The host docs checks pass and the whole suite stays green.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: What the threat model says about the model client and the choice of its endpoint, as built. / out of scope: any change to code or tests; fixing #174, #175 or #169, which are only named as open; what reviewers are told not to report ("Known gaps"); the M2 data pipeline's use of the teacher (#274); the model server itself, which nl-shell does not start yet (ADR-0018); severity levels.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): unverifiable — patch ships no test (changed: .oss-scanner/threat_model.md)
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — no security-relevant path touched
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Issue #171 asks the threat model to describe what the local and development model endpoints receive, which replies reach the terminal, and where the client's protections end.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the recorded prior-art search rules out duplicate or rejected work. The brief identifies the merged change and excludes closed PR #227 by path, but the disposable target has only one base commit and no PR history (`brief.md:19`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, item 11 described only plaintext and the model omitted HTTP redirect refusal and the response cap. The base client already enforced both (`patch.diff:32-33`, `src/nl_shell/teacher_client.py:607-622`). |
| C3 Change | PASS | After stash pop the diff matched the bundle byte for byte. Only the threat model changed, and the reporting exclusions and severity guidance remained identical to the base (`patch.diff:1-5`, `.oss-scanner/threat_model.md:555`). |
| C4 Verification (red→green) | NEEDS-HUMAN | Decide whether the claim-to-test table covers each assertion, including the negative chunk case. The table is withheld from Check and the docs-only gate exited 77, so no automated red→green establishes prose accuracy (`brief.md:7-8`, `brief.md:78`, `gate-logs/C4-verify.log:7-10`). |
| C5 Causal adequacy | PASS | Reviewers can now distinguish terminal-visible errors from discarded reader errors and planned socket isolation from current behavior. This resolves the missing review criteria without changing runtime policy (`.oss-scanner/threat_model.md:92-105`, `.oss-scanner/threat_model.md:529-532`, `src/nl_shell/repl.py:395-400`, `src/nl_shell/reader.py:249-253`). |
| T1 Structure | PASS | The exceptions to the size and deadline guarantees appear beside those guarantees, so #174 and #175 remain reportable under the existing rules (`.oss-scanner/threat_model.md:263-286`, `brief.md:43-48`). |
| T2 Shape | PASS | The sole changed path is the threat model itself. The path check found no security-relevant source change requiring a companion update (`patch.diff:1`, `gate-logs/T2-threat-model.log:7-10`). |
| T3 Runtime | PASS | The frozen full suite reports 8,463 passed, 2 skipped and 5 warnings. Missing `bashwalker` and denied socket creation limited the independent rerun here (`gate-logs/T3-suite.log:129-140`). |
| T4 Contribution | N/A | The PR description is drafted later and the contribution audit must rerun at publish. The separate host docs checks passed independently, including 6 tests, immutability, 94 links and 30 ADRs (`gate-logs/T4-contribution.log:8-10`, `gate-logs/host-docs.log:18-23`). |
| T5 Judgment | PASS | The revised limits distinguish bytes read from bytes accepted. I reproduced acceptance of a short valid completion, rejection of a short `{}` and rejection of an over-limit declared length. The extra-buffer caveat is explicit (`.oss-scanner/threat_model.md:271-279`, `src/nl_shell/teacher_client.py:616-662`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether reviewers can use these distinctions to spot regressions in request privacy, terminal output and response bounds while recognizing which protections are still planned (`.oss-scanner/threat_model.md:112-122`, `.oss-scanner/threat_model.md:253-294`, `.oss-scanner/threat_model.md:529-532`). |

### Independent checks

- The client and reader subset produced 86 passes, 1 skip and 54 environment failures. Socket creation was denied in 50 cases, including one that surfaced as a transport error. Four imports lacked `bashwalker`. The late-answer, stalled-lookup and reader-error tests passed again in isolation (`tests/test_teacher_client.py:419-435`, `tests/test_teacher_client.py:632-644`, `tests/test_reader.py:178-187`).
- With in-memory HTTP responses, the client read zero body bytes for a 307 and 800 for a 500. It accepted a 65,536-byte valid body and refused an unlabelled 65,537-byte body. A 42-byte valid completion declaring 100 bytes was accepted. Python 3.14.4 returned 131,072 bytes from a buffered `read1(-1)`. The negative HTTP chunk observation itself comes from `brief.md:78` (`src/nl_shell/teacher_client.py:607-647`).
- Direct endpoint selection refused a configured loopback URL without the flag. Unset, empty and relative runtime directories all produced no socket path. The CLI starts no session, and the agent test confirms that each new goal starts with empty state (`src/nl_shell/teacher_client.py:190-199`, `src/nl_shell/teacher_client.py:229-236`, `src/nl_shell/cli.py:99-104`, `src/nl_shell/cli.py:119-121`, `tests/test_agent_loop.py:194-198`).
<!-- pdca:leaf-complete -->

### Advisory — adversary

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

### Advisory — security-review

Attacker-reachable inputs this diff touches: none.

No attacker-reachable input touched: the patch changes only `.oss-scanner/threat_model.md` descriptions of the model socket and dev teacher endpoint. Checked the full diff for changes to input handling; no security finding.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm the recorded prior-art search rules out duplicate or rejected work. The brief identifies the merged change and excludes closed PR #227 by path, but the disposable target has only one base commit and no PR history (`brief.md:19`).
- [x] C4 Verification (red→green) — Decide whether the claim-to-test table covers each assertion, including the negative chunk case. The table is withheld from Check and the docs-only gate exited 77, so no automated red→green establishes prose accuracy (`brief.md:7-8`, `brief.md:78`, `gate-logs/C4-verify.log:7-10`).
- [x] Validation — fitness-to-purpose — Decide whether reviewers can use these distinctions to spot regressions in request privacy, terminal output and response bounds while recognizing which protections are still planned (`.oss-scanner/threat_model.md:112-122`, `.oss-scanner/threat_model.md:253-294`, `.oss-scanner/threat_model.md:529-532`).
- [x] Confirm that an issue exists for the negative-chunk-size defect. `.oss-scanner/threat_model.md:271-276` documents it as a standing limit with no issue number, while the two limits beside it cite #175 and #174. The iteration 3 sign-off said it "gets its own issue", and I cannot see whether one was filed. If it was, adding its number here would keep the entry traceable. The cause is `src/nl_shell/teacher_client.py:639`, which trusts `read1(n)` to return at most `n` bytes.
- [x] C4 fix verified: bundle test red pre-fix, green post-fix (pytest) unverifiable — patch ships no test (changed: .oss-scanner/threat_model.md)
- [x] Qualify “The state block goes to that endpoint” (`brief.md:30`). The shipped CLI starts without a session (`src/nl_shell/cli.py:99-104,119-121`). Proposal requests include the user’s request but leave state empty until a command runs, then include only its exit status (`src/nl_shell/repl.py:367-392`, `tests/test_turn_pipeline.py:346-351`). Distinguish that from the richer design at `.oss-scanner/threat_model.md:22-25`.
- [x] Separate callers in point 2 (`brief.md:29`). The proposal REPL displays backend errors, the reader discards their text (`src/nl_shell/repl.py:395-400`, `tests/test_reader.py:178-187`), and the session-dependent agent loop accepts a distinct stop verdict (`src/nl_shell/repl.py:422-423,496-501`). Scope the terminal claim to the REPL and distinguish the other interfaces from shipped CLI behavior.
- [x] Correct the units in points 4–5 (`brief.md:34-35`). The reason and body each get 200 characters before escaping and can appear together. The default 64 KiB limits accepted bodies, with one extra byte read to detect overflow (`src/nl_shell/teacher_client.py:140-147,606-621,634-645`). Specify these bounds separately so reviewers can verify them.
- [x] The negative baseline at `brief.md:8` already fails. “redirect is” occurs in shell redirection rules at `.oss-scanner/threat_model.md:263,267,421`. Compare item 11 against the HTTP 3xx refusal at `src/nl_shell/teacher_client.py:607-610` and `tests/test_teacher_client.py:296-310` instead.
- [x] Placing #174 and #175 under “Known gaps” (`brief.md:40-43`) also tells reviewers “do not report these on their own” (`.oss-scanner/threat_model.md:491`). Issue #171 asks to name “inputs and must-hold properties as built” (`notes.json`). Document the limitations beside the deadline and body limits unless the maintainer also intends to change reporting guidance.
- [x] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Confirm the path history rules out duplicate or rejected work — the scope is testable by comparison, and the brief records merged history and closed PR #227, but the supplied repository has one base commit and no PR history (`brief.md:7-8`, `brief.md:19`).
- [x] No gate can confirm this patch. `C4-verify` exited 77 because the patch ships no test (`gate-logs/C4-verify.log`), and the T3 pass (8463 passed, 2 skipped) shows only that no code broke, not that the prose at `.oss-scanner/threat_model.md:92-105`, `:112-122`, `:253-285` and `:520-523` is true. The brief's claim-to-test table is in `build-notes.md`, which is withheld from this review, so I have not checked that it exists or is correct. Someone has to read it at sign-off.

## 7. Proven / not proven
- Proven by which oracle: gates overall = unverifiable (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- File a bug: teacher client accepts a negative HTTP chunk size, so one read can exceed its byte limit by up to a read buffer (`src/nl_shell/teacher_client.py:639`); then add the issue number to the threat model entry.
- File a bug: teacher client shows an over-limit `Content-Length` uncut in the error, up to about 4,300 digits (`src/nl_shell/teacher_client.py:616-620`); the module docstring says this can't happen.
