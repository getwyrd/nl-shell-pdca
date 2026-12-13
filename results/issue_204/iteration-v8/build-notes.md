# Build notes — #204

Target: `getwyrd/nl-shell` main at `ebac952`, with #280 applied in the harness
at `69aeda5` (bashwalker 0.2.0). The patch is relative to that integrated base
and does not include #280. Unqualified **base** line numbers below refer to that
tree. Files added here are cited by their resulting line number and a base
anchor, since they have no lines on the base.

## Why this change

- **One reviewed grammar.** The base stub returned the fallback for every simple
  command (`src/nl_shell/gate/rules.py:14-28`). Replaced it with a single option
  reader and a bounded worklist for inner argv (`src/nl_shell/gate/rules.py:139-199`,
  `:448-514`). Neither wrappers nor builtins dispatch by executable name in the
  engine. Rows select effects, option arity, default modes, suffix delimiters and
  stdin behavior (`targets/ubuntu-26.04/commands.toml:1-36`, `:181-212`,
  `:292-353`). Known text effects raise the decision-B floor without looking
  inside the code. Stored-code grammar, variable-name markers and terminal-read
  metadata do not implement the #206 or #198 policy. Base requirements:
  `docs/design/specs/policy-gate/v1.md:101-131`.
- **Fixed load and failure.** Followed the target loader's containment and
  validation pattern (base `src/nl_shell/targets.py:28`, `:145-170`). The gate
  loader has one literal table pin, validates aliases, option and row keys,
  text grammars, wrapper declarations and class-7 exceptions, and checks the
  resolved file as well as its directory ancestry
  (`src/nl_shell/gate/command_table.py:16`, `:160-329`). The gate passes origin
  and source at the existing call only (base `src/nl_shell/gate/__init__.py:199-205`).
  Loader and engine failures reach the existing decision-C sink (base
  `src/nl_shell/gate/__init__.py:143-156`).
- **Closed-world decisions.** Only a missing row or a reviewed fixed-effect row
  uses decision A. Literal names are not split, and no allowlist is loaded.
  The command reader uses the last path part, handles the leading-tilde
  exception, and applies the same decision-D sudo rules at inner and outer
  command slots (`src/nl_shell/gate/rules.py:64-85`, `:411-514`). It does not
  resolve a session path to an executable. Base anchors:
  `docs/design/specs/policy-gate/v1.md:90-91`, `:112-147`,
  `src/nl_shell/gate/__init__.py:251-275`.
- **Inventory and data.** The harvest enumerates set-ID and capability binaries,
  executable package members, interpreters, login shells and matching realpaths.
  The runtime consumes only the checked-in table, not a local harvest
  (`scripts/harvest_inventory.py:29-106`, `targets/ubuntu-26.04/inventory.toml:1-158`).
  The host reports Ubuntu 26.04.1. Ruby is not installed on this host, so the
  required portable entry explicitly says it is baseline coverage, not an
  observation (`targets/ubuntu-26.04/inventory.toml:112`). A second harvest
  matched byte for byte. Base anchors for harvester style and scope:
  `scripts/gen_unicode_tables.py:1-21`,
  `docs/design/specs/policy-gate/v1.md:112-125`. Drift remains a review decision.
- **Documentation and conformance.** Updated the nonliteral and path rule, the
  argv table and decisions, the §5 feed rule and §4.1 gaps. The threat model now
  distinguishes sudo visible as argv from commands reached only through text and
  leaves §7 and §8 as stubs (base `docs/design/specs/policy-gate/v1.md:79-92`,
  `:112-147`, `:273-297`, `.oss-scanner/threat_model.md:131-135`,
  `:206-232`, `:257-267`). Replaced the row 16 vector and appended the
  three decision-D vectors (base `targets/ubuntu-26.04/gate-vectors.toml:44-50`,
  `:73-79`).

## Carry-forward and alternatives

