# Issue 204 builder handoff

The reference-host success criterion remains open. All four public verdict tests passed with the patch and failed when the production changes were reversed. The live audit ran on Ubuntu 26.04.1 and reported 13 unavailable alias/scope results out of 82. Its all-pairs assertion failed. The bundle should stay at Check until the live and whole-suite gates succeed. See `brief.md:7`, `brief.md:40`, `brief.md:111` and `tests/test_gate_commands.py:575`.

## Target and implementation

The folded base `69aeda5` and `origin/main` at `0085a2d` both resolve to tree `7479be00f6ad7efaa233013750af117d964acb09`. I built the patch from the brief and this tree. The test in the bundle is byte-identical to the test in the patch. Citations marked **base** refer to those two revisions. Other source citations refer to the patched target worktree.

| Change | Target anchors and rationale |
| --- | --- |
| Select policy for each assessment | The same selection that loads prompts now supplies the ID to both REPL startup paths. The assessment-only fallback forwards it to the gate. Standalone confirmation binds it only for its default classifier, preserving the injected protocol and edit callback. Base `src/nl_shell/cli.py:56`, `src/nl_shell/cli.py:99`, `src/nl_shell/repl.py:242`, `src/nl_shell/repl.py:311`, `src/nl_shell/confirm.py:41`. Patched `src/nl_shell/cli.py:103`, `src/nl_shell/cli.py:111`, `src/nl_shell/repl.py:152`, `src/nl_shell/repl.py:199`, `src/nl_shell/repl.py:267`, `src/nl_shell/confirm.py:69`, `src/nl_shell/confirm.py:82`. |
| Trust boundary and failure | Policy loading validates the ID and the target descriptor, checks containment of the directory and policy file, and reads only the selected target. The cache is keyed by the bytes actually read. The public gate uses its existing decision C on failure, including when the ID is omitted. Base `src/nl_shell/targets.py:27`, `src/nl_shell/targets.py:145`, `src/nl_shell/gate/__init__.py:143` and `docs/design/adr/0023-os-targets.md:35`. Patched `src/nl_shell/gate/rules.py:84`, `src/nl_shell/gate/rules.py:184`, `src/nl_shell/gate/rules.py:202`, `src/nl_shell/gate/__init__.py:140`, `src/nl_shell/gate/__init__.py:159`. |
| Command effects | The former unconditional verdict at base `src/nl_shell/gate/rules.py:26` is replaced by a per-invocation assessment. The walker owns word parts, redirects and stdin. The command layer determines which words are options, values and inner argv, and raises floors independently of rejection. The public gate still combines each result with the shell, live and sensitive stages. Base `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:31`, `docs/design/adr/0013-policy-gate-v2.md:34`, `docs/design/adr/0015-sudo-handling-v2.md:39`, `src/nl_shell/gate/__init__.py:199`. Patched `src/nl_shell/gate/rules.py:247`, `src/nl_shell/gate/rules.py:298`, `src/nl_shell/gate/rules.py:368`, `src/nl_shell/gate/rules.py:510`, `src/nl_shell/gate/rules.py:538`, `src/nl_shell/gate/__init__.py:197`. |
| Reviewed Ubuntu policy | Separate sudo and sudoedit families describe the alternatives and their implementations. The table covers wrappers, destructive effects, interpreters, builtins and installed privilege tools. The signal rule accepts named and numeric forms. Git push classifies deletion and force refspecs. Bash startup files and executable text options contribute their own effect. See `targets/ubuntu-26.04/commands.toml:7`, `:37`, `:50`, `:206`, `:218`, `:228`, `:238`, `:272`, `:318`, `:332`, `:363`, `:372`, `:392`, `:480`, `:507`, `:515`, `:524`, `:730`, `:738`, `:763`. |
| Published contract | Added selected-target semantics, the walker limit on typed pager stdin, the remaining code and path gaps, and command conformance vectors. The published outside-cwd truncation requirement remains in §4. Base `docs/design/specs/policy-gate/v1.md:101`, `:112`, `:128`, `.oss-scanner/threat_model.md:121`, `:231`. Patched `docs/design/specs/policy-gate/v1.md:127`, `:166`, `:310`, `.oss-scanner/threat_model.md:231`, `targets/ubuntu-26.04/gate-vectors.toml:49`, `:80`. |
| Reference inventory and audit | The standalone harvester reads dpkg metadata, the shell list, privilege mode bits, capabilities and realpath aliases. It reproduced the checked-in inventory byte for byte. It recorded 214 paths and 112 basenames on this host. Pytest uses an independent required program/scope list and fixed usage probes. Exceptions carry an exact version, source, rationale and arity, and exclusions state the runtime treatment. See `scripts/harvest_inventory.py:20`, `:43`, `targets/ubuntu-26.04/inventory.toml:1`, `tests/gate_usage.py:31`, `:68`, `:109`, `:164`, `:270`, `:328`, `:372`, `tests/fixtures/gate-usage/exceptions.toml:2`, `tests/fixtures/gate-usage/packages.toml:1`, `tests/test_gate_commands.py:419`, `:575`. |

