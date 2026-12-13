# Issue 280 — bashwalker 0.2.0

## Changes and rationale

Base is getwyrd/nl-shell `main` at `ebac952c74c5c9ff1bc05978ae41edbcf28a466d`. References to existing files below are to that base.

- Align bashwalker and tree-sitter with the installed release metadata. The two changed pins go from `0.1.5` to `0.2.0` and from `0.26.1` to `0.27.0`. Keep tree-sitter-bash at `0.25.1` and preserve the exact-pin rationale (`pyproject.toml:17-22`, `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`). The added `tests/test_bashwalker_pin.py:10-34` loads the real manifest and requires one unconditional exact pin per distribution, equal to installed versions. It also checks the installed walker's two dependency requirements and the intended walker release. This follows the target's `tests/` discovery (`pyproject.toml:36-40`). Testing the release string alone would miss drift in either grammar pin.
- Count a `test_command` only if its opening token is `[`. Tree-sitter gives both bracket forms the same named node type, but the mixed fixture gives one production invocation, not zero or three (`tests/test_policy_gate.py:243-247,333-344,371-378`). The targeted runner on the old helper reproduces the exact `1 == 0` failure. Keep the existing named-node traversal so a command substitution inside the test is still counted. The two new corpus entries exercise that nesting and an `if` condition, respectively. Neither counts `[[` as a command. No other expectation changed, and no `src/` code changed.
- Record this release's verdict changes next to the prior bump in ADR-0029 (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:57-60`).
- Resolve both threat-model carry-forwards by updating the untrusted-input property without a release number (`.oss-scanner/threat_model.md:206-216`). The text records that the pinned walker treats `coproc` and misread double-bracket and redirect forms as untrusted. It does not claim that the gate's rejection or descriptor policy changed. Leaving the text untouched would omit these newly guarded forms. Hard-coding the release in the property would duplicate the history that belongs in the ADR.

## Verification and forced refutation

- **Genuine red.** The configured C4 runner (`pdca.toml:948`, `engine/scripts/run-verify.sh:171-194`) ran 181 tests green with the patch. It then reversed the production changes while keeping the tests and reproduced one assertion failure, with 180 passing and no collection errors. The test read `bashwalker==0.1.5` from the reverted `pyproject.toml:20` and compared it with `0.2.0` from installed distribution metadata. C4 restored the patch. Separately, reversing `tests/test_policy_gate.py` and selecting Rule 2 through the configured suite wrapper reproduced the mixed-bracket count failure. The patched Rule 2 passed both C4 and the whole-suite run's Rule 2 item.
- **Production path.** For the pin invariant, the production change is the manifest consumed by dependency installers (`pyproject.toml:13-23`, `CONTRIBUTING.md:29-31`). The test reads that file and the actual installed distributions' metadata without mocking either input. Rule 2 calls the production `parse.shell_layer` (`tests/test_policy_gate.py:371-378`), comparing it against the grammar tree rather than deriving the expected count from the walker itself.
- **Fixture includes the fault.** C4 kept the configured venv at 0.2.0 / 0.27.0 / 0.25.1 while reverting the actual declarations at `pyproject.toml:20-22`. The grammar corpus retains the original mixed-bracket line (`tests/test_policy_gate.py:247`) and adds real single-bracket command-substitution and condition cases at that same insertion point.
- **Commit hook.** Ran the target's active `git hook run pre-commit` with the complete staged diff in an isolated index and object directory in the worktree. Both gitleaks checks passed and the machine-local-files check found no matching paths. The target config has no formatter hook (`.pre-commit-config.yaml:14-38`). `git diff --cached --check main` passed. No commit, push or PR action.

## Verdict comparison

Used the production `nl_shell.gate.classify` entry (`src/nl_shell/gate/__init__.py:82-91,147-156`) with no label and both origins on identical inputs. The build-only `verdict-diff.py` is in the bundle, not the patch. It parses every Python file under `tests/` for standalone string constants, including docstrings, not f-string interpolation fragments. It adds 6,930 generated commands from the nine Rule 4 operators, seven descriptors, and 22 targets (`tests/test_policy_gate.py:531-556,591-604`) with the five prefixes the brief specifies. The 2,930 distinct test literals and the matrix overlap by 10, leaving **9,850 distinct commands** and **19,700 decisions**. The brief cites PR #255 for precedent. Its body was not readable from this session, so no additional precedent details were assumed.

