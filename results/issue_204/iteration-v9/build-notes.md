# Issue 204 Do notes

**Disposition: partial, not ready for sign-off.** The argv engine and the three iteration-8 corrections have binding regression evidence. The full success criterion is still red. The patch targets the supplied #280 integration of `main` at `69aeda5` (the `bashwalker==0.2.0` pin is at `pyproject.toml:20`). The installed parser, `src/nl_shell/gate/parse.py`, and the target's active index were not edited.

## Changes and target-base anchors

| Base on main + #280 | Change |
| --- | --- |
| `src/nl_shell/gate/rules.py:14-28`, `src/nl_shell/gate/__init__.py:199-206` | Replace the stub with a table-driven argv interpreter and pass the existing request origin at the call site. An iterative worklist follows wrapper argv. Literal lookups use basenames, and placeholder substitutions and appended xargs argv are treated as unknown, not expanded. Text effects raise to the decision-B floor without reading payloads. |
| `src/nl_shell/targets.py:27-29`, `src/nl_shell/targets.py:145-170`, `src/nl_shell/gate/__init__.py:143-157` | New `src/nl_shell/gate/command_table.py` validates the fixed table, including grammar keys, effect vocabulary, slot defaults, and the precise class-7 gap options. The loader checks resolved containment and uses the existing decision-C exception sink. |
| `docs/design/specs/policy-gate/v1.md:111-141`, `scripts/gen_unicode_tables.py:1-21` | New `commands.toml`, `inventory.toml`, and `scripts/harvest_inventory.py`. The table records the authority, syntax and effects used by the engine. The harvester queries the target host and records the OS VERSION and evidence per name. The required `ruby` name is marked “not installed on this host” in the reviewed inventory, not presented as an observation. Tests use Ruby only as an argv word and do not need a Ruby installation. |
| `docs/design/specs/policy-gate/v1.md:90-91`, `docs/design/specs/policy-gate/v1.md:111-150`, `docs/design/specs/policy-gate/v1.md:273-317` | Describe the table, A–D decisions, stdin handling, floors and known gaps. Derive row 9 from the unreadable find operand, raise row 16, and append D rows 53–55. |
| `targets/ubuntu-26.04/gate-vectors.toml:44-50`, `targets/ubuntu-26.04/gate-vectors.toml:73-79` | Update the matching row-16 vector and append the three new conformance vectors. |
| `.oss-scanner/threat_model.md:131-135`, `.oss-scanner/threat_model.md:219-232`, `.oss-scanner/threat_model.md:257-263` | Qualify the sudo claim, replace the command-stub description, and record gaps with their issue IDs. |
| `src/nl_shell/gate/__init__.py:147-157`, `tests/test_policy_gate.py:77-85`, `tests/test_policy_gate.py:798-807` | New `tests/test_gate_commands.py` drives public classification with actual shell inputs. Its loader-specific assertions cover schema rejection, fixed location, and a symlink outside the root. No test executes its shell strings. |

## Iteration carry-forward

