# Adversarial review: issue 295

**Result: attempted to refute the evidence, the fix and the verdict; could not.** No NEEDS-HUMAN findings. Paths are relative to `$PDCA_TARGET`.

## Evidence

- **Red→green reproduced.** `tests/test_gate_bash_command_string.py` on a copy of the pre-fix tree: 110 failed, 122 passed. That file plus `tests/test_gate_commands.py` on the patched tree: 841 passed, 1 skipped. The cases call the public `classify`, with nothing mocked (`tests/test_gate_bash_command_string.py:197`).
- **The "113 red" count is slightly generous.** Three of the 113 are `test_decision_c` rows that fail pre-fix on the fixture's own assertion that the new policy line exists (`tests/test_gate_commands.py:464`). They show nothing about the defect. The other 110 do.
- **The tests can fail.** I mutated a copy of `src/nl_shell/gate/parse.py`. Dropping assignment records (`:332`), the `getopts` name (`:298`), the `-a`/`-v` destination (`:317`), the non-literal option value branch (`:313`) or the `read` option-value skip (`:279`) each turned 4 to 16 cases red. The last one is the iteration 1 finding, so it is now pinned.
- **One mutation survives.** Removing `a` from the `read` value letters (`src/nl_shell/gate/parse.py:279`) leaves the test file green. `read -a LD_PRELOAD` is currently `destructive`, and the brief says not to pin that form, so no change is asked for.

## Fix: attempted bypasses

- **Shifted operands** (`src/nl_shell/gate/parse.py:295-323`): real bash 5.3 does write the variable for `getopts $e a NAME`, `printf $e -v NAME x`, `printf "$f" NAME` (with `%n` in `$f`) and `printf -v $e NAME x` when `$e` is empty. All keep the floor, through the walker's untrusted result.
- **Other spellings and contexts:** brace expansion, globs, backslash-quoted names, `export "GLIBC_TUNABLES=$x"`, `builtin builtin export`, `command -p --`, functions, `local -x`, `select`, arithmetic writes, and launchers inside command substitution, process substitution, subshells and pipelines all keep the floor.
- **Descriptor variables:** `true {LD_LIBRARY_PATH}>/dev/null; L -c 'true'` has no unreadable-code reason, although bash does store the descriptor number in the variable. Rule 4 rejects it for typed input too, so it cannot run. Not one of the brief's writer forms.
- **Forms without the floor:** `wait -p`, `mapfile` and `unset` are ones the brief says not to pin. `compgen -V LD_PRELOAD` turns the variable into an array, which bash did not pass to the child.

## Verdict: remaining imprecision, no action requested

- **A display-only `printf` argument can still raise the class.** `printf '%s%n\n' LD_PRELOAD count; L -c 'true'` is `destructive`, although bash writes only `count` (`src/nl_shell/gate/parse.py:321-323`). This resembles the iteration 1 `read -p` finding, but needs a `%n` format, errs towards the floor, and is stated in the spec (`docs/design/specs/policy-gate/v1.md:175`).
- **The fix remains partial, as the brief intends.** Loader variables inherited or exported by an earlier command line are not seen. The spec, the architecture chapter and the threat model all say so and point to #192.

<!-- pdca:leaf-complete -->
