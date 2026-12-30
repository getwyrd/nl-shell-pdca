Attacker-reachable inputs touched: command output (including forged end markers and background bytes); session state (`PROMPT_COMMAND` and shell fd redirects).

No finding. These inputs reach the PTY copy in `src/nl_shell/session.py:520` and `src/nl_shell/session.py:1140`; checked control-record handling, marker splitting, prompt-hook separation, output filtering, bounded tail reads, and the attacker-reachable tests in `tests/test_session_terminal.py`. The patch's tests cover forged markers, a waiting prompt, late PTY reads, hostile hooks, broken control records, and buffer limits; the frozen C4 and T3 gates passed. The remaining limits are recorded in the target threat model.

<!-- pdca:leaf-complete -->
