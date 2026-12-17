# Issue 284 · Classifying immediate Bash text

Target and build base are `getwyrd/nl-shell` `origin/main` at `a9af7af6ebe3864df99130b8941d499286062163`. “Base” citations refer to that commit. Other target citations refer to that commit with `patch.diff` applied.

## Implementation decisions

| Change | Evidence on the target |
| --- | --- |
| The public classifier loads the selected policy once. Root and nested text run the same character, parse, redirect, assignment, word, command, live-resolution and sensitive-path stages. They contribute to one tally. The model label and reason escaping apply once to the result. | Base `src/nl_shell/gate/__init__.py:126`, `:134`, `:152`, `:193`. Patched `src/nl_shell/gate/__init__.py:157`, `:167`, `:174`, `:216`, `:226`. Policy order and highest floor are specified at `docs/design/specs/policy-gate/v1.md:53`. |
| The target opts in with exact literal argv prefixes for env, Bash and eval. The env prefix must end where its existing scanner finds the child. Bash accepts one literal command string or a proven stdin script. The builtin retains its session floor. The original origin and elevation follow the text. | Base `targets/ubuntu-26.04/commands.toml:230`, `:396`, `:576` and `src/nl_shell/gate/rules.py:374`, `:420`, `:477`, `:504`. Patched `targets/ubuntu-26.04/commands.toml:231`, `:398`, `:579` and `src/nl_shell/gate/rules.py:177`, `:421`, `:466`, `:566`. The startup assumptions are published in [bashwalker 0.2.1 SECURITY.md, line 7](https://github.com/getwyrd/bashwalker/blob/v0.2.1/SECURITY.md#L7). |
| Stdin carries both provenance and optional exact contents. A local redirect wins. A shared stream or a shell's own stdin script loses its guarantee of intact bytes. For a sole literal eval, descriptor state at builtin entry is available before its operand runs. | Base `src/nl_shell/gate/rules.py:263`. Patched `src/nl_shell/gate/rules.py:272`, `:287`, `:473`, `:477`, `:739` and `src/nl_shell/gate/__init__.py:208`. The descriptor and elevation requirements are at `docs/design/adr/0013-policy-gate-v2.md:75` and `docs/design/adr/0015-sudo-handling-v2.md:57`. |
| Every completed walk charges its reported visits. The next walk receives the remaining allowance with its input and depth caps preserved. Each command assessment charges the same per-classification command counter. Gate failures propagate to the public decision C handler. | Base `src/nl_shell/gate/parse.py:212`, `src/nl_shell/gate/rules.py:295`, `:304`, `:641`. Patched `src/nl_shell/gate/parse.py:215`, `src/nl_shell/gate/rules.py:322`, `:360`, `:451`, `:727` and `src/nl_shell/gate/__init__.py:146`, `:171`. The dependency pin is at `pyproject.toml:20`. |
| Four target vectors exercise the clean and opaque forms. The legacy bare-Bash assertion now requires the opaque reason. Three existing test callbacks accept the classifier's per-call context. The spec records the pending §4 sh requirement and the threat model describes the new proof boundary. | Base `targets/ubuntu-26.04/gate-vectors.toml:167`, `docs/design/specs/policy-gate/v1.md:122`, `:127`, `.oss-scanner/threat_model.md:235`. Patched `targets/ubuntu-26.04/gate-vectors.toml:176`, `:183`, `:190`, `:196`, `tests/test_policy_gate.py:151`, `:831`, `:870`, `:890`, `:930`, `docs/design/specs/policy-gate/v1.md:156` and `.oss-scanner/threat_model.md:235`. |

A recursive call to the public entry point would create another tally and another pair of budgets. A check for a literal `-c` alone would grant the same trust to bare Bash and to an invocation with extra startup options. Counting invocations alone would also grant intact fd 0 to a loop with one command in its body. The implementation uses the pinned parser to inspect the enclosing statement of an already bounded, trusted single-invocation input. The walker still supplies every word and redirect. See `src/nl_shell/gate/__init__.py:157`, `src/nl_shell/gate/parse.py:244` and `tests/test_gate_text.py:115`, `:192`.

## Refutation and verification

**(a) Genuine red — yes.** The harness ran `engine/scripts/run-verify.sh` with its venv. With the final patch, all 288 tests in the two changed modules passed. It then reversed the production and data hunks, kept the tests and reran them. Exactly 32 assertions failed, all in the new `tests/test_gate_text.py`. Both legs had zero setup and collection errors. The runner restored the patch. The new module alone passed all 98 cases on the patched tree. See `tests/test_gate_text.py:44`, `:74`, `:101`, `:209`, `:228` and `tests/test_policy_gate.py:870`.

**(b) Production path — yes.** The fixture calls public `gate.classify` with the Ubuntu target and both origins. The two observers record input bytes or limits and call the real pinned walker. Direct and wrapped inputs are compared for parse and descriptor reasons. Both elevation and forbidden sudo feeds are asserted. See `tests/test_gate_text.py:20`, `:25`, `:59`, `:74`, `:90`, `:131`, `:209`.

**(c) Fixture includes the fault — yes.** The descriptor-3 bytes are present in the outer here-feed even when the child replaces or may already have consumed it. A here-string and a quoted here-document deliver exact leading whitespace and the final LF. The 679-no-op pair reaches the walker with limits 4,096, 4,075 and 2,037. The 678-no-op pair fits. Two 128-wrapper command chains exhaust command work, and two 125-wrapper chains fit on a subsequent classification. During development, four additional assertions failed when a sole eval lost its input at entry. The final patch passes the inherited-feed and local-override cases. See `tests/test_gate_text.py:59`, `:66`, `:101`, `:109`, `:118`, `:131`, `:147`, `:209`, `:228`.

The target's installed pre-commit hook ran on all nine patch files staged in a worktree-local alternate Git index. Both gitleaks checks passed. The machine-local filename rule matched no files. The staged diff passed `git diff --cached --check`, the bundle test matched the worktree test byte-for-byte, and the final patch passed `git apply --reverse --check` on the restored tree. Applying it to a fresh index populated from `origin/main` also reproduced the worktree and bundled test exactly. Hook configuration is at `.pre-commit-config.yaml:16` and `:25`.

## Full-suite environment

NEEDS-HUMAN external dependency: local-sockets — this builder sandbox denies local socket operations needed by the reader and teacher integration tests, blocking a green full-suite result.

```toml
[[doctor.checks]]
id    = "local-sockets"
cmd   = """python3 -c 'import socket as s; tcp=s.socket(); tcp.bind(("127.0.0.1", 0)); tcp.listen(); unix=s.socket(s.AF_UNIX); unix.setsockopt(s.SOL_SOCKET, s.SO_REUSEADDR, 1); unix.bind(""); unix.listen()'"""
hint  = "Run the suite in an isolated Linux test environment with loopback TCP and Unix-domain sockets enabled."
level = "MISSING"
```

The final T3 run finished with 2,168 passed, 3 skipped and 52 failed. The failures were confined to the reader (1), teacher client (49) and teacher endpoint (2). The blocked operations include creating a loopback TCP server at `tests/test_reader.py:291` and configuring a Unix-domain server at `tests/test_teacher_client.py:158`, reached from `tests/test_teacher_client.py:249`. Run the configured `engine/scripts/run-suite.sh` on the patched worktree with those local socket operations available. The public classifier fixtures run headlessly and require only the target policy and the pinned parser dependencies (`tests/test_gate_text.py:25`, `pyproject.toml:20`).
