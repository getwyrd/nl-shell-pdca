# Issue 284 — bounded classification of literal Bash text

Base: `getwyrd/nl-shell`, `origin/main` at `a9af7af6ebe3864df99130b8941d499286062163`. References below use the patched target worktree unless marked “base”.

## Implementation decisions

- **One policy pass per program, one tally per classification.** On the base, `src/nl_shell/gate/rules.py:423` and `src/nl_shell/gate/rules.py:504` assigned the opaque floor to known text. A queue now sends each proven program through the same character, syntax, redirect, assignment, word, command, live and sensitive checks. The enclosing verdict, rejection bit, target and origin survive. The label is applied once at the end and reasons are escaped once. See `src/nl_shell/gate/__init__.py:100`, `:126`, `:158`, `:173` and `:209`. The two existing command-layer test doubles accept the added context at `tests/test_policy_gate.py:890` and `:930`.
- **One allowance per public call.** The adapter supplies the remaining work to the real walker, retaining its size and depth limits, and returns the reported work (`src/nl_shell/gate/parse.py:20`, `:211`, `:214`, `:229`). The queue debits each walk before starting the next (`src/nl_shell/gate/__init__.py:161`, `:223`). Refusal still reaches decision C at `src/nl_shell/gate/__init__.py:147`. Calling public `classify` separately on each payload would give each one a fresh 4,096 units. Both 2,047-unit bodies would pass even though the joined input requires 4,105. Charging only the bodies would also pass at 4,094. The original independent command-rule counter still runs at `src/nl_shell/gate/rules.py:330` and `:447`.
- **Reading the program requires a proven boundary.** Bash `-c` selects the first operand after option processing. A script operand precludes treating stdin as code unless `-s` selects stdin. Literal `eval` joins its arguments with spaces. The target opts in to each form and to options on wrappers that preserve the child. An unreviewed wrapper option, a runtime-dependent prefix that may shift argv, or an uncertain command position keeps the opaque path. The validator and dispatch are at `src/nl_shell/gate/rules.py:151`, `:407`, `:416`, `:461`, `:545`, `:605`, `:656` and `:704`. Target rows are at `targets/ubuntu-26.04/commands.toml:2`, `:35`, `:51`, `:67`, `:104`, `:117`, `:202`, `:212`, `:221`, `:227`, `:232`, `:243`, `:256`, `:409`, `:596`, `:640`, `:649` and `:660`. The option lists deliberately exclude Bash keyword mode (`-k`) and automatic export (`-a`). The nested walk models neither mode. Those cases and argv-zero overrides are controls at `tests/test_gate_text.py:124`.
- **Positional arguments and inherited input.** Once Bash text is accepted, the existing conservative word check still examines `$0` and all following positional words for `-c`, or all positional words for `-s` (`src/nl_shell/gate/rules.py:427`, `:432`). The inner program inherits elevation and the kind of its input. A Bash reading its program from stdin can leave bytes there for a child. Passing unknown stdin would lose §5. Passing the full literal again would assume that every child reads the complete original input. The implementation retains the feed kind and drops the consumed or shared contents. An inner redirect can replace that input. See `src/nl_shell/gate/rules.py:275`, `:295`, `:433`, `:455`, `:553` and `:723`. The positional and stdin examples are at `tests/test_gate_text.py:102`, `:118` and `:150`.
- **Existing expectation changed.** Literal `eval 'su user'` now reaches the selected `su` rule and matches direct `su user`: privileged for both origins, rejected for a proposal. The dynamic `eval "$command"` remains in the opaque corpus. See `targets/ubuntu-26.04/commands.toml:128`, `tests/test_gate_commands.py:112` and `tests/test_gate_text.py:59`. The executable policy contract and threat model are at `docs/design/specs/policy-gate/v1.md:147` and `.oss-scanner/threat_model.md:235`. Target vectors cover the command text, eval floor, inherited feed rejection and opaque keyword mode at `targets/ubuntu-26.04/gate-vectors.toml:176`, `:183`, `:190` and `:196`.

## Refutation and verification

