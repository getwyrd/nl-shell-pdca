Attacker-reachable input touched: command stdout and stderr, controlled by text in files, repositories, and commands the shell runs.

No finding. Command output reaches `OutputFilter` before the terminal mirror (`src/nl_shell/session_terminal.py:592`); I checked control strings, terminal queries, SGR conceal, split input, queue overflow, and end-of-run handling against the patch's real-bash and bytewise tests. The documented stalled-terminal prefix and UTF-8 assumption remain known gaps, not regressions from this diff.

<!-- pdca:leaf-complete -->
