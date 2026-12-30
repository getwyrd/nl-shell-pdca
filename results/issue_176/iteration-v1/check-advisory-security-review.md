Attacker-reachable inputs touched: command stdout/stderr (including forged end markers), and session-state prompt-hook output controlled by `~/.bashrc` or earlier confirmed commands.

- No finding — these inputs reach the PTY copy in `src/nl_shell/session.py:518` and `src/nl_shell/session.py:1123`. Checked marker handling before and after `D`, delayed PTY reads after `E`, the bounded tail, and passage through the terminal output filter. The added tests exercise forged markers, a waiting question prompt, delayed reads, and prompt-hook text; the frozen C4 and T3 gates pass.

<!-- pdca:leaf-complete -->
