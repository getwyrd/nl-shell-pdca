Attacker-reachable inputs touched: model-proposed command passed to `Session.run`; file contents read through `tiocsti_path` (the production path is a kernel setting).

No finding. Checked that a failed or missing TIOCSTI setting returns before PTY creation (`src/nl_shell/session.py:728-732`), that a proposed command cannot reach a PTY on a refused session (`src/nl_shell/session.py:948-950`), and that restart repeats the check after ending the old process (`src/nl_shell/session.py:692-695`). The patch's tests cover allowed and missing settings, refusal to spawn or write, and restart in both directions.

<!-- pdca:leaf-complete -->
