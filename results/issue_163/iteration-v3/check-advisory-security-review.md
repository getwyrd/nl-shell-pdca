Attacker-reachable inputs touched: command stdout/stderr, controlled by text in files, file names, or programs the shell reads or runs; it reaches the mirrored PTY output filter.

No finding. Checked control strings, terminal queries, SGR conceal, UTF-8 C1 spellings, split input, string bounds, queue overflow, and partial terminal writes in `src/nl_shell/session_terminal.py:264` and `src/nl_shell/session_terminal.py:591`. The patch's tests cover these attacker-reachable cases with real bash and focused filter tests; no new bypass or disproportionate resource use was established.
<!-- pdca:leaf-complete -->
