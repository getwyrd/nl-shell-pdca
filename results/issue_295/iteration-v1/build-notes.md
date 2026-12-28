# Build notes: issue 295

Line numbers are on base `931247c` unless marked "patched".

## What changed

| Change | Base location |
|---|---|
| `loader_variables = ["GLIBC_TUNABLES", "LD_*"]`: the reviewed names, target data (ADR-0023) | `targets/ubuntu-26.04/commands.toml:4` (added after) |
| New required field in `Policy`; decoded and validated (non-empty, a name with an optional trailing `*`) | `src/nl_shell/gate/rules.py:76-80`, `:218`, `:238` |
| `_Assessment` now gets its four policy fields by name, because `*policy` would pass the new field too | `src/nl_shell/gate/rules.py:766` |
| `writes_variable` / `_written_names`: does the input write or export a matching name | `src/nl_shell/gate/parse.py:276` (added before `_unplaced_targets`) |
| `assess_text` adds the `OPAQUE` floor when it does, then assesses the text as before | `src/nl_shell/gate/__init__.py:193` |
| Spec §4.1, threat model, architecture §8.3, each with the residual gap | `v1.md:164`, `threat_model.md:243`, `08-crosscutting-concepts.md:72` |
| Acceptance cases; three bad-`loader_variables` cases in `test_decision_c` | `tests/test_gate_bash_command_string.py:155`, `tests/test_gate_commands.py:432`, `:458` |

## Why here

`assess_text` runs only once `literal_command` has accepted a launcher (`rules.py:619-642`).
Raising the floor there covers both launch forms and every nesting level, since each nested
text computes the fact from its own layer. The nested assessment still runs, so nested
rejections and raises survive. The tally only rises, so nothing is lowered.

The fact is not handed inward as `moves_cwd` is: `env -i` really does clear the variable for
the nested Bash, and the outer floor is already in the shared tally.

## Ruled out

- **Decline the launcher** (add a condition at `rules.py:767-773`, about 1 line). It loses the
  nested `SUDO_PROMPT` rejection and the nested parse reason, which the brief forbids.
- **Check `layer.assignments` only** (about 25 fewer lines in `parse.py`). It misses
  `export NAME`, `read`, `printf -v` and `getopts`, which publish no assignment record.

## Judgement calls for sign-off

- A prefix assignment on another command (`LD_PRELOAD=/x true; L -c 'true'`) also gets the
  floor. The brief says any assignment record with such a name counts.
- For `export`, `declare`, `typeset` and `read`, every literal operand is compared, including
  option values and display or un-export forms (`read -p LD_PRELOAD x`, `declare -p LD_PRELOAD`,
  `export -n LD_PRELOAD`). These over-block and never under-block.
- `wait -p`, `mapfile` and bare `readonly NAME` are not covered (the brief allows either).
  `wait -p LD_PRELOAD` does write a value, so a follow-up could add it.
- **Partial fix.** Loader variables exported by an earlier line or inherited by the session are
  still invisible (#192). The PR text must say so, and publish writes `Fixes #295`, so decide
  first where that remainder is tracked.

## Evidence

- `engine/scripts/run-verify.sh`: C4 PASS. 781 tests across the two changed files; 85 fail with
  the production hunks reverted, all pass with them.
- `engine/scripts/run-suite.sh`: 2430 passed, 2 skipped, **5 failed**, so T3 was red here. The five
  are in `test_teacher_client.py` and `test_teacher_endpoint.py`, with `PermissionError` on
  socket creation in this builder's sandbox. The same five fail on the clean base in the same
  sandbox. Check's own T3 run, outside it, has to confirm the suite is green.
- `gitleaks` on the patch: no leaks. `git diff --check`: clean. The repo configures no formatter;
  its pre-commit hooks are the secret guard only. The hooks themselves were not run.

## Refuting the test

- **(a) Genuine red? Yes.** With production reverted: all 76 loader-variable cases, both
  nested-launch cases, all 4 nested-result cases and the 3 policy-field cases fail.
  `test_other_input_keeps_established_launch` is green both ways by design; it pins against
  over-blocking. The `<<< 'true &&'` check is preservation only; its test is red through the
  `SUDO_PROMPT` assertion.
- **(b) Production path? Yes.** Every case calls the public `gate.classify` with the shipped
  `ubuntu-26.04` policy and the real walker. Nothing is mocked.
- **(c) Fixture includes the fault? Yes.** Each red input holds the loader write and the launcher
  in one command. The gate only classifies text, so no library is actually loaded.
