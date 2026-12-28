Attacker-reachable inputs touched: model-proposed command text, including scripts the gate fully assesses from a clean launcher.

No findings. At `src/nl_shell/gate/__init__.py:238-246`, the two named bashwalker findings now reject typed input as well as proposals; rejection retains a `mutating` floor. Checked nested backticks, unquoted here-document bodies, clean-launcher `-c` and literal-stdin scripts, and unchanged partial-evidence cases. The patch's tests cover both origins and hostile examples; C4 reports 20 new cases red before the fix and all 512 passing with it.

<!-- pdca:leaf-complete -->
