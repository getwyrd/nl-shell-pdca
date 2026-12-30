Issue #339 asks the policy gate to recognize stdin scripts in shell openers and queued jobs while preserving unrelated verdicts.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the prior-art search still covers the reviewed base — `brief.md:23` records merged and closed work by path for both rules and target data, but the single local snapshot at `64f0207` cannot establish what changed since the plan at `2ea4d5e` (`brief.md:3`). |
| C2 Reproduction (red pre-fix) | PASS | With the tracked fix stashed, both origins classified `unshare <<<'sudo -i'` as mutating and allowed it with only “not allowlisted” (`gate-logs/C4-verify.log:368`, `gate-logs/C4-verify.log:512`, `tests/test_gate_opened_shell_stdin.py:45`). |
| C3 Change | PASS | The Ubuntu review covers the requested programs and explains exclusions. I counted `gnuchroot` and `fakeroot` as part of the same review under `brief.md:54` (`docs/design/specs/policy-gate/v1.md:431–440`). |
| C4 Verification (red→green) | PASS | With the pinned parsers, I reproduced 166 failures and 97 passes before the fix, then 263 passes after restoring it. The ten skipped host audits also passed separately (`pyproject.toml:20–22`, `gate-logs/C4-verify.log:15`, `gate-logs/C4-verify.log:5921`, `tests/test_gate_opened_shell_stdin.py:311`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep the destructive floor for a known job file and exclude unrelated stdin — both origins falsely reject `at -f /dev/null now <<<'sudo ls'` as privileged even though the file supplies the job (`docs/design/specs/policy-gate/v1.md:423`, `src/nl_shell/gate/rules.py:1102–1124`). |
| T1 Structure | PASS | Both origins exercise the public classifier. Separate assertions catch a missing elevation or feed refusal, and the helper rules out a generic classifier failure (`tests/test_gate_opened_shell_stdin.py:24–34`, `tests/test_gate_opened_shell_stdin.py:60–71`). |
| T2 Shape | PASS | The threat model identifies the remaining gaps in wrapper and pipe coverage. The architecture and conformance vectors agree on the direct cases (`.oss-scanner/threat_model.md:471–482`, `docs/design/architecture/08-crosscutting-concepts.md:104`, `targets/ubuntu-26.04/gate-vectors.toml:437`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen suite passed 8,726 tests with 12 skips (`gate-logs/T3-suite.log:143`). Locally, 7,249 gate tests passed with 11 skips. All 54 full-suite failures reproduced on the base under socket restrictions (`tests/test_reader.py:291`). |
| T4 Contribution | N/A | The PR description is drafted after Check and the contribution audit runs at publish (`gate-logs/T4-contribution.log:10`). I separately reproduced six passing checker tests, the immutability check, 94 valid links and 30 indexed ADRs (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Test both option orders and honor the final known mode — `at -b -l <<<'sudo ls'` is rejected for both origins just like batch submission, although the final option selects listing. The tests cover only the reverse order (`tests/test_gate_opened_shell_stdin.py:96–98`, `targets/ubuntu-26.04/commands.toml:98–104`, `src/nl_shell/gate/rules.py:1093–1101`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the remaining coverage is acceptable for #339 — pipes show only the destructive floor, and the documented wrapper, container and remote-shell cases can still omit that warning (`docs/design/specs/policy-gate/v1.md:442–445`). |

**Independent checks**

I passed the following inputs as inert strings to `classify` on `ubuntu-26.04`. For both typed input and proposals, `at -f /dev/null now` was destructive and allowed. Adding `<<<'sudo ls'` produced “requests elevation” and “forbidden stdin feed”. Adding `<<<'make > log'` instead produced a spurious output-redirection warning. The existing file cases have no competing feed (`tests/test_gate_opened_shell_stdin.py:150–152`).

With the same `<<<'sudo ls'` input, `at -l` was mutating and allowed. Both `at -b -l` and `at -l -b now` were privileged and rejected. The option scan retains the presence of both modes but loses their order (`src/nl_shell/gate/rules.py:1093`). These are classifier observations. No jobs were submitted.

**Runtime caveat**

The local full suite had 8,671 passes, 13 skips and 54 failures. I stashed the patch again and reran the three affected test files. The same 54 tests reported “Operation not permitted” on both trees when using local sockets (`tests/test_reader.py:291`, `tests/test_teacher_client.py:163`, `tests/test_teacher_endpoint.py:186`). The IPv6 probe also skipped (`tests/test_teacher_client.py:600`). The full-suite verdict relies on the frozen run. I restored the patch and checked its contents against the bundle.

<!-- pdca:leaf-complete -->
