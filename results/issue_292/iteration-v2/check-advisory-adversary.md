# Adversarial review: gate-classify-literal-bash-stdin (#292 / #284)

Grounded on the patched tree at `$PDCA_TARGET`. I ran the probes through the public `nl_shell.gate.classify` with the harness `.venv` (bashwalker 0.2.1). I ran the mutation tests on a scratch copy in my cwd.

- **Evidence: attempted to refute, could not.** `gate-logs/C4-verify.log` shows 18 of 94 tests red with the production hunks reverted and all 94 green with them applied. The red tests include all six `test_literal_true_feed` cases, which fail on `cls: 'destructive' != 'mutating'`. They go through the production path (`gate.classify`, `tests/test_gate_bash_stdin.py:15`) and do not use a re-implementation. The assertion `classify(launcher) == direct` (`tests/test_gate_bash_stdin.py:33`) compares the whole `Result`, so it is not a tautology. I reproduced green locally: 94 passed.
- **Fix: attempted to break the stdin gate, could not.** Each of these keeps `runs code the gate cannot read` (`src/nl_shell/gate/__init__.py:225`):
  - `select x in a; do true; done` (an implicit stdin reader)
  - `while true; do :; done </dev/null`, `{ true; } <&0` and `true &`
  - `coproc true`, `(( x = 1 ))` and `[[ -v a[$(cat)] ]]`
  - `export POSIXLY_CORRECT=1` and `export BASH_ENV=…`
  - partly quoted delimiters (`<<'E'OF`, `<<'EOF'""`, `<<'EOF'x`)
  - a nested launcher inside the stdin script (blocked by `trusted_launcher = None` when `from_stdin`, `src/nl_shell/gate/__init__.py:227`)

  The supported forms `0<<< 'true'`, `<< 'EOF'` (with a space before the delimiter) and `case x in x) true;; esac` correctly reach `mutating`.
- NEEDS-HUMAN [impl] — The two guards that make the `env` allowance "standalone" are each untested: `len(layer.invocations) == 1` at `src/nl_shell/gate/__init__.py:269` and `argv == command.split()` at `src/nl_shell/gate/__init__.py:273`. Removing either one alone leaves all 94 bundle tests green, because the other guard still covers it. Removing both leaves all 284 tests green across `test_gate_bash_stdin.py`, `test_gate_bash_command_string.py` and `test_policy_gate.py`. With both removed, `L <<< 'export PATH=/tmp; env -i true'` is classified `session-altering` with no unreadable-code reason. In that case `/tmp/env` is an arbitrary program that shares Bash's fd 0 and can read the rest of the script stream, which is the exact hole the code comment at `:270-271` says it closes. This is the same weakness last round's carry-forward raised for the identifier and `env` branches, now on the next guard down. Suggested fix: add `f"{LAUNCHER} <<< 'export PATH=/tmp; env -i true'"` and `f"{LAUNCHER} <<< 'true; env -i true'"` to `test_unproven_stream_is_opaque` (`tests/test_gate_bash_stdin.py:396-418`). Also add one case that only the `command.split()` guard catches, such as `env -i true # x` or `case x in x) env -i true;; esac`. Then dropping either guard turns at least one test red.
- **Verdict: no unwarranted gate claim found.** C4 and T3 pass as their logs state. T4-contribution is `deferred` to publish, as expected. The threat model and spec §4.1 text (`docs/design/specs/policy-gate/v1.md:165-175`) matches the allowlist the code enforces (`:`/`true`/`false`, `export` with literal names, a standalone `env -i … true` chain).
- **Out of scope, not filed against this diff:** stdin and `-c` share some acceptances. `export LC_ALL=<locale>; true` is accepted by both, and that can change how Bash parses later script text. `-c 'export PATH=/tmp; env -i cat'` is `session-altering` under #291. These come from #291's shared policy, and this patch keeps the two paths consistent.

<!-- pdca:leaf-complete -->