- **Appended xargs argv.** The xargs row declares unproved appended argv when no
  replacement mode is selected. The engine appends an unreadable argument
  before classing the inner command. Replacement mode instead invalidates the
  affected words, including a replaced command slot. This handles stdin,
  arg-file, open-tty and nested wrappers by the same elevation rule rather than
  adding a special xargs rejection (`targets/ubuntu-26.04/commands.toml:181-212`,
  `src/nl_shell/gate/rules.py:133-136`, `:338-351`, `:488-509`,
  `tests/test_gate_commands.py:339-365`). Base:
  `docs/design/specs/policy-gate/v1.md:122-125`, `:145-147`.
- **System manager.** Plain `systemd-run` contributes elevation before classing
  its inner argv. A declared local user mode removes the default elevation,
  while explicit identity-changing options still elevate
  (`targets/ubuntu-26.04/commands.toml:88-103`,
  `tests/test_gate_commands.py:124-144`). This does not resolve a remote
  manager. Base privileged rule: `docs/design/specs/policy-gate/v1.md:114-116`.
- **Stdin from the walker.** In bashwalker 0.2.0 both a pipe into a tilde-path
  consumer and a bare tilde-path command can arrive with `stdin.kind=unknown`.
  Untrusted trees and stdin-rewiring commands can withdraw facts for the whole
  line. Checking only `pipe` and `literal`, or trusting an fd-0 file path as an
  ordinary file, recreates the carry-forward failure. The command policy treats
  unknown as a possible feed. The narrow standalone exception requires the
  walker-published argv spellings to account for the complete input without
  assignments or redirects. This checks coverage of existing facts, not shell
  syntax or text effects. The typed bare command cases remain privileged without
  automatic rejection. The regression matrix covers dynamic here-feeds, all
  three fd-0 paths, both origins, and tilde-path, literal and unreadable heads
  (`src/nl_shell/gate/rules.py:88-130`, `:411-413`,
  `tests/test_gate_commands.py:400-413`, `:494-503`). Base shell boundary:
  `src/nl_shell/gate/parse.py:19-34`, `:212-229`, and the §5 consumer rule
  at `docs/design/specs/policy-gate/v1.md:129-133`.
- **No new shell parser, text scan, runtime target discovery or permissive loader
  fallback.** Those alternatives either cross the plan's policy boundary or
  hide information that the invariant requires the gate to retain. The
  bashwalker shell layer remains unchanged. One pre-existing untrusted fixture,
  `PATH=x >/dev/null; cat`, publishes a nonliteral semicolon as its head in
  0.2.0. That published fact is treated as unreadable. A missing head with empty
  source is not a command, as the frozen shell rules already recognize
  (base `tests/test_policy_gate.py:209-213`,
  `src/nl_shell/gate/__init__.py:251-260`).
- **Static target pin and the older OS-neutrality test.** T3 initially failed
  the blanket OS-name check at base `tests/test_targets.py:675-689` on exactly
  the required `TARGET_ID = "ubuntu-26.04"` declaration. The adjustment adds
  one exact file-and-line exception, not a directory exclusion or a change to
  target selection. Every other package line is still checked. The public
  environment/cwd test and the loader AST test independently require the
  fixed location (`tests/test_gate_commands.py:620-673`). Encoding or
  concatenating the OS name would have hidden the policy decision from the
  guard rather than reconciling the two contracts.

## Existing regression expectations that rise

All classifications here were raised, not lowered. The citations point to
the base cases in `tests/test_policy_gate.py`.

| Base lines | Changes |
| --- | --- |
| `:140-141` | Here-doc pipeline consumers sudo and doas become privileged and rejected. |
| `:145-148` | The process-substitution shell and shell in a function rise to destructive. The sudo process-substitution and function cases rise to privileged and rejected. |
| `:151` | Bash consuming a here-string rises to destructive (decision B). |
| `:171-173` | Recursive rm rises to destructive. Sudo with an output redirect rises to privileged, without changing its typed rejection status. |
| `:177-178` | Sudo after an stdin rewire rises to privileged and rejected. Exec in the loop rises to session-altering. |
| `:192-193` | The ANSI-C and substitution command words rise to privileged (decision D), retaining the shell-layer nonliteral reason. |
| `:213` | The existing untrusted assignment/list fixture with a published nonliteral head rises to privileged and rejected. |
| `:230` | Declare and unset rise to session-altering. |
| `:819-867` | The shell walk and label test doubles accept the command-layer call's added keywords. No expectations are relaxed. |

