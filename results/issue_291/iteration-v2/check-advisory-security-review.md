# Advisory security review: gate-classify-literal-bash-command-string

**Attacker-reachable input this diff touches:** the model's proposal text (threat model "Where untrusted input enters" item 5). Typed input from the user is trusted, but it uses the same code path. The diff changes how the gate classifies the reviewed Ubuntu 26.04 clean launcher `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '<literal>'`. The gate now runs the literal operand through the full policy instead of giving it the opaque `destructive` floor. That is where a class could be lowered, so I tested it against the "What must hold" list ("a privileged or destructive step is classed lower" is High; "a destructive command is classed as merely mutating" is Medium).

## Findings

No finding. I found no input that gets a lower class than the same text gets when typed directly. I also found none that gets past the opaque floor without a proven clean context. Each case below was checked through `nl_shell.gate.classify` (patched tree, harness `.venv`), for both `typed` and `proposal` origin.

- **Exact-prefix gate** (`src/nl_shell/gate/rules.py:549-556` and `:457-468`; `targets/ubuntu-26.04/commands.toml:240`, `:405`):
  - These keep the opaque floor: `env -i PATH=. …`, `env -i LC_MESSAGES=C PATH=. …`, `env -i -- LC_MESSAGES=C …`, `bash -c -- '…'`, `x=1 <launcher>`, `time <launcher>` and `<launcher> &`.
  - These also keep it, because stdin is not established as terminal (`rules.py:734-736`): `<launcher> < /etc/shadow`, `0<&0` and `<&2`.
  - `env -i LC_MESSAGES=C -- /usr/bin/bash … -c 'rm -rf x'` gives `mutating`. Here the gate treats `--` as the command name, and that matches GNU env, which exits 127 (`env: '--': No such file`). The env row already worked this way before the patch, so it is not a regression.
  - The iteration-1 test gap is closed: `tests/test_gate_bash_command_string.py:88-89` now includes both `PATH=.` variants.
- **Execution-context drift inside the operand:**
  - These stay `destructive` with the opaque reason (and are rejected for a proposal where the direct form is): `alias`/`trap` stored code (the new `nested` stored-code raise at `rules.py:543-544`), `hash -p`, `enable -f`, `. ./x`, `builtin eval`, `mapfile -C`, `set -o history; … fc -s`, and `shopt -s expand_aliases` with an alias and a newline.
  - `declare -x BASH_ENV=./x; bash -c :` is rejected.
  - `PATH=.; ls` gives `session-altering`, the same as the direct form (protected names are the Known gap / #206).
  - The default `PATH` that `env -i bash` uses on this Ubuntu 26.04 host is `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin`, with no `.`. So a bare command word cannot pick up a binary from the cwd of a cloned repo.
- **Taint and decoding of the operand:** `words[-1].literal` is false for `$'…'`, so `-c $'rm\x1b -rf x'` stays opaque, and decoded control characters never reach the nested assessment or its reason strings. The hidden-character check also runs again on nested text (`__init__.py:178`).
- **Rejections and outer class survive nesting:** `sudo -S`, `SUDO_PROMPT` assignment, fd-3 redirects and `privileged` labels all propagate (`rules.py:466-467` adds every nested reason with its class and `rejected`).
- **Resource exhaustion:**
  - The walker allowance is shared. `Limits(max_work=0 or <0)` makes bashwalker raise `work budget exceeded` (`bashwalker/core.py:1560`); it does not treat that value as unlimited.
  - The command allowance is shared through `CommandBudget`. Both start fresh for each top-level `classify` (`__init__.py:164`).
  - Nesting depth is limited by the 8 KiB cap: the deepest `shlex.quote` nesting is 7 levels, which classifies in about 35 ms. Any `RecursionError` would become decision C (`__init__.py:155`).
- **Display vs run:** unchanged. The gate classifies the exact outer text; this diff adds no rewrite.

Forward note, not a finding: `live.resolve` is still the fail-closed stub (`src/nl_shell/gate/live.py:15-19`). When #192 adds real session-snapshot resolution, nested invocations will reach it through `__init__.py:221`. Their real context is the clean child (no functions or aliases, default `PATH`), not the outer session. #192 should take this into account.

<!-- pdca:leaf-complete -->
