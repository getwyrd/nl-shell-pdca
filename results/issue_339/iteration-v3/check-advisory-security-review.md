Attacker-reachable inputs touched: model-proposed command text, literal stdin feeds, and file names used by `at -f` (including attacker-controlled symlinks).

- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:1157` — A text-only attacker controls a job-file symlink and can steer the model's proposed command. For `at -f ./job now <<<'sudo -i'` with `./job` pointing to `/dev/stdin`, `names_a_file()` treats the spelling as a separate file, so `open_shell()` returns before assessing the literal feed. `at` would read that feed as its job, but the gate would retain only the unreadable-code floor instead of identifying and rejecting the privileged proposal. The new tests cover a plain `job` and literal `/dev/stdin`, but no symlink to stdin. Toolchain unavailable here (`bashwalker` cannot be imported); finding unconfirmed.

Checked the opened-shell option handling, nested script assessment, and the frozen C4/T3 gate evidence; no other finding.
<!-- pdca:leaf-complete -->
