# Security review (advisory): issue 204, gate-command-table-engine

**Attacker-reachable inputs this diff touches:** the model's proposal (threat model input 5) and typed command text shaped by session state (input 4). Both now reach the new command layer `rules.classify` (`src/nl_shell/gate/rules.py:615`) through `gate.classify(..., target_id=...)` (`src/nl_shell/gate/__init__.py:140-197`). That function decides class, rejection and §5 sudo handling. `commands.toml` and `inventory.toml` are repository data, not attacker input. `scripts/harvest_inventory.py` runs only on the reference host. The CLI/REPL/confirm changes only pass the selected target ID through.

Method: I ran the patched gate from `$PDCA_TARGET/src`, using a venv that has the pinned `bashwalker==0.2.0`, `tree-sitter==0.27.0` and `tree-sitter-bash==0.25.1`. I sent about 330 crafted commands through it, each as both `proposal` and `typed`.

## Findings

- NEEDS-HUMAN [human] — **High** (a privileged step is classed lower), with a **Medium** variant (a destructive step classed as mutating). The problem is at `src/nl_shell/gate/rules.py:16` and `:298-301`, and `tests/test_gate_commands.py:142` pins it. The input is the model's proposal, or typed text. When an unclassified wrapper's argument is the target's own sudo-rs path, the conservative argv check skips it. That check only counts a path whose directory is `/bin`, `/sbin`, `/usr/bin` or `/usr/sbin` (`SYSTEM_DIRS`). This patch's own `inventory.toml:584-626` records `/usr/lib/cargo/bin/sudo` as the realpath of `/bin/sudo`, `sudo-rs` and `sudoedit`, with mode `0o4755`. `harvest_inventory.py` includes `/usr/lib/cargo/bin` in `SYSTEM`, so the inventory and the classifier disagree about which directories count. The same bypass also skips the §5 rejection:
  - `chrt 1 /usr/lib/cargo/bin/sudo -S true` gives `mutating`, not rejected, for both origins.
  - `echo pw | chrt 1 /usr/lib/cargo/bin/sudo -S true` gives `mutating`, not rejected.
  - `setsid /usr/lib/cargo/bin/sudo -s` and `chrt 1 /usr/lib/cargo/bin/su` give `mutating`.
  - `chrt 1 /usr/lib/cargo/bin/coreutils/rm -r /` gives `mutating`.
  - With `/bin/sudo` in place of the cargo path, `chrt 1 /bin/sudo true` gives `privileged`, rejected for a proposal.
  - With the cargo path as the command word, `/usr/lib/cargo/bin/sudo -S true` gives `privileged`, rejected.

  The effect: a tainted proposal that elevates is not `privileged`, so it never gets clean-room re-derivation. The confirm screen labels it as a plain mutation. A `-S` or pipe feed into sudo is not rejected. The spec's §4.1 text ("a path argument qualifies only when its lexically normalized directory is /bin, /sbin, /usr/bin or /usr/sbin") allows this on purpose. The test lists `something /usr/lib/cargo/bin/sudo true` as a *permitted control*. So this is a policy-boundary choice, not an accident, and it needs a human decision. The likely fix is to accept, as elevation evidence, any path that the target inventory records as a privilege program (at least `/usr/lib/cargo/bin` and `/usr/lib/cargo/bin/coreutils`). That fix would update the spec sentence and flip that control test to an attacker-case test. Reproduce with `gate.classify("chrt 1 /usr/lib/cargo/bin/sudo -S true", origin="proposal", target_id="ubuntu-26.04")` and expect `privileged`, rejected.

## Checked, no finding

- **§5 sudo rules.** These are all rejected for both origins:
  - `-S`, `--stdin`, `-p`/`-pX`/`--prompt=`, `-A`, and bundled forms (`-kS`, `-iS`). Abbreviated long options (`--std`, `--pro=x`) are rejected as indeterminate.
  - `SUDO_ASKPASS`/`SUDO_PROMPT` set through a prefix, `env`, `run0 --setenv` or `export`.
  - A pipe, here-string or here-doc feeding sudo, su, doas, pkexec or `busybox su`, including through `time`, `env`, `nice`, `timeout`, `xargs`, `find -exec`, `screen` and unknown wrappers (`chrt`, `setsid`, `flock`, `strace`) when they name a system-directory path.
  - `-s`/`-i` with a feed.
  - Quoted, escaped and ANSI-C spellings of `sudo` (`"sudo"`, `s\udo`, `su''do`, `$'\x73udo'`) are recognised. A non-literal command word (`$SUDO`, `${S}udo`, `$(…)`) is `privileged` and rejected for a proposal.
- **§4 destructive list.** These are all `destructive` or higher:
  - `rm -r/-R/--recursive`, including permuted (`rm x -rf`), path (`/usr/bin/../bin/rm`), `\rm`, `command`/`exec` and glob/variable operand forms.
  - `chmod`/`chown -R`, with the option before or after the operand.
  - `dd`, `mkfs*`, `wipefs`, `shred`, `truncate`.
  - `find -delete`/`-exec rm`.
  - `git clean`, `git reset --hard` (also `HEAD --hard` and after `-C`/`-c`/`--git-dir`), `git push --force`/`-f`/`+ref`/`:ref`/`--mirror`/`--delete`.
  - `systemctl` stop/disable/mask/kill/isolate/poweroff/reboot/halt, with global options.
  - `kill -9`/`-KILL`/`-s KILL`/`-n 9` `-1`, also after `--`.
  - Wrappers (`env`, `nice`, `nohup`, `time`, `timeout`, `xargs`, `watch`) are classed by their inner command.
- **Known gaps the patch records in the threat model, not counted again here:**
  - Opaque executable text (#205): `sh -c 'sudo -S true'`, `env -S 'sudo -S x'` and `watch 'sudo …'` give `destructive`, not rejected.
  - `git -c core.sshCommand=…`, `tar --to-command`/`-I` and `ssh -o ProxyCommand` keep the mutating floor, as spec §4.1 says.
- **Fail-closed behaviour.**
  - A missing or invalid `target_id` (for example `confirm()` called with no classifier) makes `rules.load` raise `GateFailure`, which becomes decision C (`rules.py:193-205`).
  - The policy path is limited to `TARGETS_ROOT/<plain id>/commands.toml` with a symlink-escape check. The ID comes from CLI target selection, not from cwd or model text.
  - Edits made in the confirm loop are re-assessed with the same target (`repl.py:268`, `:319-329`).
- **Resource limits.** Worst-case 8 KiB inputs (`foo find find …`, `sudo` × 1600, nested `xargs`, `find -exec find …`) hit the 32768-unit work budget. Each takes 25–50 ms and ends as decision C (privileged, rejected), never a hang or an unhandled exception.
- **Test coverage.** `tests/test_gate_commands.py` covers the attacker cases for the system-directory paths. The one gap is the cargo-path case in the finding above, which the tests assert in the permissive direction.

<!-- pdca:leaf-complete -->
