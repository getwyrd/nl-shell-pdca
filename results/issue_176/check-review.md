Issue #176 asks nl-shell to keep questions visible after a command prints the end marker and recover unread output when Bash exits or stops.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines what must be visible before a user replies, which bytes may be lost at completion, and what the capture must retain (`brief.md:7`, `brief.md:42–54`). |
| C2 Reproduction (red pre-fix) | PASS | With production changes stashed, real Bash showed only `before` and omitted `AFTER`. The exit and stop cases also lost lines before 3000 (`tests/test_session_terminal.py:1731`, `tests/test_session_terminal.py:1900`, `gate-logs/C4-verify.log:527`, `gate-logs/C4-verify.log:554`). |
| C3 Change | NEEDS-HUMAN | Confirm whether merged or rejected work on `src/nl_shell/pty_protocol.py:224` affects the decision to follow records after degradation. The path search in `brief.md:20` covers only the two session modules, and this target has one base commit. |
| C4 Verification (red→green) | PASS | My rollback reproduced the same 30 failures among 203 tests. Restoring the patch gave 203 passes, including visible questions and complete output after exit or stop (`gate-logs/C4-verify.log:14`, `gate-logs/C4-verify.log:1062`). |
| C5 Causal adequacy | PASS | A printed marker can no longer silence a question while input is forwarded. The direct repro showed `before` and `AFTER` on screen while the capture still held only `before` (`src/nl_shell/session.py:551–561`, `src/nl_shell/session.py:1133–1144`, `tests/test_session_terminal.py:1742–1754`). |
| T1 Structure | PASS | Late bytes still pass through the terminal filter, cannot extend the result, and incur no final wait on runs without a terminal (`src/nl_shell/session.py:587–599`, `src/nl_shell/session.py:1154–1155`, `src/nl_shell/session_terminal.py:618–625`). |
| T2 Shape | PASS | The spec, architecture and threat model agree on when capture and display end. Both documented intact-channel cases exposed hook output in my rerun (`docs/design/specs/pty-protocol/v1.md:579–584`, `docs/design/architecture/08-crosscutting-concepts.md:160–165`, `.oss-scanner/threat_model.md:592–597`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | All 214 session tests and 203 terminal tests passed locally. Missing `bashwalker` prevented a local full-suite run. The frozen suite ran with 8,505 passes, 2 skips and 5 warnings (`gate-logs/T3-suite.log:130–141`). |
| T4 Contribution | N/A | The PR description is drafted after Check, so the contribution audit runs at publish (`gate-logs/T4-contribution.log:10`). The separate host docs gate passed on rerun (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | PASS | With the first PTY read delayed by 550 ms, all four healthy and degraded cases put `AFTER` exactly once in the final read and left `FORGED` out of it. The prior timing ambiguity is resolved (`tests/test_session_terminal.py:1798–1815`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether #176 can close with silent loss after a printed marker and `exit` or fd 3 closure. Suppressing indistinguishable hook text can hide a command’s final message without setting `mirror_dropped` (`brief.md:62`, `docs/design/specs/pty-protocol/v1.md:574–578`). |

**Independent checks**

- Bash 5.3.9 ran on real PTYs with ptyprocess 0.7.0. The session read live child syscall state with ptrace scope 1 and legacy TIOCSTI disabled (`brief.md:17`, `src/nl_shell/session.py:1300–1306`, `src/nl_shell/session.py:1537–1551`).
- With PTY reads delayed until Bash exited, I saw only `BEFORE` both when the command printed a marker and `AFTER` before exiting and when the command closed fd 3 and the hook printed `AFTER` before exiting. Both runs degraded on channel closure without `D` (`brief.md:44`).
- With `D` present and the marker missing, redirecting stdout showed `HOOKERR`. Uppercasing terminal output with `stty olcuc` showed `HOOKOUT`, `HOOKERR` and the prompt. Both outcomes also occurred on the base (`.oss-scanner/threat_model.md:592–597`).
- Across 6,000 varied PTY splits and final reads, command text appeared once, hook text stayed off screen and the last read never changed capture. The deadline and size tests passed (`tests/test_session_terminal.py:2189`, `tests/test_session_terminal.py:2243`).
- All six docs checker tests passed. Immutability passed, all 94 links resolved and the index covered 30 ADRs without errors (`gate-logs/host-docs.log:18–23`).

<!-- pdca:leaf-complete -->
