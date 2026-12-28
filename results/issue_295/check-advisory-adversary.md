# Adversarial review: issue 295

**Result:** I found no input in the brief's writer forms that bypasses the new floor. One over-block remains. It is low severity and errs on the safe side.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/parse.py:337-339`: a display-only `read` prompt still raises the class when an earlier option value is a **quoted** expansion.
  - **Failing case:** `read -t "$t" -p 'LD_PRELOAD? ' answer; L -c 'true'`, and the same with `L <<< 'true'`. The base gives `mutating`. The patch gives `destructive` with `OPAQUE`, for both forms and both origins (I ran both trees).
  - **Why it is wrong:** `"$t"` always yields exactly one word, so it cannot vanish and shift the operands. In real bash 5.3, `t=1; read -t "$t" -p LD_X -n1 answer` writes only `answer`.
  - **Unwarranted claim:** the branch treats every non-literal value as one that may disappear. Spec §4.1 (`docs/design/specs/policy-gate/v1.md:186-188`) justifies this with "the gate cannot tell which word bash takes", which is not true for a quoted scalar.
  - **Possible fix:** the pinned walker publishes `Word.parts[].quoting`, so quoted and unquoted values can be told apart without re-lexing. `"$@"` and `"${a[@]}"` must stay conservative, because they can yield no word.
  - **Test gap:** `tests/test_gate_bash_command_string.py:182-184` covers `"$p"` only with a real loader destination, and `$p` only unquoted. No case pins the quoted, display-only form.
  - **Severity:** P3. It is the same class as the round 1 finding (a prompt counted as a destination), but narrower. The only cost is a stronger confirmation, so a follow-up issue would also settle it.

## Attempted to refute, could not

- **Red→green evidence.** I reproduced it with bashwalker 0.2.1.
  - The patched tree gives 889 passed, 1 skipped.
  - The new tests on the base sources give 129 failures, the same number as `gate-logs/C4-verify.log`: 126 in the launcher tests and 3 in the policy-schema tests.
  - The tests call the public `classify`, with no mocks. The preservation cases are correctly not part of the red.
- **Operand parser against real bash** (`src/nl_shell/gate/parse.py:291-360`). I generated 7,314 `printf`, `read`, `declare`/`typeset`, `export` and `getopts` commands. For each I compared the parser's answer with whether bash 5.3 changed or exported the variable.
  - The only 29 differences were `export -n` forms. They remove the variable from the child's environment, so they are safe.
  - The run covered repeated `-v`, format reuse, `*` widths, `%n` modifiers, time formats and invalid conversions.
- **Other ways to write the variable** (about 90 hand-written inputs).
  - Arithmetic, `let`, brace and glob names, namerefs, `trap`, `alias`, `hash -p`, `exec {LD_…}>` and `getopts $e a LD_PRELOAD` all keep `OPAQUE`.
  - `builtin --`, `command command`, `time`, pipelines, loops and command substitutions are seen through.
  - `wait -p LD_PRELOAD` is not caught, but the brief explicitly leaves it unpinned.
- **Nested results** (`src/nl_shell/gate/__init__.py:195-200`). The floor is added and the nested text is still assessed, so the nested rejection and parse reasons survive.

## Not a new finding

- `docs/design/specs/policy-gate/v1.md:193-198`: a loader variable exported by an earlier command line, or inherited by the session, is still invisible. The brief scopes this out, and the spec, architecture and threat model all say so. The brief already leaves the `Fixes #295` tracking question to sign-off.

<!-- pdca:leaf-complete -->
