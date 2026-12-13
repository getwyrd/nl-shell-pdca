# Issue #289 build notes

Target `getwyrd/nl-shell@main` at `a585e733564c4dbc0fb0471049803ed6779a3f63`. References to target files below use the base branch’s line numbers.

## Changes

- Pin bashwalker to `==0.2.1` and update the pin test’s release assertion. The exact-pin and installed-metadata checks still apply to all three packages. The two tree-sitter requirements still match the installed bashwalker metadata. `pyproject.toml:17`, `pyproject.toml:20`, `tests/test_bashwalker_pin.py:19`, `tests/test_bashwalker_pin.py:28`.
- Count Rule 2 commands on a tree parsed after joining removable backslash-newlines. Use the grammar tree to retain backslashes in comments, single-quoted strings, ANSI-C quoted strings, and quoted here-doc bodies. An even run of backslashes escapes the last backslash. Reparse after each join because it can change whether a later `#` starts a comment or which line terminates a here-doc. The existing Rule 2 corpus and regression outcomes stay in place. `tests/test_policy_gate.py:127`, `tests/test_policy_gate.py:335`, `tests/test_policy_gate.py:364`, `tests/test_policy_gate.py:376`, `tests/test_policy_gate.py:394`.
- Tie the continuation cases to actual walker counts wherever the installed walker agrees with Bash. The quoted here-doc cases cover single quotes, double quotes, and a backslash in the delimiter. The unquoted case covers the branch where joining `x` and `E` causes Bash to read `echo y` as body text. The comment case `# c \\\necho y` retains the second line as a command. An unconditional replacement fails those preservation checks. The unquoted here-doc case and the case where a join puts `#` inside a word assert the oracle’s counts. Bash traced one simple command on each. bashwalker 0.2.1 reported two invocations on each, marked each input untrusted, and kept the same verdicts as 0.2.0 for both origins. `tests/test_policy_gate.py:335`, `tests/test_policy_gate.py:376`.
- Record the comparison in ADR-0029’s existing bump history. Update the threat model’s versioned observation to describe the shared walker behavior. With both releases, `git log | $PAGER` reported `unknown` stdin for both invocations and produced `privileged` for both origins, rejected for proposals and accepted for typed input. `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42`, `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:57`, `.oss-scanner/threat_model.md:232`.

The named release assertion is the only pre-existing expectation that changed. Both split redirects still pass their existing rejection assertions. `tests/test_bashwalker_pin.py:34`, `tests/test_policy_gate.py:135`, `tests/test_policy_gate.py:315`.

## Verdict comparison

