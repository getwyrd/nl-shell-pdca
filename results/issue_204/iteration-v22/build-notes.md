# Issue 204 builder notes

**Sign-off status.** The selected-target classifier passes the portable command contract. The reference live audit ran and failed. Full C4 and T3 still need the ordinary reference lane. The two missing execution conditions and pasteable doctor checks are below.

The patch targets `origin/main` at `0085a2d`. Its tree matches the assigned folded base `69aeda5` (`7479be00f6ad7efaa233013750af117d964acb09`). I applied the patch named in the carry-forward block as the starting implementation. Source citations below use the patched worktree unless marked **base**. Applying the finished diff to a second index initialized from `origin/main` reproduced the staged tree `84ec22f2d5029de19a9696548f988e502c6fd9e9`. The test in the bundle is byte-identical to the test in the patch.

## Policy and integration

- The CLI selects the target once and passes its ID on both startup paths. REPL assessment and standalone confirmation use that ID. Confirmation callbacks keep their existing signature. See `src/nl_shell/cli.py:56`, `src/nl_shell/cli.py:103`, `src/nl_shell/cli.py:111`, `src/nl_shell/repl.py:246`, `src/nl_shell/repl.py:268`, `src/nl_shell/repl.py:322`, `src/nl_shell/repl.py:338`, `src/nl_shell/confirm.py:41` and `src/nl_shell/confirm.py:82`.
- The public gate loads and validates the selected table, combines the command verdict with the shell assessment, and uses decision C for a policy or assessment failure. The loader checks both the target folder and the resolved policy file against the trusted root. See `src/nl_shell/gate/__init__.py:136`, `src/nl_shell/gate/__init__.py:159`, `src/nl_shell/gate/__init__.py:197`, `src/nl_shell/gate/rules.py:81`, `src/nl_shell/gate/rules.py:175`, `src/nl_shell/gate/rules.py:193` and the target-loading peer at `src/nl_shell/targets.py:27` and `src/nl_shell/targets.py:145`. The stub and its integration point are at **base** `src/nl_shell/gate/rules.py:26` and `src/nl_shell/gate/__init__.py:199`.
- Stdin attribution, whole-argument conservative raises, command and option assessment, and find actions use walker facts. Elevation, argv wrappers, subcommands, destructive actions, interpreters, builtins and installed privilege helpers are target data. See `src/nl_shell/gate/rules.py:238`, `src/nl_shell/gate/rules.py:289`, `src/nl_shell/gate/rules.py:323`, `src/nl_shell/gate/rules.py:359`, `src/nl_shell/gate/rules.py:502`, `src/nl_shell/gate/rules.py:530`, and `targets/ubuntu-26.04/commands.toml:7`, `:169`, `:238`, `:332`, `:372`, `:524` and `:653`. The walker and OS-data boundaries are recorded at `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:33` and `docs/design/adr/0023-os-targets.md:37`. The privilege rules derive from `docs/design/adr/0013-policy-gate-v2.md:36` and `docs/design/adr/0015-sudo-handling-v2.md:41`.
- The published spec, threat model and vectors identify the remaining text, stored-code, path and dynamic-stdin gaps. See `docs/design/specs/policy-gate/v1.md:127`, `:150`, `:156`, `:166` and `:310`, `.oss-scanner/threat_model.md:231` and `targets/ubuntu-26.04/gate-vectors.toml:49`. A separate run of `scripts/harvest_inventory.py:44` reproduced all 214 records of `targets/ubuntu-26.04/inventory.toml:1` byte for byte.

## Carry-forward changes

**Screen.** On this host, screen 4.9.1-3ubuntu2 prints a 14-column syntax field in its help. The description for `-m` starts with “ignore”. Consuming that verb as a metavar made the runtime scanner consume the next command as an option value. The audit now reads the syntax column. It exercises flags, option combinations, optional values and a long spelling with a single space before its description. The other parsers read delimited option forms, synopsis tokens, or named usage sections. See `tests/gate_usage.py:59`, `:118`, `:129`, `:200`, `:318`, `:340` and `tests/test_gate_commands.py:569`.

