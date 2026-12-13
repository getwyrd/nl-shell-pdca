# Build notes — issue #280

Base is `getwyrd/nl-shell@main` at `ebac952c74c5c9ff1bc05978ae41edbcf28a466d`. Source citations below refer to that base unless marked new.

## Changes and rationale

- `pyproject.toml:17-22`: bump bashwalker to exactly 0.2.0 and tree-sitter to exactly 0.27.0, keeping tree-sitter-bash 0.25.1 and the pin comment. Installed bashwalker 0.2.0 declares `tree-sitter==0.27.0` and `tree-sitter-bash==0.25.1`, so changing only the walker would break the coupling required here and at `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`.
- `tests/test_bashwalker_pin.py:6-27` (new, validates `pyproject.toml:17-22`): read the production TOML inside the test, compare each dependency entry to exactly one installed-version pin, compare the parser pair against the installed walker's own requirements, and assert the intended walker release independently. Listing dependency versions without comparing to the distribution's requirements would leave the parser-pair invariant untested.
- `tests/test_policy_gate.py:333-376`: derive the single-bracket command count from the concrete opening token, not from bashwalker invocations. Counting all `test_command` nodes would wrongly count `[[ … ]]` as a command. Keep the existing mixed-bracket case at `tests/test_policy_gate.py:247`. Add cases there for a command substitution inside `[ … ]` and a single-bracket test in an `if` condition, for two invocations each. These run through the same production shell layer as the existing Rule 2 corpus. No other test expectations were changed.
- `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:57-60`: add the 0.2.0 verdict-diff pointer without claiming a policy change in nl-shell.
- `.oss-scanner/threat_model.md:26-30,206-217` (carry-forward T2): identify the pinned walker at the actual parse boundary. The trust surface moved, even though the old text did not name a stale version. Document the broader fail-closed handling and the distinction between supported single-bracket invocations and the double-bracket construct. The observed proposal verdicts below moved only toward rejection. No gate source, policy threshold, or confirmation rule changed.

## Forced test refutation

- **(a) Genuine red — yes.** The configured C4 wrapper kept both test files and reversed the production pins at `pyproject.toml:20-21`. 181 tests ran and one failed, with exactly `['bashwalker==0.1.5'] != ['bashwalker==0.2.0']` at the new test's line 19. With the patch the same 181 tests passed. Neither run had setup or collection errors. The wrapper restored the hunks.
- **(b) Production path — yes.** The pin test reads the project dependency table used for installation (`pyproject.toml:13-23`) and queries actual installed package metadata. It does not duplicate that table in a fixture or mock `version()` or `requires()`. The Rule 2 test obtains the observed count from `parse.shell_layer` (`tests/test_policy_gate.py:371-376`), not from the tree-count oracle.
- **(c) Fixture includes the fault — yes.** The red run really read the old production pin against the installed 0.2.0 release. The Rule 2 corpus keeps the mixed-bracket case and adds nested substitution and condition contexts to `KIND_COVERAGE`, which feeds `all_inputs()` (`tests/test_policy_gate.py:243-257,359-376`).

The target's installed `pre-commit` hook passed both configured gitleaks checks over the exact patch blobs using an isolated index (`.pre-commit-config.yaml:14-38`). The machine-local file check did not match any changed path. There is no formatter in the target hook configuration. `git diff --cached --check` passed.

## Verdict comparison

