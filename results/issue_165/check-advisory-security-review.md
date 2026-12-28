Attacker-reachable inputs touched: file and directory names exposed as changed shell-fd targets; untrusted model proposals or session state can cause those redirections.

No finding. The fd target reaches `Session._fds_match` (`src/nl_shell/session.py:1355-1362`); checked the new escaping of controls, hidden characters, excess combining marks, LF, TAB, and backslashes, plus the real-session tests for hostile names and all three reason surfaces (`tests/test_session.py:1139-1165`). The patch's test covers attacker-reachable names, and the frozen C4 evidence reports it red before the fix and green afterward.

<!-- pdca:leaf-complete -->
