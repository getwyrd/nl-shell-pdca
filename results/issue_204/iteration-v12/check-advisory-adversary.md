# Adversarial review: issue 204 / gate-command-table-engine (iteration 12)

I re-ran the gate on the target with the instance venv (bashwalker 0.2.0) on this Ubuntu 26.04.1 host. Every case went through `nl_shell.gate.classify(cmd, origin=..., target_id="ubuntu-26.04")`. I checked real tool behaviour by running harmless commands (`printf`, `echo`) on this host's uutils and util-linux binaries.

**Evidence.** C4 (`gate-logs/C4-verify.log`): 314 of 726 tests fail without the fix and all pass with it. T3 (`gate-logs/T3-suite.log`): 1804 passed. The tests call the public `classify`, so they test the real code, not a copy. I could not refute the red→green evidence.

**This round's three fixes hold.**
- Tilde plus glob is caught by decision D (`rules.py:36-47`). I tried `~/[s]udo -i`, `~+/[s]udo -i`, `~-/sudo -i`, `~/"sud"o -i` and `~/sud\o -i`.
- The `coreutils` row works. I tried `coreutils nice $x -i`, `sudo coreutils chroot /`, `sudo coreutils env bash` and `coreutils --coreutils-prog=env sudo -i`.
- The fd 0-2 table works (`rules.py:61-93`). `2<&0 <&2`, `1>&0 <&1`, `2>&0 <&2` and `2<&0 <&2-` are rejected. The reversed order `<&2 2<&0` is not rejected, as intended. Descriptors 3 and up, `{fd}` and `<>` are already rejected by the shell layer.

I found three new holes in commands the gate reads as argv, which the review contract (`brief.md:347-350`) counts as defects here:

- NEEDS-HUMAN [impl] — **The `env` row has no `-f/--file <PATH>`, so `env` can hide `sudo` with no file to create.** Location: `targets/ubuntu-26.04/commands.toml:116` (the row's `value` list). This host's uutils env 0.10.0 lists `-f, --file <PATH>` in `env --help`. The engine treats an undeclared option as a flag (`rules.py:362-365`). The PATH word then becomes the inner command, and path lookup turns its last part into a row name.
  - I checked on the host: `env -f /usr/share/bash-completion/completions/kill printf 'argv1=%s\n' sudo` runs printf. So env parses that file without error and runs the next word.
  - Proposal `env -f /usr/share/bash-completion/completions/kill sudo -i` comes out `destructive`, `rejected=False`, with reasons only "not allowlisted" and "option the gate does not know: -f". At run time it is `sudo -i`, a root shell.
  - Typed `printf pw | env -f /usr/share/bash-completion/completions/kill sudo -S true` is `destructive` and not rejected. That breaks the §5 rule that a pipe into sudo and `-S` are rejected for every origin.
  - The same happens with `.../completions/git sudo bash`. It also happens with `touch rm; env -f rm sudo -i`.
  - Fix: declare `-f --file` as value-taking, plus `-h` and `-V`. Add regression tests.
  - A more general hardening is worth a look: under a `runs-command-at` row, an unknown option means the inner-command slot is unknown. Read the later words as opaque argv (decision A and D), not as the start of the inner command.
- NEEDS-HUMAN [impl] — **uutils `timeout` reads options after DURATION, but the row stops reading options there, so decision D, decision A and §5 are all bypassed.** Location: `targets/ubuntu-26.04/commands.toml:144-152` (no `scan = true`), and `rules.py:467-468` (option parsing ends at the first operand).
  - I checked on the host: `timeout 5 -v printf 'ran:%s\n' x` and `timeout 5 -k 1 printf 'ran:%s\n' x` both run printf. The `-v` and `-k 1` are taken as timeout's options.
  - The gate reads `-v` (or `-k`) as an opaque inner command. Decision A does not read non-literal words, so:
    - proposal `timeout 5 -v $x -i` is `mutating`, `rejected=False`. Decision D requires `privileged` and rejected.
    - proposal `timeout 5 -k 1 $x -i` is `mutating`, `rejected=False`.
    - proposal `timeout 5 -v /usr/bin/sud? -i` is `mutating`, `rejected=False`.
    - typed `printf pw | timeout 5 -v sudo -S true` is `privileged`, not rejected. §5 requires a rejection.
  - The wrapper property test (`tests/test_gate_commands.py:657`, prefix `timeout 5`) never puts an option after the duration, so it cannot catch this.
  - Fix: set `scan = true` on the row. Add the missing `-f` and `-p` short forms (as of uutils 0.10.0 they are `-f/--foreground` and `-p/--preserve-status`). Add the four cases above as tests.
  - `chroot` (`commands.toml:195-203`) has the same parsing: uutils `chroot /nonexistent-dir --version` prints the version. In practice it only matters under sudo, where the elevated operand check already rejects.
- NEEDS-HUMAN [impl] — **The `unshare` row has no value-taking `-l/--load-interp <file>` or `--owner <uid:gid>`.** Location: `targets/ubuntu-26.04/commands.toml:208-210`, checked against `unshare --help` on this host.
  - Same mechanism as `env -f`: proposal `unshare -l rm sudo -i` is `destructive`, not rejected. At run time unshare loads the file `rm` and runs `sudo -i`.
  - This one is less practical than `env -f`, because `-l` implies `--mount-binfmt` and needs a namespace that allows it.
  - The row also has no `--map-auto`, `--keep-caps` or `--mount-binfmt`.
- NEEDS-HUMAN [impl] — **The sudo row has no value-taking `-U/--other-user` and no flag `-B/--bell`.** Location: `targets/ubuntu-26.04/commands.toml:10-11`. Both appear in `sudo --help` (sudo-rs) and `sudo.ws -h` on this host.
  - Typed `sudo -U root -S true` and `sudo -l -U root -S true` are `privileged`, `rejected=False`. The gate reads `root` as the inner command, so it never sees `-S` as sudo's option. §5 rejects `-S` for every origin.
  - Low impact: no pipe, and `-U` only works in list mode.
  - In the safe direction, `-E --preserve-env` is declared as a plain flag, but sudo accepts `--preserve-env=list`. So typed `sudo --preserve-env=PATH apt update` is rejected as an "unknown `--` option" (an over-rejection the user will hit).
- NEEDS-HUMAN [human] — **The arity check keeps failing the same way, and the hand-maintained rows keep drifting from the real tools.** This is the fifth round in a row with option-arity drift: systemd-run `-d`, machinectl, watch `-q`, sudo.ws `-N`, and now env `-f`, timeout options after DURATION, unshare `-l` and sudo `-U`.
  - Iteration 10 item 6(b) asked to check the rows against each binary's `--help`. That check covers only the elevating rows, so the wrappers that can hide `sudo` (env, timeout, unshare) are not checked.
  - The human should decide whether to:
    - extend that check to every `runs-command-at` row, comparing each against `--help` on the target host, or
    - change the engine so an unknown option, or a gap between operand and inner command, on a wrapper row never lets a later word escape decisions A and D.

Attempted and not refuted: redirect moves through fds 3 and up, `{fd}`, `<>`, `/proc/$$/fd/0` and `/dev/fd/0/` (the shell layer rejects them). `coreutils --coreutils-prog=sudo` is harmless: coreutils has no sudo applet. `env -f ./echo sudo -i`, `env -f /dev/null …` and `unshare --owner 0:0 sudo -i` are caught by decision A, because the value word becomes an opaque command that names sudo.
<!-- pdca:leaf-complete -->
