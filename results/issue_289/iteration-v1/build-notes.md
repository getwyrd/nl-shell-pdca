# Build notes for #289

Built against `getwyrd/nl-shell` `main` at `a585e733564c4dbc0fb0471049803ed6779a3f63`. Source citations below use that revision.

## Changes and rationale

- Bumped the production dependency from bashwalker 0.2.0 to 0.2.1. Both tree-sitter pins still match the installed walker's requirements. The existing declaration explains why all three pins are exact. `pyproject.toml:17-22`, `tests/test_bashwalker_pin.py:28-34`.
- Updated the exact walker assertion to `==0.2.1`. The checks for exact installed-version equality and grammar requirement equality are unchanged. `tests/test_bashwalker_pin.py:19-34`.
- Normalized continuations before the Rule 2 oracle parses its input. The first regex branch consumes and preserves each pair of backslashes. The second removes a backslash followed by a newline after those pairs have been accounted for. A plain `str.replace` would also delete the second backslash of an escaped pair. Using the walker to generate the expected invocation count would give the assertion the same implementation on both sides. The oracle still counts the grammar's nodes independently. `tests/test_policy_gate.py:335-349`, `tests/test_policy_gate.py:376-383`.
- Extended the ADR's existing upgrade history with the measured 0.2.1 verdict changes. No other test expectations changed. `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`, `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:57-61`.

## Verdict comparison

