# Issue 204 Do handoff

The verdict and grammar regressions exercise the real classifier, but this bundle is **not ready for sign-off**. The success criterion also requires the live sudo-family audit and green T3. Neither can be established in the builder sandbox. The patch is against folded base `69aeda5`; both it and `origin/main` resolve to tree `7479be00f6ad7efaa233013750af117d964acb09` (the target and evidence requirements are in `brief.md:5-19`). No prior attempt artifacts were opened and nothing was pushed.

## Why this change

- The stub had no way to preserve command-specific effects (`src/nl_shell/gate/rules.py:26-28`). The replacement uses one trusted target table, scanned argv grammar, a per-invocation budget, and monotone verdict aggregation. It consumes only the published walker interfaces and exact pins (`src/nl_shell/gate/parse.py:19-34`, `pyproject.toml:17-22`). Known argv children can add their effects, while known code positions stay opaque. Command names through proven slots, conservative argument names, and unreadable heads are distinct paths. The original aggregation point and failure boundary remain in place (`src/nl_shell/gate/__init__.py:143-156`, `:194-214`).
- The trusted reader follows the target loader’s plain-ID, resolved-folder, validated-read boundary and also refuses a file that resolves outside its target (`src/nl_shell/targets.py:145-169`; new `src/nl_shell/gate/command_table.py:70-106`). CLI selection already identifies the target (`src/nl_shell/cli.py:60-65`, `:99-113`), so the slice threads that ID through the REPL assessment and the direct confirmation seam (`src/nl_shell/repl.py:146-201`, `:246-264`, `src/nl_shell/confirm.py:41-46`, `:65-88`). It does not derive policy from a caller-selected filesystem root, environment, or cwd. The synthetic endpoint target gets a valid copy inside a test-only trusted root instead of defeating decision C (`tests/test_teacher_endpoint.py:87-96`, `:215-225` on the base, plus new socket-free fixture regression at patched `:239-244`). Other synthetic startup cases are status-only or do not reach the REPL (`tests/test_cli.py:35-61`, `tests/test_targets.py:140-169`, `:696-720`, `tests/test_backend.py:342-385`). Direct tests pin the shipped target, and the gate test modules run with a simulated Ubuntu 24.04 release. The existing model-label/live/walk seams still return their scripted verdicts (`tests/test_policy_gate.py:819-877` on the base).
- Iteration 14/15 requirements are covered by explicit classifier tests, including typed unreadable heads without blanket rejection, recognizable §5 flags and feed, system-directory names but not arbitrary filename operands, unsafe option floors, literal parts of assignment names, query vs child/code behavior, process-wide PID operands, unknown intermediaries under elevation, wrapper stdin replacement and runtime appended argv. The target spec preserves the §4 enumerated list, calls out truncating redirects and stored trap code as gaps, and aligns conformance row 16 with the target vector (`docs/design/specs/policy-gate/v1.md:101-147`, `:280`; `targets/ubuntu-26.04/gate-vectors.toml:44-50`; `.oss-scanner/threat_model.md:127-135`, `:228-232`). The two pre-existing backslash spellings were not edited.
- The new inventory script records release, system-directory aliases, package ownership/version and setid/capability/shell evidence. Its generated file compared byte-for-byte on the supplied filesystem. The audit is test-only and mandatory on a supplied driver context or when both inventory aliases exist. It checks release before probing, invokes metadata only through fixed executable paths, compares arities in both directions and keeps version-bound manual records separate from sudo probes (`brief.md:56-79`; new `scripts/harvest_inventory.py:21-95`, `tests/gate_help_audit.py:19-48`, `:63-188`, `:242-319`, `tests/test_gate_commands.py:249-264`). This builds on the target-specific data layout at `targets/ubuntu-26.04/gate-vectors.toml:1-10`, not a host-selected rule in `src/`.

