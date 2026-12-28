Issue #170 should let Ctrl-C cancel an ordinary or staged (`@`) model request and return to the prompt without ending the REPL.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Both routes have observable success criteria. The next prompt and first socket closure must occur within two seconds of SIGINT, followed by a distinct answered request and clean EOF (`brief.md:7–8`). |
| C2 Reproduction (red pre-fix) | PASS | Both pre-fix traces show the interrupt escaping the client wait through `Repl.run()`, and both tests report that specific failure (`gate-logs/C4-verify.log:67–78,125,174,225–235,283,332`). |
| C3 Change | PASS | Ordinary and staged proposals share the affected wait. Line editing, command submission and agent cleanup retain separate interrupt handling (`src/nl_shell/repl.py:217–219,238–246,365,394–400,452–462`). |
| C4 Verification (red→green) | PASS | The TCP gate recorded only the two cancellation cases failing without the fix and all 84 passing with it, with no collection or setup errors (`gate-logs/C4-verify.log:10–15,336–340`). Local TCP creation was denied on both legs (`tests/test_teacher_client.py:163`). |
| C5 Causal adequacy | PASS | The client already abandons an interrupted exchange. Handling the interrupt at the proposal wait lets the loop resume before parsing, assessment or review, without treating cancellation as server failure (`src/nl_shell/teacher_client.py:540–550`, `src/nl_shell/repl.py:394–403,413`). |
| T1 Structure | PASS | The server records the body before signalling. The next read requires peer EOF or reset before sending the follow-up, and ordered bodies and exact output rule out cancelling the wrong turn (`tests/test_teacher_client.py:85–96,735–745,855–891`). |
| T2 Shape | PASS | The runtime view and threat model agree on cancellation before gating. The revised TLS and DNS caveats match when the client can take ownership of a socket and stop a send (`docs/design/architecture/06-runtime-view.md:36–37`, `.oss-scanner/threat_model.md:205–210`, `src/nl_shell/teacher_client.py:377–383,442–464,586–588`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The patched suite recorded 7,791 passes, two skips and five PTY deprecation warnings (`gate-logs/T3-suite.log:120–131`). Locally 25 client tests passed, but missing `bashwalker` prevented REPL suite collection (`src/nl_shell/gate/rules.py:16`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The mandatory publish gate will audit the contribution artifacts (`gate-logs/T4-contribution.log:10`). The separate host docs checks passed on rerun (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN | Confirm that merged and closed or rejected work on the affected paths leaves #170 open to this fix. The brief records that search for `src/nl_shell/repl.py` only, and the single-commit copy has no PR history to settle prior decisions on the other paths (`brief.md:17`, `patch.diff:1,18,32,55`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether immediate prompt recovery and “Model request cancelled.” meet user expectations when a pending lookup or TLS handshake can continue after cancellation (`src/nl_shell/repl.py:47`, `.oss-scanner/threat_model.md:205–210`). |

### Independent checks

- I stashed only the production fix, ran both new cases, restored the stash and repeated them. Both runs stopped at loopback socket creation with `PermissionError` before the REPL ran. The restored diff matched `patch.diff` byte for byte. The TCP verdict rests on the captured gate run.
- For a separate signal check, I loaded the unchanged REPL class definitions from each revision in isolation because the gate dependency was missing. I sent real SIGINT while an audit hook held the client at name lookup. Both routes escaped after one read before the fix. With the fix, both printed exactly one cancellation line, read again and returned 0 at EOF in about 31 ms. This check did not exercise TCP closure or an answered follow-up.
- With executable files named `show` and `list` on PATH, the router classified both test requests as natural language and the shorter “show disk usage” as a command (`src/nl_shell/router.py:140–147`, `tests/test_teacher_client.py:851`).
- The changed paths include both the REPL and threat model. The six docs checker tests and immutability check passed, with zero broken links across 94 links and zero index problems across 30 ADRs.

<!-- pdca:leaf-complete -->