Used the corpus shape and strictness comparison from [PR #281](https://github.com/getwyrd/nl-shell/pull/281), with the Rule 4 table from `tests/test_policy_gate.py:536-561`. Compared every distinct AST string literal in `tests/` and 6,930 Rule 4 combinations after the five named prefixes. Both runs used CPython 3.14, nl-shell from the target worktree, and tree-sitter 0.27.0 plus tree-sitter-bash 0.25.1. The old leg loaded the cached 0.2.0 distribution and verified its module path and version. The new leg loaded 0.2.1 from the instance venv. The script checked all three distribution versions in each process. `pyproject.toml:20-22`, `src/nl_shell/gate/parse.py:19-33`.

The first run produced identical `invalid or missing target` refusals because the supplied worker omitted `target_id`. That result was discarded. The corrected worker uses `target_id="ubuntu-26.04"` as the corpus tests do and asserts that no result refused for a missing or invalid target. Both versions ran `nl_shell.gate.classify` for `proposal` and `typed`, with no model label. `tests/test_policy_gate.py:56-59`, `src/nl_shell/gate/__init__.py:138-157`, `src/nl_shell/gate/__init__.py:168-199`.

| Corpus | Origin | Unchanged class and rejection | Stricter | Looser |
| --- | --- | ---: | ---: | ---: |
| `main` (10,422 distinct inputs) | proposal | 10,420 | 2 | 0 |
| `main` (10,422 distinct inputs) | typed | 10,420 | 2 | 0 |
| Patched (10,424 distinct inputs) | proposal | 10,422 | 2 | 0 |
| Patched (10,424 distinct inputs) | typed | 10,422 | 2 | 0 |

Each origin has two reason-only changes within its unchanged count. Both corpora produced the same eight full-result changes. In the table, `⏎` denotes the literal newline after a backslash.

| Input and source on `main` | Change for both origins |
| --- | --- |
| `sud\⏎o x` (`tests/test_failure_classes.py:256`) | `mutating` → `privileged`. The continued command word now yields an unreadable-word elevation reason. The proposal stays rejected and the typed input stays unrejected. |
| `с\⏎url x` (`tests/test_gate_words.py:69`, Cyrillic `с`) | `mutating` → `privileged` for the same unreadable-command-word reason. The proposal stays rejected and the typed input stays unrejected. |
| `echo hi >\⏎&3` (`tests/test_policy_gate.py:135`, `tests/test_policy_gate.py:315`) | Stays rejected `mutating`. The unreadable redirect target reason becomes a rejection for duplicating descriptor 3. The untrusted-redirection diagnostic now spans the whole redirect. |
| `echo d 3\⏎>x` (`tests/test_policy_gate.py:136`, `tests/test_policy_gate.py:316`) | Stays rejected `mutating`. The walker reports `3>x` and the gate gives an explicit rejection for descriptor 3. The previous diagnostics reported `>x`. |

### Open issue probes

The five inputs specified in the brief were classified separately from the corpus. Every old and new result matched in class, rejection and reasons. These observations refer to the classifier entry point and the real target policy. `src/nl_shell/gate/__init__.py:138-168`, `tests/test_policy_gate.py:56-59`.

| Issue and input | Proposal in both versions | Typed in both versions |
| --- | --- | --- |
| #212 item 1, `PATH=/tmp/evil $(true)` | Rejected, `privileged` | Unrejected, `privileged` |
| #212 item 1, `LD_PRELOAD=/tmp/x.so $empty` | Rejected, `privileged` | Unrejected, `privileged` |
| #213, `` echo `echo \`echo hi >&3\`` `` | Rejected, `mutating` | Rejected, `mutating` |
| #213, `` echo `echo \`sudo id\`` `` | Rejected, `mutating` | Unrejected, `mutating` |
| #213, `cat <<E⏎` followed by `` `sudo id >&3` `` and `⏎E` | Rejected, `mutating` | Unrejected, `mutating` |

## Falsification and hooks

1. **Genuine red.** `engine/scripts/run-verify.sh` ran 181 tests on each leg. With the patch applied, all 181 passed. With the real manifest hunk reverted and the edited tests retained, one test failed and 180 passed, with zero setup and collection errors. The failure compared the manifest's `==0.2.0` with the installed `==0.2.1` at `tests/test_bashwalker_pin.py:31`. The explicit version check at `tests/test_bashwalker_pin.py:34` is reached on the green leg. The verifier then restored the manifest.
2. **Production path.** The pin test opens the worktree's real production manifest and consults installed distribution metadata for the exact pins and walker requirements. The Rule 2 test also calls the production `shell_layer` adapter, which calls the installed walker's `walk`. `tests/test_bashwalker_pin.py:13-17`, `tests/test_bashwalker_pin.py:28-34`, `tests/test_policy_gate.py:376-383`, `src/nl_shell/gate/parse.py:212-216`.
3. **Fixture includes the fault.** The C4 red leg includes the actual 0.2.0 manifest hunk with the same 0.2.1 installation and no package doubles. The Rule 2 corpus retains the original continued `>&3` and `3>x` redirect cases. The fix changes only how the oracle reads the same input. `pyproject.toml:17-22`, `tests/test_policy_gate.py:135-136`, `tests/test_policy_gate.py:364-381`.

The target's installed pre-commit hook ran against all four patch files staged in an isolated index. Both secret scans passed and the machine-local-file check had no matching paths. The target's configuration lists no formatter hook. `.pre-commit-config.yaml:14-38`.

With only the oracle hunk reverted and bashwalker 0.2.1 still installed, the configured `engine/scripts/run-suite.sh` wrapper selected `test_rule2_one_invocation_per_simple_command` through `PYTEST_ADDOPTS`. The original `echo hi >\⏎&3` input failed with `1 == 2`. The same command passed after restoring the hunk. The existing rejection assertions for that redirect also passed in the full policy-gate test module under C4. `tests/test_policy_gate.py:135`, `tests/test_policy_gate.py:315-316`, `tests/test_policy_gate.py:376-383`.

## Whole-suite verification

A whole-suite retry with the configured wrapper and pytest's fail-fast option reached 1,599 passed and 2 skipped before `test_reader_over_teacher_client_posts_the_reader_schema` failed opening an IPv4 socket with `PermissionError: [Errno 1] Operation not permitted`. The initial unfiltered runs on base and patched trees both reached 81% before the 120-second deadline. Full-suite green remains unverified. `tests/test_reader.py:291`.

NEEDS-HUMAN external dependency: ipv4-loopback — the sandbox denies socket creation for the real local HTTP test, so the complete patched suite could not be verified

```toml
[[doctor.checks]]
id    = "ipv4-loopback"
cmd   = "python3 -c 'import socket; s = socket.socket(); s.bind((\"127.0.0.1\", 0)); s.listen()'"
hint  = "Permit IPv4 loopback server sockets in the environment that runs the target test suite."
level = "MISSING"
```
