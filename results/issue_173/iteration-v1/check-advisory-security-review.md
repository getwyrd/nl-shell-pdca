Attacker-reachable inputs touched: `~/.bashrc` session state, specifically disabled builtins and the resulting baseline `B` and `F` snapshot records.

- No finding. At `src/nl_shell/session.py:829` and `src/nl_shell/session.py:1496`, checked hostile `enable -n` startup state, malformed `B` records, and missing `__nls_snap` in `F`; each degrades the session before a command runs. The patch's real-bash tests cover the four hostile state changes, refusal without a PTY write, and healthy controls; C4 reports red before the fix and green after it.

<!-- pdca:leaf-complete -->
