Issue #321 upgrades bashwalker to 0.3.0 and requires rejection of unread expansions and misparsed lone dollars in typed commands, proposals and reviewed launcher scripts.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether v1 can cover the new rejections and the observed drop from `privileged` to `destructive` for both origins. The line remains rejected, but v1 requires v2 for class reductions (`docs/design/specs/policy-gate/v1.md:903-906`, `tests/test_gate_partial_evidence.py:774-782`). |
| C2 Reproduction (red pre-fix) | PASS | Both examples were confirmable as `mutating` for both origins on 0.2.1. On the stashed base with 0.3.0 only proposals were rejected (`tests/test_policy_gate.py:429`, `tests/test_policy_gate.py:461`, `gate-logs/C4-verify.log:205`, `gate-logs/C4-verify.log:683`). |
| C3 Change | NEEDS-HUMAN | Decide whether to bundle the rule with the upgrade because the pin alone leaves typed commands confirmable. ADR-0029 calls for a separate upgrade and a complete verdict list. Confirm the remaining path history described below (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`, `brief.md:20`). |
| C4 Verification (red→green) | PASS | With the five test files retained and 0.3.0 installed, stashing the production change gave 50 failures and 2,980 passes. Restoring it gave 3,030 passes, matching `gate-logs/C4-verify.log:54` and `gate-logs/C4-verify.log:1045-1047`. |
| C5 Causal adequacy | PASS | The pin supplies the missing findings and the shared assessment rejects them at both depths. All 892 verdicts changed by the rule alone were typed rejections with class and reasons intact (`src/nl_shell/gate/__init__.py:75-82`, `src/nl_shell/gate/__init__.py:225-248`). |
| T1 Structure | PASS | The public Ubuntu classifier tests would catch a renamed finding, blanket rejection of other parse problems or loss of the merged command's elevation reason (`tests/test_policy_gate.py:56-59`, `tests/test_policy_gate.py:542-581`). |
| T2 Shape | PASS | The threat model and architecture agree on all four findings and the cost to ordinary commands (`.oss-scanner/threat_model.md:246-255`, `docs/design/architecture/08-crosscutting-concepts.md:74-81`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen whole-suite run recorded 8,455 passes, two skips and five warnings (`gate-logs/T3-suite.log:129-140`). Local socket permissions prevented a full repeat (see below). |
| T4 Contribution | N/A | The PR description is drafted after Check and the mandatory publish gate reruns the contribution audit (`gate-logs/T4-contribution.log:10`). The separate host documentation checks passed again (`gate-logs/host-docs.log:18-23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | P3 — Narrow the here-document workaround in `docs/design/specs/policy-gate/v1.md:760-765`. “The same expansions” includes backticks. Both origins still reject an unindented backtick body, so advise switching those to `$(…)` too (`tests/test_policy_gate.py:369`, `tests/test_policy_gate.py:399`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether preventing confirmation of hidden commands justifies refusing ordinary input such as `echo "$USER $(date)"` and whether the pin's proposal relaxations are acceptable (`docs/design/adr/0013-policy-gate-v2.md:115-116`, `tests/test_policy_gate.py:443-452`, `tests/test_policy_gate.py:584-589`). |

### Evidence for sign-off

**Version and scope.** I used both interpreters named in `brief.md:95-97` with tree-sitter 0.27.0 and tree-sitter-bash 0.25.1. On the original pin, 99 of 247 selected policy cases failed, including both origins of both reproductions. I restored the production files and confirmed the target diff matched `patch.diff` byte for byte.

I compared both origins for 17,794 distinct strings from base and patched test literals, observed classifier calls and all 1,386 Rule 4 combinations (`tests/test_policy_gate.py:1166-1180`). On the 6,033 base literals I reproduced the 216 and 77 changes in `brief.md:107`. My broader sample is smaller than Plan's estimate (`brief.md:109`). Check the complete per-input list for publication against ADR-0029. The review bundle contains no such list.

- The pin alone left 32,122 verdicts unchanged, tightened 865, loosened four and changed only reasons for 2,597.
- The typed rule left 34,696 verdicts unchanged and tightened 892. No classes or reasons changed in that step.
- The line at `tests/test_gate_partial_evidence.py:774` loses elevation evidence when the walk becomes untrusted (`docs/design/specs/policy-gate/v1.md:737-738`). Both origins drop a class. Only typed input temporarily becomes confirmable, and the new rule restores rejection.
- The proposals `echo PS4` and `assignment to PS4` merely name the variable and become confirmable. All seven potential writes listed in `brief.md:112` stayed rejected as proposals (`tests/test_policy_gate.py:585-589`, `tests/test_policy_gate.py:1456`).

**Prior art.** `brief.md:20` records merged history for the pin and gate and closed-unmerged checks for five paths. The disposable target has one base commit and no remote. Confirm merged and rejected work for the remaining paths, especially the four other test files, architecture and threat model, before assuming there is no conflicting decision.

**Documentation.** In Bash 5.3, both unindented forms below printed the same text. With `target_id="ubuntu-26.04"`, the first still reported both the unquoted here-document backtick and unread-expansion findings. Only the second was confirmable for both origins. The existing tests already distinguish these forms.

```bash
cat <<E
`printf example`
E
cat <<E
$(printf example)
E
```

**Host caveat.** My suite run had 8,400 passes, three skips and 54 failures. Socket creation or binding was denied in the reader and teacher tests (`tests/test_reader.py:291`, `tests/test_teacher_client.py:163`, `tests/test_teacher_endpoint.py:186-194`). Of the 54, 51 raised permission errors directly and three observed the permission error instead of the expected timeout or missing-socket message. The extra local skip was IPv6 loopback. The changed tests all ran.

<!-- pdca:leaf-complete -->
