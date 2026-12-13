# Issue 204 Do notes

**Partial. Hold for Check and human follow-up.** The public verdict regression is verified, but the brief's complete alias/scope live audit and full T3 are not established. Do not treat the focused pass as authority to ship this policy. No previously archived implementation, review, or gate log was used as source.

## Why this change

The shell layer was already feeding a per-invocation verdict into a monotone tally. The stub always returned `mutating`, so the change is at that composition point, not at command execution. Selected-target data makes the effects reviewable independently from the walker and does not create an alternate executable lookup. Decision C handles unavailable policy rather than making it indistinguishable from an ordinary command with no applicable row. Base anchors are `src/nl_shell/gate/rules.py:14-28`, `src/nl_shell/gate/__init__.py:109-156,199-206` and `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:31-46`.

I ruled out loading from a config directory or falling back to another target because both break the selected-target trust boundary. I ruled out shell re-lexing and executing the classifier's input because neither measures the pinned walker's production path. I did not rank these alternatives on cost. Sources are `src/nl_shell/targets.py:27-28,132-133,145-169` and `docs/design/adr/0023-os-targets.md:35-54`.

## Production and evidence anchors on target main

The builder worktree started clean at folded `69aeda5`. Its tree, `0085a2d^{tree}`, and the builder's starting tree all resolved to `7479be00f6ad7efaa233013750af117d964acb09`. New files have no lines in that tree. The following lines are their base design or integration anchors.

| Change | Target-main anchor |
| --- | --- |
| New command-row engine, schema and trusted `commands.toml` load | `src/nl_shell/gate/rules.py:14-28`, `src/nl_shell/targets.py:27-28,132-133,145-169`, `docs/design/adr/0023-os-targets.md:35-54` |
| Command effects, walker facts, preserved floor and decision C | `src/nl_shell/gate/parse.py:19-35,57-64`, `src/nl_shell/gate/__init__.py:109-156,159-206`, `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:31-46`, `docs/design/specs/policy-gate/v1.md:53-77,101-147` |
| Pass the selected ID through assessment-only CLI, execution-capable CLI and REPL fallback | `src/nl_shell/cli.py:56-65,99-115`, `src/nl_shell/repl.py:146-201,242-264` |
| Standalone confirmation uses the supplied ID. Injected classifier and review callback keep their signatures | `src/nl_shell/confirm.py:41-46,65-89`, `src/nl_shell/repl.py:311-339` |
| Target vectors, §4.1 facts and remaining threat-model gaps | `targets/ubuntu-26.04/gate-vectors.toml:1-10,44-57`, `docs/design/specs/policy-gate/v1.md:101-147,248-285`, `.oss-scanner/threat_model.md:224-232` |
| Independent §3–§5 verdict cases, config selection and public regression | `docs/design/specs/policy-gate/v1.md:101-147`, `tests/test_targets.py:139-168`, `src/nl_shell/cli.py:56-65,99-104`, `src/nl_shell/repl.py:242-264` |
| Reference inventory and initial usage-audit machinery | `docs/design/adr/0023-os-targets.md:35-54`, `docs/design/specs/policy-gate/v1.md:112-147,248-285`. Inventory was collected from `/etc/os-release`, `/etc/shells`, installed dpkg records and filesystem metadata, not inferred from the policy |
| Direct gate call and shell-stage spy migrations | `tests/test_policy_gate.py:56-59,127-230,717-724,819-828,858-873`, `tests/test_gate_words.py:28-78` |
| Existing REPL and confirmation caller migrations | `tests/test_backend.py:135,237-239,428-431,583-619`, `tests/test_repl.py:35,178-179`, `tests/test_charsafety.py:64-73`, `tests/test_input_modes.py:77-80`, `tests/test_agent_loop.py:149-153` |
| Teacher and full-turn seams retain their existing purpose | `tests/test_teacher_client.py:737`, `tests/test_teacher_endpoint.py:212-224`, `tests/test_turn_pipeline.py:126,384,405-407,437-443`. The latter probe forwards the selected ID. The synthetic endpoint target receives policy under a test-controlled trusted root |
| Verification and configured commit hook | Harness `pdca.toml:934-953`, `engine/scripts/run-verify.sh:130-149,156-168,184-205`, `engine/scripts/run-suite.sh:11-26`. Target `.pre-commit-config.yaml:14-38` |

## Forced refutation of the public verdict regression

- **(a) Genuine red — yes for all four public cases.** The configured C4 wrapper kept the tests in place and reversed the production hunks. With the named regression selected, all four passed with the patch. On reversal, the same assertions in `test_public_stub_verdicts[rm]`, `[sudo]`, `[sudo-stdin-proposal]` and `[sudo-stdin-typed]` failed. The observed red verdict in each case was `mutating`, not rejected, with `not allowlisted`. There were no collection errors. The portable focused run also included those four named assertion failures on reversal.
- **(b) Production path — yes for those four.** The real CLI selects the named shipped target on a deliberately nonmatching OS. The scripted interactive seam constructs the real REPL with CLI kwargs unchanged and records the real `_assess(...).assessment.verdict`. No classifier or target resolver is mocked. See `tests/test_targets.py:139-168`, `src/nl_shell/cli.py:56-65,99-104` and `src/nl_shell/repl.py:242-264` on main.
- **(c) Fixture includes the fault — yes for those four.** Both legs classify the same recursive removal, ordinary elevation, and disallowed sudo stdin forms for the specified origins. The fake os-release controls selection only. No shell is started and no classified command is executed. **No for complete live-audit evidence.** The package records are real and the live test does not skip in this topology, but successful help and all required alias/scope pairs were not obtained. The portable tests of usage parsing and equality do not cover that gap.

