Attacker-reachable inputs touched: model-proposed command text, including commands steered by untrusted file contents, names, output, or session state; scripts within proposed commands that the gate assesses in full.

- No finding. These inputs reach `src/nl_shell/gate/__init__.py:238-246`; the change only adds rejection for the two named bashwalker findings and leaves the existing class floor in place. Checked nested launcher scripts and both origins against `tests/test_policy_gate.py:342-458` and the C4 red/green gate evidence; the tests include hidden `sudo` and fd 3 commands, plus unchanged cases.

<!-- pdca:leaf-complete -->
