Issue #305 fixes missing Ubuntu 26.04 policy-gate refusals when an elevating command can inherit a feed from shell text the gate reads.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines which inputs require hard refusal, what proves stdin was replaced, and which original verdicts must survive for both origins (`brief.md:11`, `brief.md:36`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the classifier ran and failed the inherited-feed assertions. The typed elevation case returned `privileged` with `rejected=False` (`tests/test_gate_bash_stdin.py:293`, `review-red.log:21`). |
| C3 Change | PASS | The rejected and accepted controls cover the requested nested stdin and complete `bash -c` boundaries, and check that original reasons survive (`tests/test_gate_bash_stdin.py:289`, `tests/test_gate_bash_stdin.py:766`, `tests/test_gate_bash_stdin.py:933`). |
| C4 Verification (red→green) | PASS | On the folded base, 564 of 971 tests failed with the production patch stashed. After restoration, all 971 passed with the pinned parser and walker. The frozen gate recorded the same counts (`gate-logs/C4-verify.log:25`, `gate-logs/C4-verify.log:16030`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve target names formed by interior numbers while keeping brace work bounded. Endpoint sampling can drop a digit-bearing wrapper name before the feed check considers it (`src/nl_shell/gate/braces.py:174`, `src/nl_shell/gate/rules.py:835`, `targets/ubuntu-26.04/commands.toml:188`). |
| T1 Structure | PASS | Nested assessments share the walk and command budgets, and malformed wrapper proofs fail closed at policy load (`src/nl_shell/gate/__init__.py:207`, `src/nl_shell/gate/rules.py:239`, `tests/test_gate_bash_stdin.py:1158`). |
| T2 Shape | PASS | The changed security surface has matching sections in the threat model, spec and architecture. The threat-model path check and host docs checks passed on rerun (`.oss-scanner/threat_model.md:283`, `docs/design/specs/policy-gate/v1.md:216`, `docs/design/architecture/08-crosscutting-concepts.md:74`). |
| T3 Runtime | PASS | The frozen suite passed 7,771 tests with two skips. The local suite passed 7,718, with 52 socket-related failures that also reproduced on the base and three skips (`gate-logs/T3-suite.log:129`, `review-suite.log:2372`, `tests/test_reader.py:291`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The contribution audit runs at publish, and the separate host docs gate passed (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:21`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether the Ubuntu target can rely on the documented name and wrapper proofs, given the remaining assumptions about inherited functions, replaced executables, symlinks and service-manager stdin (`.oss-scanner/threat_model.md:289`, `.oss-scanner/threat_model.md:310`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the added hard refusals protect elevation while leaving the supported interactive workflows usable with the documented stdin redirect and wrapper exceptions (`docs/design/specs/policy-gate/v1.md:228`, `docs/design/specs/policy-gate/v1.md:348`). |

**Brace range evidence.** With the harmless word `item{-10..10}`, Bash 5.3.9 emitted 21 words including `item0`. The scanner emitted eight and omitted `item0`. The signed-endpoint comparison keeps its inputs at eight members or fewer, and the `run0` case has a single member. The threat model’s claim that a brace list cannot hide a target name needs to account for interior members (`tests/test_gate_bash_stdin.py:521`, `tests/test_gate_bash_stdin.py:1056`, `.oss-scanner/threat_model.md:300`).

**Prior art and ordering.** Checked main’s commit history for all nine affected paths. The relevant merged changes include the original feed rule, readable stdin scripts, inherited cwd and the loader floor. The sole closed-unmerged PR, #227, touched a workflow outside those nine paths. The matching prerequisite PRs #313, #314 and #315 were open at review time. The disposable review target contained their folded base `4786094`, and the restored patch matched the supplied diff. [#282](https://github.com/getwyrd/nl-shell/pull/282) · [#294](https://github.com/getwyrd/nl-shell/pull/294) · [#312](https://github.com/getwyrd/nl-shell/pull/312) · [#227](https://github.com/getwyrd/nl-shell/pull/227) · [#313](https://github.com/getwyrd/nl-shell/pull/313) · [#314](https://github.com/getwyrd/nl-shell/pull/314) · [#315](https://github.com/getwyrd/nl-shell/pull/315)

**Wrapper evidence.** Harmless descriptor probes saw `/dev/null` for default `xargs` and `find -ok`, and the original pipe for `xargs -a FILE`. The sandbox denied access to the systemd user bus. The systemd mode evidence comes from classifier fixtures and the prior live check on systemd 259 recorded in `brief.md:76`. To repeat the two basic modes on the reference host with a running user manager, run these from a writable scratch directory. Expect a `pipe:[…]` in the first case and `/dev/null` in the second.

```sh
printf 'probe\n' | systemd-run --user --wait --collect --quiet --pipe /usr/bin/readlink /proc/self/fd/0
printf 'probe\n' | systemd-run --user --wait --collect --quiet \
  --property="StandardOutput=append:$PWD/review-systemd-fd.log" /usr/bin/readlink /proc/self/fd/0
tail -n 1 review-systemd-fd.log
```

**Local runtime caveat.** The sandbox denied TCP and Unix socket creation. All 52 affected reader and teacher tests failed again with the patch stashed. The request to rerun the loopback test outside the sandbox was rejected (`review-socket-baseline.log`).

<!-- pdca:leaf-complete -->
