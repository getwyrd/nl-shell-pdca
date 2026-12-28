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