I ruled out parser changes and source re-lexing because neither restores the published-facts boundary, and ruled out a permissive policy fallback because it would defeat decision C. I also ruled out turning the mandatory audit into a fixture test. The scope is unsplit, with under 30 KB of new command engine, validator and inventory script code, excluding data, test code and the existing callsites. No alternative was rejected on an unquantified cost claim.

## Refutation and observed verification

- **(a) Genuine red — yes for runtime behavior.** I reversed the production hunks with the tests in place and used the configured `engine/scripts/run-suite.sh` wrapper to select the command test file. The three original public assertions rejected the stub’s actual `mutating`, not-rejected results, and the required live audit failed at its explicit in-body inventory assertion. No collection failure was substituted for a test failure. See the binding cases in new `tests/test_gate_commands.py:32-112` and the baseline stub at `src/nl_shell/gate/rules.py:26-28`.
- **(b) Production path — yes for runtime behavior.** The same assertions call the public gate, which consumes the shipped table and the pinned walker’s invocations. The synthetic-target test goes through real `cli.main`, `Repl` and the trusted loader, without sending a model request. The grammar fixture checks and the help audit do not stand in for those calls (`src/nl_shell/gate/__init__.py:174-210`, `src/nl_shell/gate/rules.py:246-479`, `tests/test_teacher_endpoint.py:219-244`).
- **(c) Fixture contains the fault — yes for runtime behavior.** These cases retain the exact arguments and origins (including the literal find placeholder, unreadable wrapped command slots, piped stdin and nonliteral assignment values). The post-fix live check also sees the five installed sudo aliases and attempts every required live invocation. **Their help cannot be obtained in this sandbox**; no fixture stands in for them (`tests/test_gate_commands.py:32-160`, `:249-264`, `tests/gate_help_audit.py:242-319`).
- The patched command, conformance-vector and synthetic-target selection run reported **279 passed and one mandatory live audit failure**. In the live audit, the remaining reported failures were the five denied sudo-family help probes. C4’s ordinary green-leg invocation also failed rather than quietly skipping the mandatory audit. A broader run through T3 independently failed opening a local socket in `tests/test_reader.py:291` with `PermissionError: [Errno 1] Operation not permitted`. No T3-wide pass is claimed.
- The bundled test is byte-identical to the worktree test. The target’s installed pre-commit hook passed against the full staged patch in an isolated index, including the staged-blob secret scan. `git diff --check` and a cached application check against HEAD passed. The hook configuration is `.pre-commit-config.yaml:1-45`. No formatter was declared there.

## External dependencies missing in this execution environment

NEEDS-HUMAN external dependency: live-sudo-help-context — the five fixed-path help probes exit 1 under the builder’s no-new-privileges restriction, blocking the live option/arity evidence and C4 success criterion

```toml
[[doctor.checks]]
id = "live-sudo-help-context"
cmd = 'for x in sudo sudo.ws sudo-rs sudoedit sudoedit-rs; do LC_ALL=C timeout 4s "/usr/bin/$x" --help </dev/null >/dev/null || exit 1; done'
hint = "Run Check on the provisioned inventory host in its normal unprivileged user context, where the packaged sudo metadata modes can start."
level = "MISSING"
```

NEEDS-HUMAN external dependency: local-test-sockets — the builder denies local socket creation, blocking confirmation of T3 including the default teacher endpoint transport test

```toml
[[doctor.checks]]
id = "local-test-sockets"
cmd = 'python3 -c "import socket; a=socket.socket(); a.bind((\"127.0.0.1\", 0)); b=socket.socket(socket.AF_UNIX); b.bind(bytes([0])+str(id(b)).encode())"'
hint = "Use a Check runner that permits loopback TCP and Unix-domain sockets for the target suite."
level = "MISSING"
```

Run the ordinary C4 and T3 gates on that host with the driver’s `PDCA_WORKTREE` context. Require the live audit to report nonempty coverage with no unexplained discrepancies, the genuine red C4 leg, and a green T3 before sign-off. Inventory regeneration and hook checks alone do not prove this.
