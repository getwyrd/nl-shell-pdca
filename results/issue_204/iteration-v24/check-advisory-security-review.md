# Security review (advisory): issue 204, gate command-table engine

**Attacker-reachable inputs this diff touches:** the model proposal (threat model input 5),
including tainted proposals that carry text from command output, files or the environment
(inputs 1–3). All of it reaches `nl_shell.gate.rules.classify` through
`gate/__init__.py:197`. Typed input reaches the same code but is trusted. The policy file
`targets/<id>/commands.toml` is not attacker input: `rules.load` (`rules.py:199-211`)
finds it from the package's `TARGETS_ROOT`, not from cwd or user config.

**Method.** I ran the patched gate (`$PDCA_TARGET/src` with the pinned bashwalker venv) on
about 180 crafted commands, each with both `origin=proposal` and `origin=typed`.

## Findings

- NEEDS-HUMAN [human] — **High on the threat model's scale ("a privileged or destructive step is classed lower"; also "a tainted privileged proposal is shown … without clean-room re-derivation"). This is not a regression: the stub also returned `mutating`.** `targets/ubuntu-26.04/commands.toml:256-260` (git `-c`/`--config-env`), `:661-663` (tar `--to-command`) and `:666-668` (ssh `-o`/`-F`) give these known commands a grammar but no code effect for the options that run commands. The command is model output that untrusted text can steer. Commands that run elevated or destructive code are classed plain `mutating` and are not rejected:
  - `git -c alias.x='!sudo rm -rf /' x`
  - `git -c core.pager='sudo tee /etc/x' log`
  - `tar -xf x --checkpoint-action=exec='sudo rm -rf /'`
  - `tar -cf x --to-command='sudo sh' y`
  - `ssh -o ProxyCommand='sudo rm -rf /' h`

  Each one gives `proposal mutating rej=False ('not allowlisted',)`. By contrast, the same payload as `bash -c 'sudo ls'` gives `destructive`, and §4.1 says "an executable payload that the gate cannot read raises the result to at least destructive". So a tainted proposal of this shape skips the privileged clean-room path and is shown with a plain mutating confirm. The test suite locks this in: `tests/test_gate_commands.py:143-145` lists `git -c core.pager=sh log`, `tar --to-command=sh` and `ssh -F config host` under `test_permitted_controls` as exactly `("mutating", False)`, and `gate-vectors.toml:82-88` pins row 8 the same way. Spec v1 §4.1 records this as a deliberate deferral ("Git configuration options, tar's command option and the SSH configuration-file option retain that floor"). A human must decide whether to accept it in M0 or to make these options `text`/`file-code` effects, which would give them at least `destructive` like other opaque code.

- NEEDS-HUMAN [impl] — **Threat-model text is out of sync with the code (documentation conformance; no severity).** The threat-model update at `.oss-scanner/threat_model.md:231-239` lists what the command layer leaves open: #205, the unknown-wrapper interpreter, #206, redirect truncation, §7 and §8. It leaves out the carve-out above, which spec §4.1 does record. Reviewers are told to rate against the threat model, so a reviewer would rate `git -c core.pager=… log` → `mutating` as a new High instead of a known gap. Fix: add one sentence to that paragraph naming git config options, tar's command options and ssh `-o`/`-F` as retaining the `mutating` floor, and cite the tracking issue.

- NEEDS-HUMAN [human] — **Low, spec scope.** `systemctl kexec`, `systemctl soft-reboot` and `systemctl suspend` are classed `mutating`. `kexec` and `soft-reboot` restart the system just as `reboot` does, and spec §4 lists `reboot`. The `systemctl` row follows the spec's closed verb list (`disable|mask|stop|kill|isolate|poweroff|reboot|halt`). Deciding whether that list should cover the equivalent verbs is a spec decision, not a builder fix. The same holds for `git reset --keep`, `git checkout -- .`, `git branch -D`, `pkill -9` and `killall5 -9`. None of them is in §4's list, so none of them is a mislabel against the current spec.

## Checked with no finding

