Attacker-reachable inputs: model-proposed command text, stdin feeds, file and path names, and shell-variable expansions in command arguments.

- No security finding. Checked shell-opener option parsing, unknown arguments, visible commands, inherited feeds, and nested assessment in `src/nl_shell/gate/rules.py:1169` and `src/nl_shell/gate/__init__.py:298`. The patch's tests exercise hostile inputs for both typed and proposal origins; frozen C4 reports 857 passed and T3 reports 9,320 passed.
- NEEDS-HUMAN [human] — Independent classifier reproduction was unavailable because this sandbox lacks `bashwalker`; no additional finding was confirmed. The frozen gate logs provide the available runtime evidence.

<!-- pdca:leaf-complete -->
