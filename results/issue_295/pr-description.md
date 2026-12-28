## Summary

**User impact:** A command that changes how programs load their libraries, and then starts a clean Bash, could be approved with a simple `y`. Code that nl-shell never looked at could run as part of that command. The shipped CLI only assesses commands and does not run them yet, so nobody is exposed to execution today.

This PR makes such commands require the stronger confirmation used for destructive ones (typing the operand or `yes`). It is a **partial fix**: it only covers changes visible in the command being assessed, not ones made earlier in the session.

Reported in [#295](https://github.com/getwyrd/nl-shell/issues/295).

## What to look at

The gate normally reads the script handed to a clean launcher and rates the command by what that script does. The launcher's first program, `env`, still starts with the current shell's environment. So the question is whether this input writes or exports a variable the dynamic loader reads.

To try it, classify this text (nothing is executed) with target `ubuntu-26.04`:

```
export LD_LIBRARY_PATH=/x; /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'true'
```

Before: `session-altering`. After: `destructive`, with the reason `runs code the gate cannot read`. It is not rejected in either case.

Most of the review effort belongs in the new helpers that decide which words Bash writes to (`export`, `declare`, `read`, `printf`, `getopts`).

Known limits, beyond the earlier-session case:

- **Missed:** `read -p $prompt`, where an unquoted value splits into the prompt and a variable name.
- **Missed:** `compgen -W '${LD_PRELOAD:=/x}'`.
- **Stricter than needed:** a `read` prompt naming a loader variable after a quoted option value, such as `read -t "$t" -p 'LD_PRELOAD? ' answer`.
- **Stricter than needed:** `printf '%b%n' 'x\c' LD_PRELOAD`, where Bash stops before writing.
- **Stricter than needed:** plain `declare LD_PRELOAD`, and a one-command prefix such as `LD_PRELOAD=/x true; …`.

## Root cause

`env -i` clears the environment only for the Bash it starts. The launcher precondition looked at the launching command's own prefix assignments, redirects and function context, not at what the rest of the input does to loader variables.

## Fix

- `targets/ubuntu-26.04/commands.toml` names the loader variables (`LD_*`, `GLIBC_TUNABLES`); `rules.py` validates the new required field.
- `parse.writes_variable` checks the assignments the walker reports, plus literal operand names of `export`, `declare`/`typeset`, `read`, `printf` (`-v`, `%n`) and `getopts`, which produce no assignment record.
- When it matches, the gate adds the unreadable-code floor and still assesses the script, so nested rejections and parse reasons survive.
- Policy-gate spec v1 §4.1, architecture §8.3 and the threat model describe the condition and the remaining gap.

The inherited-environment part remains for the live session snapshot (#192). That work has to apply to the launch decision itself, because a launcher is never `read-only`.

## Verification

- **Claim:** writing or exporting a loader variable keeps the floor, for typed and proposed input and for both `-c` and here-string launches.
  - **Checked:** `src/nl_shell/gate/__init__.py:195-200`, `src/nl_shell/gate/parse.py:351-360`.
  - **Test:** `test_loader_variable_leaves_launch_unestablished` and `test_nested_loader_variable_leaves_launch_unestablished` in `tests/test_gate_bash_command_string.py`.
- **Claim:** the nested script's own rejections and parse results are not lost.
  - **Checked:** `src/nl_shell/gate/__init__.py:197-200`.
  - **Test:** `test_loader_floor_keeps_nested_results`.
- **Claim:** ordinary input, and listed cases where a loader name is only data, keep their previous verdict.
  - **Checked:** `src/nl_shell/gate/parse.py:291-348`.
  - **Test:** `test_other_input_keeps_established_launch` (passes before and after).
- **Claim:** a missing or invalid variable list is refused.
  - **Checked:** `src/nl_shell/gate/rules.py:228-232`.
  - **Test:** `test_decision_c` in `tests/test_gate_commands.py`.
- **Red to green:** the two changed test files give 129 failures without the production change and 889 passes (1 skipped) with it. The full suite passes with 2,543 tests and 2 skipped.

Fixes #295
