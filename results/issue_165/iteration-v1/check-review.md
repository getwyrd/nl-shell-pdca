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
