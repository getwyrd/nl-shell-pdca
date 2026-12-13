# Build notes — issue 204

## Base and rationale

The patch is against the folded Do worktree base `69aeda5738a246c93d733cbbf5d7b87a2122a234`.
Its tree `7479be00f6ad7efaa233013750af117d964acb09` equals the recorded target main
commit `0085a2d`'s tree. No branch, commit in the target history, push or PR was created.

The runtime replaces the stub with a schema-checked target table and a shared argument
reader. It distinguishes a proven child, a proven option or value, an opaque operand,
and a slot the walker cannot place. The command engine adds floors and rejections while
the existing gate keeps ownership of shell facts, redirects, words, model labels and
class aggregation. The two orthogonal inputs, target identity and invocation stdin,
are passed explicitly. Code text is never fed back to the shell parser.

## Target-branch citations

References in this table are to the target base, including the anchors for new files.

| Change | Target anchor and rationale |
|---|---|
| Replace the command stub with reviewed policy, bounded argv composition, and scoped child stdin | `src/nl_shell/gate/rules.py:1-28`, `src/nl_shell/gate/__init__.py:199-206`, `src/nl_shell/gate/parse.py:17-33`. The walker publishes the facts and the gate owns policy under `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:31-46`. Table effects implement the command-owned portions of `docs/design/specs/policy-gate/v1.md:101-147`. |
| Load policy for the selected target and fail closed | `src/nl_shell/targets.py:27-28,132-133,145-169` establishes the repository root, plain ID and containment pattern. The policy also checks file containment and validates target metadata. It raises the existing decision C at `src/nl_shell/gate/__init__.py:143-156`, including for an omitted ID. The OS data boundary is `docs/design/adr/0023-os-targets.md:35-54`. |
| Propagate selection through the CLI, REPL and confirmation | `src/nl_shell/cli.py:56-65,99-113` already selects the prompt target. Both REPL startup paths now forward the same ID. `src/nl_shell/repl.py:146-201,242-264,311-339` carries that ID to the gate and preserves the injected review callback. `src/nl_shell/confirm.py:41-46,65-85` keeps the injected classifier protocol and uses the caller's ID on the standalone default path. |
| Migrate existing verdict callers and seams | `tests/test_policy_gate.py:56-59,127-231,757-769,819-877`, `tests/test_gate_words.py:5,29-76`, `tests/test_backend.py:135,220-245,428-431,583-619`, `tests/test_repl.py:35,178`, `tests/test_turn_pipeline.py:126,384,397-454`, `tests/test_agent_loop.py:150-158`, `tests/test_targets.py:139-168`, `tests/test_teacher_client.py:737`, `tests/test_teacher_endpoint.py:85-95,211-225`. The updated shell regressions retain their redirect, escaping, and assignment assertions, with exact classes adjusted where command effects supersede the stub floor. The synthetic assessing target gets a reviewed policy under its test-controlled trusted root. `tests/test_failure_classes.py:79-82` is unchanged. |
| Ship commands, inventory, regeneration, vectors, and independent tests | `docs/design/adr/0023-os-targets.md:35-54`, `targets/ubuntu-26.04/gate-vectors.toml:1-10`, `docs/design/specs/policy-gate/v1.md:112-147,255-298`. The host inventory records installed package sections and versions, login shells, executable aliases, modes and capability bytes. Hardware-independent behavior cases are independent of the table and the inventory. The CLI test mirrors the peer at `tests/test_targets.py:139-168`. |
| Document the contract and its limits | `docs/design/specs/policy-gate/v1.md:33-34,53-77,101-147,248-253,271-297` and `.oss-scanner/threat_model.md:121-135,231-232`. The published §4 list stays intact, including its existing-file truncation requirement. §4.1 and the threat model record the pinned walker's unknown typed pager stdin, interpretations deferred to #205/#206, and the separate §7/§8 gaps. |

## Choices and evidence

- I ruled out a default policy or discovery from cwd/config/environment because either
  could let unavailable or unselected policy return an ordinary verdict
  (`src/nl_shell/cli.py:56-65`, `src/nl_shell/targets.py:145-169`). The config test uses
  conflicting *valid* policy files and a separate outside target. It keeps the trusted
  selected-ID verdict and establishes the CLI-over-config precedence.
