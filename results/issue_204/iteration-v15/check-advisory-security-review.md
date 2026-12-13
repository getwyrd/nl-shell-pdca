Attacker-reachable inputs this diff touches: the command string given to `gate.classify` — a model proposal (threat-model input 5, steerable by text-only attackers through inputs 1–3) and typed/edited input — now interpreted by the new command layer (`src/nl_shell/gate/rules.py`, `src/nl_shell/gate/command_table.py`, `targets/ubuntu-26.04/commands.toml`). The `--target` id reaching the table loader is trusted user config.

# Security review — issue 204, gate-command-table-engine

**Verdict: six findings (five `[impl]`, one `[human]`); the worst is High.** Each one is a command string the new layer classes lower than the same command spelled plainly, or a §5 rejection it drops. None is worse than the pre-patch stub, which classed everything `mutating`; each breaks a guarantee this patch adds to the spec and threat model.

How I checked: I ran the patched classifier from `$PDCA_TARGET/src` with the pinned bashwalker 0.2.0, `target_id="ubuntu-26.04"`. No classifier input was executed. Real-tool behaviour was confirmed on the Ubuntu 26.04 host with inert arguments only.

## Findings

- NEEDS-HUMAN [impl] — **High** (privileged step classed lower; a wrapper hides a privileged step; §5 rejection lost). `src/nl_shell/gate/rules.py:157-160`, `:473-479`, `:577-578`. Input: a proposal or typed command with an unreadable word in a known wrapper's child-command slot. The scan stops at the word, the floor is taken from the wrapper row alone (`_highest(nice)` is `mutating`), and `opaque()` ignores non-literal words, so decision D never applies.
  - `nice ${Z:-sudo} -i` as a proposal gives `mutating`, not rejected. The bare `${Z:-sudo} -i` and `nice -- ${Z:-sudo} -i` both give `privileged`, rejected. The `${Z:-…}` default needs no session state.
  - Same result for `nohup`, `time`, `xargs`, `nice -n 5`, and for `nice su{do,} -i` and `nice s?do -i`. `env`, `unshare` and `watch -x` give `destructive`; `command` and `exec` give `session-altering`. None is rejected.
  - §5 is lost too: typed `nice ${Z:-sudo} -S true` and `echo pw | nice ${Z:-sudo} true` are `mutating`, not rejected.
  - Destructive case: `nice "${Z:-rm}" -rf /` is `mutating`.
  - Related: proposal `machinectl $x` (x = `shell`) is `privileged` but not rejected, because elevation is only proven after the subcommand is read.
  - `timeout 5 $x`, `chroot / $x` and `find -exec $x \;` already behave correctly. Tests cover only the elevated form (`tests/test_gate_commands.py:77-78`).
  - Fix: on a child-grammar row, an unreadable word that may be the child command word gets decision D. Add the strings above as regressions.

- NEEDS-HUMAN [impl] — **High** for the sudo forms, **Medium** for the destructive form. `src/nl_shell/gate/rules.py:485-504` and `:546-554` treat any option tagged `query` as "prints and exits": it suppresses the code and shell floors and skips the child. Two tagged options do not exit.
  - `targets/ubuntu-26.04/commands.toml:677` — `xargs --show-limits`. On the host, `echo marker | xargs --show-limits echo RAN` prints `RAN marker`. Gate results: `echo / | xargs --show-limits rm -rf` is `mutating` (plain `xargs rm -rf` is `destructive`); `xargs --show-limits sudo -i` as a proposal and typed `echo x | xargs --show-limits -a f sudo -S true` are `mutating`, not rejected; proposal `sudo xargs --show-limits sh -c id` is not rejected.
  - `targets/ubuntu-26.04/commands.toml:1619` — awk `-W` declared `flag:query`. `-W` takes a value and only `-W version` exits; on the host `awk -W interactive 'BEGIN{print "awk-ran"}'` runs the program. Gate results: `awk -W interactive 'BEGIN{system("id")}'` is `mutating`, although the patch's own vector row 10 makes the plain form `destructive`; proposal `sudo awk -W interactive '…'` is not rejected, while `sudo awk 'BEGIN{}'` is.
  - No test covers either. Fix: retag both rows, and consider letting `query` suppress floors only when nothing code-bearing or child-bearing follows.