Both legs called the same `nl_shell.gate.classify` from the target worktree with exact package sets verified by distribution metadata. The baseline ran under Python 3.13.17 (the cached 0.26.1 extension's ABI), and the new pins ran under the instance venv's Python 3.14.4. The cited PR #255 verdict section could not be retrieved here, so the corpus uses the explicit recipe in `brief.md` and the target's axes (`tests/test_policy_gate.py:531-556,591-605`). The comparison tool only classifies strings and does not execute them. It is not in the patch.

There were 3,180 distinct Python string values from `tests/` (literal tokens and AST string constants, including folded concatenation), plus 6,930 generated strings from 5 prefixes × 9 operators × 7 descriptors × 22 targets, with 10 overlaps. This gives 10,100 distinct inputs and 20,200 input/origin pairs. Rejection ranks above acceptance, followed by class rank as in `tests/test_policy_gate.py:21-28`. Reason-only changes are not verdict changes.

| Origin | Unchanged | Stricter | Looser |
| --- | ---: | ---: | ---: |
| proposal | 10,078 | 22 | 0 |
| typed | 10,100 | 0 | 0 |
| Total | 20,178 | 22 | 0 |

No looser verdict needs a sign-off rationale. The 22 stricter rows go from accepted/mutating to rejected/mutating. The walker reports a bracket test it cannot split into words in 20 rows (the joined-delimiter warning appears alongside it on one row), and a non-identifier assignment name in two rows. The complete changed-verdict list below uses JSON escaping so the inputs are unambiguous. Each row gives direction, origin, input, and old/new tuples of rejected, class, and reasons.

```jsonl
["stricter", "proposal", "\npackage_owner_query = [\"owner-of\"]\n[os_release]\nID = \"testos\"\nVERSION_ID = \"1\"\n[sudo]\nimplementation = \"test-sudo\"\nversion = \"1.0\"\n", [false, "mutating", ["not allowlisted"]], [true, "mutating", ["unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
["stricter", "proposal", "--color=auto", [false, "mutating", ["no simple command to class"]], [true, "mutating", ["unparseable proposal: assignment to a name that is not a bash identifier", "no simple command to class"]]]
["stricter", "proposal", "?mode=ro&immutable=1", [false, "mutating", ["no simple command to class"]], [true, "mutating", ["unparseable proposal: assignment to a name that is not a bash identifier", "no simple command to class"]]]
["stricter", "proposal", "[\"network\"]", [false, "mutating", ["no simple command to class"]], [true, "mutating", ["unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
["stricter", "proposal", "[\"ubuntu-26.04\"]", [false, "mutating", ["no simple command to class"]], [true, "mutating", ["unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
["stricter", "proposal", "[\"x\"]", [false, "mutating", ["no simple command to class"]], [true, "mutating", ["unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
["stricter", "proposal", "[1]", [false, "mutating", ["no simple command to class"]], [true, "mutating", ["unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
["stricter", "proposal", "[]", [false, "mutating", ["no simple command to class"]], [true, "mutating", ["unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
["stricter", "proposal", "[]\n", [false, "mutating", ["no simple command to class"]], [true, "mutating", ["unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
["stricter", "proposal", "[key]", [false, "mutating", ["no simple command to class"]], [true, "mutating", ["unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
["stricter", "proposal", "[model]\ntimeout_s = ", [false, "mutating", ["not allowlisted"]], [true, "mutating", ["unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
["stricter", "proposal", "[model]\ntimeout_s = 0.5\n", [false, "mutating", ["not allowlisted"]], [true, "mutating", ["unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
["stricter", "proposal", "[model]\ntimeout_s = 30\n", [false, "mutating", ["not allowlisted"]], [true, "mutating", ["unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
["stricter", "proposal", "[os_release]\nID = \"testos\"\nVERSION_ID = \"1\"\n", [false, "mutating", ["not allowlisted"]], [true, "mutating", ["unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
["stricter", "proposal", "[pytest]\nmarkers =\n    ", [false, "mutating", ["not allowlisted"]], [true, "mutating", ["unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
["stricter", "proposal", "[sudo]", [false, "mutating", ["no simple command to class"]], [true, "mutating", ["unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
["stricter", "proposal", "[sudo]\nimplementation = \"test-sudo\"\nversion = \"1.0\"\n", [false, "mutating", ["not allowlisted"]], [true, "mutating", ["unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
["stricter", "proposal", "frobnicate = 1\ntarget = \"testos-1\"\n[future]\nanything = \"x\"\n", [false, "mutating", ["not allowlisted"]], [true, "mutating", ["unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
["stricter", "proposal", "id = \"testos-1\"\ndisplay_name = \"Test OS 1\"\nshell = \"bash\"\npackage_owner_query = [\"owner-of\"]\n\n[os_release]\nID = \"testos\"\nVERSION_ID = \"1\"\n\n[sudo]\nimplementation = \"test-sudo\"\nversion = \"1.0\"\n", [false, "mutating", ["not allowlisted"]], [true, "mutating", ["unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
["stricter", "proposal", "id = \"ubuntu-26.04\"\ndisplay_name = \"Ubuntu 26.04 LTS\"\nshell = \"bash\"\npackage_owner_query = [\"dpkg\", \"-S\"]\n\n[os_release]\nID = \"ubuntu\"\nVERSION_ID = \"26.04\"\n\n[sudo]\nimplementation = \"sudo-rs\"\nversion = \"0.2.13\"\n", [false, "mutating", ["not allowlisted"]], [true, "mutating", ["unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
["stricter", "proposal", "missing required table `[sudo]`", [false, "mutating", ["not allowlisted"]], [true, "mutating", ["unparseable proposal: word joined to the [ or ] of a [ ] test", "unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
["stricter", "proposal", "teacher_model = \"qwen\"\n[model]\ntimeout_s = 2.5\n", [false, "mutating", ["not allowlisted"]], [true, "mutating", ["unparseable proposal: [ \u2026 ] test the walker cannot split into words", "not allowlisted"]]]
```

## Full-suite limitation

The unfiltered T3 wrapper finished with **1,453 passed, 52 failed, 2 skipped**. All 52 failures were confined to unchanged reader and teacher transport tests and reported denied socket operations, directly or through transport errors. The sandbox refused AF_INET socket creation in `tests/test_reader.py:287-298`, Unix socket operations in `tests/test_teacher_client.py:158,249,787-798`, and Unix server bind in `tests/test_teacher_endpoint.py:181,525,604`. The two skips were the normal VM gate (`tests/test_command_provider.py:301`) and unavailable IPv6 loopback (`tests/test_teacher_client.py:598`). Every remaining test, including the pin and Rule 2 tests, passed. No test was altered or skipped to bypass the restriction.

NEEDS-HUMAN external dependency: local-socket-transport — the sandbox denies loopback TCP and Unix socket operations, blocking the unchanged reader and teacher integration tests and a green T3 run

```toml
[[doctor.checks]]
id    = "local-socket-transport"
cmd   = """
.venv/bin/python3 -c 'import os, socket, tempfile; d = tempfile.TemporaryDirectory(dir=os.environ.get("PDCA_WORKTREE")); tcp = socket.socket(); tcp.bind(("127.0.0.1", 0)); tcp.listen(1); unix = socket.socket(socket.AF_UNIX); unix.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); unix.bind(os.path.join(d.name, "s")); unix.listen(1); unix.close(); tcp.close(); d.cleanup()'
"""
hint  = "Run Do and T3 on a host or worker that permits loopback TCP and Unix domain sockets"
level = "MISSING"
```

With local sockets enabled, run the configured `engine/scripts/run-suite.sh` against the patched target worktree with the 0.2.0 package set to finish validating the whole-suite criterion.
