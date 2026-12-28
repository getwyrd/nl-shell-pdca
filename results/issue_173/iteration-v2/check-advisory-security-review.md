Attacker-reachable inputs touched: `~/.bashrc` session state, specifically disabled builtins and the baseline `B`/`F` snapshot records.

Checked the startup check at `src/nl_shell/session.py:829` and `src/nl_shell/session.py:1496` against disabled hook builtins, including `enable` and `compgen`, and the hostile-state tests; the check degrades before commands are accepted. No finding.

<!-- pdca:leaf-complete -->
