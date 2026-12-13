# Issue #204 — Do hand-off

## Outcome

**Not complete.** The argv engine, reviewed-table candidate, host inventory, regression tests and policy text are in the patch. Full C4 runs 400 tests, with 398 passing and two failing. Both failures are the typed, unreadable-command pipelines at `tests/test_gate_commands.py:248`. They remain ordinary assertions, with no xfail, stand-in or substitute result. The success criterion is not met.

The patch base is the harness's detached `69aeda5` (`pdca-integrate: issue_280`), carrying bashwalker 0.2.0 on `main`'s `ebac952` base. The old command-layer entry point is `src/nl_shell/gate/rules.py:26-28`. Unless marked “new,” the line references below are on that base. New file locations have no prior line numbers, so the adjacent base anchor identifies their target-branch contract.

## What changed and why

| Base anchor | Patch location and rationale |
| --- | --- |
| `src/nl_shell/gate/rules.py:1-28`, `src/nl_shell/gate/parse.py:57-64`, spec `docs/design/specs/policy-gate/v1.md:103-125` | `src/nl_shell/gate/rules.py:30-374` (new implementation). One argv walker interprets data options, scoped subcommands, effects and child spans. It carries the maximum class and accumulated reasons, and uses an explicit worklist for inner argv. Decision A does not split words. Decision B never reads code. Decision D uses the sudo option grammar rather than keeping a second password-option list. |
| `src/nl_shell/targets.py:28`, `:145-170`, `src/nl_shell/gate/__init__.py:143-157` | `src/nl_shell/gate/command_table.py:1-155` (new). A cached load uses one fixed path, checks the resolved file is inside the targets root, and validates effects, keys, option shapes and wrapper defaults. Lookup and validation exceptions reach the existing decision-C sink. |
| `src/nl_shell/gate/__init__.py:199-206` | Only the command-layer call changes to pass `origin`. The classifier uses stdin and redirect facts on the invocation and leaves `parse.py` and shell redirects untouched. |
| Spec `docs/design/specs/policy-gate/v1.md:103-147` | `targets/ubuntu-26.04/commands.toml:1-903` (new). Names and options, including wrapper boundaries, xargs replacement strings, scoped destructive operations and sudo flags, are data. Text effects name their grammar and variable-name positions are marked for later children. |
| Spec `docs/design/specs/policy-gate/v1.md:114-125`, `scripts/gen_unicode_tables.py:16-21` | `scripts/harvest_inventory.py:1-91` and `targets/ubuntu-26.04/inventory.toml:1` (new). The generator uses the host version, permissions, capabilities, shell list, package sections, and alias families. It does not run from the classifier or tests. The host had no installed `ruby` executable in the inspected directories, so the required coverage entry is explicitly tagged `required-target-not-installed` (`inventory.toml:397`), not represented as a binary found on the host. This did not block static classification. |
| Spec `docs/design/specs/policy-gate/v1.md:79-147`, `:273`, `:280`, `:317` | Same spec §§2, 4, 4.1 and 5 describe the implemented data split, decision-B boundary, conservative floors and known gaps. Row 9's class is derived from the runtime `{}` operand. Row 16 is raised and rows 53–55 are added. |
| `.oss-scanner/threat_model.md:131-135`, `:229-232`, `:257-270` | Clarified the scope of sudo checks, removed the command-stub claim and documented remaining gaps. Live resolution and sensitive-path stubs are unchanged. |
| `targets/ubuntu-26.04/gate-vectors.toml:4-9`, `:44-50`, `:79`, `src/nl_shell/gate/vectors.py:97-105` | Row 16 now asserts proposal rejection and the D reason. Rows 53–55 append matching vectors. Rejected vectors omit the class as the existing vector schema requires. The new public regressions also assert the privileged class. |
| `src/nl_shell/gate/__init__.py:147-156`, `tests/test_policy_gate.py:234-239`, `:798-807` | `tests/test_gate_commands.py:19-350` (new). Behaviour, table properties, fixed location and failure checks use public classification. New APIs and files are read in test bodies so their absence on the reverted tree does not prevent collection. |

### Existing expectations raised, never lowered

- `tests/test_policy_gate.py:140-141`: sudo and doas fed through pipes now classify privileged and reject.
- `tests/test_policy_gate.py:145-148`: shell process substitution and function body examples now see their destructive interpreter or privileged sudo. Existing redirect rejections and the function-definition reasons stand.
- `tests/test_policy_gate.py:151`: bash with a here-string is destructive (decision B).
- `tests/test_policy_gate.py:171-173`: recursive rm is destructive and sudo rm is privileged, preserving redirect reasons.
- `tests/test_policy_gate.py:177-178`: the previously stubbed sudo and exec classifications raise to privileged and session-altering respectively.
- `tests/test_policy_gate.py:192-193`: decision D raises both expanded command words to privileged. The shell's existing nonliteral reason remains.
- `tests/test_policy_gate.py:213`: bashwalker already publishes a nonliteral command slot in the untrusted assignment/redirection case. Decision D raises it to privileged while leaving the assignment reason in place.
- `tests/test_policy_gate.py:230`: declare/unset is session-altering. The injected command-layer helpers at `:823` and `:863` accept the new keyword without changing the behaviours they model.

