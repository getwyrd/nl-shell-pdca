Review #298, which classifies reviewed Ubuntu uutils `env` split strings by the command they launch and keeps conservative policy for unproven forms.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The acceptance criteria identify when a literal command earns the ordinary wrapper floor and when uncertainty or an existing refusal must still govern confirmation (`docs/design/specs/policy-gate/v1.md:301`, `docs/design/specs/policy-gate/v1.md:316`). |
| C2 Reproduction (red pre-fix) | PASS | On the stashed base, the short, long and empty-with-trailing-argv controls failed verdict equality in both origins with `destructive` instead of `mutating` (`tests/test_gate_env_split.py:54`). |
| C3 Change | PASS | Both origins retain the unreadable-code floor for unresolved option values and signal forms, and the decoded command still receives the independent stdin refusal (`tests/test_gate_env_split.py:177`, `tests/test_gate_env_split.py:197`, `tests/test_gate_env_split.py:324`). |
| C4 Verification (red→green) | PASS | With the test retained, the independent stash rerun reproduced 173 assertion failures before the fix and all 331 tests passed after restoration, matching `gate-logs/C4-verify.log:7196` and `gate-logs/C4-verify.log:16`. |
| C5 Causal adequacy | PASS | A proven split now reaches ordinary argv policy, which addresses the lost command semantics while preserving uncertainty and independent refusals. Real uutils 0.10.0 agreed on the inert delimiter, comment, termination and split-pass controls (`src/nl_shell/gate/rules.py:765`, `src/nl_shell/gate/rules.py:882`). |
| T1 Structure | PASS | Target selection keeps the version-specific grammar confined to the Ubuntu policy, and the decoder handles text without running a program (`targets/ubuntu-26.04/commands.toml:243`, `src/nl_shell/gate/uutils_env.py:28`). |
| T2 Shape | PASS | The spec, architecture and threat model describe the new trust boundary and its residual risks. The inspected security-path changes and threat-model update agree with `gate-logs/T2-threat-model.log:10` (`docs/design/architecture/08-crosscutting-concepts.md:89`, `.oss-scanner/threat_model.md:276`). |
| T3 Runtime | PASS | The local gate suite passed 4,346 tests with one skip, including shared walker and command exhaustion with the pinned parser and walker. The frozen full suite passed 5,842 tests with two skips and supplies the listener-dependent evidence (`tests/test_gate_env_split.py:495`, `gate-logs/T3-suite.log:103`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit reruns at publish. Independently rerun host docs checks passed (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:21`). |
| T5 Judgment | NEEDS-HUMAN | Confirm [PR #313](https://github.com/getwyrd/nl-shell/pull/313) lands first. It was open at review time, and the verified base already contains its Bash stdin support (`src/nl_shell/gate/rules.py:967`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the documented refusal gap for an unestablished `env` is acceptable for #298 — the unreadable-code floor still applies and an input whose refusal depends solely on decoded argv can remain confirmable (`.oss-scanner/threat_model.md:296`). |

Prior art was checked against main's history for all eight affected files and against the changed paths of the only closed, unmerged PR, #227. The existing target policy and launcher work appear in merged history. Both new files have no main history, and #227 touched only a workflow file. [Main history](https://github.com/getwyrd/nl-shell/commits/main/) · [PR #227 files](https://github.com/getwyrd/nl-shell/pull/227/files)

The local sandbox denied IPv4 socket creation and failed the Unix-domain teacher fixture during socket setup (`tests/test_teacher_client.py:158`). The frozen full-suite result is the evidence for that part of T3. The local red and green runs exercised real tree-sitter-bash 0.25.1 and bashwalker 0.2.1, including its work counter (`src/nl_shell/gate/parse.py:230`).

<!-- pdca:leaf-complete -->
