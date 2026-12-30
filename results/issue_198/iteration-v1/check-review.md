Issue #198 assesses each command against the selected target’s allowlist and explains terminal and here-input decisions while keeping confirmation mandatory.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief distinguishes an argv match from permission to execute and specifies observable reasons for both accepted and denied shapes (`brief.md:6`, `brief.md:31`, `docs/design/specs/policy-gate/v1.md:70`). |
| C2 Reproduction (red pre-fix) | PASS | With production changes stashed and the target ID supplied, `ls -la`, `cat` and `foo <<<x` each returned `mutating` with only `not allowlisted` (`gate-logs/C4-verify.log:189`, `gate-logs/C4-verify.log:2718`, `gate-logs/C4-verify.log:3731`). |
| C3 Change | NEEDS-HUMAN | Confirm no later merged or rejected work on these paths supersedes #198, especially the #205/#206 overlap — the path review covers `ebac952`, while the supplied history contains only a snapshot of `2ea4d5e` (`brief.md:12`, `brief.md:20`). |
| C4 Verification (red→green) | PASS | I reproduced 182 failures among 2,913 tests before the fix and all 2,913 passes after restoring it, including the three specific reasons (`gate-logs/C4-verify.log:52`, `gate-logs/C4-verify.log:6817`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Require a full match for the §2 exemption — `env -0 <<<x` loses the here-input reason despite its denied option because any command-policy row suffices (`src/nl_shell/gate/allowlist.py:164`, `brief.md:31`). |
| T1 Structure | PASS | Broader shapes stay in test fixtures, and vectors 19–20 exercise the shipped target with reason checks (`tests/fixtures/gate-allowlist/ubuntu-26.04/allowlist.toml:4`, `targets/ubuntu-26.04/gate-vectors.toml:114`, `tests/test_policy_gate.py:1406`). |
| T2 Shape | PASS | The threat model identifies the tested assessment boundary and explicitly leaves ownership and file types unverified (`.oss-scanner/threat_model.md:466`, `.oss-scanner/threat_model.md:477`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen run shows 8,610 passes, two skips and five warnings. All 54 local socket-related failures also occurred on the unmodified base (`gate-logs/T3-suite.log:141`, `tests/test_reader.py:291`). |
| T4 Contribution | N/A | The PR description is drafted after Check, so the contribution audit is due at publish (`gate-logs/T4-contribution.log:10`). The separate host docs checks passed on rerun (`gate-logs/host-docs.log:18`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve each command’s assessment independently — in `ls -a; ls -a >out` the second redirect incorrectly disqualifies the first invocation too. Add a per-command regression independent of the live stub (`src/nl_shell/gate/__init__.py:284`, `src/nl_shell/gate/__init__.py:321`, `tests/test_gate_allowlist.py:264`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether assessment alone meets the milestone and whether #12 owns installed-policy trust, vector reconciliation and the mixed file/stdin wording before live use (`brief.md:45`, `src/nl_shell/gate/live.py:17`). |

### Reproduced behavior

I classified text with the shipped and fixture targets for both typed and proposed input. Both findings affect explanations or candidacy. The final class stayed `mutating` in each case.

- **C5** — `env -0 <<<x` and its quoted here-document equivalent returned only `not allowlisted` and `env: option -0 in -0 is not listed`. The control `cat -A <<<x` also reported `here-input to non-allowlisted command`. The new exception at `docs/design/specs/policy-gate/v1.md:849` extends beyond launchers that interpret stdin as code. Narrow it and cover a denied shape with a command row alongside the existing partial-match test (`tests/test_gate_allowlist.py:230`).
- **T5** — I observed the arguments to `live.resolve` at `src/nl_shell/gate/__init__.py:351`. A standalone `ls -a` reached it as a candidate. With `ls -a; ls -a >out`, both arrived as `mutating` and the only final reason was `output redirection: >out`. Keep that reason and the overall floor while evaluating the first command independently, as §1 requires (`docs/design/specs/policy-gate/v1.md:70`). The current candidate helper ties the controls to the temporary §7 message (`tests/test_gate_allowlist.py:46`, `brief.md:33`).

### Evidence limits

- **Parser versions** — The target pins bashwalker 0.3.0, tree-sitter 0.27.0 and tree-sitter-bash 0.25.1 (`pyproject.toml:20–22`). I used those versions for both C4 legs. With bashwalker 0.2.1 from `brief.md:17`, all 147 allowlist tests passed, but the same 112 other tests failed on the base and the patch. The brief’s version is stale.
- **Runtime** — My suite run had 8,555 passes, three skips and 54 failures. Socket creation returned `PermissionError` in reader and teacher tests, including `tests/test_teacher_client.py:163` and `tests/test_teacher_endpoint.py:194`. I reran all three affected test files on the base and compared failing test IDs. The sets were identical.
- **Prior work** — The brief records a path check covering merged #203, #255 and #267 and closed-unmerged #227 (`brief.md:20`). A history query over all 15 changed paths returned only `6eac947`, the local base snapshot. There is no remote or later closed-PR history in this bundle.
- **Documentation** — I reran all six checker tests, immutability, 94 relative links and the index of 30 ADRs with no failures (`gate-logs/host-docs.log:18–23`).

<!-- pdca:leaf-complete -->
