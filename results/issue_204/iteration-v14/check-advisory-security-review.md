# Security review (advisory) — issue 204 / gate-command-table-engine

**Attacker-reachable inputs touched:** the model's proposal string (threat model "Where untrusted input enters" item 5, steerable by items 1–3) now reaches the new command layer `rules.classify(invocation, origin=…)` (`src/nl_shell/gate/__init__.py:201`). Typed input takes the same path; it is trusted, but its class must still be right. The checked-in table `targets/ubuntu-26.04/commands.toml` is trusted data, not attacker input.

**How I checked:** I ran the patched `nl_shell.gate.classify` from `$PDCA_TARGET/src` on crafted strings, using the harness `.venv` interpreter (bashwalker 0.2.0, tree-sitter-bash 0.25.1). Every verdict quoted below is observed output; the classifier only parses, and no probe string was executed. I did not re-run pytest or the live host audit. Severities use the threat model's scale. The pre-patch stub classed everything `mutating`, so none of these is a regression against base; each is a place where the new classifier falls short of the floor it now claims.

## Findings

- NEEDS-HUMAN [impl] — **Medium** (destructive classed as merely mutating) — `src/nl_shell/gate/rules.py:176-182`. Input: an option word the walker cannot read, written by the model in a proposal. `_scan` treats a non-literal word as uncertain only for rows with a child, subcommands or expression mode. For every other reviewed row it becomes a plain operand, so the destructive option it may expand to is dropped. This breaks the brief's invariant that an unreadable word cannot silently erase a higher class. All of these come back `mutating`, not rejected, for both origins:
  - `rm $(printf %s -rf) ~`
  - `chmod $(echo -R) 777 /`
  - `git push $(echo --force)`
  - `git reset $(echo --hard)`
  - `kill $(echo -9) -1`

  The same happens when xargs appends argv at run time: `echo -rf "$HOME" | xargs rm` is `mutating`, because `rules.py:370-371` acts on `append-stdin` only for elevated proposals. `tests/test_gate_commands.py` has no non-literal-option case for any of these rows. A fix must keep `rm -- "$f"` out of the raise, since `--` proves it an operand.

- NEEDS-HUMAN [impl] — **Medium** (same scale entry) — `src/nl_shell/gate/rules.py:308-309`. Input: proposal argv behind any command name with no row. `conservative()` raises to `destructive` only when the named row has `floor == "destructive"` or `operand in ("glob", "refspec")`. `refspec` exists only on the `git push` subcommand, which a top-level `rows.get(name)` never returns, so that branch cannot fire. Rows whose destructive effect sits in an option or subcommand are therefore not raised. Prefixing an unreviewed argv wrapper turns the §4 forms `mutating`:
  - `setsid git clean -fdx`
  - `setsid git push --force`
  - `ionice chmod -R 777 /`
  - `setsid find / -delete`
  - `setsid kill -9 -1`
  - `setsid systemctl poweroff`

  The only test of this path is `foo shred` (`tests/test_gate_commands.py:52`), a floor-destructive row.

- NEEDS-HUMAN [human] — **Medium** (same scale entry; it also bears on "wrappers … don't hide a privileged step") — `src/nl_shell/gate/rules.py:310-315`. Input: a proposal that names a shell or interpreter row behind an unreviewed wrapper. The decision-B floor is applied through opaque argv only when `ctx.elevated and self.proposal`. Otherwise an interpreter named in the arguments raises nothing. `mutating`, not rejected, both origins:
  - `setsid bash -c 'rm -rf ~'`
  - `stdbuf -oL python3 x.py`
  - `setsid sh -c 'sudo rm -rf /'`
  - `script -c 'sudo rm -rf /' /dev/null`

  Without the wrapper, `bash -c …` is `destructive`. So one unlisted word (`setsid`, `stdbuf`, `ionice`, `chrt`, `taskset`, `script`) lowers floor B. Under elevation the same closed-world gap leaves the proposals `sudo script` and `sudo runuser` `privileged` but not rejected, though both open a root shell. This needs a human decision because decision A as briefed names only elevating and destructive rows. Extending it to code-bearing rows, or adding rows for those util-linux and coreutils wrappers, changes scope and over-raises commands such as `man bash`.

- NEEDS-HUMAN [impl] — **Medium** — `targets/ubuntu-26.04/commands.toml:257` with `src/nl_shell/gate/rules.py:447` and `:457-459`. Input: proposal argv for `ruby`. `-v` is declared `flag query`, and a `query` tag suppresses both the code-file operand floor and all further effects. But per ruby(1), `ruby -v script.rb` prints the version and then runs the script; it exits only when given alone.
  - `ruby -v evil.rb` is `mutating` (plain `ruby evil.rb` is `destructive`).
  - The proposal `sudo ruby -v evil.rb` is `privileged`, not rejected (`sudo ruby -w evil.rb` is rejected for "elevated opaque code").
  - The only ruby test is `ruby -e 'true'` (`tests/test_gate_commands.py:283`).

  Ruby is not installed here or on the reference host (the fixture says "Optional outside this host"), so the runtime behaviour comes from the manual, not from a run. More generally, `query` is trusted to mean "exits without running anything" for every row and nothing audits that.

