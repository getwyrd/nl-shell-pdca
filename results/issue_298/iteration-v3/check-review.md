Review Ubuntu 26.04 `env` split-string classification so proven argv gets its inner policy and uncertain forms retain the unreadable-code floor.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines when the Ubuntu grammar may lower classification and preserves independent refusals and shared budgets. The acceptance cases distinguish decoded argv, literal stdin and forwarding (`brief.md:5`, `brief.md:23`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed, the short, long and empty-string cases failed on `destructive` versus `mutating` in both origins (`tests/test_gate_env_split.py:54`). |
| C3 Change | PASS | The change stays within the target grammar, classifier, regression tests and required policy docs. The loader-assignment and literal-stdin tests pin the carry-forward decisions (`targets/ubuntu-26.04/commands.toml:246`, `tests/test_gate_env_split.py:343`, `tests/test_gate_env_split.py:365`). |
| C4 Verification (red→green) | PASS | The independent run produced 145 assertion failures before the fix and all 255 split cases passed after restoration. The separate pinned-walker check passed, and the frozen gate agrees (`gate-logs/C4-verify.log:15`, `gate-logs/C4-verify.log:6274`). |
| C5 Causal adequacy | PASS | Recovering effective argv addresses the loss of inner policy facts. Whole-word elevation, forbidden stdin and shared budget exhaustion still produce their own refusals (`src/nl_shell/gate/rules.py:875`, `tests/test_gate_env_split.py:238`, `tests/test_gate_env_split.py:251`, `tests/test_gate_env_split.py:422`). |
| T1 Structure | PASS | The target selects the grammar and invalid policy fails closed, keeping target syntax out of shared policy decisions (`targets/ubuntu-26.04/commands.toml:246`, `tests/test_gate_env_split.py:442`). |
| T2 Shape | PASS | The policy spec, threat model and architecture describe the conditions for a lower confirmation class. An independent path comparison confirmed the threat-model update alongside all affected policy files (`gate-logs/T2-threat-model.log:10`, `.oss-scanner/threat_model.md:276`, `docs/design/architecture/08-crosscutting-concepts.md:89`). |
| T3 Runtime | PASS | The frozen whole suite recorded 5,766 passed and two skipped. After loading the missing display dependencies and retrying the local failures, the remaining 52 failures all traced to sandbox socket permissions (`gate-logs/T3-suite.log:102`, `reviewer-suite-retry.log:644`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish. The independent host docs rerun passed immutability, link and ADR checks (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:21`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Restore and test the planned fallback for unreviewed optional signal forms — `env --block-signal=INT -S 'true'` and the same option inside the split each returned `mutating` with no unreadable-code reason in both origins (`brief.md:13`, `targets/ubuntu-26.04/commands.toml:238`, `src/nl_shell/gate/rules.py:762`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that uutils 0.10.0 semantics are the right deployment boundary and that the documented loader and lookup assumptions are acceptable for a lower confirmation class. Sign off on the stacked change after its forwarding prerequisite lands (`.oss-scanner/threat_model.md:288`, `brief.md:59`). |

The disposable base had the same tree as the head of the still-open forwarding prerequisite. The independent red-to-green run used that folded base. [PR #313](https://github.com/getwyrd/nl-shell/pull/313)

Prior art was checked on all eight affected paths in merged main history and against the file list of the sole closed, unmerged PR. The merged history supplies the target policy, literal Bash assessment and loader protections. The closed PR touched only the linked-issue workflow. [Target policy PR](https://github.com/getwyrd/nl-shell/pull/282) · [Walker pin PR](https://github.com/getwyrd/nl-shell/pull/290) · [Closed PR files](https://github.com/getwyrd/nl-shell/pull/227/files)

The local suite initially lacked `prompt_toolkit` and `wcwidth`. With the cached dependencies supplied, 115 of the 167 failed cases passed on retry. The other 52 failed when opening, binding or connecting to local sockets. The escalation request to rerun those tests with sockets enabled could not be completed. The T3 verdict uses the full frozen run, where the reader and teacher suites ran. Separate target, vector and architecture checks passed locally with 678 passed and one skipped.

Inert `printf` probes on the installed uutils 0.10.0 matched the decoder for quoting, escaped delimiters, comments, truncation and rejected double-quoted `\c`. [Tagged uutils grammar](https://github.com/uutils/coreutils/blob/0.10.0/src/uu/env/src/split_iterator.rs#L128-L330)

<!-- pdca:leaf-complete -->
