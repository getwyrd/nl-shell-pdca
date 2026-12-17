# Adversarial review: gate-classify-literal-bash-command-string (#284 / issue_291)

**Bottom line:** I could not break the fix itself. I found one test gap that could let a real bypass back in, and one note on how the confirm prompt reads.

## Evidence I re-ran

- I installed the pinned `bashwalker==0.2.1` into a local venv and ran `tests/test_gate_bash_command_string.py` and `tests/test_policy_gate.py` against `$PDCA_TARGET`: **236 passed**.
- The red run in `gate-logs/C4-verify.log` (17 of 236 failed on the base) checks out:
  - The failures are real behaviour changes seen through the public `nl_shell.gate.classify`: `destructive` versus `mutating`, missing parse reasons, and a missing decision C on sibling exhaustion.
  - The tests call the production path. The only monkeypatch is an observing wrapper around `gate.parse.walk`, which still calls the real walker.
  - None of the tests is circular or re-implements production logic.

## Attempts to break it (none succeeded)

- **Operand-text fidelity.** I compared the text the gate passes to the nested walk against the operand Bash actually receives, over 15 quoting forms: `\<newline>` inside double quotes, `\$(…)`, `` \` ``, mixed `'a'"b"`, `\\`, `"\x"`, `$'…'`, `$"…"`, `${x-…}`, and backslash-escaped words.
  - Every literal case matched exactly.
  - Every non-literal case fell back to the opaque floor (`rules.py:457-465`).
- **Syntax errors after earlier commands.** `bash -c` runs line 1 before it hits a syntax error on line 2. I checked whether the walker drops commands that come before the error.
  - Inputs: `rm -rf ~\n)`, `rm -rf ~; )`, `rm -rf ~ &&` and `fi\nrm -rf ~`.
  - All of them keep `recursive removal` and give `destructive`, matching the direct input.
- **Reaching code that the nested shell stores or loads.**
  - `trap` forms all keep `runs code the gate cannot read` (`rules.py:543`): `builtin`, `command`, `command --`, `\trap`, `'trap'`, `tr''ap`, `exec`, `time`, and `trap` inside a function, subshell, brace group, `if` or `for`, with EXIT, ERR, DEBUG or RETURN.
  - So do `PROMPT_COMMAND`, `PS4` with `set -x`, `declare -n` to PS4, `BASH_ENV`, `ENV`, `enable -f`, `hash -p`, `shopt -s expand_aliases` with `alias`, `coproc` and `mapfile -C`.
- **Losing the outer context.** Each of these stays opaque or keeps the outer class:
  - `sudo` launcher, and launchers behind `nice` or `env`;
  - stdin from `< /dev/null`, `<<<` or a pipe;
  - a trailing `&`, a prefix assignment, `-O extglob`, or a positional argument;
  - an extra `PATH=.` inside `env -i`, `--debug` in place of `-i`, and `/usr/bin/sh` or `/usr/bin/rbash`.
- **Bash's default PATH after `env -i`.** On this Ubuntu 26.04.1 host, `bash 5.3.9` gives `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin`. It has no `.`, so command lookup in the clean shell cannot reach the cwd.
- **Budgets.**
  - `Limits(max_work=0)` refuses the first node (bashwalker `core.py:1560`), so a fully used allowance cannot turn into "no limit".
  - On a realistic input under 8 KiB without wrapper chains, the shared 32,768 command allowance stays well below the ceiling, so ordinary sibling scripts should not hit the new decision C.

## Mutation testing

I mutated a scratch copy in my cwd and re-ran both test files.

- **Caught (7):** removing any of these makes the tests fail:
  - the stored-code check;
  - the assignment check, the stdin check, and the literal-operand check;
  - an exact match on only the first two words of the env prefix;
  - per-walk allowance (no sharing);
  - a fresh command allowance for each nested call;
  - dropping the child's rejection;
  - forcing the nested origin to `typed`.
- **Survived but harmless (5):** each is redundant given the exact prefix match.
  - `kind == "command"`: declaration and unset invocations cannot start with `/usr/bin/env`.
  - `len(words) == len(prefix)`: lists of different lengths already compare unequal.
  - Both `not unknown` checks.
  - The `not clean_environment` chain check: nesting `env -i` again is semantically the same.
- **Survived and matters (1):** the next finding.

## Findings

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/__init__.py:193`: no test covers the nested guard `if nested and feature not in {"syntax error", "missing token"}: raise_to("destructive", OPAQUE)`.
  - I replaced it with `if False:` in a scratch copy, and all 236 tests in both files still passed.
  - It is the only thing keeping some nested inputs at the opaque floor. Example: with the guard removed, `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'hash -p ./evil ls; ls'` drops from `destructive` / "runs code the gate cannot read" to typed `session-altering`, `rejected=False`. That command runs `./evil` from the cwd, and the prompt would ask only for a plain `y`.
  - Fix: add the `hash -p ./evil ls; ls` operand to `test_unproven_context_stays_opaque` (`tests/test_gate_bash_command_string.py:99`), or a similar feature-only case such as `enable -f ./x.so cat; cat x`.
- NEEDS-HUMAN [human] — `src/nl_shell/confirm.py:114` together with `tests/test_gate_bash_command_string.py:53`: matching the direct input makes nested session builtins report `session-altering`. The confirm prompt then shows "This changes the shell session: later commands may be classed differently." That is false for a child `bash -c`, which cannot change the user's session.
  - Example: the clean launcher with `-c 'export PATH=.; ls'` gives `session-altering`. It used to be `destructive` / opaque.
  - This is not a safety regression: `session-altering` ranks equal to `mutating`, and the brief asks for the direct-input result.
  - Decision needed: is the misleading warning acceptable, or should nested results map `session-altering` to `mutating`? That is a spec and UX choice, not a builder fix.

## Reviewer claims I checked

- I found no unwarranted claim in `check-gates.json`.
- C4 "red without the fix (17 of 236 failed), green with it" is supported by the log and by my re-run.
- T3 includes the existing budget regression (`tests/test_policy_gate.py`), and it passes.

<!-- pdca:leaf-complete -->
