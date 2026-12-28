Issue #172 requires nl-shell to refuse Bash before startup or restart when it cannot confirm that TIOCSTI is off, while preserving recovery and close behavior.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Zero launches on refusal is observable even if Bash would immediately exit. The brief also distinguishes an open refusal from a closed session (`brief.md:7`, `docs/design/specs/pty-protocol/v1.md:419–424`). |
| C2 Reproduction (red pre-fix) | PASS | With only production code stashed, I observed one unwanted launch for both enabled and missing settings and a second launch on restart (`tests/test_session.py:1384`, `tests/test_session.py:1408`, `gate-logs/C4-verify.log:115–119`). |
| C3 Change | PASS | The five changed files match the agreed lifecycle, tests and documentation scope, including the carried-forward threat model correction (`brief.md:15`, `brief.md:45`, `.oss-scanner/threat_model.md:35–38`). |
| C4 Verification (red→green) | PASS | Restoring the fix turned 3 failures and 2 passes into 5 passes locally. The frozen run shows those same three failures before the fix and 188 passes after it (`gate-logs/C4-verify.log:24–26`, `gate-logs/C4-verify.log:115–120`). |
| C5 Causal adequacy | PASS | No waiting Bash can receive input on refusal. I confirmed the old PID was gone when restart read the setting. Both paths stop before PTY creation on failure (`src/nl_shell/session.py:682`, `src/nl_shell/session.py:692–695`, `src/nl_shell/session.py:728–747`). |
| T1 Structure | PASS | A refused session retains its reason without granting execution authority. Even after two closes, callers get the ordinary closed-session errors for both calls (`src/nl_shell/repl.py:246–250`, `src/nl_shell/session.py:996–1005`, `tests/test_session.py:1365–1371`). |
| T2 Shape | PASS | The threat model now covers failure before launch and the limit on detecting later changes, consistent with the protocol and glossary (`.oss-scanner/threat_model.md:173–178`, `docs/design/specs/pty-protocol/v1.md:443–449`, `docs/design/architecture/10-quality-risks-glossary.md:71`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | All 188 session tests passed locally. Local full-suite collection lacked `bashwalker` (`pyproject.toml:20`). The frozen full run reports 7,800 passed, 2 skipped and 5 warnings (`gate-logs/T3-suite.log:120–131`). |
| T4 Contribution | N/A | The PR description is drafted after Check, so the mandatory contribution audit runs at publish (`gate-logs/T4-contribution.log:10`). The separate docs checks passed on rerun (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the recorded prior-art disposition still applies upstream — the plan cites #141 and the #154 deferral for `src/nl_shell/session.py`, but path history here contains only a synthetic base with no PR refs to corroborate merged or rejected work (`brief.md:20`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether refusing all commands until a safe restart meets the intended experience on hosts with a missing or unreadable setting — the REPL explanation and restart offer are scoped to #121 (`brief.md:15`, `docs/design/specs/pty-protocol/v1.md:440–445`). |

**Runtime evidence**

I used real Bash and ptyprocess 0.7.0. The host reported `legacy_tiocsti=0` and `ptrace_scope=1`, and the child’s `/proc/<pid>/syscall` was readable. Temporary settings exercised the unsafe and missing cases without changing the kernel. These tests reached the unwanted spawn on the old code (`tests/test_session.py:1324–1328`). I also observed refusal for empty, malformed and unreadable inputs followed by successful command execution after restoring the safe path (`src/nl_shell/session.py:1410–1426`).

<!-- pdca:leaf-complete -->
