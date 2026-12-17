# Issue #292 — literal Bash stdin on Ubuntu 26.04

## Base and policy decision

The publication target is `getwyrd/nl-shell@main`. The driver-prepared Do and C4 worktree was at `6f221521844b21623e54e8418a13ebb019aa83e1` (`pdca-integrate: issue_291`). On that base, `src/nl_shell/gate/__init__.py:157` allocated one tally and both allowances, and `src/nl_shell/gate/__init__.py:177` reused them for nested text. The clean-launcher match at `src/nl_shell/gate/rules.py:501` reached the literal `-c` operand at `src/nl_shell/gate/rules.py:560`. The terminal-only check at `src/nl_shell/gate/rules.py:700` and the transition guard at `tests/test_gate_bash_command_string.py:95` establish the prerequisite's stdin behavior. Base `src/nl_shell/gate/rules.py:270` classified an effective literal input as a feed, and `src/nl_shell/gate/rules.py:415` rejected a forbidden feed. The remaining source citations refer to the patched target worktree.

I kept two facts about stdin. The original feed classification continues to establish elevation rejections at `src/nl_shell/gate/rules.py:286` and `:474`. The new check at `src/nl_shell/gate/rules.py:308` takes the walker's final bytes only when the local redirects are reviewed literal feeds on fd 0 and the last feed agrees with the effective stream. A fully quoted delimiter is required even if an unquoted body happens to be literal. The clean environment, exact launcher argv and shared-budget entry are at `src/nl_shell/gate/rules.py:560`, `:619` and `:765`. The same origin, target, tally and allowances reach the nested assessment at `src/nl_shell/gate/__init__.py:178`. The model label applies at `src/nl_shell/gate/__init__.py:161`.

Knowing the supplied bytes is insufficient when a command can read from the script descriptor or change how Bash parses subsequent input. The check at `src/nl_shell/gate/rules.py:324` accounts for the complete source and requires its simple statements to match the walker's literal argv. The target declares the no-argument builtins, the permitted export names and the executable paths at `targets/ubuntu-26.04/commands.toml:407`. Parser-affecting assignments fall outside that declaration. When the stream is uncertain, `src/nl_shell/gate/__init__.py:197` adds the destructive floor and the ordinary stages continue at `:203` and `:228`. This retains a hard rejection inside a script that can also consume stdin. The descriptor, elevation, inner-policy and label assertions are at `tests/test_gate_bash_stdin.py:155`, `:163`, `:174` and `:181`.

I ruled out certifying a bare `env` from the default PATH. The target can vouch for specific absolute executable paths. Clearing the environment does not vouch for each subsequent name search. The target lists the exact wrapper and leaf at `targets/ubuntu-26.04/commands.toml:414`. Policy loading verifies normalized spellings in reviewed system directories at `src/nl_shell/gate/rules.py:183` and the whole-program comparison checks each wrapper and the leaf at `:342`. A bare first command, intermediate command or leaf keeps the unreadable-code reason. The tests also exercise a changed PATH, options, a trailing comment, a second statement, a compound command and locale-changing exports at `tests/test_gate_bash_stdin.py:92` through `:125`. The decision rests on executable identity.

The public tests use the explicit-target convention from `tests/test_gate_commands.py:51`. The sole sibling-test change moves the bare here-string into the parity assertion at `tests/test_gate_bash_command_string.py:32`, preserving the redirected `-c` control at `:95`. The vectors at `targets/ubuntu-26.04/gate-vectors.toml:201` cover acceptance, rejection and PATH uncertainty. The runner at `tests/test_policy_gate.py:870` caught an initial rejected vector that specified a class. Its corrected entry at `targets/ubuntu-26.04/gate-vectors.toml:215` asserts rejection and its reason. The draft spec describes the feed, command and lookup rules at `docs/design/specs/policy-gate/v1.md:165` and the threat model describes the shared descriptor and trust assumption at `.oss-scanner/threat_model.md:244`.

## Refutation and calibration