The target declares `-m` as a flag and `-s` as a shell-program value. The latter uses the existing code effect and whole-word elevation assessment. The independent tests distinguish session names, shell names and quoted command text and compare the required examples with an unknown wrapper for both origins. See `targets/ubuntu-26.04/commands.toml:498`, `src/nl_shell/gate/rules.py:347`, `:393`, `:575`, and `tests/test_gate_commands.py:258` and `:267`. No payload or proposed command was executed.

**SSSD.** The four named helpers remain in required coverage. I used the scope-exclusion option authorized at `brief.md:121`. Each exclusion binds the fixed alias and scope, installed package version, file mode, lack of execute access and exact readable package-manifest entry. The manifest identifies a build. It supplies no usage text. An executable helper takes the live path. The permission exclusion also requires a privileged operands row with no declared options. Typed and proposed invocations with an unreviewed option exercise that runtime behavior. See `tests/gate_usage.py:237`, `:299`, `tests/fixtures/gate-usage/restricted-scopes.toml:4`, `:14`, `:24`, `:34`, `targets/ubuntu-26.04/commands.toml:819`, and `tests/test_gate_commands.py:637`, `:643`, `:706` and `:749`. Reading the four binaries would fail at the same permission boundary as trying to execute them. Dropping their names would lose coverage of four inventoried privilege helpers (`targets/ubuntu-26.04/inventory.toml:1844`, `:1854`, `:1864`, `:1874`).

## Test refutation

**(a) Genuine red — yes for the classifier.** The configured C4 runner ran the 543 portable cases in the named test file with the patch, reversed its production hunks and reran the same selection. All 543 passed with the patch. With the production changes reverted, 530 failed and 13 passed, with zero collection errors. All four `test_public_stub_verdicts` cases failed on the class/rejection assertion at `tests/test_gate_commands.py:47`: the base returned `('mutating', False)` for typed recursive removal, typed ordinary elevation, and both origins of the forbidden stdin option. See `.pdca-build/c4-command.log:11`, `:22`, `:2665` and `:3196`. The focused C4 run used `PYTEST_ADDOPTS='-k "test_gate_commands and not reference_live_usage" --tb=line'`. Before correcting screen, the focused runner also recorded 21 failures against the carried-forward implementation, including the arity parser and both origins of the affected verdicts. The full live criterion is still red.

**(b) Production path — yes.** The named cases pass the explicit shipped target and a nonmatching os-release to the actual CLI. The interactive seam forwards the production keywords into a real REPL and captures its actual assessment before execution. Both C4 legs use this path. The remaining verdict tests call the public gate, including the shell-value and unknown-wrapper controls. See `tests/test_gate_commands.py:15`, `:45`, `:51`, `:258`, `:267` and the peer at **base** `tests/test_targets.py:139`.

**(c) Fixture includes the fault — yes.** The assessment includes the actual screen option cluster, the value-bearing shell selection and the complete child words. The live test uses the installed package records, both real sudo paths, closed stdin, fixed usage modes and the reference user. It visited 82 alias/scope pairs across 65 aliases. It matched 69 option sets, validated four SSSD exclusions and failed on nine scopes. See `tests/test_gate_commands.py:659`, `:706`, `:749`, `tests/gate_usage.py:24`, `:33`, `:166`, `:215`, `:352`, `tests/fixtures/gate-usage/exceptions.toml:1` and `tests/fixtures/gate-usage/packages.toml:1`. The focused live invocation used the project suite wrapper with `PYTEST_ADDOPTS='tests/test_gate_commands.py -k live_usage'`. It reported one failure, zero skips and 543 deselections (`.pdca-build/live.log:105`).

## Reference-lane blockers

