Attacker-reachable inputs touched: command stdout/stderr bytes, which a text-only attacker can supply through files or command output.

No finding. Command output reaches the alternate-screen capture filter at `src/nl_shell/session_terminal.py:71-130`; I checked lone `0x9b`, UTF-8 `C2 9B`, malformed prefixes, and whole versus split reads. The patch's tests cover those attacker-controlled cases, and the frozen C4/T3 gate evidence passes. The documented non-UTF-8 terminal behavior does not add a finding under this patch's stated UTF-8 assumption.

<!-- pdca:leaf-complete -->
