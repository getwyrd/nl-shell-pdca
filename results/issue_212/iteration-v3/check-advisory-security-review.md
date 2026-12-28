Attacker-reachable inputs: model proposed commands and typed command text; command words, redirects, here-feeds, and shell syntax they contain.

No finding. These inputs reach the new stdin feed inference and §5 refusal in `src/nl_shell/gate/parse.py:433` and `src/nl_shell/gate/rules.py:1120`. Checked command and group redirects, `exec` forms, feed transfer between descriptors, unrelated pipes, no-feed controls, both origins, and shared work-budget exhaustion against the patch tests and frozen gate logs. The patch's attacker-reachable cases are covered; the full suite passed (7,975 passed, 2 skipped).

<!-- pdca:leaf-complete -->