## Why the two cases are still red

The gate has no reliable pipeline provenance for these invocations. In bashwalker 0.2.0, `bashwalker/core.py:2843-2851` replaces **all** invocation stdin facts with `UNKNOWN` when a command can rewire stdin, including a nonliteral command head (`:3171-3204`). This erases the pipeline fact assigned at `:2047-2059`. The target exposes those already-reduced invocation facts at `src/nl_shell/gate/parse.py:212-227` and passes one invocation at a time at `src/nl_shell/gate/__init__.py:199-203`.

Using the actual installed walker, the consumer of the typed pager pipeline and the same consumer in a command list both yielded `stdin.kind == "unknown"`, no attached redirect and the same command word. The here-doc producer case also yielded an unknown consumer with no redirect. Typed `$x -i` alone yields an unknown feed as well. Treating every unknown as proved pipe input would fail all five typed-confirmation cases at `tests/test_gate_commands.py:252-256`. Searching the source or reconstructing the tree is a parser workaround explicitly out of scope. The patch reads existing explicit input edges where available and leaves the missing assertions red.

An upstream issue submission to `getwyrd/bashwalker` was attempted. The GitHub tool required approval and this run does not permit approvals, so nothing was posted. The proposed report is to expose the syntactic input edge separately from effective stdin certainty. Demonstrate with two harmless strings, `printf data | "$consumer"` and `printf data; "$consumer"`, passed as data to `bashwalker.core.walk`. The consumer currently has the same effective stdin fact in both. After the walker publishes the distinct edge, wire that through at `src/nl_shell/gate/__init__.py:201` and rerun full C4 with no deselections.

NEEDS-HUMAN external dependency: bashwalker-stdin-provenance — bashwalker 0.2.0 supplies no per-invocation syntactic pipeline fact after its stdin certainty pass, blocking the two typed Decision D pipeline assertions and a green full C4 result.
```toml
[[doctor.checks]]
id    = "bashwalker-stdin-provenance"
cmd   = ".venv/bin/python3 -c 'from bashwalker.core import walk; i = walk(\"printf data | \\\"$consumer\\\"\").invocations[-1]; assert getattr(i, \"syntactic_stdin\", i.stdin).kind == \"pipe\"'"
hint  = "Install the reviewed bashwalker release that preserves the local syntactic input edge, and use its documented field name here."
level = "MISSING"
```

## Verification and forced refutation

- **(a) Genuine red, for the supported cases.** The configured C4 wrapper with only the two blocked cases explicitly deselected ran 398 tests green and then reverted the production changes. It ran the same 398 tests and 220 failed, with zero collection errors on both legs. Public cases for `rm -rf build`, `sudo -S true` and the nonliteral proposal commands were among the failures, not just missing-table checks (`tests/test_gate_commands.py:131`, `:188`, `:234`). This diagnostic subset is **not** a substitute for full C4, which failed with the two blocked cases and did not proceed to its red leg.
- **(b) Production path, yes.** The common helper imports and calls `nl_shell.gate.classify` (`tests/test_gate_commands.py:19-33`; base `src/nl_shell/gate/__init__.py:147-156`, `:199-206`). No shell strings are executed. Apart from changing inputs to the production loader in explicit decision-C tests, there is no classifier mock or parallel implementation.
- **(c) Fixture contains the fault, yes.** The fixture contains actual wrapper argv, flags, unreadable and runtime-replaced words, and both pipelines with the missing walker facts (`tests/test_gate_commands.py:131-255`). The red run retained the same test and argv, using the base stub. The invalid-file cases use a genuinely missing, malformed or escaping file (`:296-317`).
- **Commit hook.** The target configuration (`.pre-commit-config.yaml:14-38`) has a secret guard and no configured formatter. The real installed pre-commit hook ran against the staged patch in a worktree-local alternate Git index and object directory. A cold environment could not resolve GitHub. Seeding the worktree-local cache with the already-installed hook at the exact pinned commit `83d9cd6…` let both real Gitleaks checks pass. The machine-local-file hook had no matching staged files. `git diff --cached --check` passed. No branch, commit or pull request was created.

The design rejected per-command procedural paths because they would encode separate grammar decisions instead of restoring the reviewed-data invariant (base spec `v1.md:112-147`). No alternative was rejected on an unmeasured cost claim.

### Whole-suite limit

The configured T3 suite did not complete within the 55-second Do timeout. A diagnostic `-x` rerun, after deselecting only the two known walker cases, stopped at the pre-existing network fixture in `tests/test_reader.py:286-291`: sandbox policy rejected the fixture's AF_INET socket with `PermissionError` before it could start the loopback HTTP server. That run had 1,210 passes and one skip before the socket failure. No runtime-service stand-in was used.

NEEDS-HUMAN external dependency: loopback-tcp — the execution sandbox prohibits creating the TCP socket used by the existing reader integration fixture, blocking a complete T3 suite result.
```toml
[[doctor.checks]]
id    = "loopback-tcp"
cmd   = ".venv/bin/python3 -c 'import socket; s = socket.socket(); s.bind((\"127.0.0.1\", 0)); s.close()'"
hint  = "Run T3 in a test sandbox that permits localhost TCP sockets."
level = "MISSING"
```
