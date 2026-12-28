Issue #164 asks that a lone `0x9b` neither change alternate-screen capture nor delay main-screen text, while genuine CSI sequences still work across reads.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The criteria distinguish premature capture, lost text and delayed bytes, and preserve UTF-8 U+009B across reads (brief.md:7–9, docs/design/specs/pty-protocol/v1.md:466–474). |
| C2 Reproduction (red pre-fix) | PASS | With only production code stashed, the fake reset returned `b'LEAK'` and cleared mode 1049. All three unfinished inputs returned only `b'A'` (tests/test_session_terminal.py:250–266, gate-logs/C4-verify.log:119–120,345–383). |
| C3 Change | PASS | The four affected files stay within capture, tests and documentation. Both legacy-terminal costs are explicit and the mirror check still covers `HIDDEN8` (docs/design/specs/pty-protocol/v1.md:474–478, docs/design/architecture/08-crosscutting-concepts.md:139–143, tests/test_session_terminal.py:205–215). |
| C4 Verification (red→green) | PASS | My rerun went from 17 failures and 33 passes to 50 passes after restoring the fix. The same input kept mode 1049 and returned no bytes until the matching reset (tests/test_session_terminal.py:251–255, gate-logs/C4-verify.log:10–15,402–404). |
| C5 Causal adequacy | PASS | Both complete controls and unfinished prefixes require a valid introducer, eliminating the false transition and the delay at their source. All 63,240 additional single-split cases passed across the three modes (src/nl_shell/session_terminal.py:70–84,111–130). |
| T1 Structure | PASS | Whole and bytewise tests check mode, recovery and exact output. Per-call checks catch buffering that a final flush would conceal (tests/test_session_terminal.py:219–235,242–278). |
| T2 Shape | NEEDS-HUMAN | Decide whether to qualify the threat model’s alternate-screen claim with the UTF-8 assumption. Command output remains untrusted, but raw-C1 terminals can expose alternate-screen text to capture (.oss-scanner/threat_model.md:65–68,528–532, gate-logs/T2-threat-model.log:10). |
| T3 Runtime | PASS | The frozen suite reports 7,810 passes, two skips and five warnings. Local collection stopped at missing `bashwalker`, but the affected PTY suite ran in full (gate-logs/T3-suite.log:120–131, src/nl_shell/gate/rules.py:16, tests/test_session_terminal.py:175–216). |
| T4 Contribution | N/A | The PR description is drafted after Check and the mandatory publish gate audits both artifacts then. The separate docs rerun passed six tests, immutability, 94 links and 30 ADRs (gate-logs/T4-contribution.log:10, gate-logs/host-docs.log:18–23). |
| T5 Judgment | NEEDS-HUMAN | Confirm that reversing the deliberate raw-byte behavior from #102 is consistent with prior decisions. The brief records merged and closed work by source path, but the supplied history has one base commit and no PR refs to independently verify rejected alternatives (brief.md:20, patch.diff:24–30). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether UTF-8 is the right support boundary. A legacy terminal acting on raw CSI can add alternate-screen output to capture or leave later main-screen output missing (docs/design/specs/pty-protocol/v1.md:471–478). |

**Independent runtime evidence**

A real Bash session using ptyprocess 0.7.0 and an openpty pair mirrored `MAIN\x1b[?1049hSA\x9b?1049lLEAK\x1b[?1049lBACK\r\n` and captured only `MAINBACK\n`. The session stayed healthy and dropped no mirror bytes. The host had `legacy_tiocsti=0` and `ptrace_scope=1`. The session used its normal procfs checks (src/nl_shell/session.py:730–762,1148–1179). The PTY shows which bytes reached the terminal. No graphical display was available to observe rendering.

The additional cases covered every possible byte immediately before `9B` except `C2`, every single cut in each stream, both valid CSI forms and all three screen modes. The dedicated tests cover `C2 9B` itself (tests/test_session_terminal.py:227–235,272–278).
<!-- pdca:leaf-complete -->
