# Adversarial review: issue 284 / gate-classify-literal-bash-text

**Bottom line:** I tried hard to refute the fix and found no input that gets past it. The red→green evidence holds and exercises the production path. One small finding: the patch makes one no-op command more conservative than it needs to be.

## Evidence

- **The red→green proof reproduces.** I re-ran `tests/test_gate_text.py` at `$PDCA_TARGET` with the harness venv (bashwalker 0.2.1): all 187 tests pass. In `gate-logs/C4-verify.log`, all 67 red-leg failures are assertion failures in `tests/test_gate_text.py`. None are import or collection errors.
- **The tests use the real classifier.** They call public `gate.classify` with `target_id="ubuntu-26.04"`, not a copy of the logic.
- **The walker-budget test can't pass for the wrong reason.** It records the `max_work` limit actually handed to the walker (`tests/test_gate_text.py:240-259`, expecting `[4096, 4075, 2037]`). A fix that charged the full nested walk only after it finished would fail it.
- **The changed legacy tests are not weakened.** The edits to `tests/test_policy_gate.py` only add `**kwargs` to three fake classifiers and tighten one expected reason.
- **Minor gap in the evidence (no action needed).** No red-leg failure comes from `tests/test_policy_gate.py`. So the C4 log does not show the new vector rows 53–57 (`targets/ubuntu-26.04/gate-vectors.toml:175-213`) going red. Most likely the red leg reverted that data file along with the production hunks. The brief only requires red from the new test file, and that is met.

## What I attacked, all of which stayed conservative (opaque, rejected, or ordinary as appropriate)

I ran every case below through `gate.classify` for both origins, typed and proposal.

- **Bypassing the launcher prefix.** Rows at `targets/ubuntu-26.04/commands.toml:231,398`; match at `src/nl_shell/gate/rules.py:456-460`. Tried:
  - extra `PATH=`, `BASH_ENV=` or `LC_ALL=` assignments;
  - positional words after `-c`, `-c -- x`, `-s`;
  - `rbash` and other paths for `env` or `bash`;
  - brace, glob and `$'…'` operands.

  The walker marks brace, glob and `$'…'` words non-literal. Wrappers with options (`timeout 5`, `xargs`, `sudo -u`) lose `direct`. Bare `nice`, `nohup`, `exec`, `command` and `sudo` still resolve, and they keep their own floors and the elevation.
- **Consuming or replacing the script stream** (`rules.py:314` `_input_independent`; the protect check at `src/nl_shell/gate/__init__.py:207-213`). Tried:
  - `exec </tmp/evil`, `read`, `read -r x <<< y`, `read -r -u 0`, `cat`;
  - `$(cat)` and backticks, `<(cat)`;
  - a bare nested launcher;
  - `CLEAN -c 'cat'` and `eval 'cat'` inside a stdin script.

  All keep the unreadable-code floor.
- **Output redirects that could write the script stream** (`rules.py:291` `_may_write_input`). Tried `>&0`, `1<&0`, `1>&0-`, `>&0-`, `2>&0`, `2<&0`, `>/dev/stdin`, `>/dev/fd/0`, `>>/proc/self/fd/0`, `5>&0`, `<>`. Also tried launcher-level `CLEAN <<< x 1>&0`, `CLEAN <<< x 1<>/dev/stdin`, and the same nested through `-c` and `eval`. All stay opaque and/or rejected. Harmless cases stay ordinary: `0>&1`, `0<&1`, `2>&1`, `>/dev/null`, `<&0` on a `-c` child.
- **Inheriting fd 0** (`rules.py:328` `_stdin`). Tried:
  - `cat; CLEAN`, `echo; CLEAN`, `echo hi | CLEAN`;
  - `sudo -S CLEAN <<< …`, where the password read consumes part of the stream;
  - redirect order before and after the here-feed.

  All are handled. The redirect-order case is also covered by `test_redirect_order_on_launcher`.
- **`eval` in a context not proven sole** (`src/nl_shell/gate/parse.py:213` `literal_list`). Tried top-level `eval`, `set -o posix; eval`, loops, `command eval`, `eval eval true`, multiple operands, `"$1"`. All stay opaque.
- **Elevation through nesting.** Tried `sudo CLEAN -c '…'` with `rm -rf /`, `reboot`, `sudo -S`, `$x`, `echo $(id)`. Class, reasons and proposal rejection match direct `sudo …`.
- **Budget edge cases** (`parse.py:262-271`). An exhausted allowance makes the walker raise `ParseRefused`, which the gate maps to decision C. It does not crash on `Limits(max_work=0)`. Deep nesting stops at the 8 KiB input cap with decision C.

## Findings

- NEEDS-HUMAN [impl] — **`eval --` became opaque, with no regression assertion.** `src/nl_shell/gate/rules.py:645-646` adds `or words and row.attrs.get("immediate_prefix")` to the text/stored branch. As a result, a typed or proposed `eval --` (a no-op in Bash) goes from `session-altering` to `destructive` with "runs code the gate cannot read". On the base it was `session-altering` with only "session builtin"; I confirmed both. This fails safe, so it is not a security bypass. But it is an unrequested change of verdict outside the brief's supported forms. Either narrow the clause to the case it was meant for, or add a regression assertion documenting the new verdict.

## Note on my own actions

To get the base verdicts for `eval --` and related cases, I briefly ran `git stash` / `git stash pop` in `$PDCA_TARGET`. Afterwards the working tree matched its earlier state exactly: same `git status`, and the untracked `tests/test_gate_text.py` was untouched. Nothing else was written outside my cwd.

## Verdict

I tried to refute it through launcher-prefix spoofing, stream consumption, stream replacement, output aliasing of the script fd, redirect order, unproven sole `eval`, elevation propagation and the budget edges, and could not. The only finding is the over-conservative `eval --` change above.

<!-- pdca:leaf-complete -->
