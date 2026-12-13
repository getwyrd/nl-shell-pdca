# Issue 204 builder notes

## The change after sign-off

In the uncertain argv scan, finding the word `find` warrants checking for a destructive action. It also leaves open the possibility that a later word identifies a different command. The first check already ran. Its early return discarded the second. The patch removes `find` from that return condition so the existing loop assesses the remaining whole words. Both effects contribute to the same verdict. See `src/nl_shell/gate/rules.py:271`, `:289–318` and `:503–530` in the patched target.

I kept the change in the unknown-wrapper scan. Adding another scan inside `find_actions` would also change a proven command position, where a pattern such as the argument of `find . -name su` has a known purpose. The ordinary command dispatch and the option-arity step establish that distinction at `src/nl_shell/gate/rules.py:333–346` and `:528–530`. The control at `tests/test_gate_commands.py:937` exercises it. The destructive find-action control at `tests/test_gate_commands.py:935` requires the existing evaluator to keep contributing its own reason.

## Refuting the regression

- **(a) Genuine red.** With the carried implementation and the new test, the project suite wrapper reported **18 failed, 6 passed**. With the return condition fixed, **24 passed**. Restoring just the premature return reproduced the same 18 failures. Reapplying the narrow change passed all 24 cases again (worktree logs `.builder/find-reverted.log:129` and `.builder/find-restored.log:3`). These runs selected `test_find_in_uncertain_argv` from `tests/test_gate_commands.py:924–944`. Separately, a C4 run selecting `test_public_stub_verdicts` passed all four cases, reversed the bundle's production hunks, failed all four named verdict assertions at `tests/test_gate_commands.py:47` with the original `mutating, False` result, and restored production. See worktree logs `.builder/find-before.log:129`, `.builder/find-after.log:3` and `.builder/c4-public.log:117–123`.
- **(b) Production path.** The new test calls the public gate with the shipped target at `tests/test_gate_commands.py:51–57,940–944`. Policy loading and walker dispatch run at `src/nl_shell/gate/__init__.py:159,170,195–199` and `src/nl_shell/gate/rules.py:615–618`. The four stub tests also enter through the real CLI and REPL assessment. Their scripted input ends at EOF and captures the assessment at `tests/test_gate_commands.py:15–48`, following the startup seam at `tests/test_targets.py:139–168`. All command examples are classifier inputs.
- **(c) Fixture includes the fault.** Six literal wrapper prefixes place `find` before the complete forbidden sudo invocation. Both origins must produce a privileged rejection with the stdin-option reason. The shell-opening case requires the later shell reason even when the outer sudo already supplies the privilege floor. The recursive-removal pair distinguishes a raised class from an ordinary file operand. See `tests/test_gate_commands.py:924–944` and the real policy at `targets/ubuntu-26.04/commands.toml:7,97,228,332`.

## Cumulative patch on the target

The worktree began at the brief's integration commit `69aeda5`. Its tree and `origin/main` at `0085a2d` both resolve to `7479be00f6ad7efaa233013750af117d964acb09`. I applied the implementation patch identified by the carry-forward to that clean base and made the narrow change above. The bundle contains the cumulative diff. The line references below are on the patched target unless labeled base.

- **Target selection and verdict composition.** The CLI uses the prompt selection at `src/nl_shell/cli.py:56–65` for both startup paths at `:99–114`. The REPL carries it through its constructors and gate fallback at `src/nl_shell/repl.py:152,169,186,199,246–268`. Confirmation re-assesses through the callback at `src/nl_shell/repl.py:322–339`. Standalone confirmation uses the ID when it supplies the classifier at `src/nl_shell/confirm.py:41–45,69–70,81–86`. The public gate combines the command verdict with shell and model verdicts at `src/nl_shell/gate/__init__.py:140–159,195–210`, reusing the decision-C boundary at `:136–151` (base `:143–156,199–206`).
- **Policy and evidence boundaries.** The old stub at base `src/nl_shell/gate/rules.py:26–28` is replaced by schema validation at patched `:81–190`, trusted-root and file containment checks at `:193–205`, stdin facts at `:238–258`, and the assessment and option scanner at `:261–618`. The containment peer is `src/nl_shell/targets.py:27–28,145–169`. The walker and OS-data boundaries are recorded at `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:31–46` and `docs/design/adr/0023-os-targets.md:35–54`.
- **Data and published behavior.** Elevation and wrapper grammars start at `targets/ubuntu-26.04/commands.toml:7,169`, find and subcommands at `:228,238`, filesystem and signal effects at `:332,357,363`, interpreters at `:372`, screen at `:498` and builtin floors at `:524`. Reference version and per-path records begin at `targets/ubuntu-26.04/inventory.toml:1–11`. Regeneration uses package and filesystem metadata at `scripts/harvest_inventory.py:20,43`. Updated verdict vectors are at `targets/ubuntu-26.04/gate-vectors.toml:46,81–173`. The spec publishes the command rules, dynamic stdin limitation and remaining path checks at `docs/design/specs/policy-gate/v1.md:112–170,310`. The threat model replaces the former stub statement and records the separate §7 and §8 gaps at `.oss-scanner/threat_model.md:231–239`.
- **Test seams.** Target selection reaches existing callers at `tests/test_agent_loop.py:151`, `tests/test_backend.py:135,237–239,429,583,594,619`, `tests/test_charsafety.py:71`, `tests/test_gate_words.py:29,33,54,62,69,76`, `tests/test_input_modes.py:79,164`, `tests/test_policy_gate.py:57,140–230,721,764–769,823,863`, `tests/test_repl.py:35,178`, `tests/test_targets.py:147–153`, `tests/test_teacher_client.py:737`, `tests/test_teacher_endpoint.py:86–97` and `tests/test_turn_pipeline.py:126,384,405–406,441`.
- **Command regression and usage audit.** Independent expectations begin at `tests/test_gate_commands.py:36,60,187,344`, policy isolation at `:395,427`, and inventory and live-audit checks at `:454,659–760`. The alias and scope sets, probe, comparison and restrictions are at `tests/gate_usage.py:33,166,222,241,299,352,396`. The audit reads reviewed records from `tests/fixtures/gate-usage/exceptions.toml:1`, `tests/fixtures/gate-usage/packages.toml:1` and `tests/fixtures/gate-usage/restricted-scopes.toml:4`.

