Attacker-reachable inputs touched: `~/.bashrc` and prior shell state that disable hook builtins before the baseline snapshot.

- No finding — `src/nl_shell/session.py:834` degrades a session whose baseline shows a disabled hook builtin; `src/nl_shell/session.py:1501` also treats failed `enable` and `compgen` readings as blind. Checked the `compgen`, `alias`, `trap`, and `bind` attack sequences and the per-builtin startup tests in `tests/test_session.py:1915` and `tests/test_session.py:1956`; the frozen C4 log shows the tests fail before the fix and pass with it.

<!-- pdca:leaf-complete -->
