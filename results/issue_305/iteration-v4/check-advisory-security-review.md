Attacker-reachable inputs touched — model-proposed command text and argv, nested shell text and stdin feeds, file and directory names used in redirects or wrapper options, and environment and shell state that affect command lookup.

- NEEDS-HUMAN [impl] — **High** `src/nl_shell/gate/rules.py:766` and `targets/ubuntu-26.04/commands.toml:203`. Whoever steers a proposal can supply service settings through `systemd-run --property`. The new stdin proof clears trust in the child’s program name for loader settings passed through `--setenv`, while `--property` has no corresponding effect. A service `Environment` property can change what code the child loads. In a mode that forwards stdin, the gate can still use the child’s name to clear the inherited feed, losing the §5 hard refusal. Add a classifier-only parity test beside `tests/test_gate_bash_stdin.py:408` that supplies the same inert loader setting through a service property and expects `forbidden stdin feed` for both origins.

Checked redirect order, unknown stdin, pipes and here-feeds, nested launchers, forwarding and split strings, and wrapper argv boundaries. The frozen C4 log records 521 tests passing with the fix and 256 failures with it reverted. The frozen T3 log records 7,321 passed and 2 skipped. The finding is based on the policy and code paths in the reviewed source.

<!-- pdca:leaf-complete -->
