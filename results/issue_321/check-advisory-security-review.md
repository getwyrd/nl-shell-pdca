Attacker-reachable inputs touched: model command proposals and typed shell input, including script text assessed from the reviewed Bash launcher.

- No finding. Checked the new bashwalker findings against the typed and proposal rejection paths at `src/nl_shell/gate/__init__.py:75` and `src/nl_shell/gate/__init__.py:240`. The patch's tests cover hidden expansions, lone `$` forms, nested launcher scripts, and confirmable parser findings for both origins; C4 and the full suite pass.

<!-- pdca:leaf-complete -->