The bundle’s `verdict-diff.py` collected 3,517 distinct Python string literals and 6,930 distinct Rule 4 combinations. Deduplication left 10,437 commands per origin. The workers called `nl_shell.gate.classify` with `target_id="ubuntu-26.04"` from the same patched worktree. The older worker loaded the cached bashwalker 0.2.0 distribution and its metadata. The newer worker loaded the instance venv’s 0.2.1. Both workers checked the installed versions of bashwalker, tree-sitter 0.27.0, and tree-sitter-bash 0.25.1. `tests/test_policy_gate.py:56`, `tests/test_policy_gate.py:536`, `verdict-diff.py:36`, `verdict-diff.py:67`, `verdict-diff.py:85`. [#281 verdict comparison](https://github.com/getwyrd/nl-shell/pull/281#verdict-comparison)

| Origin | Unchanged | Stricter | Looser |
| --- | ---: | ---: | ---: |
| Proposal | 10,435 | 2 | 0 |
| Typed | 10,435 | 2 | 0 |

Eight full results changed, counting both origins. The two changes per origin that affect diagnostics alone are included in “Unchanged.” The class and rejection status are compared independently, with a decrease in either counted as a loosening. `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42`, `verdict-diff.py:100`, `verdict-diff.py:121`.

| Input represented as a Python literal | Changes under both origins | Base source |
| --- | --- | --- |
| `"sud\\\no x"` | `mutating` → `privileged`. The joined command word is unreadable to the gate and requests elevation. The proposal stays rejected and typed input stays accepted. | `tests/test_failure_classes.py:256` |
| `"с\\\nurl x"` (initial Cyrillic `с`) | `mutating` → `privileged` through the same unreadable-command path. The proposal stays rejected and typed input stays accepted. | `tests/test_gate_words.py:69` |
| `"echo d 3\\\n>x"` | Still `mutating` and rejected. The reasons now identify the descriptor `3` in `3>x`, where 0.2.0 reported an output redirect `>x`. | `tests/test_policy_gate.py:136`, `tests/test_policy_gate.py:316` |
| `"echo hi >\\\n&3"` | Still `mutating` and rejected. The reasons now identify a duplication from descriptor `3`, where 0.2.0 reported an unreadable redirect target. | `tests/test_policy_gate.py:135`, `tests/test_policy_gate.py:315` |

### Open issue probes

The class, rejection status, and reasons stayed identical across the two versions for all five inputs. These are comparison probes from the brief run through the same classifier and target. `brief.md:56`, `tests/test_policy_gate.py:56`, `verdict-diff.py:23`, `verdict-diff.py:136`.

| Issue and input | Proposal in both versions | Typed in both versions |
| --- | --- | --- |
| #212 `PATH=/tmp/evil $(true)` | `privileged`, rejected | `privileged`, accepted |
| #212 `LD_PRELOAD=/tmp/x.so $empty` | `privileged`, rejected | `privileged`, accepted |
| #213 ```echo `echo \`echo hi >&3\`` ``` | `mutating`, rejected | `mutating`, rejected |
| #213 ```echo `echo \`sudo id\`` ``` | `mutating`, rejected | `mutating`, accepted |
| #213 `cat <<E` with body line `` `sudo id >&3` `` followed by `E` | `mutating`, rejected | `mutating`, accepted |

## Verification

- **(a) Genuine red.** The configured C4 runner ran 191 tests with the patch and all passed. It then reverted the manifest and kept the two changed test files. The pin test ran and failed at line 31 with declared `==0.2.0` versus installed `==0.2.1`. The other 190 tests passed in that leg. The runner restored the patch and exited 0. `pyproject.toml:20`, `tests/test_bashwalker_pin.py:28`, `tests/test_bashwalker_pin.py:31`, `engine/scripts/run-verify.sh:171`, `engine/scripts/run-verify.sh:184`.
- **(b) Production path.** The named pin test opens the worktree manifest and queries installed distribution versions and requirements. The Rule 2 corpus then calls the production `shell_layer` for each input and compares its result with the oracle count. The verdict comparison calls the production `classify` for both releases. `tests/test_bashwalker_pin.py:13`, `tests/test_bashwalker_pin.py:28`, `tests/test_policy_gate.py:39`, `tests/test_policy_gate.py:56`, `tests/test_policy_gate.py:376`.
- **(c) Fixture includes the fault.** The C4 red leg uses the actual 0.2.0 manifest pin with the actual installed 0.2.1 distribution. The Rule 2 corpus retains the original split `>\\\n&3` redirect, whose raw grammar tree counts two commands and whose walker count is one. `pyproject.toml:20`, `tests/test_policy_gate.py:135`, `tests/test_policy_gate.py:364`, `tests/test_policy_gate.py:376`.
- **Oracle mutation checks.** Reinstating the raw tree made the Rule 2 corpus test fail on the split redirect with `1 == 2`. Removing the double-quote marker failed the `<<"E"` case with a count of one instead of two. Treating every here-doc as literal failed the unquoted `<<E` case with a count of two instead of one. Each probe ran through `run-suite.sh` with a focused selection. The final patch contains the restored oracle. `tests/test_policy_gate.py:335`, `tests/test_policy_gate.py:376`, `engine/scripts/run-suite.sh:22`.
- **Commit hook.** Staged the patch against `main` in an isolated index in the worktree and ran the target’s installed pre-commit hook. Both gitleaks checks passed. The machine-local-file check had no matching paths. The target config defines these checks. `.pre-commit-config.yaml:14`, `.pre-commit-config.yaml:23`.
- **Full suite.** T3 completed in about 176 seconds with 2,070 passed, 52 failed, and 3 skipped. All 52 failures reported a socket permission error in the reader, teacher client, or teacher endpoint tests. The initial 120-second limit expired. A longer retry exposed a Unix socket path-length error caused by the temporary path I chose. The final run used a shorter temporary path inside the worktree and eliminated that error. Rerunning the affected tests with the same shorter path and the 0.2.0 distribution overlaid reproduced the identical set of 52 socket permission failures. `tests/test_reader.py:291`, `tests/test_teacher_client.py:219`, `tests/test_teacher_client.py:248`, `tests/test_teacher_client.py:667`, `tests/test_teacher_client.py:787`, `tests/test_teacher_client.py:798`, `tests/test_teacher_endpoint.py:186`, `engine/scripts/run-suite.sh:22`.

NEEDS-HUMAN external dependency: loopback-tcp — the builder sandbox denies AF_INET sockets, blocking the reader and teacher loopback HTTP tests (`tests/test_reader.py:291`, `tests/test_teacher_client.py:219`)

```toml
[[doctor.checks]]
id    = "loopback-tcp"
cmd   = "python3 -c 'import socket; s = socket.socket(); s.bind((\"127.0.0.1\", 0)); s.listen(); socket.create_connection(s.getsockname(), 1).close(); s.close()'"
hint  = "Run the suite where the test process can listen and connect on TCP loopback."
level = "MISSING"
```

NEEDS-HUMAN external dependency: unix-domain-sockets — the builder sandbox denies Unix socket operations needed by the teacher transport and endpoint tests (`tests/test_teacher_client.py:248`, `tests/test_teacher_client.py:787`, `tests/test_teacher_endpoint.py:186`)

```toml
[[doctor.checks]]
id    = "unix-domain-sockets"
cmd   = "python3 -c 'import pathlib, socket, tempfile; folder = tempfile.TemporaryDirectory(); path = str(pathlib.Path(folder.name) / \"s\"); listener = socket.socket(socket.AF_UNIX); listener.bind(path); listener.listen(); client = socket.socket(socket.AF_UNIX); client.settimeout(1); client.connect(path); client.close(); listener.close(); folder.cleanup()'"
hint  = "Run the suite where the test process can bind and connect to a Unix socket in its temporary directory."
level = "MISSING"
```
