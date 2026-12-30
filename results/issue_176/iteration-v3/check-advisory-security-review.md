Attacker-reachable inputs: command stdout/stderr (including forged end markers), prompt-hook and background output, and shell state changed by `~/.bashrc` or earlier commands.

No finding. These inputs reach the PTY copy in `src/nl_shell/session.py:525-612` and the final drain at `src/nl_shell/session.py:1228-1279`. Checked marker timing and splitting, broken control records, prompt-hook separation, filter use, and the time and byte limits. The patch's real-PTY tests cover forged markers, a waiting `read -p`, late output after `E`, hostile hooks, and bounded drains; frozen C4 evidence is red before the fix and green after it, and T3 reports 8,502 passing tests. The remaining capture and late-output limits are recorded in the target threat model.

<!-- pdca:leaf-complete -->