- NEEDS-HUMAN [impl] — **High** (§5 `-S`/`-A` rejection lost on a reviewed sudo alias; this is the precondition for the Critical "password leaves the PTY" outcome once execution is wired). `targets/ubuntu-26.04/commands.toml:89`, also `:197` and `:241`. The `sudo-rs`, `sudoedit` and `sudoedit-rs` rows declare `--preserve-env` as `value:names`, so the gate consumes the next word as its value.
  - Real sudo-rs 0.2.13 accepts the bare flag and keeps parsing: `/usr/bin/sudo-rs --preserve-env -V` prints "preserving the entire environment is not supported, '--preserve-env' is ignored" and then the version.
  - Gate results, typed: `sudo-rs --preserve-env -S true`, `sudo-rs --preserve-env -A true`, `env sudo-rs --preserve-env -S true` and `sudoedit --preserve-env -S f` are `privileged`, not rejected. The union `sudo` row gets it right (`sudo --preserve-env -S true` is rejected).
  - The audit cannot see this: the sudo-rs evidence record is the man synopsis (`tests/fixtures/gate_help/usage.toml:16-25`), which lists only `--preserve-env=list`. The only test is for `sudo.ws` (`tests/test_gate_commands.py:85-86`).
  - Fix: declare it `optional-attached:names` on those three rows and add the `-S`/`-A` regressions.

- NEEDS-HUMAN [impl] — **Medium** (typed origin only; the proposal form is still rejected). `src/nl_shell/gate/rules.py:260-266` with `:157-160`. The `env` and `sudo` argv-assignment name is recorded only when the whole word is literal.
  - Typed `env SUDO_PROMPT=$x sudo true`, `env SUDO_PROMPT="$x" sudo true`, `env SUDO_ASKPASS=~/a sudo true` and `sudo SUDO_PROMPT=$x true` are `privileged`, not rejected.
  - The prefix form `SUDO_PROMPT=$x sudo true` is rejected on the name alone (`src/nl_shell/gate/__init__.py:246`).
  - This breaks the "gate rejects overrides of `SUDO_PROMPT` and `SUDO_ASKPASS`" line and the brief's `env` boundary call. Fix: take the name from the word's leading literal part, as the walker publishes it. No test covers a non-literal value.

- NEEDS-HUMAN [impl] — **Medium** (destructive classed as merely mutating). `src/nl_shell/gate/rules.py:543` matches `kill` only when the literal argv is exactly `["-9", "-1"]`.
  - `kill -s KILL -1`, `kill -s 9 -1`, `kill -9 -- -1`, `kill -- -1` and `kill -9 -1 1` are all `mutating`.
  - `kill -KILL -1` is `destructive` only by accident, through the unknown-option floor.
  - Fix: key the rule on a `-1` pid operand with any signal spelling, and add those vectors.

- NEEDS-HUMAN [human] — **High** by the scale, but it follows a signed-off decision (carry-forward item 3) and is documented in spec §4.1 A. `src/nl_shell/gate/rules.py:50-52`: an argument containing `/` never matches a row. Carry-forward item 5's conservative checks are therefore skipped whenever the binary is given by path.
  - `setsid /usr/bin/sudo -S true` typed is `mutating`, not rejected. Proposals `setsid /usr/bin/sudo -i` and `stdbuf -o0 /usr/bin/su` are `mutating`, not rejected. Proposal `nice -5 /usr/bin/sudo -i` is `destructive`, not rejected.
  - The slash-free spellings are all `privileged`, rejected.
  - `tests/test_gate_commands.py:128` pins `cat /usr/bin/sudo` as `mutating`, so the builder cannot change this alone.
  - Decision for the human: keep the rule as is, or narrow it to "no basename match unless the directory is a system directory" (`_SYSTEM_DIRS`, `src/nl_shell/gate/__init__.py:77`). The narrowing keeps `cat /etc/passwd` unraised and closes the bypass, but changes the expectation at `:128`.

## Checked, no finding

- **Table loading** (`src/nl_shell/gate/command_table.py:168-183`): the root comes from the module path, not cwd or environment; the id must be a plain id; symlink escape and oversize are refused; every failure is decision C. The T3 red (`gate-logs/T3-suite.log`, `test_default_path_opens_no_tcp_connection`) is this fail-closed path: the CLI selects from a test `targets_root` but the loader always uses `targets.TARGETS_ROOT` (`command_table.py:169`). That is a functional regression for the gate owner, not a bypass.
- **§5 options and feeds**: about 140 spellings of `sudo -S/-A/-p` (clusters, long-option abbreviations, quoting, paths, `command`/`exec`/`env`/`nice`/`timeout`/`time`/`xargs`/`find`/`watch -x`/`runuser`/`machinectl shell`, compound commands and command substitutions) and about 45 stdin-feed forms (`stdin_kind`, `rules.py:63-128`) are rejected, apart from the cases listed above. `sudo -hS` on the union row is harmless under both implementations.
- **Resource use**: the worst 8 KiB inputs I tried classify in under 70 ms; deep wrapper chains and long argv hit the budget and become decision C.
- **Reason strings**: static or taken from the table; none echoes input.
- **Not re-raised**: gaps the brief or spec already accept (`sudo setsid bash`, `watch 'sudo …'` and `env -S` as unread text, `reboot`, `git -c alias…`, typed walker-unknown stdin).
<!-- pdca:leaf-complete -->