- **systemd-run.** The system-manager path elevates by default. Local `systemd-run --help` identifies `-d/--same-dir` as a flag and `--working-directory=PATH` as long-only, with no `-D`. The row declares every short form shown by that help, with the corresponding value mode. See the new row at `targets/ubuntu-26.04/commands.toml:74` and regression at `tests/test_gate_commands.py:130` (base authority `docs/design/specs/policy-gate/v1.md:111-128`).
- **machinectl.** Local `machinectl --help` confirms the value-taking options in the carry-forward. A known option consumes its value before verb lookup. An unknown option before an elevating verb now assumes elevation even if no known verb is visible. See the row at `targets/ubuntu-26.04/commands.toml:99` and tests at `tests/test_gate_commands.py:138-143` (base authority `docs/design/specs/policy-gate/v1.md:111-118`).
- **watch.** The `watch -x` command slot inherits stdin, so the existing feed rule sees what the wrapper received. See `targets/ubuntu-26.04/commands.toml:214` and typed plus proposal tests at `tests/test_gate_commands.py:151` (base rule `docs/design/specs/policy-gate/v1.md:128-139`).
- **xargs.** With no replacement option, the child sees a synthetic non-literal argv tail, including when `-o` changes the child's stdin to the terminal. The token runs through normal elevation and option checks rather than creating a separate sudo path. With replacement enabled, substitution marks affected argv words instead. See `src/nl_shell/gate/rules.py:236-254`, `targets/ubuntu-26.04/commands.toml:201`, and `tests/test_gate_commands.py:191` (base wrapper and sudo rules `docs/design/specs/policy-gate/v1.md:128-139`).
- **Unknown stdin.** A known privilege consumer errs on the side of rejection when the walker cannot prove its stdin. The named fd-0 paths do not prove isolation, and a here-string or here-doc carried by the invocation is still checked. For D, the missing distinction described below prevents covering three required typed inputs. No source scanning or new parser pass was added (base contract `src/nl_shell/gate/parse.py:19-34`, `src/nl_shell/gate/__init__.py:199-201`, `.oss-scanner/threat_model.md:219-223`).

## Existing expectations changed

All line numbers below are on the target base.

- `tests/test_policy_gate.py:140-141`: sudo/doas pipeline examples rise from mutating and accepted to privileged and rejected.
- `tests/test_policy_gate.py:145-148`: shell in process substitution and in a function rises to destructive. The sudo process substitution remains rejected and rises to privileged. The function containing sudo rises to privileged and rejects because the function's stdin is unproved.
- `tests/test_policy_gate.py:151`: bash here-string rises to destructive.
- `tests/test_policy_gate.py:171-173`: the two recursive rm cases rise to destructive. The sudo case rises to privileged without changing its output-redirection assertion.
- `tests/test_policy_gate.py:177-178`: the stdin-rewiring exec list rises to privileged and rejected, and the loop with exec rises to session-altering.
- `tests/test_policy_gate.py:192-193`: both non-literal command-word cases rise to privileged and still assert the shell-layer nonliteral reason.
- `tests/test_policy_gate.py:213`: bashwalker 0.2.0 emits a non-literal semicolon as an invocation head in this untrusted redirect/list shape. It now receives D's floor, while retaining the assignment reason. The parser was not changed. For the other assignment-only inputs at `tests/test_policy_gate.py:210-212`, the walker emits an empty-source slot and the command layer leaves the original class intact, as the shell rules already do at `src/nl_shell/gate/__init__.py:256-258`.
- `tests/test_policy_gate.py:230`: declaration and unset rise to session-altering. The recorder doubles at `tests/test_policy_gate.py:823` and `tests/test_policy_gate.py:863` now accept the origin keyword, with no lowered expectations.

## Missing evidence and scope decisions

NEEDS-HUMAN external dependency: bashwalker-stdin-provenance — the pinned walker erases the pipe fact needed to distinguish typed standalone unreadable command words from typed unreadable pipe consumers under decision D.

```toml
[[doctor.checks]]
id    = "bashwalker-stdin-provenance"
cmd   = """.venv/bin/python3 -c 'from bashwalker.core import walk; p=walk("echo x | $EDITOR f").invocations[-1]; s=walk("$EDITOR f").invocations[-1]; assert getattr(p, "explicit_stdin", p.stdin.kind) == "pipe"; assert getattr(s, "explicit_stdin", s.stdin.kind) != "pipe"'"""
hint  = "Provide a pinned bashwalker build that retains positive pipe evidence (for instance as Invocation.explicit_stdin) without treating general unknown stdin as a proven pipe."
level = "MISSING"
```

