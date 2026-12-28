Attacker-reachable inputs touched: model-proposed command text (steerable by untrusted content) and prior shell state from `~/.bashrc` or earlier commands.

No findings. These inputs reach `Session.run()` and the restart path. Checked the pre-spawn TIOCSTI refusal, the degraded and closed guards before PTY writes, and restart after a refused start (`src/nl_shell/session.py:688`, `src/nl_shell/session.py:725`, `src/nl_shell/session.py:948`, `src/nl_shell/session.py:996`). The new tests cover an allowed or missing setting, no bash spawn, command refusal, close, and restart recovery; C4 reports red before the fix and green after it.

<!-- pdca:leaf-complete -->
