# Adversarial review — issue 284 / gate-classify-literal-bash-text

I re-ran the proof against the patched target using the harness venv (`nl-shell-pdca/.venv`, bashwalker 0.2.1). `tests/test_gate_text.py` passes 112/112. The C4 log shows a real red leg: 38 of 302 fail on base, with genuine `destructive != mutating` assertion failures from public `gate.classify`. The red→green evidence is sound. What fails is the fix, not the evidence.

- NEEDS-HUMAN [impl] — **Code injected through stdin runs while the gate scores the launch as `mutating`. This regresses the base verdict (`destructive`/opaque), and it breaks the iteration-8 carry-forward: "keep the conservative verdict whenever a script read from standard input may … replace the stream".** `src/nl_shell/gate/__init__.py:194` accepts any literal redirect target. `src/nl_shell/gate/__init__.py:216` treats `echo` as leaving the script intact whatever its redirects do. `/dev/stdin` is an allowed device name (`src/nl_shell/gate/parse.py:69`), so it isn't even rejected. Concrete failing case for both origins:
  `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc <<'END'` / `echo 'rm -rf ~' >/dev/stdin` / `true` / `END`
  `gate.classify` returns `mutating`, `rejected=False`, reasons `('not allowlisted', 'output redirection: >/dev/stdin')`. On real Bash 5.3.9, `echo` opens the here-doc pipe for writing through `/dev/stdin`. The bytes land after the remaining script, and the parser then **executes** them: I reproduced this with `echo 'echo INJECTED-RAN-$((6*7))' >/dev/stdin` printing `INJECTED-RAN-42`. The here-string form and `>>/dev/stdin` behave the same, and both are also classified `mutating`. The same bytes as the inner script of `launch(BASH) <<< '…'` go down the identical `parser_on_stdin` path. `>/dev/fd/0` and `>/proc/self/fd/0` are rejected only because of the existing `/dev`/`/proc` target rule, not because of any stream-integrity check. **Fix:** in `parser_on_stdin` text, refuse every output or read-write redirect that could reach the parser's fd 0 (`/dev/stdin`, `>&0`, `<>`), or simply all non-`/dev/null` output redirects. Then add this case to `test_script_parser_may_lose_input` (`tests/test_gate_text.py`), which currently tests only readers (`read`, `exec 0<`, `select`) and never writers.

- NEEDS-HUMAN [impl] — **An argument boundary goes unchecked on the `-c` path.** `src/nl_shell/gate/rules.py:432` accepts any literal `-c` operand, including one that starts with `-` or `+`. The `eval` path guards against this (`rules.py`, `not args[0].text.startswith("-")`). Bash parses such an operand as options, not code: `… --norc -c -x` and `-c '-e true'` give "option requires an argument" or "invalid option", and `-c '-cecho pwned'` prints the `set -o` listing. The gate classifies the operand as Bash text and returns plain `mutating` without the opaque reason. I found **no operand that runs code**, because every probe errored out, so this is a conformance nit, not a bypass. It does contradict the brief: "unknown option or argument boundaries keep decision B". The fix is the same `startswith(("-", "+"))` guard the `eval` path already has.

- Other attempts I could not refute. Each probe ran through public `gate.classify` for both origins, and every case stayed conservative (opaque or rejected) or correct:
  - Inner command strings with inherited literal stdin under `&` / `exec` / `time` / `!` / `{ }` / `command` / `builtin` / `for` / assignments.
  - Heredoc-in-script "body mimics next command" alignment against `_plain_commands`.
  - Function definitions named `/usr/bin/env` or `/usr/bin/bash`, both at the outer level and nested.
  - `0<&-` on `true`.
  - `eval 'read x'` on a stdin script.
  - `eval` with an inner `sudo` and a fed redirect.
  - `set -o posix` in a stdin script.
  - `-c true -` (extra positional word).
  - Budget edge cases: `Limits(max_work=0)` and negative values are accepted by bashwalker and do not crash, and the shared `WorkBudget` covers root and nested walks (`src/nl_shell/gate/parse.py:224-225`).
  - The test-harness observation in `test_walk_budget`: it checks `limits=` before the walk starts, so a charge applied after the walk completes could not satisfy it.

- **The reviewer's call that is unwarranted:** the C4/T3 "pass" rows in `check-gates.json` show the tests are green, but the stream-integrity tests cover consumers only, not writers. Any claim that the iteration-8 sign-off rationale was "addressed" is not supported for writes to the parser's stream (first bullet).
<!-- pdca:leaf-complete -->
