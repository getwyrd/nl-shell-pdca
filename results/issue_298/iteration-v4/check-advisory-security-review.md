Attacker-reachable inputs this diff touches include model-proposed command text and stdin redirections, values from shell variables and session state, and file names and command output passed as arguments by `find` and `xargs`.

- No finding. Checked the split decoder and resulting command boundary in `src/nl_shell/gate/uutils_env.py:87` and `src/nl_shell/gate/rules.py:765`. The tests cover runtime values in option operands and assignments, tilde expansion, inherited loader variables, and preservation of the unreadable-code floor in both origins (`tests/test_gate_env_split.py:141`, `tests/test_gate_env_split.py:177`, `tests/test_gate_env_split.py:470`).
- Checked that decoded commands retain elevation refusals and stdin restrictions, and that nested Bash shares the root assessment budgets (`tests/test_gate_env_split.py:311`, `tests/test_gate_env_split.py:324`, `tests/test_gate_env_split.py:495`). Harmless argv probes on uutils 0.10.0 agreed with the decoder on the quote, comment, and continuation boundaries sampled. Frozen C4 and T3 logs record 331 targeted tests passed and 5,842 suite tests passed with 2 skipped.

<!-- pdca:leaf-complete -->