## Carry-forward and remaining evidence

The patch handles the bare end-of-options row and merged flag/value help forms. It adds a parser for CIFS-style `-o` suboptions, explicit synopsis supplements for the installed sudo.ws package, the selected REPL seams, alternative-name grammar, conservative escalation of whole argv words in text runners, find's action-specific terminator rule, the env split-string floor, and the added filesystem, Git and script effects. The Python exception tuple is parenthesized for the target's Python floor (`pyproject.toml:10`). This does **not** establish that the full reviewed grammar is correct. The live test currently compares the two fixed sudo implementation scopes only. CIFS has a portable parser test but is not yet wired into the live parity loop. Full live coverage needs the remaining aliases and relevant subcommand scopes, including both alternatives-managed names and their option-set union. The checked-in exception records must be validated against working live usage on the reference lane.

The raw probes used fixed binary paths, a closed stdin, a bounded timeout, and `LC_ALL=C`. The reference package records report `sudo 1.9.17p2-1ubuntu3.2`, `sudo-rs 0.2.13-0ubuntu1.3`, and the observed OS `VERSION` is `26.04.1 LTS (Resolute Raccoon)`. The process reports `NoNewPrivs: 1`. Both installed sudo implementation probes terminate before help, and mount.cifs reports that it is not installed setuid root in this namespace. In this execution context `/etc/sudo.conf` and the executable owners appear as UID 65534. No recorded or synthetic usage was substituted for a blocked live probe. Installed man page `/usr/share/man/man8/sudo.ws.8.gz` (decompressed lines 307–312 and 584) supports the named preserve-env forms and the no-update spelling, but does not establish live equality.

NEEDS-HUMAN external dependency: reference-live-usage-context — the supplied package topology is visible but its real non-executing sudo/CIFS usage is blocked by the builder sandbox, so the live alias/scope equality criterion could not be established.

```toml
[[doctor.checks]]
id    = "reference-live-usage-context"
cmd   = """for exe in /usr/bin/sudo.ws /usr/bin/sudo-rs /usr/sbin/mount.cifs /usr/sbin/mount.smb3; do test -x "$exe" && LC_ALL=C timeout 5 "$exe" --help </dev/null 2>&1 | awk 'tolower($0) ~ /^[[:space:]]*(usage|options):/ { seen=1 } END { exit !seen }' || exit 1; done"""
hint  = "Run on the actual provisioned reference lane with original executable and config ownership and a process context that permits the non-executing help modes."
level = "MISSING"
```

NEEDS-HUMAN external dependency: local-test-sockets — the teacher transport regressions require local sockets, but this sandbox denies socket creation, so the ordinary C4/T3 suites cannot establish full-suite green here.

```toml
[[doctor.checks]]
id    = "local-test-sockets"
cmd   = """python3 -c 'import socket; u=socket.socket(socket.AF_UNIX); t=socket.socket(socket.AF_INET); t.bind(("127.0.0.1",0)); u.close(); t.close()'"""
hint  = "Use the normal test lane with AF_UNIX and IPv4 loopback sockets available. No model or external network is needed."
level = "MISSING"
```

## Verification

- Focused C4 via the configured runner, public seam only, yielded 4 passed with the patch and all 4 named public verdict assertions failed on production reversal.
- Focused portable C4 via the same runner, selecting the new portable command tests and existing policy and word tests, yielded 416 passed on the patched tree, then 392 failed and 24 passed after production reversal with no setup or collection errors. The selected runs are not the ordinary unfiltered C4 gate.
- The target's installed pre-commit hook ran against the complete staged patch in a disposable index and object directory inside the worktree. Both configured gitleaks checks passed. The machine-local-files hook found no matching files. No target Python formatter is configured by these hooks.
- Unfiltered C4 exited 1. Its patched leg ran 969 cases, with 917 passed and 52 failed, plus one unrelated skip. The reference usage test ran and failed with the actual startup diagnostics from both binaries. The other failures were in the teacher client and endpoint tests. Since the green leg was red, the unfiltered wrapper did not reach production reversal.
- Unfiltered T3 ran the configured suite wrapper and exceeded the 100-second Do-beat bound (exit 124). It had reported failures before the timeout and produced no final pytest summary. I did not treat the timeout as a green suite or attribute all T3 failures to a single cause.
- Regenerating the inventory in the same topology reproduced the checked-in bytes. That measures deterministic metadata collection in this namespace, not successful alias help or parity.
- The bundle diff reverse-checks cleanly against the patched tree, and the standalone test is byte-identical to the test included in the diff. No commit, push or PR action was taken.

To finish, complete the independent alias/scope coverage, then use a reference lane that satisfies both doctor checks. Regenerate the inventory for comparison with `python3 scripts/harvest_inventory.py`, use the configured C4 gate unfiltered, and confirm the audit runs without skips and produces normalized equality for each required alias/scope pair. Review each exception's source, installed version and use. In the actual C4 red log verify the four named public failures, then run T3 unfiltered to a completed pass. None of those remaining checks can be replaced by the portable parser tests or a static review of the policy table.
