Attacker-reachable input touched: command output (stdout/stderr bytes, which a text-only attacker can supply through files or program output).

No findings. Command output reaches the alternate-screen capture filter at `src/nl_shell/session_terminal.py:71-84,106-134`. Checked lone `0x9b`, UTF-8 `C2 9B`, split sequences, and capture resumption against the changed tests at `tests/test_session_terminal.py:219-278`; the frozen C4 evidence shows those tests fail before the fix and pass after it, and T3 reports the full suite passing.

<!-- pdca:leaf-complete -->