Both workers imported the same target source. The old leg used the cached bashwalker 0.1.5 and tree-sitter 0.26.1 distributions under CPython 3.13 (the cached tree-sitter wheel's ABI). The new leg used the harness venv's 0.2.0 and 0.27.0 on CPython 3.14. Both used the same tree-sitter-bash 0.25.1 distribution, and the script checked all three metadata versions for each leg before comparing results. It did not issue any shell commands from the corpus. Verdict direction compares rejection and class rank independently (`src/nl_shell/gate/parse.py:57-64`). A drop in either counts as looser, even if the other rises.

| Origin | Unchanged verdict | Stricter | Looser | Reason-only changes (included in unchanged) |
| --- | ---: | ---: | ---: | ---: |
| proposal | 9,834 | 16 | 0 | 792 |
| typed | 9,850 | 0 | 0 | 808 |
| **Total** | **19,684** | **16** | **0** | **1,600** |

There are no looser verdicts to justify. All 16 changed verdicts were proposal-only, from accepted `mutating` to rejected `mutating`. They are listed exhaustively below. The script also emits the individual full-result changes, including diagnostics that moved without changing the verdict.

| New reason | Inputs and base citations |
| --- | --- |
| Assignment to a name that is not a bash identifier | `--color=auto` (`tests/test_target_allowlist.py:86,96`), `?mode=ro&immutable=1` (`tests/test_command_provider.py:213`) |
| Single-bracket test the walker cannot split into words | `["network"]` (`tests/test_reader.py:150`), `["ubuntu-26.04"]` (`tests/test_targets.py:326`), `["x"]` (`tests/test_teacher_endpoint.py:287`), `[1]` (`tests/test_teacher_endpoint.py:261`), `[]` (`tests/test_command_provider.py:105`), `[]\n` (`tests/test_session.py:720`) |
| Same single-bracket reason | `[model]\ntimeout_s = 0.5\n` and `[model]\ntimeout_s = 30\n` (`tests/test_teacher_endpoint.py:246,248,526`), `[sudo]` (`tests/test_targets.py:471`), `frobnicate = 1\ntarget = "testos-1"\n[future]\nanything = "x"\n` (`tests/test_targets.py:339`) |
| Same single-bracket reason | Test OS 1 target TOML (`tests/test_cli.py:6`, `tests/test_command_provider.py:20`, `tests/test_targets.py:46`, `tests/test_teacher_endpoint.py:37`), Ubuntu 26.04 target TOML (`tests/test_targets.py:32`), `teacher_model = "qwen"\n[model]\ntimeout_s = 2.5\n` (`tests/test_teacher_endpoint.py:588`) |
| Word joined to a bracket, and the single-bracket words could not be split | `missing required table \x60[sudo]\x60` (`tests/test_targets.py:471`) |

## Whole-suite environment limitation

The configured suite wrapper (`pdca.toml:949`, `engine/scripts/run-suite.sh:11-26`) completed the unfiltered run with **1,453 passed, 2 skipped, and 52 failed**, including passes for the pin test and Rule 2. All 52 failures reported socket permission errors directly (49) or asserted on outcomes containing those errors (3). The sandbox denies IPv4 socket creation (`tests/test_reader.py:287-291`, `tests/test_teacher_client.py:672-676,907-909`) and Unix-domain socket binding or connecting (`tests/test_teacher_endpoint.py:174-193`, `tests/test_teacher_client.py:780-798)). A targeted wrapper rerun confirmed the three direct IPv4 creation failures cited above. No fixtures or expectations were changed to bypass the failures.

NEEDS-HUMAN external dependency: local-sockets — the Do sandbox denies IPv4 loopback and Unix-domain socket operations, so the real local transport tests cannot establish an all-green target suite here.

```toml
[[doctor.checks]]
id    = "local-sockets"
cmd   = '''
.venv/bin/python - <<'PY'
import os
import socket
import tempfile

with socket.socket() as server:
    server.bind(("127.0.0.1", 0))
    server.listen()
    with socket.create_connection(server.getsockname(), timeout=1):
        pass
with tempfile.TemporaryDirectory() as directory:
    with socket.socket(socket.AF_UNIX) as server:
        path = os.path.join(directory, "s")
        server.bind(path)
        server.listen()
        with socket.socket(socket.AF_UNIX) as peer:
            peer.settimeout(1)
            peer.connect(path)
PY
'''
hint  = "Run the configured suite where IPv4 loopback and filesystem Unix sockets are permitted."
level = "MISSING"
```
