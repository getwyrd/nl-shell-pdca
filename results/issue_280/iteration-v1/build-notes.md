# Build notes — issue 280

Target: `getwyrd/nl-shell@main` at `ebac952c74c5c9ff1bc05978ae41edbcf28a466d`.
Citations to existing files refer to that base. `tests/test_bashwalker_pin.py` is new and uses patch line numbers.

## Changes and rationale

- `pyproject.toml:17-22`: pin bashwalker at `0.2.0` and tree-sitter at `0.27.0`. Keep tree-sitter-bash at `0.25.1` and retain the comment explaining the parser invariant. The installed 0.2.0 wheel declares both of those exact tree-sitter requirements, consistent with `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`. Changing only the walker pin would leave its installed parser requirement and the manifest in conflict.
- `tests/test_bashwalker_pin.py:7-26` (new, anchors `pyproject.toml:17-22,36-40`): read the real manifest inside the test and require one exact dependency string per installed package. Compare the tree-sitter strings independently with bashwalker's `Requires-Dist` metadata and assert the 0.2.0 pin. A hard-coded versions-only test would miss drift between the manifest and the installed distributions or between the manifest and the walker's requirements.
- `tests/test_policy_gate.py:333-344`: count a `test_command` only when its opening token is `[`. The existing mixed bracket fixture at `tests/test_policy_gate.py:247` exercises both forms against real walker invocations at `tests/test_policy_gate.py:371-376`. Counting all `test_command` nodes would give three rather than one for that fixture. No other test expectation or production gate code changed.
- `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:57-60`: add a sentence recording that 0.2.0 changed verdicts, without changing the existing bump policy at lines 42–46.

## Test refutation and commit readiness

- **(a) Genuine red — yes.** The project's `run-verify.sh` ran 181 tests and all passed with the patch. It then reverted `pyproject.toml:20-21` while keeping the tests and installed 0.2.0 stack in place. The pin test failed at `tests/test_bashwalker_pin.py:20` with `bashwalker==0.1.5` versus `bashwalker==0.2.0`. The other 180 tests passed with no collection errors. Separately, reverting just the `_tree_counts` hunk and selecting Rule 2 through `run-suite.sh` reproduced `assert 1 == 0` at `tests/test_policy_gate.py:376`. Restoring the hunk made the same selection pass.
- **(b) Production path — yes.** The pin test reads the checkout's actual `pyproject.toml:17-22` and the real environment's distribution metadata. Rule 2 calls `parse.shell_layer` with the real parser and compares it against its grammar tree, as in `tests/test_policy_gate.py:333-344,371-378`. Neither uses mocked metadata or a substitute walker.
- **(c) Fault included — yes.** The red leg keeps the installed 0.2.0/0.27.0/0.25.1 trio and restores the mismatched production pins from `pyproject.toml:20-22`. The Rule 2 fixture includes the actual `[ -f x ]` command as well as both `[[ ... ]]` forms at `tests/test_policy_gate.py:247`.
- Ran the target's active pre-commit hook against all four proposed files with a worktree-local staging index containing the exact blobs. The two gitleaks checks passed. The filename hook correctly had no matching paths. The target's hook setup configures no formatter (`.pre-commit-config.yaml:14-38`). `git diff --check` and reverse-apply validation passed.

## Full-suite limitation

The unfiltered T3 runner completed with 1,453 passed, two skipped, and 52 failures. Every failure reported `PermissionError: [Errno 1] Operation not permitted` from a local socket operation, either directly (49 tests) or in the error returned to the caller (three tests). The fixtures use loopback TCP or filesystem Unix sockets (`tests/test_reader.py:287-294`, `tests/test_teacher_client.py:148-163`, `tests/test_teacher_endpoint.py:174-184`). Selecting the first failing test through the wrapper with the genuine old 0.1.5/0.26.1 stack reproduced the same error. The full suite cannot be signed off as green from this sandbox. Run `engine/scripts/run-suite.sh` with the patched worktree and the instance venv in an environment that permits both kinds of local sockets.

NEEDS-HUMAN external dependency: local server sockets — the builder sandbox denies loopback TCP and filesystem Unix socket operations, blocking a green full-suite result

```toml
[[doctor.checks]]
id    = "local server sockets"
cmd   = '''
python3 - <<'PY'
import socket
import tempfile

with tempfile.TemporaryDirectory(dir=".") as directory:
    with socket.socket(socket.AF_INET) as tcp, socket.socket(socket.AF_UNIX) as unix:
        tcp.bind(("127.0.0.1", 0))
        tcp.listen()
        unix.bind(directory + "/s")
        unix.listen()
PY
'''
hint  = "Run Do and the full suite in a sandbox that permits loopback TCP and filesystem Unix sockets."
level = "MISSING"
```

