# Build notes: issue 295, iteration 2

Line numbers are on base `931247c` unless marked "patched".

## What changed since iteration 1

Iteration 1's launch check stays. The part that decides which operands name a written variable
(`src/nl_shell/gate/parse.py:276-323` patched) is rewritten.

- **The finding:** `read -p LD_PRELOAD answer` got the floor although bash writes only `answer`.
  The value of a `read` option is now data, except for `-a`, which names the destination.
- **Same fault elsewhere:** `declare -p`/`-f`/`-F NAME` and `export -f`/`-n NAME` write and
  export nothing, so they no longer add the floor.
- **Two traps, checked in bash 5.3.9 with a harmless name.** `export -p NAME` does export, so it
  still counts. `read -p $p -p NAME x` with an empty `$p` writes NAME, and the walker trusts that
  text. After a non-literal option value, every later literal word therefore counts.
- **One writer the brief did not list:** `printf '%n' NAME` writes a count into NAME.
  `printf '%n' LD_LIBRARY_PATH` sets it to `0`, a relative directory. `printf` operands were
  already being read there, so this is one regex and two lines. **Please confirm you want it in
  this PR.**

## All changes

| Change | Base location |
|---|---|
| `loader_variables = ["GLIBC_TUNABLES", "LD_*"]`, as target data (ADR-0023) | `targets/ubuntu-26.04/commands.toml:5` (added after) |
| New required `Policy` field, decoded and validated | `src/nl_shell/gate/rules.py:80`, `:218`, `:226`, `:238` |
| `_Assessment` gets its policy fields by name; `*policy` would pass the new one too | `src/nl_shell/gate/rules.py:766` |
| `_written_names`, `writes_variable` | `src/nl_shell/gate/parse.py:275` (added after) |
| `assess_text` adds the `OPAQUE` floor, then assesses the text as before | `src/nl_shell/gate/__init__.py:193` |
| Spec §4.1, threat model, architecture §8.3, each with the residual gap | `v1.md:164`, `threat_model.md:243`, `08-crosscutting-concepts.md:73` |
| Acceptance cases; three bad-`loader_variables` cases in `test_decision_c` | `tests/test_gate_bash_command_string.py:155`, `tests/test_gate_commands.py:432`, `:458` |

The floor is raised in `assess_text` because that runs only once `literal_command` has accepted a
launcher (`rules.py:619-642`). It covers both launch forms and every nesting level, and the nested
assessment still runs, so nested rejections survive. The fact is not handed inward as `moves_cwd`
is: `env -i` does clear the variable for the nested Bash, and the outer floor is already in the
shared tally.

## Ruled out

- **Decline the launcher** (about 1 line at `rules.py:767-773`): loses the nested `SUDO_PROMPT`
  rejection and parse reason, which the brief forbids.
- **Check `layer.assignments` only** (about 50 fewer lines in `parse.py`): misses `export NAME`,
  `read`, `printf -v` and `getopts`, which publish no assignment record.
- **Skip `read` option values without the non-literal case** (2 fewer lines): opens the
  `read -p $p -p NAME x` hole above.
- **Call bashwalker's own `_destinations`** (`core.py:4027`): private to the pinned walker, and it
  does not cover `export` or `declare`.

## For sign-off

- **Partial fix.** Loader variables exported by an earlier line or inherited by the session stay
  invisible (#192). The PR text must say so. Publish writes `Fixes #295`, so decide first where
  that remainder is tracked.
- **Not covered:** `wait -p`, `mapfile` and bare `readonly NAME` (the brief allows either).
  `wait -p` does write a value. `compgen -W '${LD_PRELOAD:=/x}'`, found by the iteration 1
  adversary, is also still open: the walker does not see it, and that finding is held for you.
  The spec and threat model say only the listed forms are looked for.
- **Still over-blocks:** a one-command prefix (`LD_PRELOAD=/x true; L -c 'true'`),
  `declare +x NAME` and plain `declare NAME`. The brief counts any such assignment record or
  operand.

## Evidence

- `engine/scripts/run-verify.sh` on this patch: C4 PASS. 841 tests ran; 113 fail with the
  production hunks reverted, none with them applied.
- Differential check (a throwaway script, not shipped): 12,562 generated `read`, `declare`,
  `typeset`, `export`, `printf` and `getopts` commands, run in real bash with a harmless name and
  compared with the gate (typed, `-c` form). In 3,935 the child saw a new value or a new export,
  and all of them keep the floor.
- `engine/scripts/run-suite.sh`: 2490 passed, 2 skipped, **5 failed**, so T3 was red here. All five
  are in `test_teacher_client.py` and `test_teacher_endpoint.py`, with `PermissionError` on
  sockets, which this builder's sandbox blocks. Check's own T3 run has to confirm the suite.
- `gitleaks` on the patch, `git diff --check` and the host docs checks: clean. The repo configures
  no formatter. Its pre-commit hooks are only the secret guard; the hooks themselves were not run.

## Refuting the test

- **(a) Genuine red? Yes.** With production reverted, 104 loader-variable cases, 2 nested-launch
  cases, 4 nested-result cases and 3 policy-field cases fail, none on an import error.
  `test_other_input_keeps_established_launch` is green on base by design and pins against
  over-blocking. Six of its eight new rows give a different class under iteration 1's code, so
  they catch the rejected behaviour. The `<<< 'true &&'` check is preservation only; its test is
  red through the `SUDO_PROMPT` assertion.
- **(b) Production path? Yes.** Every case calls the public `gate.classify` with the shipped
  `ubuntu-26.04` policy and the real walker. Nothing is mocked.
- **(c) Fixture includes the fault? Yes.** Each red input holds the loader write and the launcher
  in one command. The gate only classifies text, so no library is actually loaded.