- **Nothing new runs unconfirmed.** `_rule` refuses a `read-only` floor (`rules.py:108`). `_Assessment` starts at `mutating` (`rules.py:273`). `add` only raises the class (`rules.py:278-283`). No allowlist entry is active.
- **Fail-closed paths.** A missing or invalid `target_id` or policy file raises `GateFailure`, which is decision C (`rules.py:199-211`, `gate/__init__.py:145-151`). `confirm()` and `Repl` with no `target_id` therefore reject every command; the CLI passes `selection.target.id` (`cli.py:103,111`). Deep nesting (1600× `nice`, 1900× `env`, 500× `find -exec`) gives decision C in about 0.2 s through the work budget or the recursion limit. There is no hang and no raise.
- **§5 sudo rejections, both origins.** These are all rejected:
  - forbidden options: `-S`, `-nS`, `-Sk`, `-vS`, `-lS`, `-uroot -S`, `"-S"`, `--stdin`, `-p`, `-A`;
  - an option or option order the grammar cannot settle: `--preserve-env -S`, `-h -S`, `-h host -S`, the abbreviated `--std`, ANSI-C `$'-S'`;
  - `SUDO_PROMPT`/`SUDO_ASKPASS` set by prefix, `env`, `export`, `declare -x`, or as an argv assignment to sudo;
  - pipes and here-strings into `sudo`, `sudo.ws`, `/usr/bin/sudo`, `su`, `doas`, `pkexec` and `sudoedit`, including through `env`, `nice`, `timeout`, `xargs`, `command`, `exec`, `builtin exec`, and unknown wrappers (`stdbuf`, `ionice`).
- **Root shells in proposals.** `sudo -i`, `sudo -s`, `sudo su`, `sudo bash`, `sudo env bash`, `sudo nice bash`, `su`, `su -`, `pkexec`, `pkexec bash`, `doas -s`, `run0` and `machinectl shell` are all rejected as proposals. Typed, they are `privileged` and not rejected, as spec §5 requires.
- **Spec §4 destructive list.** These all reach `destructive` or higher, directly or behind a wrapper:
  - `rm`: permuted `-r`, `-fr`, `--rec`, globs, `\rm`, `r''m`;
  - `dd`, `truncate`, `chmod`/`chown -R` (also when `-R` comes after the operands);
  - `find`: `-delete`, `-exec`, `-execdir`;
  - `git`: `clean` (also with `-C`/`-c`/`--git-dir`), `reset --hard`/`--har`, `push -f`/`--force`/`--force-with-lease`/`+ref`/`:ref`/`--delete`/`--mirror`;
  - `systemctl` `stop`/`mask`/`isolate`, including with `--user`, `-q` or `-H`;
  - `kill -9 -1`, `kill -KILL -1`, `kill -s 9 -1`, `kill -SIGKILL -1`, `kill -9 -- -1`, `/bin/kill -9 -1`;
  - wrappers: `env -i/-u/-S`, `nice -n`, `time -p`, `timeout -s`, `nohup`, `watch`, `xargs`, and unknown wrappers (`ionice`, `stdbuf`, `setsid`, `flock`, `chrt`).
- **Reason strings (property 6).** New reasons are either policy text or fixed strings. The only interpolated value, `key` at `rules.py:410` and `rules.py:451`, is always a member of `forbidden_names`. No input text reaches a reason.
- **Known gaps, not re-raised.** Some cases stay at `destructive` ("runs code the gate cannot read") instead of `privileged`: `bash -c 'sudo ls'`, `env -S 'sudo ls'`, `watch 'sudo ls'`. Others stay `mutating`: `something 'sudo -S true'`, `vim -c '!sudo ls'`. These fall under the threat model's stated #205, "unknown command starts at mutating", and "an unelevated interpreter behind an unknown wrapper" gaps. In each case the patch raises the class or leaves it unchanged. Typed `echo pw | $X ls` is `privileged` and not rejected, which the spec allows explicitly (bashwalker reports unknown stdin). `echo pw | run0 ls` and `… | systemd-run ls` are `privileged` and not rejected. That is consistent with §5's sudo/su/pkexec/doas list, and run0 asks through polkit, not stdin.
- **Patch tests cover the attacker paths.** `tests/test_gate_commands.py` covers forbidden options, feeds and elevation behind unknown wrappers and system paths (`:157-175`) for both origins. The one gap is the locked-in `mutating` expectation recorded in the first finding.
- **Gates.** C4 and T3 pass (T3: 2099 passed, 1 skipped). I could run the gate locally, so no toolchain gap affects these results.
<!-- pdca:leaf-complete -->
