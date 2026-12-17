# Builder notes for #292

All three literal feeds of `true` now return `mutating`, `rejected=False` and the single reason `not allowlisted` for both origins. The public classifier, direct reference verdict and six comparisons are at `tests/test_gate_bash_stdin.py:20` and `tests/test_gate_bash_stdin.py:28`.

## Base and design

The publication target is `getwyrd/nl-shell@main`. Do and the local C4 verifier used the driver's folded HEAD `6f221521844b21623e54e8418a13ebb019aa83e1`, which contains #291 at `c3442a66bfb4c0bb7eb9ea856d2c200a2af55c68`. Base citations below refer to that HEAD. Other citations refer to the patched worktree.

- On the base, `src/nl_shell/gate/rules.py:271` reduces literal input to a feed category for the elevation decision at `src/nl_shell/gate/rules.py:415`. That category also covers pipes. Using it as proof of script bytes would lose the distinction exercised at `tests/test_gate_bash_stdin.py:80`. The patch retains the feed decision and separately obtains the pinned walker's final literal value. It checks every local redirect, the quoted delimiter form and the final feed before passing the bytes to the Bash row. Both orders of competing here-strings are covered. See `pyproject.toml:20`, `src/nl_shell/gate/script_stdin.py:11`, `src/nl_shell/gate/rules.py:729`, `tests/test_gate_bash_stdin.py:38` and `tests/test_gate_bash_stdin.py:52`.
- On the base, #291 enters the full policy at `src/nl_shell/gate/rules.py:560` via the clean prefix at `src/nl_shell/gate/rules.py:501`. The public classifier owns the tally and allowances at `src/nl_shell/gate/__init__.py:157`, and its nested callback shares them at `src/nl_shell/gate/__init__.py:177`. A recursive call to public `classify` would create new allowances. The patch passes the selected stdin policy through that same callback. The nested walk checks the stream and continues through the ordinary §1 stages, including §5 rejections. An inherited feed also reaches the elevation row inside the script. See `src/nl_shell/gate/rules.py:528`, `src/nl_shell/gate/rules.py:587`, `src/nl_shell/gate/__init__.py:178`, `src/nl_shell/gate/__init__.py:197`, `src/nl_shell/gate/__init__.py:227` and `tests/test_gate_bash_stdin.py:181`.
- The Ubuntu Bash row declares its exact stdin argv, non-reading builtins, declaration builtin, repeated lookup prefix and permitted external command. The target records the clean and unset-PATH assumptions beside those names at `targets/ubuntu-26.04/commands.toml:407`. The loader checks the table and requires the Bash shell grammar at `src/nl_shell/gate/rules.py:100` and `src/nl_shell/gate/rules.py:187`. Four public classifier cases withdraw or change one target allowance while retaining a positive control on the same target at `tests/test_gate_bash_stdin.py:211`.
- A script can consume later input or change how Bash decodes it. Published literal words must account for the entire source, including the gaps between commands. External lookup requires a single invocation. Simple scalar declarations exclude locale selection and the trace descriptor. An uncertain script keeps the unreadable-code floor alongside any separately established rejection. See `src/nl_shell/gate/script_stdin.py:41`, `src/nl_shell/gate/script_stdin.py:71`, `src/nl_shell/gate/script_stdin.py:92`, `tests/test_gate_bash_stdin.py:153` and `tests/test_gate_bash_stdin.py:175`.
- The target vectors start at `targets/ubuntu-26.04/gate-vectors.toml:201` and run through `tests/test_policy_gate.py:870`. The explicit target follows `tests/test_gate_commands.py:51`. The only sibling-test edit removes the obsolete bare here-string from the opaque cases. Its adjacent `-c` with stdin control remains at `tests/test_gate_bash_command_string.py:94`. The spec and threat model describe the stream, rejection and budget boundaries at `docs/design/specs/policy-gate/v1.md:165` and `.oss-scanner/threat_model.md:244`.

## Refutation and verification