The two consumer `Invocation` values compare equal on 0.2.0 for standalone and piped forms of `$EDITOR f`, `$x -i`, and `~/sudo tee /x`. Each has `stdin.kind == "unknown"` and no redirects. Bashwalker deliberately discards stdin facts for untrusted or potentially rewiring input (`bashwalker/core.py:2843-2851` in the pinned dependency). The only in-scope command-layer call receives that invocation and the origin (`src/nl_shell/gate/__init__.py:199-201` on the base). Treating every unknown as a pipe for D would reject the brief's required standalone typed cases. Treating every unknown as terminal admits the required pipe cases. A second parse, string search for pipes, or altering the walker was ruled out on scope and correctness, not on cost. Keep the three tests at `tests/test_gate_commands.py:236` red until the dependency or scope changes. An upstream report should attach the equal-invocation fact and request an explicit feed witness; no upstream issue was filed from this build.

The brief's required literal module constant also conflicts with the existing architecture guard at `tests/test_targets.py:679-689` and with the OS-neutral design described by `src/nl_shell/targets.py:1-6`. The precise guard failure names only `src/nl_shell/gate/command_table.py:10`. The same guard passes on the reverted tree. This needs a scope decision: approve a narrow explicit exception in the architecture guard, or revise the fixed-target contract. Obfuscating the string to evade the guard would defeat that test.

NEEDS-HUMAN external dependency: local-sockets — the runner's sandbox denies AF_INET and AF_UNIX sockets, so the reader and teacher integration tests cannot provide full-suite evidence.

```toml
[[doctor.checks]]
id    = "local-sockets"
cmd   = """.venv/bin/python3 -c 'import os, socket; a=socket.socket(socket.AF_INET); a.bind(("127.0.0.1", 0)); u=socket.socket(socket.AF_UNIX); u.bind((chr(0) + "pdca-" + str(os.getpid())))'"""
hint  = "Run the suite in an environment permitting loopback TCP and local Unix sockets."
level = "MISSING"
```

For example, the real reader fixture at `tests/test_reader.py:291` fails at socket creation with `PermissionError: [Errno 1] Operation not permitted`, both before and after the patch. No mock or substitute transport was used.

## Verification and forced refutation

- **(a) Genuine red?** Yes for the supported behavior. The configured C4 runner ran 245 cases from the new test excluding only the three known-red stdin-provenance cases. It passed all 245 with the patch, actually reverted the production files, then observed 237 failures and 8 passes with no collection errors. An independent run through the configured T3 runner on the reverted tree kept the whole new test and again observed real failures, not a collection failure. Eight cases from the new test already pass at baseline and are not red-leg evidence. The full C4 run is **not green**: 425 passed and the three required stdin-provenance cases failed. C4 includes the raised legacy test file as well.
- **(b) Production path?** Yes. Behavioral cases call the public `nl_shell.gate.classify` from `src/nl_shell/gate/__init__.py:147-157`, with the pinned walker, production argv engine and real on-disk command table. Only loader-failure tests replace the root constant, and the replacement file is still read by the production loader.
- **(c) Fixture includes the fault?** Yes. The original, unchanged input strings include nested xargs calls, the stdin-using downstream commands, the system-manager short flag and the machinectl value before the verb. The blocked tests retain the piped non-literal command words and assert the actual feed reason and rejected flag. The standalone peers remain in the same suite. No demonstration executes or replaces the shell command.
- **Whole suite.** The unfiltered T3 run finished with 1,694 passes, 2 skips and 56 failures. These were the three required feed cases, the architecture guard, and 52 socket-dependent failures. The separately scoped legacy policy-gate run passed all 180 tests. The full-suite count was from before the final test additions (two machinectl cases and a loader symlink case), all of which passed the final C4 green leg.
- **Commit hook.** The configured pre-commit hook ran on all patch files in an isolated index, with both gitleaks checks passing and the filename check finding no applicable files (`.pre-commit-config.yaml:14-38`). No formatter or linter is configured in these hooks. `git diff --cached --check` passed. No commit, push or PR was made.
