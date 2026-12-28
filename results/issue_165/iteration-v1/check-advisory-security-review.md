Attacker-reachable inputs touched: file names and directory names in the changed shell fd target, controlled by a text-only attacker through files in a repository or working directory.

- No finding — `src/nl_shell/session.py:1359`: the fd target reaches the degradation reason; checked `nl_shell.render` escaping of controls, hidden characters, LF, TAB, lone surrogates and backslashes. The real-session cases at `tests/test_session.py:1140` exercise hostile names and assert all three reason forms. C4 reports the cases failed before the fix and passed afterward; T3 reports the full suite passed.

<!-- pdca:leaf-complete -->
