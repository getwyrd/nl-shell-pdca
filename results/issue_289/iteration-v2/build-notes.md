# Issue #289 build notes

## Changes against `main` (`a585e73`)

- `pyproject.toml:17-22` moves the exact bashwalker pin to `0.2.1`. The installed wheel metadata requires `tree-sitter==0.27.0` and `tree-sitter-bash==0.25.1`, which match the existing pins. `tests/test_bashwalker_pin.py:28-34` still checks those requirements and the installed versions. Its final assertion now requires `==0.2.1`.
- `tests/test_policy_gate.py:335-349` counts on a raw tree-sitter parse after removing active continuations. It scans for an odd run of backslashes before a newline, uses the raw tree to preserve comments, single-quoted strings and quoted here-doc bodies, and reparses after each join to account for changes in the following lexical context. The oracle uses the raw parser API and inspects its nodes independently of the walker's continuation logic.
- `tests/test_policy_gate.py:376-383` continues to compare the count with production `shell_layer`. The new context cases give the oracle and the production walker independent expected counts for a comment, two forms of quoted here-doc, an escaped backslash, and a continuation followed by a comment. The existing redirect rejection assertions at `tests/test_policy_gate.py:135-136` and `tests/test_policy_gate.py:312-318` still apply.
- `.oss-scanner/threat_model.md:234` describes the observed stdin behavior without naming a walker release. In both versions, `shell_layer("git log | $PAGER")` reports `unknown` stdin for both invocations. `classify` returns `privileged` for both origins, rejecting the proposal and accepting typed input. This addresses the threat-model finding in `brief.md:112-115` with a statement supported by the current dependency.
- `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:60-61` extends the existing bump record to refer to the changed verdicts for #289. The corpus comparison below implements that ADR's requirement at `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`.

The global substitution from the carry-forward would turn the next physical line into comment text or consume a quoted here-doc's closing delimiter. In Bash, the comment probe printed `y`, and the quoted here-doc probe printed the literal `x\` and then `y`. The replacement oracle preserves those boundaries and retains the command-count check at `tests/test_policy_gate.py:376-383`.

An additional exploratory input, `echo x\⏎#y \⏎z` (`⏎` denotes a newline), printed `x#y z` in Bash. Joining the first continuation makes `#` part of a word. The oracle counts one invocation, while both dependency versions report two. Both versions return the same untrusted-input verdict for each origin, `mutating` and rejected for a proposal, and `mutating` and accepted for typed input. This is a pre-existing walker discrepancy observed during the oracle work at `tests/test_policy_gate.py:335-349`, outside the scoped pin bump.

## Verdict comparison

Ran the bundle's `verdict-diff.py` against the final worktree. Both subprocesses used the same instance Python, policy target `ubuntu-26.04` and working-tree source. The old leg loaded the cached 0.2.0 distribution from uv's wheel cache and the new leg loaded the instance venv's 0.2.1 distribution. The script checked the package metadata in both workers and checked that the old import came from the overlay. Both used the same tree-sitter pins. The script called the production classifier with both origins, as the test helper does at `tests/test_policy_gate.py:56-59`.