## Gate verdict diff

Compared the genuine 0.1.5/0.26.1 and 0.2.0/0.27.0 stacks with the same Python 3.14 interpreter, the same tree-sitter-bash 0.25.1, and the exact same nl-shell source. The old distributions came from cached wheel artifacts, with the CPython 3.14 wheel for tree-sitter 0.26.1. The audit asserts the installed metadata of all three packages in each subprocess and calls the real `nl_shell.gate.classify` (`src/nl_shell/gate/__init__.py:82-91,147-156`). It does not execute the command strings.

The [PR #255 comparison](https://github.com/getwyrd/nl-shell/pull/255) and `tests/test_policy_gate.py:533-556,591-606` supplied the five prefixes and the Rule 4 product. The common corpus comprised 5,912 string AST occurrences from the patched `tests/` tree, 86 additional distinct lexical literals that Python folds into longer AST constants, and 6,930 generated combinations. Deduplication produced 10,098 exact strings per origin. The bundle-only `verdict-diff.py` regenerates the comparison and prints the before/after reasons and test provenance. It is not in the patch.

A verdict is the rejection flag and class. Rejection takes precedence over the class ranks at `src/nl_shell/gate/parse.py:57-64`. Reason-only changes are included in unchanged verdicts and counted separately. No class changed.

| Origin | Unchanged | Stricter | Looser | Reason-only subset |
| --- | ---: | ---: | ---: | ---: |
| proposal | 10,075 | 23 | 0 | 796 |
| typed | 10,098 | 0 | 0 | 819 |
| Total | 20,173 | 23 | 0 | 1,615 |

There are no looser verdicts to justify. Every stricter verdict went from mutating/confirm to mutating/rejected for proposals. The two lines `--color=auto` and `?mode=ro&immutable=1` are newly untrusted as assignments to non-identifiers. The other 21 have a bracket-test word-splitting failure, sometimes also a word joined to the bracket. Complete list below, with escaped newlines showing the exact inputs.

```text
'\npackage_owner_query = ["owner-of"]\n[os_release]\nID = "testos"\nVERSION_ID = "1"\n[sudo]\nimplementation = "test-sudo"\nversion = "1.0"\n' (tests/test_backend.py:362)
'--color=auto' (tests/test_target_allowlist.py:86, tests/test_target_allowlist.py:96)
'?mode=ro&immutable=1' (tests/test_command_provider.py:213)
'["network"]' (tests/test_reader.py:150)
'["ubuntu-26.04"]' (tests/test_targets.py:326)
'["x"]' (tests/test_teacher_endpoint.py:287)
'[1]' (tests/test_teacher_endpoint.py:261)
'[]' (tests/test_command_provider.py:105)
'[]\n' (tests/test_session.py:720)
'[^\\w.-]' (tests/test_bashwalker_pin.py:16)
'[key]' (tests/test_session_terminal.py:275)
'[model]\ntimeout_s = ' (tests/test_teacher_endpoint.py:255, tests/test_teacher_endpoint.py:265)
'[model]\ntimeout_s = 0.5\n' (tests/test_teacher_endpoint.py:526, tests/test_teacher_endpoint.py:246)
'[model]\ntimeout_s = 30\n' (tests/test_teacher_endpoint.py:248)
'[os_release]\nID = "testos"\nVERSION_ID = "1"\n' (tests/test_backend.py:364)
'[pytest]\nmarkers =\n    ' (tests/test_isolation.py:53)
'[sudo]' (tests/test_targets.py:471)
'[sudo]\nimplementation = "test-sudo"\nversion = "1.0"\n' (tests/test_backend.py:365)
'frobnicate = 1\ntarget = "testos-1"\n[future]\nanything = "x"\n' (tests/test_targets.py:339)
'id = "testos-1"\ndisplay_name = "Test OS 1"\nshell = "bash"\npackage_owner_query = ["owner-of"]\n\n[os_release]\nID = "testos"\nVERSION_ID = "1"\n\n[sudo]\nimplementation = "test-sudo"\nversion = "1.0"\n' (tests/test_cli.py:6, tests/test_command_provider.py:20, tests/test_targets.py:46, tests/test_teacher_endpoint.py:37)
'id = "ubuntu-26.04"\ndisplay_name = "Ubuntu 26.04 LTS"\nshell = "bash"\npackage_owner_query = ["dpkg", "-S"]\n\n[os_release]\nID = "ubuntu"\nVERSION_ID = "26.04"\n\n[sudo]\nimplementation = "sudo-rs"\nversion = "0.2.13"\n' (tests/test_targets.py:32)
'missing required table `[sudo]`' (tests/test_targets.py:471)
'teacher_model = "qwen"\n[model]\ntimeout_s = 2.5\n' (tests/test_teacher_endpoint.py:588)
```
