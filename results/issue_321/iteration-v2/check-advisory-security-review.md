Attacker-reachable inputs touched: model-proposed command text, including commands steered by untrusted text and scripts passed to the reviewed Bash launcher.

No finding. Checked hidden expansions and lone `$` forms for typed and proposed commands, nested launcher scripts, and the changed code-variable verdicts against the target gate and patch tests. The hidden-command cases reject; the newly confirmable `echo PS4` proposal only names the variable, while a proposal that writes it remains rejected.

<!-- pdca:leaf-complete -->
