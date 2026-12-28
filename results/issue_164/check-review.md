Review #164 — prevent a lone `0x9b` from starting or ending alternate-screen capture suppression on UTF-8 terminals while preserving encoded CSI across reads.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The criteria distinguish a false reset, a false set and delayed main-screen bytes, with positive controls for encoded CSI and a matching reset (`brief.md:7–9`, `docs/design/specs/pty-protocol/v1.md:466–478`). |
| C2 Reproduction (red pre-fix) | PASS | With production stashed, the exact replay returned `b'LEAK'` and cleared mode 1049. All three incomplete inputs returned only `b'A'` (`brief.md:16`, `tests/test_session_terminal.py:252–269`). |
| C3 Change | PASS | The five changed paths match the capture rule, its tests and the requested documentation, including the prior threat-model finding. Mirroring and queue handling stay outside the change (`brief.md:15,43`, `patch.diff:1,31,46,69,170`). |
| C4 Verification (red→green) | PASS | I reran the same 50 tests with production stashed and restored. The 17 failures and 33 passes became 50 passes. The replay stayed in mode 1049 until the real reset returned `BACK` (`gate-logs/C4-verify.log:10–15,385–404`, `tests/test_session_terminal.py:250–255`). |
| C5 Causal adequacy | PASS | Both complete controls and buffered prefixes require a valid introducer. A lone byte can neither change mode nor delay output, and a split `C2 9B` still works. No capability probe is involved (`src/nl_shell/session_terminal.py:70–84,111–130`). |
| T1 Structure | PASS | Only the filter calls the simplified tail helper, no removed helper remains in use, and pending input retains its 4,096-byte bound (`src/nl_shell/session_terminal.py:76–84,124–134`). |
| T2 Shape | PASS | The threat model now limits the capture claim to UTF-8 and records both raw-C1 outcomes. Extra captured text remains untrusted, consistent with the spec and architecture (`.oss-scanner/threat_model.md:65–68,504–510,535–539`, `docs/design/architecture/08-crosscutting-concepts.md:139–143`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen full suite reports 7,810 passed, 2 skipped and 5 warnings. Local suite collection lacked `bashwalker`, but the real Bash/PTY terminal tests ran successfully here (`gate-logs/T3-suite.log:120–131`, `src/nl_shell/gate/rules.py:16`, `tests/test_session_terminal.py:175–216`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution audit runs at publish. The separate host docs checks passed on rerun (`gate-logs/T4-contribution.log:8–10`, `gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether to accept the recorded prior-art check — the brief reports deliberate earlier behavior in #102 and no closed unmerged PR touching the source path, but the single-commit snapshot cannot independently establish whether earlier work rejected this tradeoff (`brief.md:20`, `src/nl_shell/session_terminal.py:62–74`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the UTF-8 assumption fits supported terminals — a terminal acting on raw C1 can expose alternate-screen text to capture or leave later main-screen output missing (`docs/design/specs/pty-protocol/v1.md:471–478`). |

### Independent checks

- The restored target matched `patch.diff` byte for byte. I checked every byte immediately before `9B` for set and reset of modes 47, 1047 and 1049, splitting each input at every boundary. All 17,408 checks passed. Only `C2` made that byte a CSI. The tests also check immediate return before flushing and continued mirroring of `HIDDEN8` (`tests/test_session_terminal.py:205–215,263–278`).
- The host had `ptyprocess` 0.7.0, readable child Bash `/proc/<pid>/syscall`, `legacy_tiocsti=0` and `ptrace_scope=1`. The PTY test completed without session degradation (`brief.md:17`, `src/nl_shell/session.py:625–634`, `tests/test_session_terminal.py:216`).
- All six docs checker tests passed, immutability passed, 94 relative links had no breaks and 30 ADRs had no index problems (`gate-logs/host-docs.log:18–23`).
- Path history for all five files returned only the synthetic base `19497dc` for `91ff99f`. Neither historical object named in `brief.md:20` was present, and the snapshot has no remote or PR records.

### Terminal check for sign-off

The PTY stand-in records bytes (`tests/test_session_terminal.py:3–6`). GTK could not open a display here, and the sandbox denied the offscreen display socket. In Bash on a supported UTF-8 terminal, run the following. During the pause, the alternate screen should still show `LEAK`. After the real reset, the original screen should show `MAIN` and `BACK` without `LEAK`. The patched filter captured only `BACK` after entering the alternate screen.

```bash
printf 'MAIN\n\033[?1049hSA\233?1049lLEAK\n'
sleep 2
printf '\033[?1049lBACK\n'
```

<!-- pdca:leaf-complete -->
