Issue #198 asks the gate to identify read-only candidates from the selected target’s argument and stdin rules while keeping confirmation mandatory.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm that the current base supersedes the parser version in the brief — both legs exercised the base’s pinned bashwalker 0.3.0 and tree-sitter-bash 0.25.1, leaving 0.2.1 untested (`brief.md:17`, `pyproject.toml:20`, `tests/test_bashwalker_pin.py:34`). |
| C2 Reproduction (red pre-fix) | PASS | With production changes stashed and the target ID supplied, `ls -la`, `cat` and `foo <<<x` each returned unrejected `mutating` with only `not allowlisted` (`gate-logs/C4-verify.log:1469`, `gate-logs/C4-verify.log:3981`, `gate-logs/C4-verify.log:5109`). |
| C3 Change | NEEDS-HUMAN | Confirm no later merged or rejected work supersedes this assessment — the path review covers merged work and closed #227 at `ebac952`, but the supplied history contains only the snapshot of `2ea4d5e` (`brief.md:20`, `brief.md:12`). |
| C4 Verification (red→green) | PASS | I reproduced 317 failures among 3,019 tests with the fix stashed and 3,019 passes afterward. The three anchors gained their specific reasons and still required confirmation (`gate-logs/C4-verify.log:53`, `gate-logs/C4-verify.log:11959`, `tests/test_gate_allowlist.py:122`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve the explicit stdin warning alongside a later option denial — `cat README.md - -A` loses it for both origins even though the scanner still reports both operands (`src/nl_shell/gate/allowlist.py:148`, `src/nl_shell/gate/allowlist.py:209`, `brief.md:6`). |
| T1 Structure | PASS | The matcher uses the command layer’s option scanner, and tests observe each candidate before the live stub can obscure a wrong decision (`src/nl_shell/gate/rules.py:1806`, `tests/test_gate_allowlist.py:55`). |
| T2 Shape | PASS | The threat model and architecture distinguish assessment from permission to run, and vectors 19–20 exercise the shipped policy (`.oss-scanner/threat_model.md:466`, `docs/design/architecture/05-building-block-view.md:81`, `targets/ubuntu-26.04/gate-vectors.toml:115`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen suite recorded 8,716 passes and 2 skips. All 54 local failures showed socket permission errors in reader or teacher tests (`gate-logs/T3-suite.log:143`, `tests/test_reader.py:291`, `tests/test_teacher_client.py:163`). |
| T4 Contribution | N/A | The PR description is drafted after Check, so publish must rerun the contribution audit. The separate host documentation checks passed independently (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:21`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Bound the selected target metadata read — every assessment rereads all of `target.toml` without a byte cap or deadline before the allowlist limit applies (`src/nl_shell/gate/allowlist.py:97`, `src/nl_shell/targets.py:158`, `AGENTS.md:89`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether assessment alone meets #198 and confirm #12 owns installed-policy trust, vector reconciliation and any change to §2’s mixed-stdin wording before live use (`brief.md:45`, `src/nl_shell/gate/live.py:17`). |

### Evidence for iteration

- **Mixed stdin (P2)** — With the shipped target, `cat README.md -` reports `explicit stdin operand at the terminal: -`. Appending `-A` leaves only `not allowlisted` and the option denial. The trailing option cannot consume either earlier operand. The same loss occurs with `/dev/stdin`. Both versions stay `mutating`. Cover the combination alongside the separate cases at `tests/test_gate_allowlist.py:264` and `tests/test_gate_allowlist.py:278`, retaining a redirected control.
- **Metadata read (P2)** — I traced the additional read to the selected fixture folder. After loading the 396-byte target I appended a TOML comment, bringing it to 262,543 bytes. The match survived. A malformed final byte then changed the result to `not allowlisted`, confirming the loader processed the tail. The 256 KiB cap at `src/nl_shell/gate/allowlist.py:104` covers only the subsequent allowlist read. Bound revalidation or avoid the extra read while preserving target containment.

### Other checks

- The earlier regressions passed in the rerun. Only the first invocation in `ls -a; ls -a >out` qualified. Both `env -0 <<<x` and `git apply <<<x` reported here-input, as did the loop with either a here-document or a here-string (`tests/test_gate_allowlist.py:196`, `tests/test_gate_allowlist.py:316`, `tests/test_gate_allowlist.py:366`).
- All six documentation checker tests passed, immutability held, and the checks found zero broken links among 94 links and zero index problems across 30 ADRs (`gate-logs/host-docs.log:18`).
- The independent suite run had 8,661 passes, 3 skips and 54 failures. The sandbox denied socket operations in one reader test, 51 teacher client tests and two endpoint tests. I reproduced the reader failure separately at socket creation. The frozen run reported five PTY warnings (`gate-logs/T3-suite.log:139`).

<!-- pdca:leaf-complete -->
