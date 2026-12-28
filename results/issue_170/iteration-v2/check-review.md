Issue #170 asks that Ctrl-C cancel a pending ordinary or staged (`@`) model request, close its connection and return to the prompt within two seconds so the next request can succeed.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The two-second deadline covers both prompt recovery and server-observed disconnect. Ordered request bodies distinguish a successful retry from an interrupt on the wrong turn (`brief.md:7`). |
| C2 Reproduction (red pre-fix) | PASS | Both request modes lost the session after one read while the client was waiting. Pytest recorded two failures and completed the other 82 tests (`gate-logs/C4-verify.log:96–98`, `:216`, `:296–298`, `:416–423`). |
| C3 Change | PASS | Ordinary and staged proposals share the affected wait. Prompt editing, command submission and agent cleanup retain separate interrupt handling (`src/nl_shell/repl.py:217–219`, `:236–246`, `:363–366`, `:394–401`, `:454–464`). |
| C4 Verification (red→green) | PASS | The frozen run went from two targeted failures to 84 passes. Both cases require one cancellation, a timely prompt and socket close, the ordered follow-up and a clean exit (`gate-logs/C4-verify.log:10–15`, `:420–424`, `tests/test_teacher_client.py:905–915`). |
| C5 Causal adequacy | PASS | The client already shuts down an interrupted exchange. Handling the escaping interrupt at the proposal wait lets the loop resume before any cancelled response can reach assessment or review (`src/nl_shell/teacher_client.py:394–403`, `:538–550`, `src/nl_shell/repl.py:394–405`). |
| T1 Structure | PASS | The regression exercises both entry paths through the existing TCP fixture and restores the prior SIGINT handler after each case, keeping the signal change local to the test (`tests/test_teacher_client.py:152–168`, `:837–849`). |
| T2 Shape | PASS | The threat model now explicitly covers connection closure and exclusion of cancelled output from the gate, review and bash. This resolves the prior round’s documentation concern (`.oss-scanner/threat_model.md:205–207`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen suite recorded 7,791 passes, two skips and five forkpty deprecation warnings, with no failures (`gate-logs/T3-suite.log:120–131`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution audit runs again at publish (`gate-logs/T4-contribution.log:8–10`). The separate host documentation checks passed locally and in `gate-logs/host-docs.log:18–23`. |
| T5 Judgment | NEEDS-HUMAN | Confirm whether merged or rejected work on `tests/test_teacher_client.py` and `.oss-scanner/threat_model.md` affects this approach. The prior-art record covers only `src/nl_shell/repl.py` (`brief.md:17`), and the single-commit target cannot settle the other paths. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether “Model request cancelled.” and an immediate return to the prompt give users enough feedback in both modes, given that the sent request can remain visible in `:context` (`brief.md:24–27`, `src/nl_shell/repl.py:47`, `:393–401`). |

### Independent checks

- I stashed only the production fix, ran the two regression cases, restored the fix and repeated them. Both attempts and full-suite collection stopped on missing `bashwalker` (`pyproject.toml:20`). This sandbox also denied TCP socket creation. The C4 and T3 counts above come from the frozen logs. The restored diff matched `patch.diff` byte for byte.
- I ran the base and patched `Repl` class in isolation with real SIGINT and `TeacherClient.complete`, substituting an in-memory wait for HTTP. In both modes the base propagated the interrupt after one read. Both patched runs abandoned the exchange, printed one cancellation line, answered a follow-up clarification and returned 0 at EOF. The TCP disconnect and gate assertions are supported by the frozen pytest run (`tests/test_teacher_client.py:856–871`, `:905–915`).
- The host documentation rerun passed all six checker tests, the immutability check, 94 relative links and 30 ADR index entries. The target’s changed paths matched the threat-model gate evidence (`gate-logs/T2-threat-model.log:10`).
<!-- pdca:leaf-complete -->