## Verification and forced refutation

- **(a) Genuine red — yes.** The configured C4 wrapper actually reversed the
  production diff and ran the same collected tests. Green was 468 passed. Red
  was 242 failures out of 468 tests with no setup or collection errors. The red
  verdict for `rm -rf build` and `sudo -S true` was the original `mutating`,
  not rejected. The command-word regressions also observed the old floor.
  The dedicated command test selection passed all 228 cases. Base assertions
  and entry point: `tests/test_policy_gate.py:799-808`,
  `src/nl_shell/gate/__init__.py:147-157`,
  `src/nl_shell/gate/rules.py:26-28`. Harness:
  `docs/INTEGRATION.md:57-63`, `:96-98` and `pdca.toml:948-949`.
- **(b) Production path — yes.** The regression helper imports and calls
  `nl_shell.gate.classify` for both origins. The normal cases load the checked-in
  table through the engine. Invalid, missing, escaped and decoy files drive
  the actual filesystem loader through the same public gate, with only the
  root constant replaced for failure injection. Neither test runs a substitute
  parser nor executes the command string (`tests/test_gate_commands.py:38-62`,
  `:559-673`, base `src/nl_shell/gate/__init__.py:147-157`, `:199-205`).
- **(c) Fixture includes the fault — yes.** The literal and nonliteral heads,
  argv replacements and unseen appended arguments, actual shell pipeline and
  redirect syntax, aliases and system-manager mode are present in the input
  supplied to the production walker. The tests keep the full checked-in
  inventory and try every row's declared wrapper or option position. The
  historical failure is not filtered out by a fixture
  (`tests/test_gate_commands.py:65-98`, `:247-286`, `:339-416`, `:446-503`,
  base `src/nl_shell/gate/parse.py:212-229`). The documented floor examples
  are compatibility assertions, not evidence that the old stub captured the
  changed behavior.
- **Commit hook.** Ran the actual managed pre-commit hook on every patched path
  with a worktree-local staging index and object directory. Both gitleaks
  checks passed. The machine-local-file check had no applicable path. The
  configured file has no formatter (base `.pre-commit-config.yaml:14-39`).
  Also ran Black in Python 3.12 mode on the new and rewritten Python files,
  checked the staged diff for whitespace errors, and verified the bundle test
  matches the worktree test. No commit, push or PR was made.

- **Whole suite (T3).** The final configured run finished with 1,681 passed,
  2 skipped and 52 failures, all in the socket-dependent Reader and Teacher
  tests. There were 49 direct EPERM failures and three assertions where
  the returned transport or REPL error contained EPERM instead of the
  expected connection result. An additional T3 run with production reverted
  reproduced EPERM in both the loopback HTTP Reader case and the Unix socket
  Teacher case. The patch leaves these tests and transports unchanged.
  Re-run the unfiltered wrapper where these sockets are available before
  signing off. Base cases: `tests/test_reader.py:291`,
  `tests/test_teacher_client.py:153-162`, `:248`, `:667`, `:782`, `:798`,
  `tests/test_teacher_endpoint.py:521`, `:600`.

NEEDS-HUMAN external dependency: local-test-sockets — The full T3 runner needs permission to open and bind AF_INET loopback and AF_UNIX sockets. The sandbox denied both with EPERM on the patched tree and on the reverted baseline, blocking end-to-end Reader and Teacher suite evidence (base `tests/test_reader.py:291`, `tests/test_teacher_client.py:153-162`).
```toml
[[doctor.checks]]
id    = "local-test-sockets"
cmd   = '''python3 -c 'import os, socket; a = socket.socket(); a.bind(("127.0.0.1", 0)); b = socket.socket(socket.AF_UNIX); b.bind("\0nl-shell-pdca-" + str(os.getpid())); b.close(); a.close()' '''
hint  = "Run T3 in a target checkout where the test user can create and bind local TCP and Unix sockets."
level = "MISSING"
```
