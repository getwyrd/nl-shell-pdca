Attacker-reachable inputs touched: model-proposed command text, command stdin, attacker-controlled file names and symlinks, and shell session state.

- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:1128` — A cloned repository controls the `job` path and its symlink target; attacker text can steer a proposal containing `at -f job now <<<'sudo -i'`. If `job` links to `/dev/stdin`, `at` reads the here-string as its job, but the new lexical `names_a_file` check treats `job` as a separate file and skips assessing the literal script. The resulting destructive, non-rejected verdict would miss the privileged step and forbidden stdin feed. `tests/test_gate_opened_shell_stdin.py:168` covers an ordinary `job`, not this symlink. Concrete test: create `job -> /dev/stdin`, then classify that command for both origins and require `privileged` plus feed rejection. Toolchain unavailable (`bashwalker` is absent here); finding unconfirmed.

Checked the new shell-opener stdin and option paths against the patch's typed/proposal tests and frozen C4 evidence; no other finding.

<!-- pdca:leaf-complete -->