## Reference-lane verification

On Ubuntu `26.04.1 LTS (Resolute Raccoon)`, as uid 1000 with both sudo packages installed, the project wrapper ran `tests/test_gate_commands.py -k live_usage`. The reference test **ran and failed**. It matched 69 alias/scope option sets, validated four SSSD permission exclusions, and reported nine unavailable help listings. The sudo and sudoedit families reported the sandbox's no-new-privileges restriction. The two CIFS aliases reported unavailable setuid operation, and chage and gpasswd could not open the audit interface. The probe and final coverage assertion are at `tests/gate_usage.py:33–52` and `tests/test_gate_commands.py:749–759`. See `.builder/live-usage.log:105–125`.

NEEDS-HUMAN external dependency: reference-package-help — the lane must expose the installed programs' real help to the test user. Equality for nine alias/scope pairs remains unverified.

```toml
[[doctor.checks]]
id = "reference-package-help"
cmd = """export LC_ALL=C; for name in sudo sudo.ws sudo-rs sudoedit sudoedit-rs chage gpasswd; do timeout 5s /usr/bin/$name --help </dev/null 2>&1 | grep -q -- '--help' || exit 1; done; for name in mount.cifs mount.smb3; do timeout 5s /usr/sbin/$name --help </dev/null 2>&1 | grep -q 'user=' || exit 1; done"""
hint = "Run as the normal reference-lane user on the provisioned host with working package help, setuid metadata and the system audit interface."
level = "MISSING"
```

Full C4 stopped in its patched leg with **52 failed, 1,341 passed, 1 skipped**. One failure was the live audit. The others occurred in the teacher client (49) and teacher endpoint (2) tests. The local servers at `tests/test_teacher_client.py:153–162` require Unix-domain and loopback sockets. Socket operations returned EPERM here. See `.builder/c4.log:2312–2366`. The unfiltered command test file alone reported **567 passed, 1 failed, zero skipped**, with the live audit as its only failure (`.builder/command-tests.log:34–35`).

NEEDS-HUMAN external dependency: local-test-sockets — the restricted lane denies the socket operations required by the existing suite, blocking full C4 and T3 verification.

```toml
[[doctor.checks]]
id = "local-test-sockets"
cmd = """python3 -c 'import socket; a, b = socket.socketpair(); s = socket.socket(); s.bind(("127.0.0.1", 0)); s.listen(1); c = socket.create_connection(s.getsockname(), timeout=2); v6 = socket.socket(socket.AF_INET6); v6.bind(("::1", 0))'"""
hint = "Run the suite in the normal test lane with Unix-domain sockets and IPv4 and IPv6 loopback listeners available."
level = "MISSING"
```

Full T3 reported **53 failed, 2,020 passed, 2 skipped**. The report shows the live audit failure and denied socket operations, including the Unix listener bind at `tests/test_teacher_endpoint.py:186`. One skip requires the existing VM test lane and one requires IPv6 loopback. See `.builder/t3.log:32–55,165–181` and `tests/test_teacher_client.py:593–598`.

NEEDS-HUMAN external dependency: reference-vm-test-lane — the existing VM-only command-provider test skipped in this builder. Zero-skip T3 needs the designated reference test VM.

```toml
[[doctor.checks]]
id = "reference-vm-test-lane"
cmd = 'test "${NL_SHELL_TEST_VM:-}" = 1'
hint = "Use the project's designated reference test VM with its existing VM suite configuration."
level = "WARN"
```

On the provisioned lane, use the standard Check environment with `PDCA_WORKTREE` pointing to the patched target and `PDCA_BUNDLE` to this bundle. From the driver checkout run the live test as the lane user, then the unfiltered gates:

```sh
PYTEST_ADDOPTS='tests/test_gate_commands.py -k live_usage -rA' ./engine/scripts/run-suite.sh
./engine/scripts/run-verify.sh
./engine/scripts/run-suite.sh
```

The live test must pass and the full C4 reversal must fail the named public verdict cases. The unfiltered gates run at `pdca.toml:960–961` in the driver. This builder has established the classifier regression locally. Reference-lane sign-off remains pending.

## Patch and commit-hook checks

The cumulative patch passed `git diff --cached --check` and `git apply --cached --check` on an index loaded from `origin/main`. The standalone test was byte-identical to the test in the patched worktree. I staged the exact patch in a worktree-local temporary index and ran the target's installed `git hook run pre-commit` with that index and its blob store. Both gitleaks checks passed. The machine-local filename hook found no matching staged path. See `.pre-commit-config.yaml:17–39` and worktree log `.builder/hook.log:1–3`.
