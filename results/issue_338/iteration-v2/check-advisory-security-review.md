none — no attacker-reachable input touched; the diff changes only test fixtures, test helpers, tests and agent guidance.

Checked the test helper's `HOME` and `.bashrc` handling: its open directory descriptor keeps the write in the suite's temporary home, and exclusive creation refuses an existing file or link. The patch's tests cover changed and replaced home paths, links, and calls outside the suite. No finding.

<!-- pdca:leaf-complete -->
