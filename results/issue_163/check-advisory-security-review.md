Attacker-reachable inputs touched: command stdout/stderr, controlled by a program or by the author of a file the shell reads.

No finding. Command output reaches the PTY mirror in `src/nl_shell/session_terminal.py:618`; checked the filter's handling of control strings, terminal queries, conceal, split reads, queue cuts, and end-of-run flushing against the attacker-controlled cases in `tests/test_session_terminal.py`. The patched suite and red-before/green-after gate evidence pass.

<!-- pdca:leaf-complete -->
