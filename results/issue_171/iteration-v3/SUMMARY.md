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

Issue #171 asks the threat model to describe what the teacher client sends, how it chooses an endpoint, and how it limits server responses and terminal output.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the recorded prior-art check is sufficient to rule out duplicate or rejected work. The brief covers merged history by affected path and closed PR #227, but the supplied Git history contains only the synthetic base (`brief.md:14-19`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, item 11 described only plaintext and the model omitted certificate checks, the byte cap and HTTP redirects despite the client's existing protections (base `.oss-scanner/threat_model.md:100-102`, `src/nl_shell/teacher_client.py:20-35`). |
| C3 Change | PASS | The restored diff matched the bundle byte for byte. Only the threat model changed, and the known gaps and severity guidance remained unchanged (`patch.diff:1-5`, `.oss-scanner/threat_model.md:548,689`). |
| C4 Verification (red→green) | NEEDS-HUMAN | Decide whether the claim-by-claim source and test table supports sign-off after the wording correction. The table is withheld here, and the docs-only gate exited 77 because there is no executable regression test for the prose (`brief.md:7-8`, `gate-logs/C4-verify.log:7-10`). |
| C5 Causal adequacy | PASS | Reviewers can now distinguish actual endpoint selection and error exposure from planned socket isolation. The documentation gap is addressed directly without a runtime guard (`.oss-scanner/threat_model.md:92-105,283-287,522-525`, `src/nl_shell/teacher_client.py:229-236,423-428`). |
| T1 Structure | PASS | The two input paths are in items 8 and 11. The limits tracked by #175 and #174 sit beside the relevant guarantees, so neither issue becomes exempt from review (`.oss-scanner/threat_model.md:92-122,263-279,548`). |
| T2 Shape | PASS | The only changed path is the threat model itself. The scanner found no security-relevant source change requiring a companion update (`patch.diff:1`, `gate-logs/T2-threat-model.log:7-10`). |
| T3 Runtime | PASS | The frozen suite recorded 8,463 passes, two skips and five warnings. Locally 86 selected tests passed. Missing `bashwalker` blocked full collection and sandbox permissions blocked socket fixtures (`gate-logs/T3-suite.log:129-140`, `tests/test_teacher_client.py:160-163`). |
| T4 Contribution | N/A | The PR description is drafted after Check and the substantive contribution audit runs at publish. The separate host docs checks passed independently (`gate-logs/T4-contribution.log:8-10`, `gate-logs/host-docs.log:18-23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Qualify #175 so reviewers do not treat complete JSON alone as sufficient for acceptance. A short HTTP 200 body containing `{}` raised `BadResponse`, and an otherwise valid completion with a recognized length above the cap raised `ResponseTooLarge` (`.oss-scanner/threat_model.md:271-272`, `src/nl_shell/teacher_client.py:616-622,650-662`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the distinction between the shipped CLI, the session-dependent agent and the unwired reader gives reviewers enough context to judge what users disclose and what reaches their terminals (`.oss-scanner/threat_model.md:99-122`, `src/nl_shell/cli.py:99-104,119-121`). |

### Evidence for sign-off

- **Short responses.** I passed in-memory HTTP responses through Python's `HTTPResponse` and the target's `TeacherClient._content`. A valid completion returned `ok` when its declared length exceeded the received bytes by ten. With the same body and a declared length of 65,537, the client refused it before reading any body bytes. With `{}` and a declared length of 40, it rejected the missing content field. The existing schema test covers this last distinction (`tests/test_teacher_client.py:324-348`). Suggested wording for #175 is “A truncated 200 response can still be accepted if it passes the size checks and the bytes received form a valid chat completion.”
- **Read limits.** The same in-memory check accepted exactly 65,536 bytes, refused a longer body after 65,537 bytes, took 800 body bytes for a 500 and zero for a 307. The existing redirect test also checks that the second server receives no request (`src/nl_shell/teacher_client.py:604-647`, `tests/test_teacher_client.py:296-310`). These checks exercised response processing only.
- **Earlier findings.** The text no longer promises anonymity or universal early rejection based on a declared length. It distinguishes prior proposal status from the empty first request of every new agent loop (`.oss-scanner/threat_model.md:115-122,259-270`, `tests/test_turn_pipeline.py:346-351`, `tests/test_agent_loop.py:194-198`).
- **Docs checks.** All six checker tests passed, immutability passed, 94 links had no breaks and the index of 30 ADRs had no problems. The rerun matched `gate-logs/host-docs.log:18-23`.
<!-- pdca:leaf-complete -->

### Advisory — adversary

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

### Advisory — security-review

none

No attacker-reachable input touched. The diff changes only `.oss-scanner/threat_model.md`: it documents model-server responses and endpoint selection, but changes no code that receives, displays, or acts on those inputs. Checked all four diff hunks; no security finding.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm the recorded prior-art check is sufficient to rule out duplicate or rejected work. The brief covers merged history by affected path and closed PR #227, but the supplied Git history contains only the synthetic base (`brief.md:14-19`).
- [ ] C4 Verification (red→green) — Decide whether the claim-by-claim source and test table supports sign-off after the wording correction. The table is withheld here, and the docs-only gate exited 77 because there is no executable regression test for the prose (`brief.md:7-8`, `gate-logs/C4-verify.log:7-10`).
- [ ] T5 Judgment — Qualify #175 so reviewers do not treat complete JSON alone as sufficient for acceptance. A short HTTP 200 body containing `{}` raised `BadResponse`, and an otherwise valid completion with a recognized length above the cap raised `ResponseTooLarge` (`.oss-scanner/threat_model.md:271-272`, `src/nl_shell/teacher_client.py:616-622,650-662`).
- [ ] Validation — fitness-to-purpose — Decide whether the distinction between the shipped CLI, the session-dependent agent and the unwired reader gives reviewers enough context to judge what users disclose and what reaches their terminals (`.oss-scanner/threat_model.md:99-122`, `src/nl_shell/cli.py:99-104,119-121`).
- [ ] `.oss-scanner/threat_model.md:263-270` gives exact byte limits that a hostile server can exceed. It says the client "takes at most one byte more, to notice that, whatever length the server declares", and takes "up to 800 bytes" of an error body. **Failing case:** a chunked answer with a negative chunk size. `http.client` parses the size line with `int(line, 16)`, so `-1` is accepted, and `read1(n)` then returns whatever is buffered instead of at most `n` bytes. `_read` (`src/nl_shell/teacher_client.py:628-645`) appends the chunk without checking its length. I ran the real `TeacherClient` over loopback TCP on Python 3.14.4 and counted what `response.read1` returned:
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix (pytest) unverifiable — patch ships no test (changed: .oss-scanner/threat_model.md)
- [ ] Qualify “The state block goes to that endpoint” (`brief.md:30`). The shipped CLI starts without a session (`src/nl_shell/cli.py:99-104,119-121`). Proposal requests include the user’s request but leave state empty until a command runs, then include only its exit status (`src/nl_shell/repl.py:367-392`, `tests/test_turn_pipeline.py:346-351`). Distinguish that from the richer design at `.oss-scanner/threat_model.md:22-25`.
- [ ] Separate callers in point 2 (`brief.md:29`). The proposal REPL displays backend errors, the reader discards their text (`src/nl_shell/repl.py:395-400`, `tests/test_reader.py:178-187`), and the session-dependent agent loop accepts a distinct stop verdict (`src/nl_shell/repl.py:422-423,496-501`). Scope the terminal claim to the REPL and distinguish the other interfaces from shipped CLI behavior.
- [ ] Correct the units in points 4–5 (`brief.md:34-35`). The reason and body each get 200 characters before escaping and can appear together. The default 64 KiB limits accepted bodies, with one extra byte read to detect overflow (`src/nl_shell/teacher_client.py:140-147,606-621,634-645`). Specify these bounds separately so reviewers can verify them.
- [ ] The negative baseline at `brief.md:8` already fails. “redirect is” occurs in shell redirection rules at `.oss-scanner/threat_model.md:263,267,421`. Compare item 11 against the HTTP 3xx refusal at `src/nl_shell/teacher_client.py:607-610` and `tests/test_teacher_client.py:296-310` instead.
- [ ] Placing #174 and #175 under “Known gaps” (`brief.md:40-43`) also tells reviewers “do not report these on their own” (`.oss-scanner/threat_model.md:491`). Issue #171 asks to name “inputs and must-hold properties as built” (`notes.json`). Document the limitations beside the deadline and body limits unless the maintainer also intends to change reporting guidance.
- [ ] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] C1 Spec — Confirm the path history rules out duplicate or rejected work — the scope is testable by comparison, and the brief records merged history and closed PR #227, but the supplied repository has one base commit and no PR history (`brief.md:7-8`, `brief.md:19`).
- [ ] No gate can confirm this patch. `C4-verify` exited 77 because the patch ships no test (`gate-logs/C4-verify.log`), and the T3 pass (8463 passed, 2 skipped) shows only that no code broke, not that the prose at `.oss-scanner/threat_model.md:92-105`, `:112-122`, `:253-285` and `:520-523` is true. The brief's claim-to-test table is in `build-notes.md`, which is withheld from this review, so I have not checked that it exists or is correct. Someone has to read it at sign-off.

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
- Iteration delta (if iterating): Keep the iteration 3 patch and its claim table. Correct two statements in the "A model server can't make the client take an unlimited body" entry of `.oss-scanner/threat_model.md`; change no code or tests. 1. The byte limits ("at most one byte more ... whatever length the server declares", and "up to 800 bytes" of an error body) are false for a hostile server. `http.client` accepts a negative chunk size, and `read1(n)` then returns whatever is buffered: `read1(800)` on a 500 with chunk size `-1` returned 131,022 bytes, and `read1(1)` after 65,536 body bytes returned 65,476 (Python 3.14.4). Say that the limits hold for well-formed framing, and that a negative chunk size can make one read return up to a read buffer more. Still true, and worth keeping: an oversized 200 body is refused, and error text is cut to 200 characters. Add the case to the claim table in `build-notes.md`. The code defect gets its own issue. 2. The #175 limit is too broad: complete JSON alone is not enough. A short `{}` body is refused as `BadResponse`, and a recognized declared length over the cap as `ResponseTooLarge`. Suggested wording: "A truncated 200 response can still be accepted if it passes the size checks and the bytes received form a valid chat completion (#175)."
- By / date: Eduard Ralph / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- File an issue: a negative chunk size in a chunked answer gets past the teacher client's per-read limit (`read1(800)` returned 131,022 bytes; `src/nl_shell/teacher_client.py`, `_read`).
- File an issue: the teacher client shows an oversized `Content-Length` uncut in the error text, up to about 4,300 digits (`src/nl_shell/teacher_client.py:616-620`).
