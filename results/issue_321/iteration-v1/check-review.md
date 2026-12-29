Issue #321 upgrades bashwalker to 0.3.0 and rejects typed and proposed commands when the walker reports an unread expansion or a lone dollar sign joined to the next word.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether the observed class drop requires v2. The patched gate rejects both origins, but the partial-evidence case falls from `privileged` to `destructive`, and v1 requires v2 for any class lowering (`docs/design/specs/policy-gate/v1.md:887`, `tests/test_gate_partial_evidence.py:774`). |
| C2 Reproduction (red pre-fix) | PASS | Both examples were confirmable for both origins on 0.2.1. With 0.3.0 alone, both proposals were rejected while typed input stayed confirmable (`tests/test_policy_gate.py:429`, `tests/test_policy_gate.py:450`). |
| C3 Change | NEEDS-HUMAN | Confirm the path-based prior-art review covers all affected files. The brief documents core paths only. The single base commit cannot establish merged or rejected work on the threat model, architecture and four other test paths (`brief.md:20`, `patch.diff:1`, `patch.diff:58`, `patch.diff:217`). |
| C4 Verification (red→green) | PASS | Stashing only production and pin changes reproduced the same 33 failures. Restoring them passed all 2,980 tests, including installed grammar requirements (`gate-logs/C4-verify.log:53`, `gate-logs/C4-verify.log:737`, `tests/test_bashwalker_pin.py:28`). |
| C5 Causal adequacy | PASS | The pin exposes both findings and the shared assessment rejects them even inside reviewed launcher scripts. All 876 policy-only changes were typed rejections with class and reasons intact (`src/nl_shell/gate/__init__.py:75`, `src/nl_shell/gate/__init__.py:225`, `src/nl_shell/gate/__init__.py:240`). |
| T1 Structure | PASS | Public classifier tests exercise both origins on the named target, require exact finding names and preserve the full ordered reasons for controls and merged backticks (`tests/test_policy_gate.py:57`, `tests/test_policy_gate.py:522`, `tests/test_policy_gate.py:530`, `tests/test_policy_gate.py:548`). |
| T2 Shape | PASS | The threat model and architecture agree on all four findings and the cost of rejecting harmless input (`.oss-scanner/threat_model.md:246`, `docs/design/architecture/08-crosscutting-concepts.md:74`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen full suite reports 8,405 passes, two skips and five warnings. Local socket restrictions prevented a clean independent rerun (`gate-logs/T3-suite.log:138`, `tests/test_reader.py:291`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The mandatory contribution audit runs at publish. The separate host documentation checks passed again (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether to waive ADR-0029’s separate-upgrade rule and where to publish the full comparison. The pin alone leaves 26 of 27 typed cases confirmable, and the changed inputs alone exceed the PR body limit (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:44`, `brief.md:107`, `tests/test_policy_gate.py:428`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether blocking ordinary paired backticks, indented here-doc expansions and pasted prompts is acceptable to prevent confirmation of commands the gate cannot show, and whether proposals that only mention PS4 may proceed to confirmation (`docs/design/specs/policy-gate/v1.md:754`, `tests/test_policy_gate.py:558`). |

### Independent comparison

I classified 17,769 distinct strings for both origins in each configuration using target `ubuntu-26.04`. The union included Python string literals in both test trees, commands recorded during gate, REPL and turn tests, and all 1,386 Rule 4 combinations (`tests/test_policy_gate.py:1140`). This sample is smaller than the roughly 21,800 strings reported at Plan (`brief.md:109`). The 6,033 base literals alone reproduced the Plan counts of 216 and 77 changed verdicts (`brief.md:107`).

| Comparison | Same | Stricter | Looser | Reasons only |
|---|---:|---:|---:|---:|
| Base with 0.2.1 → base with 0.3.0 | 32,104 | 854 | 4 | 2,576 |
| Base with 0.3.0 → patched with 0.3.0 | 34,662 | 876 | 0 | 0 |

- Two looser proposal verdicts were `echo PS4` and the test literal `assignment to PS4`. Neither writes the variable. The patched gate rejected all seven potential writes listed in `brief.md:112` when proposed.
- The remaining two verdicts came from testing both origins for `tests/test_gate_partial_evidence.py:774`. The untrusted walk no longer contributes partial elevation evidence (`src/nl_shell/gate/__init__.py:303`). The policy restores typed rejection. The proposal stayed rejected throughout.
- In this sample, the 1,717 distinct changed inputs total 119,751 characters before adding verdicts. The PR will need room beyond the 65,536-character body to list them all (`brief.md:104`). The unpublished PR inventory was outside the review bundle.
- Bash 5.3.9 ran harmless marker commands in the pattern and here-string positions. The classifier accepted the documented alternatives for both origins, including an unindented here-document, escaped pattern text and a quoted dollar sign (`docs/design/specs/policy-gate/v1.md:755`).

### Runtime evidence

The local full suite had 8,350 passes, 54 failures and three skips. The sandbox denied TCP socket creation and Unix socket operations. All 54 failing tests also failed on the unpatched base with 0.2.1. The additional skip was IPv6 loopback (`tests/test_reader.py:291`, `tests/test_teacher_client.py:163`, `tests/test_teacher_client.py:600`, `tests/test_teacher_endpoint.py:186`). I used the frozen suite for T3.

The documentation rerun passed all six checker tests and the immutability check, with zero broken links across 94 links and zero index problems across 30 ADRs (`gate-logs/host-docs.log:18-23`). The restored target diff matched `patch.diff` byte for byte.

<!-- pdca:leaf-complete -->
