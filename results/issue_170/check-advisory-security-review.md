Attacker-reachable inputs this diff touches: none.

No attacker-reachable input touched. The changed branch at `src/nl_shell/repl.py:398` handles the user's Ctrl-C while waiting for a proposal; it returns before parsing model output, assessing it, reviewing it, or running a command. The new ordinary and staged request tests check that cancellation returns to the prompt and the first request's socket closes. No security finding.

<!-- pdca:leaf-complete -->
