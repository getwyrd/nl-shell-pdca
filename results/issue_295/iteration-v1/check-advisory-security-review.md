Attacker-reachable inputs — model-proposed shell text, including nested Bash scripts and writes to loader environment variables in the same input. Trusted typed commands use the same classification path.

No findings in this diff. I checked how assignment records and literal builtin operands reach the loader check (`src/nl_shell/gate/parse.py:281`) and how the destructive floor is added while preserving nested classes and rejections (`src/nl_shell/gate/__init__.py:195`). Missing or malformed loader-variable policy fails closed (`src/nl_shell/gate/rules.py:217`).

The regression tests submit loader writes through the public classifier for both origins and both launcher forms. They cover nested writes and preservation of independent rejections (`tests/test_gate_bash_command_string.py:189`, `tests/test_gate_bash_command_string.py:197`, `tests/test_gate_bash_command_string.py:206`). The frozen C4 log records 85 failures with the fix reverted and 781 passes with it applied. I verified the wrapped and attached builtin operand forms in Bash 5.3 with an ordinary exported variable. The inherited loader environment remains tracked under #192 (`.oss-scanner/threat_model.md:248`).

<!-- pdca:leaf-complete -->
