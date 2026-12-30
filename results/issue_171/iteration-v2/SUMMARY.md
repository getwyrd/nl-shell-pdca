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

Issue #171 updates the threat model so reviewers can assess what the model client sends, how server replies reach the terminal, and which transport and resource limits apply today.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The ten claims have observable counterparts in the client and its callers. The brief records path-specific merged history and the closed, unmerged work, including #227’s workflow-only scope (`brief.md:19`, `brief.md:28-54`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, item 11 described only plaintext and the model omitted certificate checks, the body cap and HTTP redirect refusal despite all three being active (`patch.diff:32-33`, `src/nl_shell/teacher_client.py:444-449`, `src/nl_shell/teacher_client.py:607-621`). |
| C3 Change | PASS | The restored diff matches the bundle exactly. Only the threat model changes, and #175 and #174 remain beside the limits they qualify, leaving reviewer exclusions intact (`.oss-scanner/threat_model.md:269-277`, `.oss-scanner/threat_model.md:546`). |
| C4 Verification (red→green) | NEEDS-HUMAN | Decide whether the claim-by-claim source and test references in the withheld build notes support sign-off. The comparison reproduced the documentation gap, but exit 77 means no test establishes the prose’s accuracy (`brief.md:7-8`, `gate-logs/C4-verify.log:7-10`). |
| C5 Causal adequacy | PASS | Reviewers can now distinguish server text displayed to users from parsed model output and discarded reader errors, and see that socket permissions are still a design goal (`.oss-scanner/threat_model.md:92-105`, `.oss-scanner/threat_model.md:520-523`, `src/nl_shell/repl.py:395-400`, `src/nl_shell/reader.py:248-253`). |
| T1 Structure | N/A | This change introduces no tests. The brief explicitly excludes a test that would pass on keywords alone (`brief.md:8`, `brief.md:14-17`). |
| T2 Shape | PASS | The file list agrees with the scanner’s finding that no security-relevant source path changed. This check covers path selection only (`patch.diff:1`, `gate-logs/T2-threat-model.log:7-10`). |
| T3 Runtime | PASS | The frozen patched suite recorded 8,463 passes, 2 skips and 5 warnings. I reran 86 tests successfully. Missing `bashwalker` and sandbox socket restrictions prevented a full local repeat (`gate-logs/T3-suite.log:129-140`, `pyproject.toml:20`). |
| T4 Contribution | N/A | The PR description is drafted later, so publish must rerun the contribution audit. The separate host docs checks passed independently, including six checker tests, immutability, 94 links and 30 ADRs (`gate-logs/T4-contribution.log:8-10`, `gate-logs/host-docs.log:18-23`). |
| T5 Judgment | PASS | The revised disclosure makes no anonymity promise and distinguishes prior proposal status from a fresh agent goal. The transmitted messages and the reset test support both corrections (`.oss-scanner/threat_model.md:115-122`, `src/nl_shell/teacher_client.py:502-506`, `tests/test_agent_loop.py:194-198`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether reviewers can use this wording to recognize a regression while still reporting the outstanding short-body and resolver-thread issues. Both exceptions occurred in local checks (`.oss-scanner/threat_model.md:253-285`, `brief.md:43-48`). |

### Independent checks

- The disposable target contained one base commit. The prior-art record comes from `brief.md:19`. The base itself confirmed that the earlier Ctrl-C entry covered cancellation but left out the other client guarantees. After stash pop, `git diff --check` passed and the diff matched `patch.diff` byte for byte.
- Using in-memory HTTP responses, I saw a valid 65,536-byte body accepted, an undeclared oversized response rejected after 65,537 bytes, a 500 response read up to 800 bytes, and a 307 refused before any body read. Two separately escaped excerpts produced a 432-character error without a line break (`src/nl_shell/teacher_client.py:140-147`, `src/nl_shell/teacher_client.py:604-647`).
- A valid completion two bytes shorter than its declared length was accepted. With a deliberately delayed resolver, two calls timed out while both workers remained waiting. I released and joined both workers. These checks reproduce the documented limits of the guarantees (`src/nl_shell/teacher_client.py:454-456`, `src/nl_shell/teacher_client.py:538-550`, `src/nl_shell/teacher_client.py:639-641`).
- Endpoint selection refused a configured loopback URL without the flag. Unset, empty and relative runtime directories all produced `ServerNotRunning`. The shipped CLI supplies no execution authority, and the agent loop initializes its own state on each goal (`src/nl_shell/teacher_client.py:197-199`, `src/nl_shell/teacher_client.py:230-236`, `src/nl_shell/cli.py:119-121`, `src/nl_shell/repl.py:483-493`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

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

### Advisory — security-review

Attacker-reachable inputs touched: none.

No attacker-reachable input touched: the diff changes only `.oss-scanner/threat_model.md` and does not change how server responses, model output, or other untrusted input is handled. No finding.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C4 Verification (red→green) — Decide whether the claim-by-claim source and test references in the withheld build notes support sign-off. The comparison reproduced the documentation gap, but exit 77 means no test establishes the prose’s accuracy (`brief.md:7-8`, `gate-logs/C4-verify.log:7-10`).
- [ ] Validation — fitness-to-purpose — Decide whether reviewers can use this wording to recognize a regression while still reporting the outstanding short-body and resolver-thread issues. Both exceptions occurred in local checks (`.oss-scanner/threat_model.md:253-285`, `brief.md:43-48`).
- [ ] `.oss-scanner/threat_model.md:264-265` says "a larger declared length is refused before the body is read". The code does not always do that. The check at `src/nl_shell/teacher_client.py:616` tests `response.length`, which `http.client` sets to `None` in two cases where the server did declare an over-limit length. I ran both against the real `TeacherClient`:
- [ ] No gate can confirm this patch. `C4-verify` exited 77 because the patch ships no test (`gate-logs/C4-verify.log`), and the T3 pass (8463 passed, 2 skipped) shows only that no code broke, not that the prose at `.oss-scanner/threat_model.md:92-105`, `:112-122`, `:253-285` and `:520-523` is true. The brief's claim-to-test table is in `build-notes.md`, which is withheld from this review, so I have not checked that it exists or is correct. Someone has to read it at sign-off.
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix (pytest) unverifiable — patch ships no test (changed: .oss-scanner/threat_model.md)
- [ ] Qualify “The state block goes to that endpoint” (`brief.md:30`). The shipped CLI starts without a session (`src/nl_shell/cli.py:99-104,119-121`). Proposal requests include the user’s request but leave state empty until a command runs, then include only its exit status (`src/nl_shell/repl.py:367-392`, `tests/test_turn_pipeline.py:346-351`). Distinguish that from the richer design at `.oss-scanner/threat_model.md:22-25`.
- [ ] Separate callers in point 2 (`brief.md:29`). The proposal REPL displays backend errors, the reader discards their text (`src/nl_shell/repl.py:395-400`, `tests/test_reader.py:178-187`), and the session-dependent agent loop accepts a distinct stop verdict (`src/nl_shell/repl.py:422-423,496-501`). Scope the terminal claim to the REPL and distinguish the other interfaces from shipped CLI behavior.
- [ ] Correct the units in points 4–5 (`brief.md:34-35`). The reason and body each get 200 characters before escaping and can appear together. The default 64 KiB limits accepted bodies, with one extra byte read to detect overflow (`src/nl_shell/teacher_client.py:140-147,606-621,634-645`). Specify these bounds separately so reviewers can verify them.
- [ ] The negative baseline at `brief.md:8` already fails. “redirect is” occurs in shell redirection rules at `.oss-scanner/threat_model.md:263,267,421`. Compare item 11 against the HTTP 3xx refusal at `src/nl_shell/teacher_client.py:607-610` and `tests/test_teacher_client.py:296-310` instead.
- [ ] Placing #174 and #175 under “Known gaps” (`brief.md:40-43`) also tells reviewers “do not report these on their own” (`.oss-scanner/threat_model.md:491`). Issue #171 asks to name “inputs and must-hold properties as built” (`notes.json`). Document the limitations beside the deadline and body limits unless the maintainer also intends to change reporting guidance.
- [ ] C1 Spec — Confirm the path history rules out duplicate or rejected work — the scope is testable by comparison, and the brief records merged history and closed PR #227, but the supplied repository has one base commit and no PR history (`brief.md:7-8`, `brief.md:19`).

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C4 Verification (red→green) — Decide whether the claim-by-claim source and test references in the withheld build notes support sign-off. The comparison reproduced the documentation gap, but exit 77 means no test establishes the prose’s accuracy (`brief.md:7-8`, `gate-logs/C4-verify.log:7-10`).; `.oss-scanner/threat_model.md:264-265` says "a larger declared length is refused before the body is read". The code does not always do that. The check at `src/nl_shell/teacher_client.py:616` tests `response.length`, which `http.client` sets to `None` in two cases where the server did declare an over-limit length. I ran both against the real `TeacherClient`:. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
