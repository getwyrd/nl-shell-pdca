# Advisory security review — issue 284 (gate-classify-literal-bash-text)

**Attacker-reachable inputs touched:** the model's proposal text and typed text (threat model "Where untrusted input enters" item 5, plus raw input). They now reach the gate's command layer as nested Bash text: the literal `-c` operand of the clean launcher, its literal here-string or here-doc stdin script, and a sole literal `eval` operand. Literal fd-0 bytes are also inherited by a nested child (`src/nl_shell/gate/__init__.py:146-205`, `src/nl_shell/gate/rules.py:287-318`, `:491-504`, `:529-537`, `src/nl_shell/gate/parse.py:214-266`).

The patch moves a trust boundary on purpose. For the reviewed launcher `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc`, the `destructive` opaque floor is replaced by the full-policy verdict of the inner text. So the property at risk is "a privileged or destructive step is classed lower" (High) or "a destructive command classed as merely mutating" (Medium). I probed for that directly on the patched target with the harness `.venv` interpreter (bashwalker 0.2.1, ubuntu-26.04 policy) and found no downgrade.

## What I checked (no finding)

- **The outer floors and rejections still apply.** `evaluate` adds the env and bash row floors before the interpretation branch returns (`rules.py:459`, `:493-504`). All nested verdicts go into the single top-level `_Tally`, which only raises (`__init__.py:146`).
- **Elevation, and the sudo §5 rules inside nested text, all hold.** Each case below was run for both origins:
  - `L -c 'sudo -S true'` → privileged, rejected ("forbidden stdin option").
  - `echo pw | L -c 'sudo true'`, `L -c 'sudo true' <<< pw`, `L <<< 'sudo true'`, `L -c 'cat | sudo true'` and a quoted here-doc holding `sudo -v` → privileged, rejected ("forbidden stdin feed").
  - `L -c 'SUDO_ASKPASS=/x sudo -A true'` → rejected.
  - `L -c 'echo $(sudo id)'` → privileged.
  - `L -c 'eval "sudo -S x"'` → rejected.
  - `sudo L -c 'rm -rf /'` → privileged, with "recursive removal" kept.
- **fd 3 stays unreachable from nested text.** `L -c 'echo x >&3'` and `L -c 'exec 3>/tmp/x'` are rejected through `_redirects`, which now runs on every nested layer (`__init__.py:164`).
- **Startup and context spoofing fall back to the opaque floor.** These cases keep the floor:
  - Prefix matching uses exact literal argv. A bare `env`/`bash`, `rbash`, a different path spelling, extra assignments, `--` or added options all give a suffix-length mismatch (`rules.py:453`, `:530`).
  - Wrappers with options (`timeout`, `exec`, `sudo -u`) get no child context: `exec L -c 'rm -rf /'` → destructive + opaque.
  - A function or alias cannot shadow the slashed command words, because Bash looks up functions and aliases only for names without a slash.
  - `env -i /usr/bin/bash --noprofile --norc -c 'echo $PATH'` on this host prints the Debian default PATH with no `.`, so nested bare names do not resolve via cwd.
- **Exact stdin bytes are kept only in proven cases.** `sole_command` refuses multiple invocations, assignments, non-literal redirect targets or feeds, compound statements and a trailing `&` (`parse.py:266-282`). A script fed on stdin passes only `after_read()` (FEED, with no text) to its own commands (`rules.py:499`). The eval-entry feed value is reached only under `context == "fresh"`, which requires all feeds to be literal, so an expanding here-doc's unexpanded body cannot be assessed in place of what runs.
- **Resource exhaustion is bounded.** I nested 100 quoted here-doc launchers (7,488 bytes) around `rm -rf /`. The result was destructive + "recursive removal" in 0.11 s, with no `RecursionError`. 120 levels exceeds the 8 KiB cap → decision C. Both work budgets are now shared per top-level call (`parse.py:214-225`, `rules.py:321-328`), and any `GateFailure` or other exception is decision C (`__init__.py:143-148`).
- **The `_stdin` return-value change is safe.** It now returns `UNKNOWN` where it used to return the walker's raw `file`/`unknown` kind (`rules.py:318`). No consumer distinguishes `file` (grep of `rules.py`, `sensitive.py`, `live.py`), so nothing became less conservative.
- **The tests cover the attacker-reachable cases.** `tests/test_gate_text.py` covers elevation, the forbidden feed through inherited and eval stdin, the outer descriptor rejection, unproven startup forms, and both budget exhaustions with a reset check (lines 59-147, 192-228). This is more than the friendly path. The pipe-into-launcher variant (`echo pw | L -c 'sudo true'`) has no test of its own, but I confirmed it is rejected.

No finding: the patch opens no attacker-reachable path that lowers a class, drops a rejection, leaks a secret or fails open. Gates C4, T2, T3 and host-docs pass (check-gates.json). The threat model and spec §4.1 were updated to describe the new boundary.

<!-- pdca:leaf-complete -->
