# Build notes for #292

Publication targets `main` at Plan base `a9af7af6ebe3864df99130b8941d499286062163`.
The patch is incremental to the driver’s effective base
`6f221521844b21623e54e8418a13ebb019aa83e1`, which contains accepted prerequisite
`c3442a66bfb4c0bb7eb9ea856d2c200a2af55c68` (#291). The worktree HEAD and the driver’s
`stack-base-tip` matched. C4 reversed this bundle’s production hunks in that worktree.
The citations below use the effective base unless they name the new test.

## Rationale

- The gate already sends a literal `-c` operand through the public classifier’s
  policy stages with the same origin, target, tally and work allowances. The Bash
  row now declares a separate exact argv for stdin. The command layer calls the same
  callback with the proven bytes, and the callback records whether nested commands
  inherit a script stream. The clean environment prefix, origin checks, shared budgets
  and tally mechanics come from
  `targets/ubuntu-26.04/commands.toml:230–240,396–405`,
  `src/nl_shell/gate/rules.py:98–166,293–300,496–510,560–575,689–708` and
  `src/nl_shell/gate/__init__.py:100–131,138–229`.
- The feed category also covers pipes and can survive an unknown stdin value for
  forbidden-feed policy. That category alone cannot prove executable bytes. The patch
  preserves that decision and separately checks the walker’s final local literal
  stdin against the last supported fd 0 redirect. It admits the walker’s literal
  here-string and fully quoted `<<` facts. It keeps decision B for an unproven feed,
  extra source arguments or an additional redirect that might share or replace the
  stream. The outer Rule 4 verdict remains independent.
  `src/nl_shell/gate/parse.py:99–147,218–237`,
  `src/nl_shell/gate/rules.py:271–290,404–416,535–539,689–708`.
- Bash commands can consume input before Bash reads the next command. The new
  assessment treats apparent terminal input inside a stdin script as unknown and
  retains the unreadable-code floor when the script may consume or rewire its input.
  It proves the stream stays intact for literal inert builtins, a single static
  `export` declaration, and the reviewed `env -i` chain ending in `true`. Policy
  still assesses every invocation and assignment, including those in a script that
  retains decision B. A missing command in an incomplete parse supplies no reader,
  so it retains the existing origin-specific syntax verdict. The first C4 run
  exposed the empty command in the `true &&` fixture and led to this distinction.
  `src/nl_shell/gate/__init__.py:167–232,235–266`,
  `src/nl_shell/gate/rules.py:389–399,496–519,535–541`.
- The sibling regression drops only the transition guard for the now-supported
  bare here-string. The new vectors follow the existing target format and public
  entry point. The spec and threat model describe the new proof and conservative
  fallback. `tests/test_gate_bash_command_string.py:86–108`,
  `tests/test_gate_commands.py:51–57`, `tests/test_policy_gate.py:234–241,870–874`,
  `targets/ubuntu-26.04/gate-vectors.toml:175–199`,
  `docs/design/specs/policy-gate/v1.md:156–172`,
  `.oss-scanner/threat_model.md:229–246`.

## Verification

- **Genuine red.** The configured C4 runner ran 97 tests in each leg. With this
  bundle’s production hunks reversed on the folded #291 base, 26 failed, with
  zero setup or collection errors. All three `true` forms failed for both origins
  with `destructive`, `rejected=False` and the unreadable-code reason. All 97 passed
  with the production hunks applied. The six verdict assertions in
  `tests/test_gate_bash_stdin.py:21–35` establish red independently of the sibling
  guard and vectors. The production boundary and prior default are at
  `src/nl_shell/gate/__init__.py:138–160` and `src/nl_shell/gate/rules.py:535–539`.
- **Production path.** The fixtures pass inert strings to `gate.classify` with
  `target_id="ubuntu-26.04"` for typed and proposal origins. They use the actual
  target rows, pinned walker and nested policy. With the harness interpreter,
  bashwalker 0.2.1, tree-sitter 0.27.0 and tree-sitter-bash 0.25.1 were installed.
  Inspecting the three inputs returned `Stdin(kind='literal', value='true\n')` in
  each case. `tests/test_gate_bash_stdin.py:9–35`, `pyproject.toml:18–22`,
  `src/nl_shell/gate/__init__.py:138–159,187–225`,
  `src/nl_shell/gate/parse.py:218–237`.
- **Fixture includes the fault.** The public calls include the complete reviewed
  launcher and the actual here-string or here-document. Swapping the two literal
  redirects in the protected-assignment fixture changes whether that assignment
  reaches Bash, and the test checks both outcomes. The uncertainty cases exercise
  actual redirect replacement and aliasing, opaque input, unsupported delimiters
  and commands that can consume or rewire the stream. The mixed pairs use the
  prerequisite’s unchanged calibration of 679 colon commands and 128 `env -i`
  prefixes. Each member alone gives the ordinary verdict and both mixed orders
  exhaust the named allowance for each origin. `tests/test_gate_bash_stdin.py:38–60,80–170`,
  `tests/test_gate_bash_command_string.py:128–170`,
  `src/nl_shell/gate/rules.py:271–300,412–416`,
  `docs/design/specs/policy-gate/v1.md:165–168`.
- The project’s T3 wrapper passed the focused run covering both Bash files and the
  regression vector table (98 passed). The target’s configured pre-commit hook ran
  against all eight patch paths with a temporary index and object directory in
  the worktree. Both gitleaks checks passed, and the machine-local-files check had
  no matching paths. The broader T3 run for the gate and policy-gate tests passed with 926 passes and 1 skip. The target config defines no formatter.
  `tests/test_policy_gate.py:870–874`, `.pre-commit-config.yaml:14–38`.

## Whole-suite environment

The full T3 run reached a reader test that requires a real loopback TCP listener.
The fail-fast rerun reported 1 failure, 1,706 passes and 2 skips. Repeating that reader
case with this bundle’s production hunks reversed produced the same
`PermissionError: [Errno 1] Operation not permitted` at socket creation. The run without fail-fast
run timed out after reaching the same failing test, so a complete T3 result is
unverified. The C4 and focused T3 results above remain verified.
`tests/test_reader.py:291`, `engine/scripts/run-suite.sh:23–28` (harness).

NEEDS-HUMAN external dependency: ipv4-loopback-listener — the sandbox denies socket creation for the reader fixture, blocking a complete T3 result on both the effective base and the patched tree

```toml
[[doctor.checks]]
id    = "ipv4-loopback-listener"
cmd   = ".venv/bin/python3 -c 'import socket; s = socket.socket(socket.AF_INET, socket.SOCK_STREAM); s.bind((\"127.0.0.1\", 0)); s.listen(1); s.close()'"
hint  = "Run T3 in a sandbox that permits an IPv4 loopback TCP listener on an ephemeral port."
level = "MISSING"
```
