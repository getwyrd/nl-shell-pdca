Attacker-reachable inputs touched: command output, including forged end markers; session state, including prompt hooks and control-channel disruption.

- No finding. Checked marker handling, PTY copying through the output filter, control-record ordering, prompt-hook separation, final-read bounds, and the patch's hostile-input tests. The documented residual limits are tracked known gaps.

<!-- pdca:leaf-complete -->
