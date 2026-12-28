# Result — issue 165 / escape-fd-target-in-degrade-reason

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: When a command redirects one of the shell's own fds, `Session._fds_match` puts the target's file name into the degrade reason unescaped (`src/nl_shell/session.py:1352-1361`, `f" (now {target})"`). A hostile file name carries terminal escapes into `Session.degraded_reason`, `SessionDegraded.reason` and `str(SessionDegraded)`, and from there to whatever prints them. [Issue #165](https://github.com/getwyrd/nl-shell/issues/165).
- Success criterion: In `tests/test_session.py`, a real session runs `exec 2>` onto a file whose name holds, in turn: `ESC ]52;c;QUFB BEL`; a newline; a TAB; U+202E; U+2800; and the raw byte `0xff`. Each run degrades with code `outside-check`, and for each of `session.degraded_reason`, the exception's `reason` and `str(exception)`: no character is a control character (C0 including LF and TAB, DEL, C1), a lone surrogate, or one `nl_shell.render.is_hidden` reports. Nothing is silently dropped: each of these characters shows as a visible escape in its place, so the reason for a name with a newline or TAB differs from the reason for the same name without it. The reason still names fd 2 and shows the ordinary part of the file name, and a plain name such as `plain.log` still reads as `plain.log`.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: The file name in the degrade reason for a changed shell fd. / out of scope: showing degrade reasons in the REPL (it prints none today); other reasons, including the paths the caller of `Session` passes in (`tiocsti_path`, `proc_root`), which go into reasons unescaped (`src/nl_shell/session.py:1392-1405`); `CommandResult.output`.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (7 of 185 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: unverifiable — security-relevant paths changed without a threat-model update: docs/design/specs/pty-protocol/v1.md src/nl_shell/render.
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Issue #165 asks for visible escapes in session degradation messages so a redirected file name stays readable on one line and cannot trigger terminal actions.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm whether prior work on the renderer, PTY spec or tests affects this scope — `brief.md:20` records merged and closed-unmerged history only for `src/nl_shell/session.py`, and the one-commit copy cannot settle the other paths. |
| C2 Reproduction (red pre-fix) | PASS | With production changes stashed, six real Bash redirects exposed raw characters and one left literal escape text ambiguous. Only the plain name passed (`tests/test_session.py:1163-1165`, `gate-logs/C4-verify.log:186-194`). |
| C3 Change | PASS | Existing callers retain their rendering behavior — both previous backslash settings matched the base across all 1,114,112 Unicode code points (`src/nl_shell/render.py:172-189`). |
| C4 Verification (red→green) | PASS | Restoring the fix took the real PTY regression from 1/8 to 8/8 passing with `outside-check` intact. All 185 session tests passed locally (`tests/test_session.py:1052-1063`, `gate-logs/C4-verify.log:24-26`). |
| C5 Causal adequacy | PASS | The full target is safe before the tracker stores it, so the session and both exception representations share the same single-line reason (`src/nl_shell/session.py:1355-1364`, `src/nl_shell/pty_protocol.py:174-178`, `src/nl_shell/session.py:423-424`). |
| T1 Structure | PASS | Exact expected names on all three surfaces catch deletion and ambiguous escapes, while the plain-name case protects readability (`tests/test_session.py:1140-1165`). |
| T2 Shape | NEEDS-HUMAN | Decide whether to document the single-line rule in the threat model — file names and filtered output are already covered, but LF and TAB ordinarily remain visible (`gate-logs/T2-threat-model.log:10`, `.oss-scanner/threat_model.md:69-71`, `.oss-scanner/threat_model.md:160-172`). |
| T3 Runtime | PASS | The frozen full suite reports 7,797 passed, 2 skipped and 5 warnings (`gate-logs/T3-suite.log:120-131`). Local collection stopped at the missing `bashwalker` import (`src/nl_shell/gate/rules.py:16`). |
| T4 Contribution | N/A | The PR description is drafted later and the contribution audit runs at publish (`gate-logs/T4-contribution.log:10`). I reproduced all six checker passes, immutability, 94 valid links and 30 indexed ADRs (`gate-logs/host-docs.log:18-23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Add the PTY session’s responsibility for escaping untrusted file names to `docs/design/architecture/05-building-block-view.md:57` — the new requirement at `docs/design/specs/pty-protocol/v1.md:429-431` lacks the same-PR architecture update required by `AGENTS.md:69-71`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the visible escapes preserve enough information for callers to identify the redirected file — the REPL still gives a generic failure, so this change only improves the reasons available through the session API (`brief.md:7`, `src/nl_shell/repl.py:360-363`). |

The independent run used `ptyprocess` 0.7.0 and real Bash with readable child syscall information, `legacy_tiocsti=0` and `ptrace_scope=1` (`brief.md:17`, `src/nl_shell/session.py:1390-1406`, `src/nl_shell/session.py:1293-1305`). Extra redirects of fd 1 and fd 2 preserved visible escapes for DEL, C1 and literal backslashes in the file name and LF and TAB in the parent directory.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 165

**Not refuted.** I attempted to refute the evidence, the fix and the verdict, and could not. There are no NEEDS-HUMAN findings.

## The evidence

- **Red→green reproduced.** I re-ran the fd tests in a scratch copy of the target. With `src/nl_shell/session.py` and `src/nl_shell/render.py` reverted, 7 tests fail; with the patch, all pass. This matches the 7 failures in `gate-logs/C4-verify.log`. The eighth case, `plain`, passes both ways, as it should: it is a no-regression check, not proof of the fix.
- **Production path.** `tests/test_session.py:1158` runs `exec 2>…` in a real bash session. It checks `degraded_reason`, `reason` and `str(exception)`, with nothing mocked.
- **Not a tautology.** The test uses `render.is_hidden`, but also has its own C0/DEL/C1/surrogate check and compares against hard-coded escaped names (`tests/test_session.py:1140-1165`). Silently dropping a character would fail it.

## The fix

- **Other hostile names, in a real session.** `src/nl_shell/session.py:1359` held for all of these:
  - C1 CSI (U+009B), DEL, CR and U+2028
  - four combining marks in a row
  - a name of 250 newlines
  - a name imitating the end of the message (`x)⏎(now y`); it stays on one line
  - a file deleted after the redirect, which the kernel reports with ` (deleted)` appended
- **Every code point.** I ran each one from U+0000 to U+10FFFF through `render.escape(..., backslash=True, one_line=True)` (`src/nl_shell/render.py:172`). No output held a hidden character, LF or TAB.
- **Other callers of `escape`.** `one_line` defaults to `False` (`src/nl_shell/render.py:172`, `:179`), so their output is unchanged. The T3 suite log is green; I did not re-run the full suite.

## The verdict

- **T2 is "unverifiable", not a defect.** The patch adds no input and moves no trust boundary. File names are already listed as untrusted, and "Output rendering is filtered everywhere" is already a must-hold property (`.oss-scanner/threat_model.md:69`, `:170`). I see no need for a threat-model edit; the gate leaves that decision to sign-off.
- **Other unescaped reasons are outside this diff.** The brief excludes the caller-supplied paths, such as `src/nl_shell/session.py:1395-1411`, so I do not raise them.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: file names and directory names in the changed shell fd target, controlled by a text-only attacker through files in a repository or working directory.

- No finding — `src/nl_shell/session.py:1359`: the fd target reaches the degradation reason; checked `nl_shell.render` escaping of controls, hidden characters, LF, TAB, lone surrogates and backslashes. The real-session cases at `tests/test_session.py:1140` exercise hostile names and assert all three reason forms. C4 reports the cases failed before the fix and passed afterward; T3 reports the full suite passed.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm whether prior work on the renderer, PTY spec or tests affects this scope — `brief.md:20` records merged and closed-unmerged history only for `src/nl_shell/session.py`, and the one-commit copy cannot settle the other paths.
- [ ] T2 Shape — Decide whether to document the single-line rule in the threat model — file names and filtered output are already covered, but LF and TAB ordinarily remain visible (`gate-logs/T2-threat-model.log:10`, `.oss-scanner/threat_model.md:69-71`, `.oss-scanner/threat_model.md:160-172`).
- [ ] T5 Judgment — Add the PTY session’s responsibility for escaping untrusted file names to `docs/design/architecture/05-building-block-view.md:57` — the new requirement at `docs/design/specs/pty-protocol/v1.md:429-431` lacks the same-PR architecture update required by `AGENTS.md:69-71`.
- [ ] Validation — fitness-to-purpose — Decide whether the visible escapes preserve enough information for callers to identify the redirected file — the REPL still gives a generic failure, so this change only improves the reasons available through the session API (`brief.md:7`, `src/nl_shell/repl.py:360-363`).
- [ ] T2 security-relevant change also updates the threat model unverifiable — security-relevant paths changed without a threat-model update: docs/design/specs/pty-protocol/v1.md src/nl_shell/render.
- [ ] The acceptance test can pass after silently deleting characters from the filename. `brief.md:7` requires only the “ordinary part” to survive, while `notes.json` asks for the name to be “formatted with `!r` (or escaped via the render escape function)”. Require visible escapes so a name containing a newline stays distinguishable from the same name without it. Include a TAB case too. Lines 7 and 27 forbid raw TAB, but none of the inputs exercises it, and `src/nl_shell/render.py:75,114-116` exempts it from hidden characters.
- [ ] Narrow the invariant in `brief.md:9` to the changed fd target. Line 15 excludes other reasons, yet line 20 claims this is the only raw interpolation. `src/nl_shell/session.py:626,1392-1405` puts the caller-supplied `tiocsti_path` directly into a reason. Only the file contents get `!r`. A path containing a newline still breaks the global promise after the fd fix.
- [ ] `brief.md:23` lists M0 as settled. The triage comment says “Milestone left for the maintainer.” The supplied record shows P1 but no milestone assignment, and `sources/design/adr/0026-issue-priority-scheme.md:119-120` reserves that decision for the maintainer. Mark M0 as unconfirmed unless the planner can cite the assignment.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — T2 Shape — Decide whether to document the single-line rule in the threat model — file names and filtered output are already covered, but LF and TAB ordinarily remain visible (`gate-logs/T2-threat-model.log:10`, `.oss-scanner/threat_model.md:69-71`, `.oss-scanner/threat_model.md:160-172`).; T5 Judgment — Add the PTY session’s responsibility for escaping untrusted file names to `docs/design/architecture/05-building-block-view.md:57` — the new requirement at `docs/design/specs/pty-protocol/v1.md:429-431` lacks the same-PR architecture update required by `AGENTS.md:69-71`.. Deferred, not addressed here: 4 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 3 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