The direct caller migration preserves the existing intent of the character, proposal, routing, execution-authority and live-stage tests. Verdict expectations that described the old stub were updated for the newly classified commands. Call sites and fixture seams are at `tests/test_policy_gate.py:57`, `:140`, `:213`, `:721`, `:823`, `tests/test_gate_words.py:29`, `tests/test_backend.py:135`, `:237`, `:619`, `tests/test_repl.py:35`, `tests/test_turn_pipeline.py:126`, `:405`, `:441`, `tests/test_agent_loop.py:151`, `tests/test_targets.py:147`, `tests/test_teacher_client.py:737`, `tests/test_teacher_endpoint.py:86`, `tests/test_charsafety.py:71` and `tests/test_input_modes.py:79`.

## Carry-forward and alternatives

- The six package records requested in `brief.md:104` have version-matched sources and usage evidence. The available `pppd --help` prints a short keyword listing on this host. The audit uses that live listing and checks named supplements from the matching executable's linked option tables. Its extended display required a configured device in this lane. Sources and versions are at `tests/fixtures/gate-usage/packages.toml:12`, `:22`, `:32`, `:42`, `:52`, `:62`. Sudo grammar and reviewed exceptions are at `targets/ubuntu-26.04/commands.toml:7`, `:22`, `:37`, `:50` and `tests/fixtures/gate-usage/exceptions.toml:2`, `:66`.
- Text options apply the whole-word conservative check to their value. Find receives the remaining argv in an uncertain wrapper. Its plus terminator requires an eligible action and a literal preceding placeholder. Signal conditions, startup file reads and push deletions are asserted through the public gate. See `brief.md:106`, `src/nl_shell/gate/rules.py:298`, `:368`, `:510`, `tests/test_gate_commands.py:120`, `:232`, `:273`, `:715`, `:756` and `:782`.
- I ruled out inspecting shell payload text or reparsing a redirect to reconstruct pipeline membership. Either would assign meaning without the walker facts that the design requires. The ordinary typed pager and positive pipe controls exercise that decision. See `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:35`, `docs/design/specs/policy-gate/v1.md:127`, `tests/test_gate_commands.py:232` and `:273`.
- I ruled out replacing the failed sudo probes with extracted strings. The portable parser regression uses packaged help excerpts. Only real help from the selected program can complete the reference audit for those aliases. See `brief.md:40`, `tests/test_gate_commands.py:480`, `:575` and `tests/gate_usage.py:372`.

## Refutation and verification

**(a) Genuine red.** Yes for the four named public cases. The unmodified base first failed all four. I then ran the project's C4 wrapper with `PYTEST_ADDOPTS='-k test_public_stub_verdicts'`. It passed all four with production applied, reversed the production changes, and failed the four expected class/rejection assertions. The reversal kept the CLI seam, input, origin, selected ID and tests identical. There were zero setup or collection errors in either leg. This is focused evidence. The unfiltered C4 remains red. See `tests/test_gate_commands.py:15`, `:45`, `engine/scripts/run-verify.sh:184` in the harness, and the four recorded failures at worktree `.venv/do/c4-public.log:117`.

| Input and origin | Base class and rejection | Patched class and rejection |
| --- | --- | --- |
| `rm -r build`, typed | mutating, allowed to confirmation | destructive, allowed to confirmation |
| `sudo true`, typed | mutating, allowed to confirmation | privileged, allowed to confirmation |
| `sudo -S true`, proposal and typed | mutating, allowed to confirmation | privileged, rejected |

The test additionally requires the corresponding reason substrings “recursive removal”, “requests elevation” and “stdin option” at `tests/test_gate_commands.py:45`.

**(b) Production path.** Yes. The seam constructs the real REPL with the production kwargs and reads its real assessment. No input reaches a shell executor. The standalone confirmation test exercises its default classifier too. See `tests/test_gate_commands.py:15`, `:45`, `:721`, `src/nl_shell/cli.py:103` and `src/nl_shell/repl.py:267`.