- NEEDS-HUMAN [impl] — **Medium** — `targets/ubuntu-26.04/commands.toml:1272` with `src/nl_shell/gate/rules.py:460`. Input: proposal argv for `screen`. `-X` is declared `flag edit`, which sets a code boundary with no code floor. `screen -X` sends a command to a running session, where `stuff` types keystrokes into its shell and `exec` runs a program.
  - `screen -X stuff 'rm -rf ~'` is `mutating`.
  - `screen -S s -X exec rm -rf x` is `mutating`.
  - The proposal `sudo screen -S s -X stuff 'id'` is `privileged`, not rejected.

- NEEDS-HUMAN [impl] — **Medium** — `docs/design/specs/policy-gate/v1.md:120-124`. The rewritten §4 `destructive` list drops three normative items the base spec had: "redirection that truncates an existing file (`>`) outside the cwd", the `mkfs*` wildcard, and `kill -9 -1`. The first was never built and still is not: the proposal `: > ~/.ssh/authorized_keys` is `mutating`. The second is narrowed to the names installed on the reference host (`commands.toml:181`): `mkfs.btrfs /dev/sda` is `mutating`. The third is implemented but no longer specified. The brief asked for scoped gaps to be documented, not for obligations to be removed. Restore the items or list them as explicit gaps.

- NEEDS-HUMAN [impl] — **Low** — `targets/ubuntu-26.04/commands.toml:1091`. The `run0` row fixes `feed = "terminal"`. As I recall run0(1), with neither `--pty` nor `--pipe` it passes the caller's stdio through when stdio is not a TTY; the recorded help fixture does not say either way. `echo pw | run0 sudo true` is not rejected in either origin, while `echo pw | run0 --pipe sudo true` is rejected for the stdin feed. The brief requires the feed ban when a §5-family child receives the feed. Practical impact is small because the child is already root.

- NEEDS-HUMAN [human] — **Low** (off-reference configuration) — `targets/ubuntu-26.04/commands.toml:419` and `:457`. The name `sudo` is bound to the sudo-rs grammar, where `-h` is `flag query`. On a host whose alternatives point `sudo` at sudo.ws, `-h localhost` is the host option. There `sudo -h localhost -S true` is `privileged`, not rejected, in both origins, and `sudo -h localhost bash` is not rejected as a proposal. `sudo.ws -h localhost -S true` is rejected correctly. Live resolution is out of scope for this slice, but this is the one place where it reaches the "sudo password never leaves the PTY" property. The human should decide whether the `sudo` row takes the stricter reading of both grammars.

## Noted, not raised as findings

- `targets/ubuntu-26.04/commands.toml:193`: git's `-c`, `--config-env` and `--exec-path` are plain values. `git -c core.fsmonitor='rm -rf ~' status` is `mutating`, and the proposal `sudo git -c alias.x='!sh' x` is not rejected. This falls inside the documented class-7 gap (`docs/design/specs/policy-gate/v1.md:173`) and matches how `sudo make install` is treated.
- `src/nl_shell/gate/rules.py:338`: typed input with any non-literal command word is now rejected, for example `$EDITOR notes.txt` ("sudo-family invocation receives a possible stdin feed"). The walker reports that word's stdin as unknown. This fails closed, and the gate-vector row 16 change shows it is intended, but it is a visible change for typed input.
- `src/nl_shell/gate/command_table.py:14`: the table path is hardwired to one target id, not taken from the selected target. This is what turns T3 red (`gate-logs/T3-suite.log`, `test_no_os_name_in_package_code`), so the deterministic gate already blocks on it.

## Checked, no finding

- **Table loading** (`src/nl_shell/gate/command_table.py:144-153`): the path derives from the package file, not cwd or environment. I pointed the root at a file symlink leaving the target, a target-directory symlink leaving the root, and a missing root; all three gave `privileged`, rejected, "could not class". A stray environment variable and a different cwd changed nothing.
- **Cost and failure**: inputs near 8 KiB (4000 invocations, 70 nested `env`, 4000-word argv) return within about 50 ms, as decision C or a normal verdict. `classify` never raised.
- **Reason strings** are fixed text or table text and never echo input.
- **§5 options**: `-S`, `-A` and `-p` are rejected in clusters, attached, with `=`, abbreviated (`--ask`), after value options, and through `env`, `nice`, `timeout`, `time`, `command` and `exec`.
- **§5 feeds**: pipes, here-strings and file redirects into sudo are rejected, including through groups, subshells, loops, functions and `exec <file`.
- **Prompt overrides**: `SUDO_PROMPT` and `SUDO_ASKPASS` are rejected as prefix assignments, as `export`/`declare`, and as `env` or sudo operands.
- **Command-word spellings**: `\sudo`, `'sudo'`, `su""do`, `/usr/bin/sudo` and `../../usr/bin/sudo` all resolve to the sudo row.
- **Root-shell proposals**: every listed form is rejected, including `sudo -i`, `sudo su`, `pkexec bash`, bare `su`, `run0`, `machinectl shell`, and `sudo env|nice|timeout|xargs|find -exec … bash`.
- `scripts/harvest_inventory.py` and `tests/gate_help_audit.py` call `subprocess.run` with an argv list, a fixed environment and closed stdin. Neither takes attacker input.

<!-- pdca:leaf-complete -->
