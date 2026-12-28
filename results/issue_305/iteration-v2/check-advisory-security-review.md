Attacker-reachable input: model-proposed command text, including nested scripts, stdin redirections, and wrapper arguments.

- No security finding. A steered model controls the command text that reaches `src/nl_shell/gate/__init__.py:255`. Checked how the gate carries an established feed into nested commands and rejects a feed to an elevating command at `src/nl_shell/gate/rules.py:473`, `src/nl_shell/gate/rules.py:863`, and `src/nl_shell/gate/rules.py:1187`. The public classifier tests cover both proposal and typed origins, including nested launchers, forwarding scripts, split strings, replaced stdin, and prior rejection reasons (`tests/test_gate_bash_stdin.py:267`, `tests/test_gate_bash_stdin.py:292`, `tests/test_gate_bash_stdin.py:319`, `tests/test_gate_bash_stdin.py:381`). The frozen C4 run recorded 64 failures with the fix reverted and all 243 tests passing with it applied.

<!-- pdca:leaf-complete -->
