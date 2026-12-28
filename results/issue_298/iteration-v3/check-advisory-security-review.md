Attacker-reachable inputs touched — model-proposed `env` options, split strings and trailing arguments, including runtime values from shell variables that repository tooling can set.

- NEEDS-HUMAN [impl] — **High**, `src/nl_shell/gate/uutils_env.py:147` and `src/nl_shell/gate/rules.py:1094`. The split pass copies the remaining arguments once it sees an original operand. A decoded option can consume that operand as its value, so the final option parser is still active in the copied arguments. It then treats a shell expansion as exactly one required option value. A model can supply the command text and repository tooling can set the expanded variable. Bash can supply zero or multiple arguments there, changing which command runs. The patch drops the unreadable-code floor in this case, so a destructive or privileged step can escape its required classification.

  An inert regression case is `/usr/bin/env -i -S '-u' X -u $Y /usr/bin/printf --version`. Bash with uutils 0.10.0 printed the `env` version with `Y` unset and the `printf` version with `Y=X`. The pinned classifier returned `mutating`, unrejected, in both origins. The opaque fallback returned `destructive` with `runs code the gate cannot read`. The runtime-value cases at `tests/test_gate_env_split.py:180` miss expansions consumed as option values after the split pass stops. Assert that this case retains the unreadable-code floor in both origins.

The existing tests cover decoded sudo stdin and prompt-variable refusals, literal Bash stdin, forwarding exclusions, loader floors and shared budgets. The frozen C4 and T3 gates passed.

<!-- pdca:leaf-complete -->
