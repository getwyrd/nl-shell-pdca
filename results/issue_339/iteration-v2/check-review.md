Issue #339 asks the Ubuntu 26.04 policy gate to judge stdin as code when a program opens a shell or queues a job, while preserving unrelated verdicts.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the prior-art search covers the affected paths — `brief.md:23` records merged and closed work for `rules.py` and `commands.toml`, but the single-commit snapshot cannot establish whether earlier decisions also constrain `parse.py` and `__init__.py`. |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed, both origins allowed `unshare <<<'sudo -i'` as mutating with only “not allowlisted”. The run had 220 assertion failures and 117 passes (`tests/test_gate_opened_shell_stdin.py:45`, `gate-logs/C4-verify.log:10251`). |
| C3 Change | PASS | All 100 comparisons for commands expected to stay unchanged matched the base, including reason order and elevated option refusals. All 17 new vectors passed (`tests/test_gate_opened_shell_stdin.py:231`, `tests/test_gate_opened_shell_stdin.py:270`, `targets/ubuntu-26.04/gate-vectors.toml:437`). |
| C4 Verification (red→green) | PASS | Restoring the patch gave 337 passes with the pinned parser and walker. The ten skipped option audits passed separately on Ubuntu 26.04.1 (`gate-logs/C4-verify.log:16`, `tests/test_gate_opened_shell_stdin.py:352`, `pyproject.toml:20`). |
| C5 Causal adequacy | PASS | Both origins distinguish a known job file from stdin and retain the destructive floor for unreadable code. Literal feeds contribute independent elevation and rejection reasons within shared limits (`src/nl_shell/gate/rules.py:1114`, `src/nl_shell/gate/__init__.py:304`). |
| T1 Structure | PASS | Malformed policy entries fail closed, and installed-program checks run only under the repository’s reference-host marker (`tests/test_gate_opened_shell_stdin.py:328`, `tests/test_gate_opened_shell_stdin.py:352`, `tests/conftest.py:32`). |
| T2 Shape | PASS | The review list, architecture and threat model agree on scope and distinguish unreadable jobs from literal text (`docs/design/specs/policy-gate/v1.md:424`, `docs/design/architecture/08-crosscutting-concepts.md:104`, `.oss-scanner/threat_model.md:471`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen run reports 8,800 passes, 12 skips and five warnings (`gate-logs/T3-suite.log:144`). All 54 local failures also occurred on the base under socket restrictions (`tests/test_reader.py:291`, `tests/test_teacher_client.py:163`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution audit runs again at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | PASS | Both option orders, job-file precedence, `runuser` command text and both `fakeroot` aliases now have passing regression cases for both origins (`tests/test_gate_opened_shell_stdin.py:96`, `tests/test_gate_opened_shell_stdin.py:127`, `tests/test_gate_opened_shell_stdin.py:167–180`, `tests/test_gate_opened_shell_stdin.py:242`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the conservative classifications and documented exclusions fit #339 — the gate treats a final `-b` as submission even where the spec says conflicting modes queue nothing, and remote shells and some containers remain outside coverage (`docs/design/specs/policy-gate/v1.md:434`, `docs/design/specs/policy-gate/v1.md:455`). |

**Independent checks**

- The target matched the patch byte for byte after restoring the stash. The path history returned one synthetic base commit and no remotes. None of the three merged commits cited in `brief.md:23` was present.
- The focused policy run passed 7,324 tests and skipped 11 host checks. I ran the ten new checks separately. The classifier tests use inert strings, as required by `brief.md:11`. No live `at` service was needed or exercised.
- The local full suite had 8,745 passes, 54 failures and 13 skips. I reran the affected reader and teacher tests against the unpatched base and compared the failing test IDs. They matched exactly. The sandbox denied socket creation, including the IPv6 probe that accounts for the extra skip (`tests/test_teacher_client.py:595`, `tests/test_teacher_endpoint.py:185`).
- For both origins, a single literal script containing 700 no-ops stayed destructive. Two such scripts together exhausted the walker allowance. Repeating the comparison with 128 environment wrappers per script exhausted the command allowance. Both exhausted cases were rejected under decision C (`docs/design/specs/policy-gate/v1.md:722`).
- The separate T4 documentation checks passed again. Six checker tests passed, immutability held, all 94 relative links resolved and the index covered 30 ADRs without errors (`gate-logs/host-docs.log:18`).
<!-- pdca:leaf-complete -->
