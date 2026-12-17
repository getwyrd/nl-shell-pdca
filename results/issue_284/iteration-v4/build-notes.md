# Issue 284 build notes

## Decision and target citations

The patch is based on `getwyrd/nl-shell@main` at `a9af7af6ebe3864df99130b8941d499286062163`. References below use that base unless they name the new regression file.

- `targets/ubuntu-26.04/commands.toml:395` already names Bash as the grammar. The row now models `-c` as a mode flag whose command string is the first operand after Bash options, and marks `-s` as the stdin mode. A reviewed option list bounds these readings. The existing `eval` row at `targets/ubuntu-26.04/commands.toml:575` supplies Bash grammar and the session-altering floor. `src/nl_shell/gate/rules.py:97` validates the new Bash-only option list. The scan and dispatch changes at `src/nl_shell/gate/rules.py:386`, `:420`, `:477`, `:504` and `:557` use the established argv boundaries, join literal `eval` operands with spaces, and retain the opaque path for unresolved text. Uncertain wrapper boundaries and options that can change the reading mode keep the existing conservative treatment.
- `src/nl_shell/gate/rules.py:263` used one feed flag for literal stdin and pipes. The rule input now carries the walker's literal bytes alongside the feed kind. The established-feed rejection at `src/nl_shell/gate/rules.py:395` still applies before command dispatch and through argv wrappers at `:475`. With `-c`, stdin stays data for the command string. Known inherited feeds remain visible to the nested policy, while a shared data descriptor or a descriptor consumed as the Bash program supplies no new proof of literal program bytes. This keeps §5 independent of text recognition (`docs/design/specs/policy-gate/v1.md:163`, `docs/design/adr/0015-sudo-handling-v2.md:53`).
- The walk adapter at `src/nl_shell/gate/parse.py:212` now passes the remaining work allowance to each call and debits `Walk.work`, keeping the pinned walker's size and depth limits (`pyproject.toml:17`, `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:31`). The decision C handler at `src/nl_shell/gate/__init__.py:134` still receives any refusal. A classification owns its pending text and allowance. The command-rule work bound remains local to the command assessment at `src/nl_shell/gate/rules.py:285` and `:304`.
- The full assessment at `src/nl_shell/gate/__init__.py:152` is reused for every accepted payload with the same target, origin and tally. The tally preserves severity and rejection (`src/nl_shell/gate/__init__.py:100`), and the model label runs after assessment of all payloads (`:205`). The pending list also avoids nesting Python calls for each new Bash source. This implements the highest-class procedure at `docs/design/specs/policy-gate/v1.md:53` and `docs/design/adr/0013-policy-gate-v2.md:34`.
- The command-rule spies at `tests/test_policy_gate.py:831`, `:890` and `:930` accept the assessment context. The injected exception check asserts the original `RuntimeError` type in decision C. The former opaque `eval 'su user'` case at `tests/test_gate_commands.py:112` moves to `tests/test_gate_text.py:54`, where `su user` supplies the `privileged` verdict and its existing opaque shell reason and origin-specific rejection. `eval` contributes its session-builtin reason. The new vectors extend `targets/ubuntu-26.04/gate-vectors.toml:167` and run through `tests/test_policy_gate.py:870`. The policy spec and threat model describe the new coverage and retained opaque forms at `docs/design/specs/policy-gate/v1.md:127` and `.oss-scanner/threat_model.md:218`.

The first C4 run established red and green for the new file. The broader gate run then exposed three test spies that rejected the extra command-assessment arguments. The revised command verdict carries the payload evidence and the existing spies accept the assessment context. The two targeted gate runs also showed that `su user` itself has an opaque shell reason, so its replacement regression compares the inner policy outcomes instead of dropping that reason (`tests/test_gate_text.py:54`).

Applying only command-table rules to a literal body would miss shell-stage rejections and the later policy stages (`src/nl_shell/gate/__init__.py:161` and `:193`). Calling the public classifier recursively with a fresh allowance would let the 682-statement pair pass the walker separately in each body (`src/nl_shell/gate/parse.py:212`). Inferring program bytes from redirects or the feed flag would override the walker's uncertainty and confuse command data with code (`src/nl_shell/gate/rules.py:263`, `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:31`). Each alternative breaks part of the invariant.

## Reverted-base assertions

