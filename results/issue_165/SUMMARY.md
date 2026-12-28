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
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/pty-protocol/v1.md src/nl_shell/render.p
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Issue #165 asks that a redirected shell file descriptor’s target remain identifiable in a single-line degrade reason without exposing terminal controls or hidden characters.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The criterion distinguishes escaping from deletion, requires a readable ordinary name and covers all three public forms of the reason while keeping REPL behavior out of scope (`brief.md:7`, `brief.md:15`, `docs/design/specs/pty-protocol/v1.md:424-431`). |
| C2 Reproduction (red pre-fix) | PASS | With only the production changes stashed, real Bash exposed all six unsafe inputs and left a literal escape ambiguous. Only the plain name passed (`tests/test_session.py:1140-1149`, `gate-logs/C4-verify.log:109`, `gate-logs/C4-verify.log:186-194`). |
| C3 Change | PASS | The changed descriptor still triggers `outside-check` even if reading its target fails. Other messages retain the renderer’s default behavior (`src/nl_shell/session.py:1348-1365`, `src/nl_shell/render.py:172-187`). |
| C4 Verification (red→green) | PASS | After stash pop all eight cases passed locally, including the code and exact visible name on all three surfaces. The frozen session run went from 7 failures out of 185 to 185 passes (`tests/test_session.py:1052-1063`, `tests/test_session.py:1153-1165`, `gate-logs/C4-verify.log:24-26`, `gate-logs/C4-verify.log:193-195`). |
| C5 Causal adequacy | PASS | Escaping the full target before the first reason is stored protects both the session and the exception even when a caller prints either directly (`src/nl_shell/session.py:1355-1363`, `src/nl_shell/pty_protocol.py:174-178`, `src/nl_shell/session.py:423-424`, `src/nl_shell/session.py:826-827`). |
| T1 Structure | PASS | A single character policy keeps hidden characters and excess combining marks consistent across displays. The existing session fixture exercises real redirects in isolated directories (`src/nl_shell/render.py:178-189`, `tests/test_session.py:59-75`). |
| T2 Shape | PASS | The threat model explains why this message needs stricter escaping, and the protocol and architecture agree on the PTY session’s responsibility (`.oss-scanner/threat_model.md:173-176`, `docs/design/specs/pty-protocol/v1.md:429-431`, `docs/design/architecture/05-building-block-view.md:57`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen suite recorded 7,797 passes, 2 skips and 5 warnings. All eight new cases and three existing descriptor refusal cases passed independently. Missing local `bashwalker` prevented a full rerun (`gate-logs/T3-suite.log:120-131`, `tests/test_session.py:1121-1136`, `src/nl_shell/gate/rules.py:16`). |
| T4 Contribution | N/A | The PR description is drafted after Check, so the mandatory publish gate owns the contribution audit. The separate host documentation checks passed on rerun (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18-23`). |
| T5 Judgment | NEEDS-HUMAN | Confirm whether prior merged or rejected work on `src/nl_shell/render.py:172` constrains the shared API change — the path review records #141 and no closed unmerged PRs for `session.py` only (`brief.md:20`). The supplied history contains one base commit and no PR refs. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the visible escapes give callers enough information to identify the redirected file — the API distinguishes a literal backslash from a control character, while the REPL still shows only a generic failure (`tests/test_session.py:1141-1149`, `src/nl_shell/repl.py:360-363`). |

### Independent checks

- The target diff matched `patch.diff` byte for byte before and after the stash cycle. The PTY runs used Bash 5.3.9, ptyprocess 0.7.0 and the real Linux proc filesystem with `legacy_tiocsti=0` and `ptrace_scope=1`. No dependency from `brief.md:17` needed a substitute.
- I compared the base and patched renderers across all 1,114,112 Unicode code points in chunks with both backslash settings. Default output matched throughout. Enabling single-line output changed only LF and TAB to `\x0a` and `\x09` (`src/nl_shell/render.py:172-189`).
- All six documentation checker tests passed, immutability passed, 94 relative links resolved and the index covered 30 ADRs without errors (`gate-logs/host-docs.log:18-23`).
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review (advisory): issue 165

**No findings. I tried to refute the evidence, the fix and the gate verdict, and could not.**

- **Red→green evidence: holds.** I re-ran the redirected-fd tests in a scratch copy. With the patch, 11 passed. With `src/nl_shell/session.py` and `src/nl_shell/render.py` reverted, 7 failed and 4 passed. The same seven cases fail in `gate-logs/C4-verify.log`: osc52, newline, tab, bidi, braille-blank, raw-byte and typed-escape. Each failure I could read is the test's own assertion on the raw reason, not an import or setup error. `plain` passes both ways, as a regression guard should.
- **Production path: exercised.** `tests/test_session.py:1154` drives a real bash through `Session` and reads the public `degraded_reason`, `reason` and `str(exception)`. Nothing is mocked. Its check for raw characters covers C0, DEL, C1 and surrogates separately from `render.is_hidden`, so it does not rely only on the code under test. It also requires the exact escaped name, so dropping a character would fail.
- **Character coverage: no gap found.** I ran every code point (U+0000 to U+10FFFF) through `render.escape(..., backslash=True, one_line=True)`, the call at `src/nl_shell/session.py:1359`. No output held a hidden character, LF or TAB, and no two inputs gave the same output.
- **Inputs the tests do not cover: all safe.** In real sessions I tried a hostile name on fd 1, a hostile directory name, a deleted target (`(deleted)` suffix), four combining marks in a row, CR with U+2028, raw `0x9b` next to encoded U+009B, and a pipe target. Each degraded with `outside-check`, with no hidden character, LF or TAB in the message.
- **Other callers: unchanged.** `one_line` defaults to `False` (`src/nl_shell/render.py:172`), so existing `escape` callers and `command_rows` keep LF and TAB as before. `gate-logs/T3-suite.log` shows the whole suite green (7797 passed, 2 skipped); I did not re-run it.
- **Docs: match the code.** The rule at `docs/design/specs/pty-protocol/v1.md:428-431` and the text at `.oss-scanner/threat_model.md:173-176` describe what the code does. The round 1 request for an architecture update is met at `docs/design/architecture/05-building-block-view.md:57`.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: file and directory names exposed as changed shell-fd targets; untrusted model proposals or session state can cause those redirections.

No finding. The fd target reaches `Session._fds_match` (`src/nl_shell/session.py:1355-1362`); checked the new escaping of controls, hidden characters, excess combining marks, LF, TAB, and backslashes, plus the real-session tests for hostile names and all three reason surfaces (`tests/test_session.py:1139-1165`). The patch's test covers attacker-reachable names, and the frozen C4 evidence reports it red before the fix and green afterward.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Confirm whether prior merged or rejected work on `src/nl_shell/render.py:172` constrains the shared API change — the path review records #141 and no closed unmerged PRs for `session.py` only (`brief.md:20`). The supplied history contains one base commit and no PR refs.
- [x] Validation — fitness-to-purpose — Decide whether the visible escapes give callers enough information to identify the redirected file — the API distinguishes a literal backslash from a control character, while the REPL still shows only a generic failure (`tests/test_session.py:1141-1149`, `src/nl_shell/repl.py:360-363`).
- [x] The acceptance test can pass after silently deleting characters from the filename. `brief.md:7` requires only the “ordinary part” to survive, while `notes.json` asks for the name to be “formatted with `!r` (or escaped via the render escape function)”. Require visible escapes so a name containing a newline stays distinguishable from the same name without it. Include a TAB case too. Lines 7 and 27 forbid raw TAB, but none of the inputs exercises it, and `src/nl_shell/render.py:75,114-116` exempts it from hidden characters.
- [x] Narrow the invariant in `brief.md:9` to the changed fd target. Line 15 excludes other reasons, yet line 20 claims this is the only raw interpolation. `src/nl_shell/session.py:626,1392-1405` puts the caller-supplied `tiocsti_path` directly into a reason. Only the file contents get `!r`. A path containing a newline still breaks the global promise after the fd fix.
- [x] `brief.md:23` lists M0 as settled. The triage comment says “Milestone left for the maintainer.” The supplied record shows P1 but no milestone assignment, and `sources/design/adr/0026-issue-priority-scheme.md:119-120` reserves that decision for the maintainer. Mark M0 as unconfirmed unless the planner can cite the assignment.
- [x] C1 Spec — Confirm whether prior work on the renderer, PTY spec or tests affects this scope — `brief.md:20` records merged and closed-unmerged history only for `src/nl_shell/session.py`, and the one-commit copy cannot settle the other paths.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 3 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
