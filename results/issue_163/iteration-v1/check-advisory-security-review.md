Attacker-reachable inputs touched: command output (stdout and stderr, including attacker-controlled file contents printed by commands).

No finding. Command output reaches the new mirror filter at `src/nl_shell/session_terminal.py:597`; checked control-string and terminal-query removal, conceal handling, split reads, queue drops and partial writes against the patch's tests. The frozen C4 gate reports 76 passing tests with the fix, and an additional 50,000 chunk-boundary comparisons matched.

<!-- pdca:leaf-complete -->