**(a) Genuine red — yes.** Before editing production, the suite wrapper ran the new file against the folded #291 tree. The six cases at `tests/test_gate_bash_stdin.py:28` all failed on the launcher verdict. The final C4 run of `engine/scripts/run-verify.sh` executed 146 tests successfully with the patch, reversed the production changes and ran the same 146 tests. All 37 failures came from the new stdin file, including all six positives. Both legs had zero setup and collection errors. The verifier restored the patch.

**(b) Production path — yes.** The tests pass inert source text to the public `gate.classify` with the Ubuntu target at `tests/test_gate_bash_stdin.py:20`. Its real parser calls the pinned walker with the remaining allowance at `src/nl_shell/gate/parse.py:223`. The command grammar, stream check, nested tally and rejection are the production paths cited above. The target-withdrawal test uses the same loader and edits only policy data in a copy of the Ubuntu target at `tests/test_gate_bash_stdin.py:224`.

**(c) Fixture contains the fault — yes.** The competing redirects carry different script bytes. The last protected export must reject, and overwriting it with `true` must clear that effect. File replacement, descriptor copying, the plain pipe, stored code and the pinned walker's three unsupported delimiter forms remain in the inputs. The tests check both the descriptor rejection and the origin-specific parse reasons at `tests/test_gate_bash_stdin.py:38`, `tests/test_gate_bash_stdin.py:52`, `tests/test_gate_bash_stdin.py:77`, `tests/test_gate_bash_stdin.py:98` and `tests/test_gate_bash_stdin.py:105`.

The carry-forward guards were also weakened individually and restored. Dropping the single-invocation condition made four tests fail, covering both origins for each multi-command example. Dropping the final source-coverage check made both trailing-comment tests fail. Dropping the `LC_` name check made six tests fail across `LC_ALL`, `LC_CTYPE` and `LC_MESSAGES`. See `src/nl_shell/gate/script_stdin.py:71`, `src/nl_shell/gate/script_stdin.py:73`, `src/nl_shell/gate/script_stdin.py:100` and `tests/test_gate_bash_stdin.py:136`.

The budget fixtures required no recalibration on the folded SHA. Each source passes alone. Pairing `-c` and stdin in either order exhausts the intended allowance for both origins. The fixtures use 679 colon commands and 128 environment prefixes at `tests/test_gate_bash_stdin.py:191`, following #291's base fixtures at `tests/test_gate_bash_command_string.py:137` and `tests/test_gate_bash_command_string.py:166`. The wrapper run of both Bash files and the policy/vector file passed all 336 tests.

The installed target pre-commit hook ran against the nine-file patch staged in a worktree-local temporary index. Both gitleaks checks passed. The machine-local filename hook found no matching path. The configured checks are at `.pre-commit-config.yaml:17` and `.pre-commit-config.yaml:24`. The indexed diff passed `git diff --cached --check`.

## Full-suite limitation

The unrestricted test selection reached 52 socket-related failures in the reader and teacher suites, with 2,208 passes and three skips in that run. Reversing this patch and rerunning the reader case reproduced the same `PermissionError: [Errno 1] Operation not permitted` when it created its loopback server at `tests/test_reader.py:291`. The teacher suite also opens Unix-domain and TCP servers at `tests/test_teacher_client.py:158` and `tests/test_teacher_client.py:161`. Full-suite sign-off requires a runner with local socket permissions.

NEEDS-HUMAN external dependency: local-socket-listeners — the sandbox denied local TCP and Unix socket operations, blocking a green full-suite T3 result.

```toml
[[doctor.checks]]
id = "local-socket-listeners"
cmd = """
python3 - <<'PY'
import os
import socket
import tempfile
with tempfile.TemporaryDirectory() as d:
    for family, address in [(socket.AF_INET, ("127.0.0.1", 0)), (socket.AF_UNIX, os.path.join(d, "s"))]:
        with socket.socket(family, socket.SOCK_STREAM) as server:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(address)
            server.listen(1)
PY
"""
hint = "Run T3 in an environment that permits loopback TCP and filesystem Unix-domain listeners."
level = "MISSING"
```