**(a) Genuine red — yes.** The configured C4 runner (`engine/scripts/run-verify.sh` in the harness) reversed the production hunks, kept the tests and restored the patch afterward. Its red leg executed 888 tests: 44 assertion failures, 844 passes and one separate skip. All failures were in the new file. The green leg had 888 passes and one skip. A fresh run of the restored `tests/test_gate_text.py` through the integration's reproduction runner passed all 92 cases. The new file alone accounts for 44 failures and 48 passes on the reverted tree. Decision B and the three original §5 feed controls passed in both legs (`tests/test_gate_text.py:106`, `:124`).

Each cell in the next table is a separately collected C4 red-leg assertion failure. **D** means the observed result was `destructive`, `rejected=False`, with both `not allowlisted` and `runs code the gate cannot read`. **M** is non-rejected `mutating` with `not allowlisted` and no opaque reason. **C** is rejected `privileged` with the exact reasons `could not class` and `work budget exceeded`.

| Pytest case | Typed, reverted → patched | Proposal, reverted → patched | Assertion |
| --- | --- | --- | --- |
| `command-text` | D → M | D → M | `tests/test_gate_text.py:29`, `:43` |
| `here-string` | D → M | D → M | `tests/test_gate_text.py:30`, `:43` |
| `quoted-heredoc` | D → M | D → M | `tests/test_gate_text.py:31`, `:43` |
| `within-budget` (670 twice) | D → M | D → M | `tests/test_gate_text.py:168`, `:172` |
| `over-budget` (682 twice) | D → C | D → C | `tests/test_gate_text.py:168`, `:175` |

**(b) Production path — yes.** The fixture passes both origins and the real target ID to public `nl_shell.gate.classify` (`tests/test_gate_text.py:5`, `:10`, `:15`). It uses the installed parser and walker pinned at `pyproject.toml:20`. The tests assert the gate's class, origin-dependent rejection and reasons. In particular, an inner syntax error, fd rejection, enclosing elevation, and higher label each drive a different part of §1 (`tests/test_gate_text.py:65`, `:74`, `:80`, `:86`, `:97`).

**(c) Fixture includes the fault — yes.** Each aggregate input contains two complete sibling invocations with real `:` statements. The 670 pair takes 4,033 units including the 11-unit outer walk. The 682 pair takes 4,105. The latter fails closed, then a fresh classification of one 682-statement wrapper succeeds (`brief.md:26`, `tests/test_gate_text.py:168`). Feed data, positional elevation words, and reading-mode flags remain present in their respective inputs (`tests/test_gate_text.py:36`, `:106`, `:118`, `:124`, `:150`). These are classifier strings only.

The installed target pre-commit hook ran on all ten changed files using a private index and object directory in the isolated worktree. Both pinned Gitleaks checks passed, including the staged-blob scan. The machine-local filename hook found no matching path (`.pre-commit-config.yaml:17`, `:23`, `:33`). The target configures no formatter hook. `git diff --cached --check origin/main` passed.

The full T3 runner returned exit 1. Pytest reported 2,159 passes, three skips and 52 failures. All 52 failure traces contained a socket permission denial: one reader test, 49 teacher-client tests and two teacher-endpoint tests. T3 collected before the final three parameter cases were added. The final C4 and focused green counts above include them.

NEEDS-HUMAN external dependency: local-sockets — the full T3 suite needs permission to use TCP loopback and Unix-domain sockets. The sandbox denied TCP creation at `tests/test_reader.py:291` and Unix-domain binding at `tests/test_teacher_endpoint.py:186`. A focused rerun reproduced the TCP denial. The 92 gate cases and C4 completed here.

```toml
[[doctor.checks]]
id    = "local-sockets"
cmd   = """.venv/bin/python3 -c 'import socket, tempfile; d = tempfile.TemporaryDirectory(dir="."); tcp = socket.socket(); tcp.bind(("127.0.0.1", 0)); tcp.listen(); unix = socket.socket(socket.AF_UNIX); unix.bind(d.name + "/check.sock"); unix.listen(); unix.close(); tcp.close(); d.cleanup()'"""
hint  = "Run the suite in an environment that permits TCP loopback and local Unix-domain sockets."
level = "MISSING"
```

For human verification, apply the bundle on the cited base and run the configured `engine/scripts/run-suite.sh` with that worktree as `PDCA_WORKTREE` in a socket-enabled runner. The reader and teacher fixtures provide their own servers.
