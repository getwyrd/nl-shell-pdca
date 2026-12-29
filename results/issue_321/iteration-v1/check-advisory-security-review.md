Attacker-reachable inputs touched: model-proposed command text, including clean Bash launcher scripts; untrusted file or command output can steer those proposals. The same gate path also handles user-typed command text.

- No finding: checked the bashwalker 0.3.0 pin (`pyproject.toml:20`) and the four typed-input rejection findings (`src/nl_shell/gate/__init__.py:75`, `src/nl_shell/gate/__init__.py:240`) against hidden command substitutions, lone-dollar forms, and nested launcher scripts. The patch tests both origins with concrete hostile strings such as `echo ${x#$(sudo id)}` and `<<<$ sudo true` (`tests/test_policy_gate.py:518`); frozen C4 and T3 gate evidence passes.

<!-- pdca:leaf-complete -->
