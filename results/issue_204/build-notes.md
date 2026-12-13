# Issue 204 builder evidence

The patch targets `getwyrd/nl-shell@main` at `0085a2d`. The assigned worktree started at `69aeda5`. Both commits have tree `7479be00f6ad7efaa233013750af117d964acb09`. Citations below use the patched target line numbers unless identified as base. I applied the implementation diff named by the carry-forward to the clean worktree before making this iteration's changes.

## Merged-/usr and stock inventory

- The target inventory records the setuid cargo implementations of su and sudo at `targets/ubuntu-26.04/inventory.toml:1704` and `:1714`. On this reference host `/lib` links to `usr/lib`. The policy now lists all seven corresponding library-directory spellings alongside the canonical directories at `targets/ubuntu-26.04/commands.toml:7`. These entries are exact parents. Subdirectories and the unrelated `/usr/libexec` tree do not inherit membership. The published rule is at `docs/design/specs/policy-gate/v1.md:136`.
- One policy object supplies the directory set to both consumers. Absolute-path normalization and parent membership are at `src/nl_shell/gate/rules.py:75` and `:82`, the uncertain argv scan at `:315`, and the direct command-word reason at `src/nl_shell/gate/__init__.py:193` and `:255`. Direct paths containing a dot component or ending in a slash retain the shell floor. A host `realpath` lookup would make this offline verdict depend on the assessor's filesystem. Checking two package paths alone would leave the five other reviewed library parents uncovered. The independent required spellings and the equality check against the inventory are at `tests/test_gate_commands.py:509` and `:517`.
- The inventory generator matches installed package name, version and architecture against local Ubuntu archive metadata for the reference release codename before it admits package-owned executables and their aliases. Dpkg status by itself also describes locally installed packages. The origin query and manifest map are at `scripts/harvest_inventory.py:21`, executable/link ownership at `:80`, and the alias pass at `:115`. Two independent generator runs agreed byte-for-byte. The regenerated inventory contains 209 paths and the exact reference VERSION at `targets/ubuntu-26.04/inventory.toml:1`. Five entries from two third-party packages fell out on this host. Four were aliases of the NodeSource build. The reviewed Node interpreter grammar and its independent membership expectation remain at `targets/ubuntu-26.04/commands.toml:446` and `tests/test_gate_commands.py:536`.
- The developer-installed desktop helper and its package evidence were removed from the shipped inventory, policy, probe list, package records and wrapper expectations. The adjacent retained entries are at `targets/ubuntu-26.04/inventory.toml:1724`, `targets/ubuntu-26.04/commands.toml:796`, `tests/gate_usage.py:223` and `:256`, `tests/fixtures/gate-usage/packages.toml:73`, and `tests/test_gate_commands.py:912` and `:974`. The threat model now states the Git, tar and SSH configuration-option floor at `.oss-scanner/threat_model.md:237`.

## Command layer and callers carried into the patch

The base command stub returned one verdict at `src/nl_shell/gate/rules.py:26`. The base integration points are the decision-C mapping at `src/nl_shell/gate/__init__.py:143`, command composition at `:199`, and the shell path check at `:261`. The CLI selection/startup, REPL assessment/confirmation and injected protocol peers on the base are `src/nl_shell/cli.py:56` and `:99`, `src/nl_shell/repl.py:242` and `:311`, and `src/nl_shell/confirm.py:41`. The stale base threat-model statement was at `.oss-scanner/threat_model.md:231`.

