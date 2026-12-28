Review #213’s proposed extension to reject typed input when bashwalker reports nested backticks or a backtick in an unquoted here-document body.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether this new refusal belongs in v1 — the compatibility rules explicitly cover class increases but leave new rejections unspecified (`docs/design/specs/policy-gate/v1.md:861-866`). |
| C2 Reproduction (red pre-fix) | PASS | With only the production fix stashed, 29 assertions failed on 28 distinct typed inputs. Both original examples remained confirmable despite the findings (`gate-logs/C4-verify.log:42`, `gate-logs/C4-verify.log:131`). |
| C3 Change | NEEDS-HUMAN | Confirm the prior-art check still covers the reviewed base — `brief.md:21` records merged and closed-unmerged work by gate path, but the one-commit snapshot cannot establish intervening decisions since Plan (`brief.md:3`). |
| C4 Verification (red→green) | PASS | Restoring the fix gave 534 passes with bashwalker 0.2.1 and tree-sitter-bash 0.25.1. The local failure list matched the frozen run exactly (`pyproject.toml:20-22`, `gate-logs/C4-verify.log:19-21`, `gate-logs/C4-verify.log:538-569`). |
| C5 Causal adequacy | PASS | The base already reported both findings. The missed refusal arose in the typed verdict, and full launcher assessments share that decision while partial evidence still ignores untrusted text (`src/nl_shell/gate/__init__.py:223-246`, `src/nl_shell/gate/rules.py:1011-1021`). |
| T1 Structure | PASS | The gate relies on the pinned walker for parsing. Higher classes and accumulated reasons survive rejection, with no second parser or capability probe (`src/nl_shell/gate/__init__.py:117-126`, `src/nl_shell/gate/__init__.py:238-248`). |
| T2 Shape | PASS | The threat model and architecture limit the new refusal to the two findings and identify the cost to harmless input (`.oss-scanner/threat_model.md:213-221`, `docs/design/architecture/08-crosscutting-concepts.md:74-78`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen suite passed 8,133 tests with 2 skipped (`gate-logs/T3-suite.log:134-135`). Local socket restrictions caused the same 52 failures with and without the fix (`tests/test_reader.py:291`, `tests/test_teacher_client.py:161`, `tests/test_teacher_endpoint.py:186`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution audit is mandatory at publish (`gate-logs/T4-contribution.log:8-10`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether to extend #213 to typed commands — proposals were already rejected and this rule removes the user's option to confirm (`brief.md:7`, `docs/design/adr/0013-policy-gate-v2.md:115-116`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether preventing confirmation of hidden commands warrants refusing literal backticks, mixed expansion and text, and already visible commands too (`docs/design/specs/policy-gate/v1.md:734-747`). |

**Independent checks**

- I compared the base and patched public classifier on 48 distinct inputs for each origin. Only 28 typed rejection flags changed, all to true. Both previously rejected typed cases, all proposals, all classes and every reason matched the base (`tests/test_policy_gate.py:342-431`). Two red assertions cover the same privileged case (`tests/test_policy_gate.py:377`, `tests/test_policy_gate.py:453-458`).
- With harmless `printf` substitutions, Bash expanded the nested and unquoted examples and printed literal backticks for the escaped and alternatively quoted cases (`tests/test_policy_gate.py:367-374`). The walker exposed only `cat` for the direct here-document at `tests/test_policy_gate.py:350`, but also exposed `echo` and `sudo` for the substitution at `tests/test_policy_gate.py:377`. The latter retained `privileged` and “requests elevation” after rejection.
- The local suite had 8,080 passes and 3 skips. All 52 failures showed permission errors during socket operations or assertions about the resulting error. I stashed the fix again and reproduced the identical failure list across the three affected modules. IPv6 loopback was also unavailable (`tests/test_teacher_client.py:598`).
- The separate T4 documentation checks passed locally. All six checker tests passed, immutability held, 94 links resolved and the ADR index covered 30 records without errors (`gate-logs/host-docs.log:18-23`).
- The restored target diff matched `patch.diff` byte for byte. Its base already contained the #212 tests (`tests/test_policy_gate.py:680-686`). The snapshot identifies base `eb1ed5f` and has no remote or PR history. Plan names `91ff99f` (`brief.md:3`).

<!-- pdca:leaf-complete -->
