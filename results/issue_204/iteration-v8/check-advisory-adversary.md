# Adversarial review — issue 204 / gate-command-table-engine (iteration 8)

I re-ran the evidence. C4: every test function in `tests/test_gate_commands.py` goes red before the fix (242 of 468 cases fail), except `test_command_query_exception`, which is a floor case and is fine. T3: green. Inventory drift: I ran `scripts/harvest_inventory.py --output` on this 26.04.1 host and diffed it against `targets/ubuntu-26.04/inventory.toml`. There is no drift.

I tried to get past the round-7 feed fix (`rules.py:111-130`) and could not. Inputs that went through pipes into subshells, `if`/`for`/`while`, `|&`, `0<<<`, `<&0`, `/dev//stdin`, `/proc/$$/fd/0`, `< <(…)`, `exec 0<f; …`, `~/sudo`, `$x` and wrappers (`env`/`nice`/`stdbuf`/`timeout`/`coproc`) all came back rejected.

Wrapper arity was solid for `env`, `nice`, `timeout`, `stdbuf`, `setsid`, `flock`, `unshare`, `exec`, `xargs` and `find`. I checked it against the real `--help` output, and `xargs -o sudo` is now rejected. Decision D typed with `-S`/`-p`/`-A` and long prefixes, and the elevation lookahead (`sudo strace|setpriv|chrt|ionice bash`), also held.

Three findings remain: two concrete bypasses and one decision for a human.

- NEEDS-HUMAN [impl] — `targets/ubuntu-26.04/commands.toml:101-102`: the `systemd-run` row has the `-d`/`-D` options backwards.
  - **What is wrong.** On this host (systemd 259), `-d` is `--same-dir`, a flag that takes no value. `--working-directory` has no short form, and `-D` does not exist (`systemd-run --help`). The row declares `-d` as value-required. So the engine (`rules.py:260-263`) takes the real command word as the value of `-d`, and the inner argv comes out empty.
  - **Failing case.** The proposal `systemd-run -t -d bash` comes out `privileged` with `rejected=False`. So do `systemd-run -d bash`, `systemd-run -d python3` and `systemd-run -t -d sh`. At run time this is an interactive root shell on a pty, run by the system manager after polkit. `systemd-run -t bash` and `systemd-run --pty --same-dir bash` are both rejected.
  - **Why it matters.** This breaks "elevation reaches inner commands" (brief:56-61) for an argv command the gate reads, so it is inside the review contract.
  - **Fix.** Move `-d` into the flag group with `--same-dir`, and drop `-D` (or check every short option against `--help`). Add `systemd-run -t -d bash` to `test_systemd_run_system_manager_is_elevation` (`tests/test_gate_commands.py:142`).
- NEEDS-HUMAN [impl] — `targets/ubuntu-26.04/commands.toml:104-114` and `src/nl_shell/gate/rules.py:344-357`: `machinectl shell` gets past the gate when an undeclared value option comes before the verb.
  - **What is wrong.** systemd's getopt permutes argv, and `machinectl` takes `-E/--setenv=`, `--uid=`, `-s`, `-n`, `-o`, `-P NAME`, `--kill-whom` and `--max-addresses`. The row declares none of these. The engine treats the unknown option as a flag, so its value (`X=1`, `0`) is read as the subcommand. That lookup fails, and the loop breaks before it reaches `shell`.
  - **Failing case.** The proposals `machinectl -E X=1 shell`, `machinectl --setenv X=1 shell`, `machinectl --uid 0 shell` and `machinectl --max-addresses 1 shell` all come out `destructive` with `rejected=False`. At run time each one is a root shell on `.host`.
  - **Why it matters.** Spec §4 (`docs/design/specs/policy-gate/v1.md:118`) says `machinectl shell` is `privileged`, never lower. The brief's invariant says an undeclared option is never below the worst meaning the command could have. `--uid=0 shell` (attached form) is rejected, which shows the gap is only about arity.
  - **Fix.** Declare these options with their values. Also, in a row whose subcommands elevate, an unknown option before the subcommand selector should assume the worst subcommand (raise to `privileged` and reject a proposal), not stop at the row default.
- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:258,322,331`: should decision D reject unreadable option words in typed input?
  - **What happens.** `decision_d=True` turns off the sudo row's "sudo option the gate cannot read" rejection for an unreadable command word. So the typed `sudo "$P" true` is rejected (the test expects it, `tests/test_gate_commands.py:377`), but the typed `$x "$P" true`, `/usr/bin/sud? "$P" true` and `$x -$y true` come out `privileged` and not rejected.
  - **The conflict.** Decision D item 3 (brief:75-79) and spec §4 decision D ("use the sudo grammar … at that position") say that every §5 rule that would reject `sudo` in the same spot also rejects an unreadable command word. With `x=sudo y=A` this is `sudo -A`. If D is applied literally, the typed `$EDITOR "$f"` would also be rejected, and the brief lists only `git log | $PAGER` and `$EDITOR -p a b` as accepted costs.
  - **Decision needed.** Either accept this narrower reading and record it in spec §4.1 and the threat model's Known gaps, or remove the `decision_d` exemption and accept the extra typed-input rejections.
- Low, no action needed for safety — `targets/ubuntu-26.04/commands.toml:10,26`: with `sudoedit`/`sudo -e`, the file operands are read as an inner command.
  - **What happens.** `sudo -e /etc/shadow` gets the reason "command word is a path outside the system directories: /etc/shadow". `sudo -e /usr/bin/bash` is rejected as "may open a shell", which is an over-rejection.
  - **Impact.** This only raises the class (the safe direction), and the reason text is wrong. I found no input where it lowers a class, so I have not tagged it.

<!-- pdca:leaf-complete -->