- I ruled out splitting payloads or recovering a missing pipe from source spelling.
  Those would claim facts the pinned walker did not publish
  (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:31-46`). For instance,
  `git log | $PAGER` reports unknown on this pin. Local redirect handling can propagate
  a published here feed through ordered descriptor operations without inventing a
  starting pipe for an unknown descriptor. The test pairs a real published pipe with
  a known recipient and checks that replacing the recipient's stdin changes the verdict
  (`docs/design/specs/policy-gate/v1.md:129-147`).
- The host predicate read Ubuntu 26.04 with both installed package records, and the exact
  version was `26.04.1 LTS (Resolute Raccoon)`. The audit checked 27 fixed executable
  paths and 30 alias/scope pairs, with no live-test skip. Six sudo paths had an actual
  nonzero help probe with the “no new privileges” diagnostic. Only those paths used
  the installed manuals for sudo `1.9.17p2-1ubuntu3.2` and sudo-rs
  `0.2.13-0ubuntu1.3`, after verifying executable alias identity and package versions.
  All other pairs used actual help from this host. The versioned option exceptions
  address the incomplete find `-regextype` synopsis and the sudo-rs manual's short
  prompt typo, with no unmatched entries in either direction
  (`docs/design/specs/policy-gate/v1.md:112-147`, `tests/gate_usage.py` in the patch).
  The 50 executable groups and 431 package records regenerated byte-for-byte. The
  harvester is not called by pytest.
- The configured target pre-commit hook ran over the patch in a worktree-local index.
  Both gitleaks checks passed. The machine-local filename rule had no matching files.
  No additional formatter is configured in `.pre-commit-config.yaml:1-38`.
  The configured host docs checks also passed. The test copy in the bundle matches
  `tests/test_gate_commands.py` byte-for-byte.

## Refute the test

**(a) Genuine red — yes.** The configured C4 wrapper actually reversed the production
hunks and reran the named test module, with tests retained. Its green leg ran 311 cases
without skips. On reversal 294 of 311 failed, with zero setup or collection errors.
Specifically, each `test_public_stub_verdicts` case ran through the exact same entry
point on both legs. `recursive-removal` saw `(mutating, False)` rather than
`(destructive, False)`, `ordinary-elevation` saw `(mutating, False)` rather than
`(privileged, False)`, and both sudo stdin cases saw `(mutating, False)` rather than
`(privileged, True)`. These were the verdict tuple assertions, not the table-prerequisite
failures. The wrapper restored the production patch afterwards
(`engine/scripts/run-verify.sh:130-149,156-168,184-205` in the harness).

**(b) Production path — yes.** The CLI seam only supplies an EOF reader and captures
`Repl._assess(...).assessment.verdict`. It forwards production kwargs unchanged to the
real REPL, which invokes the public gate. All independent policy cases use the public
classifier, and the live comparison reads the shipped table instead of mirroring it
in a classifier stand-in (`src/nl_shell/cli.py:56-65,99-113`,
`src/nl_shell/repl.py:242-264`, `src/nl_shell/gate/__init__.py:199-206`).

**(c) Fixture includes the fault — yes.** The CLI selects the shipped ID against a
fake nonmatching os-release, and the identical four real inputs go through the actual
shell walker and real gate. No command in the verdict tests is executed. The reference
verify uses the actual installed aliases, including both sudo implementations, and
asserts inventory presence before the usage comparison. The portably simulated audit
failures are separate and do not count for reference coverage
(`tests/test_targets.py:139-168`, `docs/design/specs/policy-gate/v1.md:63-77,112-147`).

## Verification limit

The red-to-green run above selected only the brief's new regression module with the
configured C4 runner. A separate selection of affected non-network tests under the
T3 wrapper passed all 854 cases. Neither filtered run is a substitute for its
unfiltered gate. The unfiltered C4 also selects the migrated tests and did not go
green in this agent sandbox. It reported 51 failures in the teacher client and endpoint
files from socket permission failures or assertions downstream of those failures.
The unfiltered T3 reached the same class of failures and exceeded the bounded Do run.
Run both gates without a selection filter in a lane with socket access. The command
test's live audit ran and passed on this reference host.

NEEDS-HUMAN external dependency: local-socket-access — the agent sandbox denies creation of sockets used by existing teacher transport tests, so unfiltered C4 and T3 could not establish green evidence.

```toml
[[doctor.checks]]
id    = "local-socket-access"
cmd   = "python3 -c 'import socket; a=socket.socket(); a.bind((\"127.0.0.1\", 0)); a.close(); socket.socket(socket.AF_UNIX).close()'"
hint  = "Run Check in a reference lane that permits Unix-domain and loopback TCP test sockets."
level = "MISSING"
```