- The reviewed command data starts at `targets/ubuntu-26.04/commands.toml:30`. The wrapper and subcommand grammars, destructive conditions, interpreter modes, builtin floors and inventoried privileged tools start at `:193`, `:252`, `:356`, `:396`, `:548` and `:677`. The command layer validates the schema, verifies target/file containment, carries stdin facts into inner argv, and evaluates rows with a finite work budget at `src/nl_shell/gate/rules.py:97`, `:191`, `:218`, `:263`, `:304`, `:386`, `:529` and `:557`. The trusted root and target loader are at `src/nl_shell/targets.py:27` and `:145`. The target-data and walker boundaries are in `docs/design/adr/0023-os-targets.md:35` and `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:33`.
- The decision-C handler and per-invocation composition are at `src/nl_shell/gate/__init__.py:138` and `:193`. The CLI uses the prompt selection at `src/nl_shell/cli.py:56` for both startup paths at `:103` and `:111`. REPL construction, assessment and re-review are at `src/nl_shell/repl.py:152`, `:186`, `:246`, `:268` and `:319`. The default standalone assessment uses its target at `src/nl_shell/confirm.py:69` and `:82`. The injected classifier protocol is at `:41`.
- The conformance vectors include recursive removal, elevation, wrapper and forbidden-option verdicts at `targets/ubuntu-26.04/gate-vectors.toml:97`. The text describes the command layer, deferred text/stored-code rules, typed dynamic recipient, §5 feeds and remaining redirect/live-resolution gaps at `docs/design/specs/policy-gate/v1.md:127`, `:153`, `:156` and `:170`, and `.oss-scanner/threat_model.md:231`.
- Direct callers and synthetic-target fixtures select reviewed policy at `tests/test_policy_gate.py:57`, `tests/test_gate_words.py:29`, `tests/test_backend.py:135`, `tests/test_repl.py:35`, `tests/test_turn_pipeline.py:126`, `tests/test_agent_loop.py:151`, `tests/test_targets.py:149`, `tests/test_teacher_client.py:737`, `tests/test_teacher_endpoint.py:95`, `tests/test_charsafety.py:71` and `tests/test_input_modes.py:79`.
- The public verdicts, origin-specific path cases, config selection and inventory checks are at `tests/test_gate_commands.py:45`, `:184`, `:193`, `:473` and `:500`. Live probing and bidirectional option/arity comparison use `tests/gate_usage.py:33`, `:166` and `:394`. The live test consumes versioned exceptions, package evidence and restricted scopes at `tests/test_gate_commands.py:741`, `:771` and `:815`, backed by `tests/fixtures/gate-usage/exceptions.toml:1`, `tests/fixtures/gate-usage/packages.toml:1` and `tests/fixtures/gate-usage/restricted-scopes.toml:4`.

## Refutation and verification

**(a) Genuine red.** The T3 wrapper selected `test_inventory_path_arguments`, `test_direct_command_path_reason` and `test_inventory_membership_and_privilege` against the carried implementation before the production edits. It reported 19 failed and 26 passed. All seven new argument examples failed for each origin. With the changes, all 45 passed. I then removed exactly the seven new directory entries at `targets/ubuntu-26.04/commands.toml:9` and repeated the same selection. Seventeen cases failed, including the 14 wrong verdicts at `tests/test_gate_commands.py:187`. Both direct canonical-path checks still passed during this narrower reversal. I restored the entries. The worktree logs are `.pdca-do/aliases-before.log:139`, `.pdca-do/aliases-after.log:3` and `.pdca-do/aliases-reverted.log:127`.

I also ran C4 with pytest selecting only `test_public_stub_verdicts`. Its production reversal kept the test in place. All four public verdicts passed with the patch, then failed at the same assertion, `tests/test_gate_commands.py:47`, with the base reporting `('mutating', False)` in every case. Both legs ran all four cases with zero setup or collection errors. The wrapper restored the production files on exit. The four named tests appear in `.pdca-do/c4-public-final.log:8` and `.pdca-do/c4-public-final.log:23`. The unfiltered C4 outcome is below.

**(b) Production path.** The test provides only interactive input/output to the real REPL constructor at `tests/test_gate_commands.py:23`. It selects the shipped ID through the CLI against a nonmatching os-release and captures the real assessment before execution at `:27`. The path cases call the public gate at `:51`, require an ordinary verdict, and assert the reason and rejection as well as the class at `:184` and `:193`.

**(c) Fault present.** The strings at `tests/test_gate_commands.py:171` retain the uncertain outer command, the literal merged-directory spelling and, where applicable, the pipe and forbidden option. They enter the pinned walker with the selected shipped policy. Nearby controls at `:179` cover a nonrecursive removal and a path outside the target set. The test at `:509` independently names the required spellings. The live test at `:725` selected this host from OS and installed-package facts and attempted all its required scopes. The observed permission failures remained test failures.

