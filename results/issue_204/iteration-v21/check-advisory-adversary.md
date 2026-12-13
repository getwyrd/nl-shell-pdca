# Adversarial review — issue 204 / gate-command-table-engine (round 21)

I re-ran the bundle test file (`tests/test_gate_commands.py`) on the patched `$PDCA_TARGET` on the Ubuntu 26.04.1 reference host. I used an existing venv interpreter that has `bashwalker` installed, with `PYTHONPATH=src` pointing at the target. I also probed `nl_shell.gate.classify(..., target_id="ubuntu-26.04")` directly with about 150 inputs, each as a proposal and as typed input.

**Refuted.** The gate failure is real and reproduces. I also found a new §5 / monotonicity bypass in the `screen` row.

- NEEDS-HUMAN [impl] — **The live audit still fails on the reference host, so C4 and T3 are red.** This is a defect, not a toolchain problem. `tests/gate_usage.py:235-236` adds `krb5_child`, `ldap_child`, `selinux_child` and `sssd_pam` (under `/usr/libexec/sssd/`) to `REQUIRED`, but they are not in `UNAVAILABLE_HELP` (`tests/gate_usage.py:254-267`). On this host these files are `-rwxr-x--- root:sssd`, and the lane user (uid 1000) is not in group `sssd`. So `probe()` (`tests/gate_usage.py:31`) gets `[Errno 13] Permission denied` every time, and `test_reference_live_usage` fails at `tests/test_gate_commands.py:658`. I reproduced this locally with the same four errors, and both attempts in `gate-logs/C4-verify.log` and `gate-logs/T3-suite.log` show it. This is the same kind of guaranteed failure that the round-20 sign-off (item 1) said must be fixed. These helpers need version-matched package-evidence records in `tests/fixtures/gate-usage/packages.toml`, plus a branch that uses live help when `os.access(path, X_OK)` succeeds, as pppd and dbus-daemon-launch-helper already have. Their inventory rows already exist at `targets/ubuntu-26.04/inventory.toml:1844-1874`. The builder apparently did not run `-k live_usage` on the reference host, which the round-20 carry-forward (item 8) explicitly required.
- NEEDS-HUMAN [impl] — **The C4 log never shows the red leg failing on `test_public_stub_verdicts`.** The green leg fails first, so the red leg is never run (`gate-logs/C4-verify.log:16,141` contain only "C4 green leg" headers). The required red→green evidence for the three public verdicts is therefore missing in this round. Classifier behaviour on those three inputs is correct, though: I checked `rm -r build` → destructive, `sudo true` → privileged/not rejected, and `sudo -S true` → privileged/rejected (also when typed).
- NEEDS-HUMAN [impl] — **HIGH: `screen -m` lets a command bypass §5 and the monotonicity rule.** `targets/ubuntu-26.04/commands.toml:501` declares screen's `-m` as `required` (meaning it takes a value). But the real `screen -?` output says `-m            ignore $STY variable, do create a new screen session.`, so `-m` is a flag.
  - **Results.** These proposals all come back `mutating`, "not allowlisted", **not rejected**:
    - `screen -dm sudo -S true`
    - `screen -d -m sudo -S true`
    - `screen -m sudo -S true`
    - `screen -dm su` (a root shell)
    - `screen -dm bash`
  - **Unknown-command control.** The same argv after an unknown command, `foo -dm sudo -S true`, is privileged and rejected. A known row therefore lowers the verdict, which violates the round-17 monotonicity rule. Also, `screen -D -m sudo rm -rf /` is only `destructive`, without the elevation raise.
  - **Root cause.** The audit parser `screen_usage` (`tests/gate_usage.py:296-312`, heuristic at `:308`) calls an option `required` whenever its description starts with a lowercase word ("ignore …"). The policy row was then fitted to that misparse. Because both sides share the same mistake, the "both-direction equality" check passes and gives false confidence.
  - **Fix.** Parse `-m` as `flags`, fix the row, and add proposal and typed regressions for `screen -dm sudo -S true` / `screen -dm su`. The existing vector `screen sudo -S true` (`tests/test_gate_commands.py:215`) does not cover this.
- NEEDS-HUMAN [impl] — **`screen -s <shell>` hides a shell or elevation that the unknown-command path catches.** `screen -s su` and `screen -s /usr/bin/su` come back `mutating`, not rejected, while `foo -s su` is privileged, rejected, "opens a shell". `-s` is "Shell to execute rather than $SHELL", but the row (`targets/ubuntu-26.04/commands.toml:501-503`) declares it as a plain `required` value with no effect. So its value never goes through the whole-argument conservative raise that round 20 (item 3) required for every text/code option value.
- **Attempted, could not refute:**
  - **Wrapper value-consuming options:** `timeout -s/-k`, `nice -n -5`, `stdbuf -o`, `env -C/-u/--chdir/--`, `xargs -I/-a/-n/-P`, `ionice`, `chrt`, `taskset`, `flock`, `setsid`, `chroot`, `unshare`.
  - **sudo value options:** `-D/-C/-g/-R/-T/-U/-r/-t/-h/-u`, the `-uS` user-name case, abbreviated long options (`--std`, `--pro=`, `--ask`, which go to indeterminate → reject), `sudo -- -S`, nested `sudo env sudo -S`.
  - **Command paths and builtins:** literal and non-system paths to sudo; `command`/`exec`/`builtin`.
  - **find:** `-exec`/`-ok` with sudo.
  - **watch/tmux:** `watch -x/--exec/-n 1 --`, `tmux new -d`/`new-window`.
  - **busybox applets.**
  - **Destructive spellings:** `kill` SIGKILL spellings aimed at `-1` (`kill -TERM -1` / `kill -- -1` stay mutating, which matches the spec's §4 text `kill -9 -1`), `mkfs`/`mke2fs`/`mkswap`/`wipefs`/`shred`/`dd`, `chmod`/`chown -R`, git push/clean/reset variants, systemctl verbs with leading options.

  All of these behaved as the brief requires.
<!-- pdca:leaf-complete -->
