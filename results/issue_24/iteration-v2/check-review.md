Issue #24 asks for 13 Ubuntu 26.04 privilege-prompt observations, dated guest evidence and an offline replay test for #13.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Resolve which spec and architecture updates belong in the three-file plan. The target-file rule requires both, while the PTY spec delegates sudo prompts to ADR-0015 (`brief.md:14`, `brief.md:58`, `AGENTS.md:69-71`, `docs/design/specs/pty-protocol/v1.md:28-29`). |
| C2 Reproduction (red pre-fix) | FAIL | The corpus is absent, but focused pytest exited 4 because the test file was also absent. No test collected to demonstrate the required assertion failure (`brief.md:7`). |
| C3 Change | FAIL | The zero-byte `patch.diff` supplies none of the corpus, dated findings or test. The clean target also lacks all three, leaving #13 without replay inputs (`brief.md:6`, `docs/design/adr/0015-sudo-handling-v2.md:81-83`). |
| C4 Verification (red→green) | N/A | Unverifiable. The gate exited 77 before pytest and there was no change to stash or restore. Neither a passing corpus nor rejection of invalid cases was demonstrated (`gate-logs/C4-verify.log:7-10`, `brief.md:7`). |
| C5 Causal adequacy | NEEDS-HUMAN | Arrange access to the disposable stock guest. Both read-only libvirt connections were denied, so there is no independent observation of the default prompt or override precedence to establish guest origin (`brief.md:16`, `brief.md:50-52`). |
| T1 Structure | FAIL | The required offline test is missing. No independent check enforces the 13 IDs, byte encoding or outcome constraints, even though that test can collect without a guest (`brief.md:17`, `brief.md:32-44`). |
| T2 Shape | N/A | The threat-model scanner found no changed paths to assess. Its zero exit provides no evidence about future target data (`gate-logs/T2-threat-model.log:7-10`). |
| T3 Runtime | PASS | The frozen run shows 8,463 passed, 2 skipped and 5 warnings on the unchanged tree. This resolves the prior suite failure for this run only and gives no coverage of #24 (`gate-logs/T3-suite.log:139-140`, `brief.md:61-62`). |
| T4 Contribution | FAIL | Both docs attempts stopped at the empty patch after six checker tests passed. I reproduced Git exit 128. The separate contribution check exited 0 without further output (`gate-logs/host-docs.log:24-27`, `gate-logs/host-docs.log:42-45`, `gate-logs/T4-contribution.log:7-9`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the reported closed-unmerged PR file search covers all three paths before ruling out rejected work. Local history has no hits, and the bundle contains only the summary of the PR search (`brief.md:19`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether #13 can replay the stock behavior without exposing input. Zero of 13 cases could be matched to output bytes, status and provenance. Keep #24 open until #13 uses the vectors (`brief.md:11`, `brief.md:50`). |

### Independent checks

- The clean target's HEAD and local `origin/main` both resolve to `2ea4d5e`. For each path in `brief.md:6`, `git ls-tree HEAD` and `git log --full-history` on both `origin/main` and all available refs returned no entries. The cited precedent `59ce736` added `targets/ubuntu-26.04/gate-vectors.toml:1-10`, which covers policy decisions.
- The focused run used `python3 -B -m pytest -p no:cacheprovider -q tests/test_sudo_pty_vectors.py`. Full-suite collection in this reviewer environment stopped at the missing `bashwalker` import (`src/nl_shell/gate/rules.py:16`, `pyproject.toml:20`). T3 therefore rests on the captured run.
- I reran all six docs checker tests successfully. Separate checks on the base found zero broken links among 94 and zero ADR index problems among 30 ADRs. `git apply --check` reported “No valid patches in input”, so there was no proposed tree to check for immutability.
- For the next evidence review, the password and warm-cache rules are at `.oss-scanner/threat_model.md:138-146`, sudo passthrough is at `docs/design/architecture/08-crosscutting-concepts.md:163-166`, and the existing vector read is at `tests/test_policy_gate.py:1490-1492`. The corresponding line ranges in `brief.md:14` and `brief.md:18` have shifted.

### Guest checks still owed

Both `virsh --readonly --connect qemu:///session list --all --name` and the same check against `qemu:///system` returned “Operation not permitted”. No host privilege commands ran. The review inputs contained no `manual-validation.md`.

1. On the disposable guest only, verify the snapshot, stock defaults, locale and package versions against `targets/ubuntu-26.04/target.toml:29-33`. Use a real PTY and the password-required dummy account in `brief.md:15`. Capture output only and discard any run that echoes input.
2. Independently repeat the recorded cold default interaction with neither override, then reset credentials and repeat with distinct environment and option prompts. Require a PTY prompt for the default and identify which override actually appeared from the second capture (`brief.md:32-35`).
3. For each shipped ID, decode the offset hexdump, recompute SHA-256 over the full output, compare the selected ranges with replay bytes, and verify status and routing separately for non-prompt outcomes (`brief.md:24-26`, `brief.md:50`).
<!-- pdca:leaf-complete -->