**(c) Fixture includes the fault.** Yes for classification. Each public case selects the shipped Ubuntu target against a nonmatching os-release. The clean-base stub returns the same mutating result for removal, elevation and forbidden sudo stdin. Separate typed/proposal cases bind the specific command effects, forbidden options, wrapper positions and actual walker stdin. The live fixture also retained all 82 required pairs and failed on the 13 it could not establish. See `tests/test_gate_commands.py:45`, `:120`, `:232`, `:273`, `:333`, `:575`, `:715` and `:756`.

The target's configured secret guard ran against both the staged diff and all staged blobs in an isolated worktree-local index. Both secret scans passed. The machine-local-file hook had no matching filenames. The target config declares no formatter hook. Ruff formatting and lint passed for the new and rewritten Python modules. The patch applies cleanly to the target base and reverses cleanly in the worktree. Git whitespace checks and the target docs-immutability check passed. See `.pre-commit-config.yaml:17`, `:23`, `:28`, `pyproject.toml:12` and worktree `.venv/do/hooks-final.log:1`.

The portable bundle run passed all 505 selected cases, including no-child controls at `tests/test_gate_commands.py:816`. The unfiltered C4 green leg ran 1,331 tests, with 1,279 passing and 52 failing. One additional test skipped. Of the 52 failures, 51 were existing socket-dependent tests and one was the live audit. The unfiltered T3 suite recorded 1,958 passed, 53 failed and two skipped. Its failures were the live audit and 52 socket-dependent tests in the reader, teacher client and teacher endpoint suites. The isolated live run executed the audit, with 505 tests deselected and zero skips. See worktree `.venv/do/portable-final.log:10`, `.venv/do/c4-full.log:2351`, `.venv/do/t3.log:2406` and `.venv/do/live-final.log:118`.

## Environment and remaining evidence

NEEDS-HUMAN external dependency: reference-help-context — the installed sudo programs refuse to print help with no_new_privs set, chage and gpasswd cannot open their audit interface, and the CIFS helpers report that their setuid owner is not root. These nine program audits cannot establish live equality here.

```toml
[[doctor.checks]]
id = "reference-help-context"
cmd = "LC_ALL=C /usr/bin/sudo.ws --help </dev/null | grep -q -- --command-timeout && LC_ALL=C /usr/bin/sudo-rs --help </dev/null | grep -q -- --other-user && LC_ALL=C /usr/bin/chage --help </dev/null | grep -q -- --lastday && LC_ALL=C /usr/bin/gpasswd --help </dev/null | grep -q -- --members && LC_ALL=C /usr/sbin/mount.cifs --help </dev/null 2>&1 | grep -q 'user='"
hint = "Run as the normal reference test user on the provisioned Ubuntu host where those documented help commands return usage."
level = "MISSING"
```

NEEDS-HUMAN external dependency: sssd-helper-usage — four private capability-bearing SSSD programs were inventoried. This account cannot execute or read their binaries. Their privileged floor is present at `targets/ubuntu-26.04/commands.toml:819`, but their version-matched argv grammars have not been established.

```toml
[[doctor.checks]]
id = "sssd-helper-usage"
cmd = "for n in krb5_child ldap_child selinux_child sssd_pam; do test -x /usr/libexec/sssd/$n || exit 1; done"
hint = "Provide normal-user reference help or reviewed, version-matched Ubuntu package usage for these private helpers."
level = "MISSING"
```

NEEDS-HUMAN external dependency: local-test-sockets — sandbox socket creation or binding fails with EPERM, blocking existing teacher transport, endpoint and reader tests in C4 and T3.

```toml
[[doctor.checks]]
id = "local-test-sockets"
cmd = """python3 -c "import socket; s=socket.socket(); s.bind(('127.0.0.1',0)); u=socket.socket(socket.AF_UNIX); u.bind(bytes([0])+b'nlshell-doctor-'+str(s.getsockname()[1]).encode())" """
hint = "Use the reference test runner that permits loopback TCP and local Unix sockets."
level = "MISSING"
```

On the reference lane, run the focused live case through the normal T3 wrapper with `PYTEST_ADDOPTS='tests/test_gate_commands.py -k live_usage'`, then run C4 and T3 with that filter unset. Inspect the live comparison and every reported alias difference. Supply exact matching package semantics for inaccessible helpers before sign-off. Confirm that the public verdict assertions go red on the normal C4 reversal. The selector and assertions are at `tests/gate_usage.py:22` and `tests/test_gate_commands.py:575`. The transport fixtures use real sockets at `tests/test_teacher_client.py:674` and `tests/test_teacher_endpoint.py:185`.
