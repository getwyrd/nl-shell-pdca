Issue #173 asks nl-shell to refuse commands when a builtin disabled by `~/.bashrc` makes the initial Bash snapshot unreliable.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether to extend refusal beyond snapshot readers to `eval`, `read`, `shift` and `:` — the first three affect prompts, input or status, while the brief identifies no harm for `:` (`brief.md:40–47`). |
| C2 Reproduction (red pre-fix) | PASS | With only the production fix stashed, 18 of 31 focused cases failed on Bash 5.3.9. All four scenarios created `MARK`, confirming an observable effect (`tests/test_session.py:1964–1966`, `gate-logs/C4-verify.log:298,331,365,400`). |
| C3 Change | NEEDS-HUMAN | Confirm the recorded prior-art conclusion for `src/nl_shell/session.py` — `brief.md:20` covers merged and closed unmerged work by path, but the single-commit target has no PR history to independently rule out a previously rejected approach. |
| C4 Verification (red→green) | PASS | After stash pop, all 31 focused cases passed, including both refusals without PTY writes in each scenario. The full session gate went from 18 failures to 214 passes (`tests/test_session.py:1966–1969`, `gate-logs/C4-verify.log:24,432–434`). |
| C5 Causal adequacy | PASS | A reader that fails identically on every snapshot can no longer establish a healthy baseline in the supplied cases, even when both ways of listing disabled builtins are impaired (`src/nl_shell/session.py:829–835`, `src/nl_shell/session.py:1505–1510`, `tests/test_session.py:1932–1943`). |
| T1 Structure | PASS | The startup matrix covers all 16 hook builtins and will fail if the list diverges from the Bash hooks (`tests/test_session.py:1827–1834`, `tests/test_session.py:1904–1906`). |
| T2 Shape | PASS | The threat model and glossary both identify the new startup condition, and the protocol lists it among refusal triggers (`.oss-scanner/threat_model.md:39–40`, `docs/design/architecture/10-quality-risks-glossary.md:71`, `docs/design/specs/pty-protocol/v1.md:442–443`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen suite reports 7,826 passed, 2 skipped and 5 warnings (`gate-logs/T3-suite.log:120–131`). Local full-suite collection stopped on missing `bashwalker`, while the real PTY cases ran here (`pyproject.toml:20`, `src/nl_shell/session.py:752–754`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution audit reruns at publish (`gate-logs/T4-contribution.log:10`). The separate host documentation checks passed on rerun (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Narrow the protocol’s blanket compatibility claim and enforce the per-builtin exception contract — the current wording contradicts two passing startup tests, and an unexpected timeout for `declare` would pass unnoticed (`docs/design/specs/pty-protocol/v1.md:89–91`, `tests/test_session.py:1718–1726`, `tests/test_session.py:1925–1926`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether refusing every command until the user fixes the startup configuration and restarts is acceptable for affected users — all four demonstrated cases were prevented, and the three benign controls remained usable (`brief.md:7`, `tests/test_session.py:1966–1982`). |

### Findings for the builder

- **P2 — Startup exception coverage.** `brief.md:7` allows `SessionDegraded` for `declare` and `SessionTimeout` for the other four names if startup raises. The shared catch at `tests/test_session.py:1925–1926` accepts either for every name. Check the expected exception by name and continue to allow a returned degraded session. On rerun, `declare` raised `SessionDegraded`, `printf`, `set` and `builtin` timed out, and `return` yielded a degraded session.
- **P3 — Protocol wording.** Limit the assurance at `docs/design/specs/pty-protocol/v1.md:89–91` to the new hook check. Disabling `readonly` or `unset` still prevents the required pins and degrades startup. Both existing cases passed on rerun (`tests/test_session.py:1718–1726`, `src/nl_shell/session.py:812–818`).

### Evidence limits

The focused runs used real Bash and `ptyprocess` with readable Linux syscall data, `legacy_tiocsti=0` and `ptrace_scope=1` (`brief.md:17`). The restored worktree diff matched `patch.diff` byte for byte. The documentation rerun passed six checker tests and immutability, with no broken links among 94 and no index issues among 30 ADRs (`gate-logs/host-docs.log:18–23`).
<!-- pdca:leaf-complete -->