| Verification | Observed outcome |
| --- | --- |
| Entire `tests/test_gate_commands.py` via `engine/scripts/run-suite.sh` | 606 passed, one failed, zero skipped. The failure was the live audit at `tests/test_gate_commands.py:820`. See `.pdca-do/command-module.log:34`. |
| Required live selection via the same wrapper with `PYTEST_ADDOPTS='tests/test_gate_commands.py -k live_usage'` | One ran and failed. On Ubuntu 26.04.1 as UID 1000, 68 alias/scope option sets matched, four reviewed permission exclusions validated, and nine scopes failed. See `.pdca-do/live.log:105` and `:130`. |
| Full C4 | 1,380 passed, 52 failed, one skipped. The live audit and socket-dependent tests failed on the patched leg, so the wrapper stopped before its full red leg. The IPv6 transport case skipped. See `.pdca-do/c4-final.log:157`. |
| Full T3 | 2,059 passed, 53 failed, two skipped. The failures were the live audit and 52 transport-related tests. The two skips were the optional VM case and IPv6 loopback. See `.pdca-do/t3-final.log:179`. |
| Target hook and documentation checks | The installed pre-commit hook ran on a private index containing the entire patch. Both gitleaks checks passed. The filename prohibition had no matching files. The configured host documentation check passed its six tests, immutability check, 91 links and 30 ADR entries. Its temporary index and Git objects were placed in the assigned worktree. See `.pre-commit-config.yaml:15`, `:23`, `.pdca-do/hooks.log:1` and `.pdca-do/host-docs-final.log:9`. |
| Patch and bundle consistency | Applied the full diff to an index initialized from `origin/main`. The result exactly matched the staged tree `1d1882e6453b103efbe6aaaf744d7e957730981d`. `git diff --cached --check` passed, the worktree matched that index, and the bundled test was byte-identical to `tests/test_gate_commands.py:1`. |

## Reference-lane requirements

NEEDS-HUMAN external dependency: reference-package-help — the supplied sandbox suppresses setuid behavior and audit access, preventing nine installed aliases from returning the usage evidence required at tests/test_gate_commands.py:801.

```toml
[[doctor.checks]]
id = "reference-package-help"
cmd = """
for path in /usr/bin/chage /usr/bin/gpasswd /usr/bin/sudo /usr/bin/sudo-rs /usr/bin/sudo.ws /usr/bin/sudoedit /usr/bin/sudoedit-rs /usr/sbin/mount.cifs /usr/sbin/mount.smb3; do
  LC_ALL=C timeout 5 "$path" --help </dev/null 2>&1 | grep -Ei '^[[:space:]]*(usage|options):' >/dev/null || exit 1
done
"""
hint = "Run the check as the ordinary lane user on the provisioned Ubuntu 26.04.1 host where these package help modes work."
level = "MISSING"
```

The five sudo-family programs reported `no new privileges`. The two CIFS aliases reported unavailable setuid-root operation. Chage and gpasswd could not open the audit interface. The live audit requires recognized package usage and all remaining option differences to reconcile at `tests/gate_usage.py:70`, `:111`, `:166` and `tests/test_gate_commands.py:820`. The required evidence is still outstanding.

NEEDS-HUMAN external dependency: local-test-sockets — sandbox socket creation and binding returned EPERM in the existing transport tests, preventing green C4 and T3 runs.

```toml
[[doctor.checks]]
id = "local-test-sockets"
cmd = """python3 -c "import socket as s; u=s.socket(s.AF_UNIX); u.bind(''); u.listen(); v=s.socket(); v.bind(('127.0.0.1',0)); v.listen(); w=s.socket(s.AF_INET6); w.bind(('::1',0)); w.listen()" """
hint = "Run pytest on the reference lane with Unix-domain and IPv4/IPv6 loopback sockets available to the test user."
level = "MISSING"
```

Both proposed doctor checks returned exit 1 in the assigned sandbox. For sign-off, run the live selection and then the two configured gates with their normal environment on the provisioned lane. From the harness checkout, with `PDCA_WORKTREE` and `PDCA_BUNDLE` pointing to the prepared worktree and bundle, run the following commands.

```sh
PYTEST_ADDOPTS='tests/test_gate_commands.py -k live_usage' ./engine/scripts/run-suite.sh
./engine/scripts/run-verify.sh
./engine/scripts/run-suite.sh
```

Confirm the live selection actually passes, all C4 cases run on its patched leg, and its reversal fails the four named verdict assertions at `tests/test_gate_commands.py:47`. The socket cases needing a normal test lane are exemplified by `tests/test_teacher_client.py:112`, `:116` and `:593`. The full reference-lane success criterion remains open.
