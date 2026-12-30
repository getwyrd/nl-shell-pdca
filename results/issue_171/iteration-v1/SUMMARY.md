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

Issue #171 asks the threat model to describe what the local model client and dev teacher can receive, expose on the terminal, and keep the REPL waiting for.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the path history rules out duplicate or rejected work — the scope is testable by comparison, and the brief records merged history and closed PR #227, but the supplied repository has one base commit and no PR history (`brief.md:7-8`, `brief.md:19`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, item 11 described only plaintext and the document omitted certificate checks, the byte cap and HTTP redirects despite the existing client behavior (`patch.diff:30-32`, `src/nl_shell/teacher_client.py:444-449`, `src/nl_shell/teacher_client.py:604-622`). |
| C3 Change | PASS | The restored diff matches the bundle exactly and stays within the threat model. The two open limits sit beside the guarantees they qualify, leaving reporting rules and severity unchanged (`.oss-scanner/threat_model.md:260-275`, `brief.md:14`). |
| C4 Verification (red→green) | NEEDS-HUMAN | Decide whether the source comparison and required claim-to-test table substantiate the prose — the docs-only gate exited 77, and the table is withheld from this review (`gate-logs/C4-verify.log:7-10`, `brief.md:7-8`). |
| C5 Causal adequacy | PASS | Reviewers can now trace which caller exposes server errors and distinguish the shipped CLI from the session-only loop and reader, closing the missing trust-boundary description (`.oss-scanner/threat_model.md:92-104`, `src/nl_shell/cli.py:99-104`, `src/nl_shell/cli.py:119-121`, `src/nl_shell/reader.py:244-253`). |
| T1 Structure | N/A | The brief excludes code and tests, so there is no new test structure to assess (`brief.md:14-17`). |
| T2 Shape | PASS | Only the threat model changed. The path check found no security-relevant source change requiring a companion update (`patch.diff:1-4`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen patched suite reports 8,463 passed, 2 skipped and 5 warnings. I independently reran 81 passing cases, with full collection and socket tests limited by the review host (`gate-logs/T3-suite.log:129-140`, `tests/test_teacher_client.py:163`). |
| T4 Contribution | N/A | The PR description is drafted later, so publish must rerun the contribution audit. The separate host docs checks passed independently (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18-23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Remove the assurance that the server cannot tell who is asking — the absence of client credentials gives no anonymity guarantee, and identifying request text reaches the server verbatim (`.oss-scanner/threat_model.md:114-117`, `src/nl_shell/prompts.py:198-202`, `src/nl_shell/teacher_client.py:502-506`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether reviewers can use these boundaries to recognize regressions while keeping the unfinished server isolation and known lookup and short-body limits visible (`.oss-scanner/threat_model.md:251-282`, `.oss-scanner/threat_model.md:517-520`). |

### Evidence for sign-off

- **Item 11.** I built a request with the shipped Ubuntu prompt and the example “My name is Alex Example. Show my disk usage.” The final user message retained the name and request. The existing request test checks complete message delivery and the absence of an authorization header (`tests/test_teacher_client.py:229-240`). Ending the sentence after “other credential” would accurately describe that evidence.
- **Client behavior.** With in-memory HTTP responses, the client accepted a valid 65,536-byte body, rejected an oversized body after 65,537 bytes, read 800 bytes for a 500 and zero for a 307. It also accepted a complete reply eight bytes short of its declared length, consistent with #175 (`src/nl_shell/teacher_client.py:604-647`). A 200-character excerpt expanded to 203 characters after escaping (`src/nl_shell/teacher_client.py:140-147`).
- **Rerun limits.** Full local collection stopped at the missing `bashwalker` import (`src/nl_shell/gate/rules.py:16`). The sandbox denied socket creation before the redirect test could start either server (`tests/test_teacher_client.py:296-310`). The focused rerun covered reader errors, late answers and stalled lookups (`tests/test_reader.py:178-187`, `tests/test_teacher_client.py:419-435`, `tests/test_teacher_client.py:632-644`). The host docs rerun passed six tests and immutability, with zero broken links across 94 links and zero problems across 30 ADRs.

<!-- pdca:leaf-complete -->

### Advisory — adversary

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

### Advisory — security-review

Attacker-reachable inputs touched: none.

No attacker-reachable input touched — the diff changes only `.oss-scanner/threat_model.md`; it does not change how server responses or other untrusted inputs are handled. No finding.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm the path history rules out duplicate or rejected work — the scope is testable by comparison, and the brief records merged history and closed PR #227, but the supplied repository has one base commit and no PR history (`brief.md:7-8`, `brief.md:19`).
- [ ] C4 Verification (red→green) — Decide whether the source comparison and required claim-to-test table substantiate the prose — the docs-only gate exited 77, and the table is withheld from this review (`gate-logs/C4-verify.log:7-10`, `brief.md:7-8`).
- [ ] T5 Judgment — Remove the assurance that the server cannot tell who is asking — the absence of client credentials gives no anonymity guarantee, and identifying request text reaches the server verbatim (`.oss-scanner/threat_model.md:114-117`, `src/nl_shell/prompts.py:198-202`, `src/nl_shell/teacher_client.py:502-506`).
- [ ] Validation — fitness-to-purpose — Decide whether reviewers can use these boundaries to recognize regressions while keeping the unfinished server isolation and known lookup and short-body limits visible (`.oss-scanner/threat_model.md:251-282`, `.oss-scanner/threat_model.md:517-520`).
- [ ] `.oss-scanner/threat_model.md:117-118` says the state block "is empty until a command has run and then holds only the last exit status". That is false for the first request of every `@@` loop. `src/nl_shell/repl.py:484` starts each loop with `state = ""` and never reads `self._status`. Only later steps get a status (`src/nl_shell/repl.py:531`). **Failing case:** run a command, then start a new `@@ goal`; the first request carries an empty state block. `tests/test_agent_loop.py:198` pins this: after earlier runs, the new goal sends `"State=\nRequest=new goal"`. The sentence comes from brief point 3, but the brief also says the code decides. Fix: limit the sentence to the proposal path, or add that each `@@` loop starts empty.
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix (pytest) unverifiable — patch ships no test (changed: .oss-scanner/threat_model.md)
- [ ] Qualify “The state block goes to that endpoint” (`brief.md:30`). The shipped CLI starts without a session (`src/nl_shell/cli.py:99-104,119-121`). Proposal requests include the user’s request but leave state empty until a command runs, then include only its exit status (`src/nl_shell/repl.py:367-392`, `tests/test_turn_pipeline.py:346-351`). Distinguish that from the richer design at `.oss-scanner/threat_model.md:22-25`.
- [ ] Separate callers in point 2 (`brief.md:29`). The proposal REPL displays backend errors, the reader discards their text (`src/nl_shell/repl.py:395-400`, `tests/test_reader.py:178-187`), and the session-dependent agent loop accepts a distinct stop verdict (`src/nl_shell/repl.py:422-423,496-501`). Scope the terminal claim to the REPL and distinguish the other interfaces from shipped CLI behavior.
- [ ] Correct the units in points 4–5 (`brief.md:34-35`). The reason and body each get 200 characters before escaping and can appear together. The default 64 KiB limits accepted bodies, with one extra byte read to detect overflow (`src/nl_shell/teacher_client.py:140-147,606-621,634-645`). Specify these bounds separately so reviewers can verify them.
- [ ] The negative baseline at `brief.md:8` already fails. “redirect is” occurs in shell redirection rules at `.oss-scanner/threat_model.md:263,267,421`. Compare item 11 against the HTTP 3xx refusal at `src/nl_shell/teacher_client.py:607-610` and `tests/test_teacher_client.py:296-310` instead.
- [ ] Placing #174 and #175 under “Known gaps” (`brief.md:40-43`) also tells reviewers “do not report these on their own” (`.oss-scanner/threat_model.md:491`). Issue #171 asks to name “inputs and must-hold properties as built” (`notes.json`). Document the limitations beside the deadline and body limits unless the maintainer also intends to change reporting guidance.

## 7. Proven / not proven
- Proven by which oracle: gates overall = unverifiable (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C4 Verification (red→green) — Decide whether the source comparison and required claim-to-test table substantiate the prose — the docs-only gate exited 77, and the table is withheld from this review (`gate-logs/C4-verify.log:7-10`, `brief.md:7-8`).; T5 Judgment — Remove the assurance that the server cannot tell who is asking — the absence of client credentials gives no anonymity guarantee, and identifying request text reaches the server verbatim (`.oss-scanner/threat_model.md:114-117`, `src/nl_shell/prompts.py:198-202`, `src/nl_shell/teacher_client.py:502-506`).; `.oss-scanner/threat_model.md:117-118` says the state block "is empty until a command has run and then holds only the last exit status". That is false for the first request of every `@@` loop. `src/nl_shell/repl.py:484` starts each loop with `state = ""` and never reads `self._status`. Only later steps get a status (`src/nl_shell/repl.py:531`). **Failing case:** run a command, then start a new `@@ goal`; the first request carries an empty state block. `tests/test_agent_loop.py:198` pins this: after earlier runs, the new goal sends `"State=\nRequest=new goal"`. The sentence comes from brief point 3, but the brief also says the code decides. Fix: limit the sentence to the proposal path, or add that each `@@` loop starts empty.. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
