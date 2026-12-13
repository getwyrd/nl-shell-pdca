# Adversarial review — issue 204 / gate-command-table-engine (round 13)

The toolchain was available: I used the instance `.venv` (bashwalker 0.2.0) against the patched tree at `$PDCA_TARGET`. Every case below was run through the public `nl_shell.gate.classify(cmd, origin=..., target_id="ubuntu-26.04")`. The gate logs show C4 red→green (354/766 red without the fix) and T3 green (1844 passed).

- NEEDS-HUMAN [impl] — **sudo.ws `-h host` takes a separate word, and that word hides the §5 rejecting options for typed input.** `targets/ubuntu-26.04/commands.toml:10` declares `-h --help` as a flag. sudo 1.9.17 (`sudo.ws --help`: `[-h host]`, `-h, --host=host`) takes the next non-option word as the remote host and keeps reading options after it. I checked this on the host: `sudo.ws -n -h x -l` reports "unable to resolve host x", so `x` was used as the host. `sudo.ws -n -h "$(hostname)" -S true` gets as far as "a password is required", so it would run with `-S`. The engine instead reads `x` as the inner command, and the `-S`/`-p`/`-A` after it become unknown options of an opaque command (`rules.py:232-245`). Typed `sudo.ws -h desktop -S true`, `sudo.ws -h desktop -p Password: true` and `sudo.ws -h x -A true` come out `privileged`, **rejected=False**. Proposals are still rejected, but only through "option the gate does not know". This is a §5 bypass for a command the gate reads as argv, and the same arity class the sign-offs keep flagging. Fix: give sudo.ws `-h` the "optional separate value when the next word does not start with `-`" grammar, or treat `-h` followed by a non-option word as value-taking. Add typed tests `sudo.ws -h h -S true`, `-h h -p x true` and `-h h -A true`.
- NEEDS-HUMAN [impl] — **`systemd-run -p/--property` and `run0 --property` values run commands as root, and the row reads them as plain values.** `commands.toml:99` (`-p --property`, `--timer-property`, `--path-property`, `--socket-property`) and `commands.toml:87` (`--property`) carry no text effect. `option()` (`rules.py:299-304`) only passes the whole value word to `operand()`, which looks up `word.text.rsplit("/")[-1]`. These proposals come out `privileged`, **rejected=False**:
  - `systemd-run -t -p "ExecStartPre=sh" true`. With `--pty` the ExecStartPre shell gets the tty, so this is an interactive root shell.
  - `systemd-run -t -p "ExecStartPre=@/bin/sh x" true`
  - `systemd-run -p "ExecStartPre=/bin/bash -c 'chmod 4755 /tmp/r'" true`
  - `run0 --property="ExecStartPre=/bin/sh -c id" true`

  Only the bare-path spelling `ExecStartPre=/bin/sh` happens to be caught. The equivalent `sudo bash -c '…'` is rejected. This bypasses "elevation reaches inner commands" (`brief.md:56-61`) through an option value, not through text the brief defers to #205. Fix in data: mark the `*-property` options `runs-text` with a named unparsed grammar (e.g. `systemd-property`). Decision B then rejects them under `elevates`. Add the four cases above as regressions.
- NEEDS-HUMAN [impl] — **The --help arity audit that rounds 10 and 12 asked for never runs in any gate, and it fails on the inventory host.** `tests/test_gate_commands.py:830-833` skips the test unless `NL_SHELL_AUDIT_WRAPPER_HELP=1`. That is the "1 skipped" in `gate-logs/C4-verify.log`. When I ran it on this host it **failed** with five mismatches:
  - `sudo/sudo-rs/sudo.ws --preserve-env: table=optional, help=value/flags`
  - `sudo.ws -h: table=flags, help=value`

  The `-h` mismatch is the real bypass in the first bullet. So the audit would have caught it, but nobody ran it. The audit also only checks options the table already declares (`:846-875`). For example, systemd-run's `--root-directory`, `--json`, `--job-mode`, `--expand-environment`, `--background`, `--no-pager` and `--on-timezone-change` are absent from `commands.toml:98-99` and never checked. Proposals fail closed on these as unknown options, but typed input falls into ambiguous parsing. Any claim that "the arity check covers every runs-command-at row" is not backed by gate evidence. Fix: make the audit pass on this host (parse `--opt=list`-style help lines correctly, handle sudo's `-h host`) and report undeclared help options as well.
- Note (not a NEEDS-HUMAN item): part of the C4 red leg fails for the wrong reason. Twelve `tests/test_teacher_endpoint.py` cases error at setup with ImportError, and many `test_policy_gate.py::test_regression_table` rows go red because the vectors changed. The red leg of `tests/test_gate_commands.py` itself is substantive (`rm -rf build`, `sudo -S true` and the decision-D cases come out `mutating`), so the C4 claim holds for the bundle test.

Attempts that held (I tried to refute these and could not):
- **Round-12 `&>`/`&>>`:** `&>` and `&>>` no longer erase the feed.
- **fd moves through fd ≥3:** `3<&0 <&3` is rejected by the shell layer.
- **`<&0-`, `0<&0-`:** still treated as a feed.
- **`/dev/stdin` spellings:** `//`, `/./` and a trailing `/` are normalized; `..` and `/proc/*/root` are rejected by the shell layer.
- **env:** `-f`, `--file=` and `-frm`.
- **timeout with options after DURATION:** `-v`, `-k`, `--kill-after=`, `--signal`.
- **unshare:** `-l` and `--load-interp=`.
- **sudo:** `-U` and `--preserve-env[=]`.
- **Undeclared wrapper options** become opaque argv under A and D.
- **Multicall and builtins:** `coreutils`/`busybox` with `--coreutils-prog`, and the `exec`/`command`/`builtin`/`time` prefixes.
- **find:** `-exec`/`-execdir`/`-ok`/`-okdir` with `{} +`.
- **Shell-opening forms:** machinectl verb-eating options, systemd-run `-d`/`-S`, and run0 with no command.

<!-- pdca:leaf-complete -->