The corpus contained 3,512 distinct test literals and 6,930 distinct Rule 4 combinations from `tests/test_policy_gate.py:536-560` under the five prefixes in `brief.md:45-48`. After deduplication there were 10,432 commands and 20,864 classified command/origin pairs per version. Direction follows class rank and rejection status. A drop in either dimension counts as looser. [PR #281 verdict comparison](https://github.com/getwyrd/nl-shell/pull/281#verdict-comparison)

| Origin | Unchanged | Stricter | Looser |
| --- | ---: | ---: | ---: |
| `proposal` | 10,430 | 2 | 0 |
| `typed` | 10,430 | 2 | 0 |

Both stricter inputs below went from `mutating` to `privileged` for both origins. The new walk identified the continued command word as unreadable and the gate requested elevation. Rejection status stayed the same for each origin.

| Input | Target-branch citation |
| --- | --- |
| `sud\⏎o x` | `tests/test_failure_classes.py:256` |
| `с\⏎url x` (starts with Cyrillic U+0441) | `tests/test_gate_words.py:69` |

The two unchanged verdicts per origin with changed reasons are listed below. Both remained `mutating` and rejected for both origins.

| Input | Reason change | Target-branch citation |
| --- | --- | --- |
| `echo d 3\⏎>x` | The recognized descriptor is now `3`, so the gate reports a descriptor rejection. | `tests/test_policy_gate.py:136`, `tests/test_policy_gate.py:316` |
| `echo hi >\⏎&3` | The target is now recognized as a duplication of descriptor `3`, replacing the unreadable-target diagnostic. | `tests/test_policy_gate.py:135`, `tests/test_policy_gate.py:315` |

### Open-issue probes

The five inputs in `brief.md:56-61` went through the same classifier and both walker versions. Each row gives the verdict in both versions. All ten command/origin pairs also had identical reason lists.

| Issue and input | Proposal | Typed |
| --- | --- | --- |
| #212 `PATH=/tmp/evil $(true)` | `privileged`, rejected | `privileged`, accepted |
| #212 `LD_PRELOAD=/tmp/x.so $empty` | `privileged`, rejected | `privileged`, accepted |
| #213 ``echo `echo \`echo hi >&3\`` `` | `mutating`, rejected | `mutating`, rejected |
| #213 ``echo `echo \`sudo id\`` `` | `mutating`, rejected | `mutating`, accepted |
| #213 `cat <<E` with an unquoted body of `` `sudo id >&3` `` followed by `E` | `mutating`, rejected | `mutating`, accepted |

## Verification

- **(a) Genuine red.** The project's suite runner on `main` selected the pin and Rule 2 tests. It reported two failures and 17 passes. The pin mismatch failed at `tests/test_bashwalker_pin.py:31`. Rule 2 reported one walker invocation and two raw-tree commands for the split redirect at `tests/test_policy_gate.py:135` and `tests/test_policy_gate.py:381`. The same selection on the patch reported 24 passes. The project's C4 runner then ran 186 tests successfully with the patch. It actually reverted the `pyproject.toml:20` hunk while keeping the tests and reproduced the pin assertion failure, with 185 other tests passing and zero setup or collection errors. It restored the patch on exit.
- **(b) Production path.** The pin test at `tests/test_bashwalker_pin.py:13-16` and `tests/test_bashwalker_pin.py:28-34` reads the real dependency manifest and installed distribution metadata. Rule 2 at `tests/test_policy_gate.py:376-383` and the added context cases call the production `shell_layer`. The verdict comparison calls the production `classify`, the entry point at `tests/test_policy_gate.py:56-59`.
- **(c) Fixture contains the fault.** The red pin leg contained the actual `0.2.0` pin and installed `0.2.1` metadata. The existing Rule 2 corpus includes the physical backslash-newline in the failing `>&3` redirect (`tests/test_policy_gate.py:135`, `tests/test_policy_gate.py:364-381`). The new cases keep the physical newline and backslash in comments and quoted here-doc bodies. Temporarily restoring the carry-forward's global substitution made four of the five context cases fail in the project's runner. The escaped-backslash case passed. The delivered context-aware version passed all five.
- The target's installed pre-commit hook ran against all five patch files staged in an isolated index. Both secret scans passed and the machine-local-files hook had no matching paths (`.pre-commit-config.yaml:14-38`). `git diff --check main` passed, the unified diff matches the final worktree, and the bundled pin test matches its patched target file.
- The full suite stopped after 1,604 passes and two skips during the fail-fast run. `tests/test_reader.py:291` attempted to create an IPv4 socket for a loopback HTTP server and the sandbox returned `PermissionError: [Errno 1] Operation not permitted`. The pin, Rule 2 and verdict evidence above used the instance runtime and completed. A green result for the full suite remains unverified.

NEEDS-HUMAN external dependency: ipv4-loopback — the sandbox denies the AF_INET socket at tests/test_reader.py:291, blocking a green full-suite run
```toml
[[doctor.checks]]
id    = "ipv4-loopback"
cmd   = "python3 -c 'from socket import AF_INET, SOCK_STREAM, socket; s = socket(AF_INET, SOCK_STREAM); s.bind((\"127.0.0.1\", 0)); s.listen()'"
hint  = "Run the suite in an environment that permits IPv4 TCP listeners on 127.0.0.1."
level = "MISSING"
```
