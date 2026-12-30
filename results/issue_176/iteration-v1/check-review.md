Issue #176 asks that a command printing the session’s end marker cannot hide later output or a live question while the terminal still forwards input.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm that the path-based review covers closed or rejected alternatives that could affect the chosen output rule. `brief.md:20` lists both session files, merged work and the earlier #157 review, but the supplied history contains only one synthetic base commit and no PR refs or remote. |
| C2 Reproduction (red pre-fix) | PASS | With production changes stashed, 10 of 12 selected cases failed. The stand-in missed both LAST and the delayed AFTER for one and two printed markers (`tests/test_session_terminal.py:1701`, `tests/test_session_terminal.py:1778`). |
| C3 Change | PASS | The scope preserves ordinary capture with and without a terminal, and keeps the separate early-capture limitation explicit (`tests/test_session_terminal.py:1861`, `.oss-scanner/threat_model.md:581`, `brief.md:15`). |
| C4 Verification (red→green) | PASS | After stash pop all 178 terminal tests passed locally, including the question that must appear before the answer is sent (`tests/test_session_terminal.py:1713`). The frozen full-file runs show 13 failures before and 178 passes after (`gate-logs/C4-verify.log:666`, `gate-logs/C4-verify.log:14`). |
| C5 Causal adequacy | PASS | A printed marker alone can no longer silence a waiting command. Checking for D after each read also distinguishes ordinary hook output, and a later marker releases delayed command text through the filter (`src/nl_shell/session.py:1127`, `src/nl_shell/session.py:568`, `src/nl_shell/session_terminal.py:624`). |
| T1 Structure | PASS | The real Bash tests verify the marker itself, exact screen contents, and a complete next command, so missing, duplicated or leaked lines are observable (`tests/test_session_terminal.py:1676`, `tests/test_session_terminal.py:1779`, `tests/test_session_terminal.py:1684`). |
| T2 Shape | PASS | The protocol, architecture and threat model all distinguish screen output from capture and identify the remaining limits (`docs/design/specs/pty-protocol/v1.md:537`, `docs/design/architecture/08-crosscutting-concepts.md:160`, `.oss-scanner/threat_model.md:574`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen run reports 8,480 passed and 2 skipped (`gate-logs/T3-suite.log:139`). Local full-suite collection lacked bashwalker. All 178 terminal tests and 11 related session cases passed here. |
| T4 Contribution | N/A | The PR description is drafted after Check. The mandatory publish gate will audit both contribution artifacts (`gate-logs/T4-contribution.log:10`). The separate host docs checks passed on rerun (`gate-logs/host-docs.log:18`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Enforce the 256 KiB tail limit on the final read. A real PTY supplied 264,000 bytes, consuming 1,856 bytes beyond the documented cutoff that can include background output (`src/nl_shell/session.py:1215`, `src/nl_shell/session.py:1535`, `docs/design/specs/pty-protocol/v1.md:552`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether showing live questions justifies the usual 10 ms extra wait per terminal command, given that very late text can still disappear silently and a hook printing the marker can expose its own text (`docs/design/specs/pty-protocol/v1.md:551`, `.oss-scanner/threat_model.md:574`). |

### Tail limit and regression coverage

I drove `Session._read_tail` with an `os.openpty()` master and a writer sending 3,000-byte chunks on the slave every 0.1 ms. The call handed 264,000 bytes to `feed_tail`. With 4,095-byte writes it handed over 266,175 bytes. The budget is 262,144 bytes (`src/nl_shell/session.py:357`). The loop checks the size before reading, then appends the entire chunk (`src/nl_shell/session.py:1219`–`1222`). The excess has already left the PTY by the time the buffer is processed.

Limit the underlying read to the remaining allowance. Add a test with an uneven final chunk that checks both the total consumed and the bytes left unread. The existing assertion at `tests/test_session_terminal.py:1890` checks only the retained buffer. Clarify that the tail budget applies to the extra drain, since the separate wait for a first marker runs before it (`src/nl_shell/session.py:1140`, `src/nl_shell/session.py:1194`).

### Evidence checks

- The local run used ptyprocess 0.7.0 and real Bash. The host allowed the child syscall check, with legacy TIOCSTI set to 0 and ptrace scope set to 1 (`brief.md:17`, `src/nl_shell/session.py:794`, `src/nl_shell/session.py:813`, `src/nl_shell/session.py:1277`).
- One frozen pre-fix failure was the absent new constant (`gate-logs/C4-verify.log:639`). The independent behavioral failures establish the reproduction without relying on it.
- Six documentation checker tests passed. Immutability passed, 94 links had no breaks, and 30 ADRs had no index problems (`gate-logs/host-docs.log:21`). The restored target diff matched `patch.diff` byte for byte.

<!-- pdca:leaf-complete -->