NEEDS-HUMAN external dependency: reference-package-help — the sandbox sets NoNewPrivs, remaps root ownership and denies the audit interface. The five sudo/sudoedit aliases, two CIFS aliases, chage and gpasswd could not emit their real option listings. Their normalized option sets and the full reference-lane result remain unverified.

```toml
[[doctor.checks]]
id = "reference-package-help"
cmd = '''
export LC_ALL=C
has_usage() { timeout 6 "$1" --help </dev/null 2>&1 | grep -F -- "$2" >/dev/null; }
for name in sudo sudo.ws sudo-rs sudoedit sudoedit-rs; do
    has_usage "/usr/bin/$name" --stdin || exit 1
done
for name in mount.cifs mount.smb3; do
    has_usage "/usr/sbin/$name" 'user=' || exit 1
done
has_usage /usr/bin/chage --lastday && has_usage /usr/bin/gpasswd --administrators
'''
hint = "Run as the ordinary reference-lane user with normal package ownership, setuid execution and access to the kernel audit interface."
level = "MISSING"
```

NEEDS-HUMAN external dependency: local-test-sockets — sandbox socket creation returns EPERM. Existing teacher and reader integration tests could not exercise their real Unix and loopback TCP connections, preventing full C4/T3 verification.

```toml
[[doctor.checks]]
id = "local-test-sockets"
cmd = """python3 -c 'import os, socket as s; tcp=s.socket(); tcp.bind(("127.0.0.1", 0)); tcp.listen(); unix=s.socket(s.AF_UNIX); unix.bind(bytes(1)+str(os.getpid()).encode()); unix.listen()'"""
hint = "Run the existing suite in the reference lane with local Unix and loopback TCP sockets enabled."
level = "MISSING"
```

The unfiltered C4 green leg reported 52 failures, 1,317 passes and one skip, with no collection errors (`.pdca-build/c4.log:2364`). Its first integration failure is socket creation. The target's teacher fixture starts real local servers at `tests/test_teacher_client.py:112` and `:153`. On the normal lane, first run the focused live command above and then the configured `engine/scripts/run-verify.sh` and `engine/scripts/run-suite.sh` without a selection, using the harness exports for this bundle and worktree.

The final unfiltered T3 run finished in 179.08 seconds with 1,996 passes, 53 failures and two skips. The live audit failed once and the reader/teacher socket tests accounted for the other 52 failures. The pre-existing VM-only command-provider test and the IPv6-loopback teacher test skipped. The reference live audit ran without a skip. See `.pdca-build/t3-final.log:164`, `:178` and `:180`, `tests/test_command_provider.py:301` and `tests/test_teacher_client.py:598`. Both proposed doctor rows parse as TOML and return exit 1 in this lane.

## Commit checks and caller changes

The target's configured pre-commit hook ran against the exact staged blobs in a worktree-local index. Both gitleaks checks passed, and the forbidden-filename hook found no matching files. The configuration at `.pre-commit-config.yaml:17` defines the checks. The patch also passed `git diff --check`. No formatter hook is configured.

The existing verdict callers and synthetic-target seams select the reviewed target where they expect an ordinary assessment. Their changed hunk starts in the patched tree are listed below.

| Path | Line anchors |
| --- | --- |
| `tests/test_agent_loop.py:151` | 151 |
| `tests/test_backend.py:135` | 135, 237, 239, 429, 583, 594, 619 |
| `tests/test_charsafety.py:71` | 71 |
| `tests/test_gate_words.py:29` | 29, 33, 54, 62, 69, 76 |
| `tests/test_input_modes.py:79` | 79, 164 |
| `tests/test_policy_gate.py:57` | 57, 140, 145, 151, 171, 177, 192, 213, 230, 721, 764, 767, 823, 863 |
| `tests/test_repl.py:35` | 35, 178 |
| `tests/test_targets.py:147` | 147, 154 |
| `tests/test_teacher_client.py:737` | 737 |
| `tests/test_teacher_endpoint.py:86` | 86, 95 |
| `tests/test_turn_pipeline.py:126` | 126, 384, 405, 441 |
