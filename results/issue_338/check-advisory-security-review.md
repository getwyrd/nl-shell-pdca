Attacker-reachable inputs touched: none.

No attacker-reachable input touched: the diff changes only pytest isolation code, its tests, and `AGENTS.md`. Checked the `HOME` and `.bashrc` handling against the threat model; the changed helper is invoked by tests, not by the shipped REPL or gate. No finding.

<!-- pdca:leaf-complete -->
