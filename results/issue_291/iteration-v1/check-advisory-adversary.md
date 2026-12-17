# Adversarial review — issue #291 (gate-classify-literal-bash-command-string)

**Verdict: I tried to refute this fix and could not.** None of the findings below block accept. The two observations are advisory only.

## Evidence (C4 / T3)

- I re-ran the bundle tests on the patched `$PDCA_TARGET` using the harness `.venv` (`bashwalker==0.2.1`). Result: `232 passed`, which matches `gate-logs/C4-verify.log`.
- The red leg in the log fails 23 tests, all in `tests/test_gate_bash_command_string.py`. They fail on the production assertion `('destructive', False) == ('mutating', False)` and on missing decision C. The legacy `tests/test_policy_gate.py` edits do not cause any of these failures.
- Every test calls the public `nl_shell.gate.classify`. There is no mirrored re-implementation.
- The walker test (`tests/test_gate_bash_command_string.py:599-625`) wraps the real `parse.walk`. It checks two things:
  - Each nested walk's `max_work` equals the previous limit minus the previous walk's `work`.
  - The second nested walk raises.
- **Possible tautology I checked and ruled out.** `test_unproven_context_stays_opaque` would also pass on the base, but it is a guard, not the red proof.
- **Zero-budget edge.** At `src/nl_shell/gate/parse.py:226`, `remaining` can reach exactly 0. bashwalker's check (`core.py:1560`, `self.work > max_work`) then refuses on the first node, so a zero budget does not mean unlimited. This fails closed.

## Refutation attempts (all failed)

I probed about 75 inputs for both origins. In none of them does the nested launcher come out laxer than the same text run directly.

- **Prefix spoofing** (`src/nl_shell/gate/rules.py:450`, `:553`): reordered `--norc --noprofile`, `--debug` in place of `-i`, extra `FOO=bar` or `--` in the env argv, `-O extglob`, trailing positional args, `/usr/bin/rbash`, and `$'true'` as the operand. All of these stay `destructive` with `runs code the gate cannot read`, because both lists are compared exactly and by length.
- **Execution context**: piped stdin, `< /dev/null`, a here-string, a background `&`, `time`, `nice`, `sudo -u nobody`, and `BASH_ENV=… launcher`. All stay opaque. `launcher_position` reaches the inner command only through plain `sudo` (`rules.py:556`).
- **Bash's real PATH on this host**: I checked the default PATH and expand_aliases under the clean launcher (Ubuntu 26.04, bash 5.3.9):
  - `env -i … bash --noprofile --norc -c 'echo $PATH'` prints `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin`. There is no `.`, so cwd hijacking of an allowlisted name is not possible.
  - `expand_aliases` is off.
- **Stored or deferred code inside the operand**: `trap` (also via `builtin`, `command`, `\trap`, a quoted name, `--`, inside a function, inside `if`, inside `$(…)`), `alias … ; ls`, `eval`, `source`/`.`, `complete -C`, `mapfile -C`, `PROMPT_COMMAND`, `enable -f`, `hash -p`, `x=rm; $x`, `read x; $x`.
  - Each result is at least as strict as the direct form.
  - Every class or rejection difference I found goes toward stricter.
  - The `sudo` + launcher forms are also at least as strict as `sudo <text>`. For example, a proposal of `sudo L -c 'trap … EXIT'` is rejected.
- **Composition** (`rules.py:455`): the nested `cls` and `rejected` are re-added once per nested reason. A nested reasons list is never empty: `_assess` always appends at least `no simple command to class`, and `-c ''` confirms this. So a class or rejection cannot be lost by looping over zero reasons. `_Assessment` starts at `mutating`, so a nested verdict cannot lower the launcher's floor.
- **Recursion and budgets**: deep launcher nesting is bounded by the shared 4,096 walker allowance and the 8 KiB input limit. Even a `RecursionError` would fall into the `except Exception` decision C at `src/nl_shell/gate/__init__.py:146-149`. The only other `shell_layer` caller is `src/nl_shell/confirm.py:91`, which counts invocations and calls without a budget. That is unchanged and is not a gate verdict.

## Non-blocking observations (no rebuild requested)

- `src/nl_shell/gate/rules.py:446` checks `words` (any argument), not an actual stored-code operand. As a result, listing forms inside an operand are floored to `destructive` with `runs code the gate cannot read`:
  - `L -c 'trap -p'` gives `destructive`, while direct `trap -p` gives `session-altering`.
  - `-p` is an option, not stored code, so this is broader than the spec text ("Stored-code operands … retain the unreadable-code floor").
  - It only ever over-classifies, never under-classifies, so it is not a safety defect. It is a precision nit for a later change.
- `src/nl_shell/confirm.py:91` counts only outer invocations. For example, `L -c 'rm -r a; rm -r b'` is shown as "destructive (1 command)". This display was the same before the patch, when the launcher was opaque, and the class is correct. It is a UX detail outside this diff's scope.

No NEEDS-HUMAN items. I could not find a concrete input that breaks the fix, a red→green that passes for the wrong reason, or an unwarranted claim in `check-gates.json` or `brief.md`.

<!-- pdca:leaf-complete -->