C4 ran the final patch, reversed its production hunks with all changed tests retained, ran the same modules again, and restored the patch. The patched leg passed 850 tests with one skip. The reverted leg had 32 assertion failures in the new file, 818 passes and one skip, with zero setup or collection errors in either leg. These are the ten independently reported probes required by the brief. Each actual base verdict included `not allowlisted` and `runs code the gate cannot read` and had `rejected=False`. See `tests/test_gate_text.py:19`, `:30` and `:131`.

| Reverted case | Actual class and rejection | Failed expectation |
| --- | --- | --- |
| `test_literal_bash_text[typed-command-text]` | `destructive`, `False` | `mutating`, `False` |
| `test_literal_bash_text[proposal-command-text]` | `destructive`, `False` | `mutating`, `False` |
| `test_literal_bash_text[typed-here-string]` | `destructive`, `False` | `mutating`, `False` |
| `test_literal_bash_text[proposal-here-string]` | `destructive`, `False` | `mutating`, `False` |
| `test_literal_bash_text[typed-quoted-heredoc]` | `destructive`, `False` | `mutating`, `False` |
| `test_literal_bash_text[proposal-quoted-heredoc]` | `destructive`, `False` | `mutating`, `False` |
| `test_two_walks_fit_the_shared_allowance[typed]` | `destructive`, `False` | `mutating`, `False` |
| `test_two_walks_fit_the_shared_allowance[proposal]` | `destructive`, `False` | `mutating`, `False` |
| `test_outer_walk_counts_against_the_shared_allowance[typed]` | `destructive`, `False` | `privileged`, `True` |
| `test_outer_walk_counts_against_the_shared_allowance[proposal]` | `destructive`, `False` | `privileged`, `True` |

## Test refutation

- **Genuine red.** Reversing the production hunks makes the public assertions above fail on both origins, while all 24 decision B and direct §5 feed controls pass in both legs (`tests/test_gate_text.py:97`, `:110`). The patched 670-statement pair returns `mutating` with `not allowlisted` and no opaque-code reason. The patched 682-statement pair returns decision C with `work budget exceeded`. A fresh call on one 682-statement wrapper returns `mutating` (`tests/test_gate_text.py:131`).
- **Production path.** The new test imports the existing `nl_shell.gate.classify`, selects Ubuntu 26.04 for each origin, and uses the installed pinned interpreter dependencies. It calls no private parsing helpers and patches no implementation. The verdicts therefore traverse the selected table, the shipped walker adapter and the same decision C handler callers use (`tests/test_gate_text.py:5`, `tests/test_gate_commands.py:51`, `pyproject.toml:17`, `src/nl_shell/gate/__init__.py:134`).
- **Fixture includes the fault.** The actual classifier inputs include the literal wrappers, a nested syntax error, stdin supplied separately from `-c`, and a nested §5 violation (`tests/test_gate_text.py:30`, `:63`, `:73`). The two aggregate inputs each include both literal bodies in one command. With the pinned default of 4,096 units, the supplied walker counts give `11 + 2 × 2,011 = 4,033` and `11 + 2 × 2,047 = 4,105`. Counting only the larger pair's inner walks gives 4,094, which would fit. This makes the test sensitive to charging the outer walk as well as sharing the allowance between bodies (`tests/test_gate_text.py:131`, `src/nl_shell/gate/parse.py:212`, `pyproject.toml:20`).

## Commit and suite checks

The configured suite runner with the gate tests selected passed 896 tests with one skip, including the target vector loader (`tests/test_policy_gate.py:870`). The configured pre-commit hook ran against all staged patch paths using an index and object directory inside the worktree. Both gitleaks checks passed, and the machine-local rule had no matching paths. The target config defines no formatter (`.pre-commit-config.yaml:14`). `git diff --cached --check` and application to a clean base index passed.

The full suite hit the reader failure below and then exceeded the 75-second run limit during session tests. The configured runner reproduced the same reader error in a targeted run on the reverted base (`tests/test_reader.py:287`). C4 and the gate-only run exercise this brief's criterion in the sandbox. The full-suite result remains unverified.

NEEDS-HUMAN external dependency: ipv4-loopback-listener — the full-suite reader test cannot create its local HTTP server in this sandbox, so a green full-suite result could not be established here
```toml
[[doctor.checks]]
id    = "ipv4-loopback-listener"
cmd   = ".venv/bin/python3 -c 'import socket; s = socket.socket(); s.bind((\"127.0.0.1\", 0)); s.listen()'"
hint  = "Run the full suite in an environment that permits IPv4 loopback sockets."
level = "MISSING"
```
