Review #163’s filter for command output mirrored to the terminal, preserving raw capture, prompt timing and full-screen controls.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines observable terminal bytes, capture, queue limits and the exact exceptions for mode 2048 and retained reports (`brief.md:7`, `brief.md:47–55`, `brief.md:94–101`). |
| C2 Reproduction (red pre-fix) | PASS | With only production code stashed, real Bash delivered OSC 52 and conceal to the stand-in terminal. The original example failed on the first byte (`tests/test_session_terminal.py:1190–1197`, `gate-logs/C4-verify.log:29–37`). |
| C3 Change | NEEDS-HUMAN | Decide whether to rely on the recorded path history for `src/nl_shell/session_terminal.py` — triage found #102 and no closed unmerged PR, but the disposable target has one base commit and no remote to independently rule out rejected work (`brief.md:21`, `patch.diff:192`). |
| C4 Verification (red→green) | PASS | I reproduced 86 failures and 75 passes before restoring the fix, then 161 passes with the same tests. The real Bash cases checked both display and capture (`tests/test_session_terminal.py:1201–1216`, `gate-logs/C4-verify.log:14–16`, `gate-logs/C4-verify.log:3008–3010`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Enforce the documented 999 limit within colour groups and add regression cases — both spellings of `CSI 38;5;1000;8m` yielded `CSI 38;5;1000m` on the PTY, retaining a parameter §6.2 says must go (`src/nl_shell/session_terminal.py:235–248`, `docs/design/specs/pty-protocol/v1.md:510–515`). |
| T1 Structure | PASS | The filter runs before the first terminal write and has per-run state. Capture still receives the original input, so display changes cannot erase evidence from it (`src/nl_shell/session.py:523–527`, `src/nl_shell/session_terminal.py:493–498`, `src/nl_shell/session_terminal.py:624–625`). |
| T2 Shape | PASS | The protocol, architecture and threat model cover full-screen filtering, retained input reports and the stalled-write limit (`gate-logs/T2-threat-model.log:10`, `docs/design/architecture/08-crosscutting-concepts.md:139–147`, `docs/design/specs/pty-protocol/v1.md:548–559`, `.oss-scanner/threat_model.md:507–520`). |
| T3 Runtime | PASS | The frozen full suite recorded 7,921 passes, two skips and five forkpty warnings. My local full suite stopped at collection because this host lacks bashwalker, so the suite verdict relies on the gate (`pyproject.toml:20`, `gate-logs/T3-suite.log:122–133`). |
| T4 Contribution | N/A | The PR description is drafted after Check and the mandatory contribution audit runs at publish. The separate host documentation checks passed again locally (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18–23`). |
| T5 Judgment | PASS | Both spellings failed on the base and passed after restoration for rectangle attributes, title-stack queries and mixed mode 2048. The stall tests verify the actual prefix received after overflow (`tests/test_session_terminal.py:1047–1057`, `tests/test_session_terminal.py:1072–1075`, `tests/test_session_terminal.py:1593–1612`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether #78 can count the listed requests as sufficient coverage — retained focus, mouse and private cursor controls can still elicit input on some terminals, and the PTY records bytes without emulating replies (`.oss-scanner/threat_model.md:507–515`, `.oss-scanner/threat_model.md:545`, `tests/test_session_terminal.py:1123–1129`). |

**Independent checks**

- The restored target matched the complete patch. Bash ran with ptyprocess 0.7.0, readable child syscall state, `legacy_tiocsti=0` and `ptrace_scope=1`. The real session remained healthy (`brief.md:18`, `src/nl_shell/session.py:1152–1163`, `src/nl_shell/session.py:1387–1408`).
- Whole and bytewise feeds agreed with the PTY for ESC and UTF-8 C1. The filter reduced `CSI 31;8;1000m` to `CSI 31m`, yet retained 1000 in both indexed colour and `CSI 48;2;1000;0;0;8m`. The latter yielded `CSI 48;2;1000;0;0m`. Raw capture remained intact. This establishes a byte-contract discrepancy. The PTY does not render text, so visual effects remain untested (`src/nl_shell/session_terminal.py:217–251`).
- The host documentation rerun passed six checker tests and immutability, with zero broken links among 94 and zero index problems across 30 ADRs (`gate-logs/host-docs.log:18–23`).

<!-- pdca:leaf-complete -->