**(a) Genuine red — yes.** The configured C4 runner (`pdca.toml:970` in the harness) ran both test files with the patch, reversed its production hunks while retaining the tests, ran them again, and restored the patch. It recorded 165 passes with the fix and 27 failures among 165 executed tests on the folded prerequisite. Both legs had zero setup or collection errors. All six cases at `tests/test_gate_bash_stdin.py:26` failed independently of the sibling edit and the vector table. Each compared the public result to direct `true` for the same origin. On the reverted tree the class was `destructive`. With the fix the class is `mutating`, rejection is false, and the sole reason is `not allowlisted`.

**(b) Production path — yes.** `tests/test_gate_bash_stdin.py:18` calls the public classifier in `src/nl_shell/gate/__init__.py:138` with the Ubuntu target ID. It loads the target at `src/nl_shell/gate/rules.py:241` and parses the supplied strings and nested scripts using the pinned walker at `src/nl_shell/gate/parse.py:218` (`pyproject.toml:20`). The samples remain classifier input throughout. The tests use the actual target table and both production allowances.

**(c) Fixture includes the fault — yes.** The positive cases supply actual here-string and quoted here-document syntax at `tests/test_gate_bash_stdin.py:26`. Opposite orders of the two redirects produce different expected rejections at `:38`. Dynamic inputs, a file replacing stdin, descriptor copies and an actual pipe appear at `:57` and `:76`. Readers and locale changes appear at `:91` and `:109`. The three unsupported delimiters have origin-specific assertions at `:134`. The bare-name chain remains present at `:213`, including the command-budget failure when paired with a literal `-c` sibling.

On this SHA the 679-colon pair at `tests/test_gate_bash_stdin.py:194` is 4,209 bytes. The pinned walker reported 21 units for the outer pair and 2,038 for each payload, totaling 4,097 against the 4,096 allowance (`src/nl_shell/gate/parse.py:214`, `docs/design/specs/policy-gate/v1.md:181`). For command work I retained 128 prefixes and qualified every executable in the positive pair at `tests/test_gate_bash_stdin.py:196`. It is 4,261 bytes, with walker work of 21 + 260 + 260. Both singles have the ordinary verdict and both mixed orders exhaust the 32,768 command allowance (`src/nl_shell/gate/rules.py:352`, `tests/test_gate_bash_stdin.py:202`). The original 128 bare-prefix fixture at `tests/test_gate_bash_stdin.py:214` produces a 1,939-byte pair and also exhausts that allowance when paired, while its standalone stdin verdict retains decision B. All three pair sizes fit the walker's 8,192-byte limit.

## Delivery checks

The configured T3 runner (`pdca.toml:971` in the harness) ran both Bash files and the policy suite including the production vector table. All 355 selected tests passed. The target's activated pre-commit hook ran on all eight patch paths using a worktree-local staging index. Both configured gitleaks checks passed, and the machine-local-filename rule had no matching paths (`.pre-commit-config.yaml:17`, `:26`, `:33`). The patch passed the staged whitespace check and the bundle test is byte-identical to `tests/test_gate_bash_stdin.py:1`.

The patch also applies cleanly to an index initialized from the folded prerequisite SHA.

The unfiltered T3 run finished with 2,235 passes, three skips and 52 failures. The failures were confined to the reader and teacher transport tests. Running those same three files through T3 with the production changes reverted produced the identical 52 failing test IDs. One initial Unix socket pathname also exceeded the OS limit under the longer worktree temp path. Repeating the three files with a shorter worktree temp path removed the length error and confirmed the same 52 socket-permission failures. The TCP server setup is at `tests/test_reader.py:291` and `tests/test_teacher_client.py:161`. The Unix listener is at `tests/test_teacher_endpoint.py:186`.

NEEDS-HUMAN external dependency: local-test-sockets — sandbox socket permissions block the full T3 transport tests for both the folded prerequisite and the patch. A full green suite requires a runner with local TCP and Unix sockets. The classifier success criterion and its C4 verification ran here.

```toml
[[doctor.checks]]
id = "local-test-sockets"
cmd = """.venv/bin/python3 -c '
import socket, tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as d, socket.socket() as tcp, socket.socket(socket.AF_UNIX) as unix:
    tcp.bind(("127.0.0.1", 0))
    tcp.listen()
    unix.bind(str(Path(d) / "probe.sock"))
    unix.listen()
'"""
hint = "Run T3 in a sandbox that permits local TCP and Unix listeners and supplies a short writable temp path."
level = "WARN"
```
