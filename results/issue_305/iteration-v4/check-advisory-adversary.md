# Adversarial review: issue 305

**Result: refuted on one confirmed leak, with two smaller gaps.** I rebuilt the pinned toolchain in the scratch directory (bashwalker 0.2.1, tree-sitter 0.27.0, tree-sitter-bash 0.25.1). In the findings, `L` is the reviewed launcher and `FEED` is `forbidden stdin feed`.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:1325`: **the feed reaches `sudo` after a `find … {} +` action, and the gate does not refuse it.**
  - Failing cases, all `privileged`, `rejected=False`, no `FEED`, origin `typed`:
    - `L <<< 'x=1; find . -exec echo {} + -exec sudo ls \;'`
    - `L <<< '(find . -exec echo {} + -exec sudo ls \;)'`
    - `L <<< 'if true; then find . -type f -exec grep -l x {} + -exec sudo ls {} \; ; fi'`
  - The same `find` as a plain statement is refused, so the verdict depends only on the surrounding syntax.
  - Cause: `{} +` ends an action only when `self.in_full` is true, which it is not inside a compound command or after an assignment. The first action then swallows `+ -exec sudo ls`. Its command is `echo`, so rule 4 takes the real `sudo` for data. `placed` starts from `self.shown` and stays true, and `{}` passes `_fixed`, so neither guard fires.
  - Any data name triggers it (`echo`, `which`, `printf`, `ls`, `grep`), and so do `xargs` and `systemd-run` as the first command.
  - Ground truth on Ubuntu 26.04.1, bash 5.3.9, GNU find 4.10.0: with `readlink /proc/self/fd/0` in place of `sudo ls`, the first two shapes print the here-string's `pipe:[…]`.
  - A fuzz run with a harmless stand-in for `sudo` found 92 leaks in 9,843 scripts, all containing this construct. A second run without it found none in 11,443.
  - Likely repair: accept `{} +` as the terminator when `self.shown` holds too, or treat an action with an undecided `+` as not placed. Pin the compound forms; the new tests only use `\;` between actions.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:769`: **a loader variable set through a systemd property is missed.**
  - `L <<< 'systemd-run --pipe -p Environment=LD_PRELOAD=/x which sudo'` is not refused. The equivalent `-E LD_PRELOAD=/x` is refused, and pinned at `tests/test_gate_bash_stdin.py:408`.
  - Also not refused: `--property=Environment=LD_PRELOAD=/x`, `-p EnvironmentFile=/tmp/e`, `run0 --property=Environment=LD_PRELOAD=/x which sudo`, and `systemd-run --pipe -p "Environment=LD_PRELOAD=/x" xargs sudo ls`.
  - This contradicts the new spec text at `docs/design/specs/policy-gate/v1.md:267`: behind a wrapper that sets `PATH` or a loader variable for its command, neither rule 2 nor rule 4 holds. Only the `assignment`, `child-variable` and `environment-file` effects are checked, and `-p`/`--property` has no effect in the rows.
  - Same gap for another machine or root: `systemd-run --pipe -M c which sudo`, `systemd-run --pipe --root-directory=/x which sudo` and `run0 --machine=c which sudo` are not refused, although the spec withdraws both rules for `machinectl shell` for that reason (`v1.md:270`).
  - The gate verdicts were run. The systemd side was not: this session blocked `systemd-run`, so it rests on the documented meaning of these options.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/parse.py:172`: **rule 1 accepts relative names that can be the feed (minor).**
  - `L <<< 'sudo ls 2<&0 <stderr'` is not refused. With the working directory at `/dev`, `stderr` is descriptor 2, which `2<&0` has just made a copy of the feed. In real bash, `cd /dev; readlink /proc/self/fd/0 2<&0 <stderr` prints the here-string's pipe.
  - The code and `v1.md:233` already exclude relative `stdin` and `0` because the directory can be `/dev` or `/dev/fd`. `stderr`, `stdout`, `1` and `2` need the same treatment. This needs the session to be in `/dev` already: a `cd /dev` in the script is rejected for another reason.

## Attempted and not refuted

- **Red→green evidence.** Reproduced: 521 passed with the fix; 256 failed and 265 passed on the base with the new test file, matching `gate-logs/C4-verify.log`. The tests call the public `gate.classify`, not a copy. T3 (7,321 passed) was read from its log, not re-run. Both gates are genuine; they miss the first finding because no test puts `{} +` in a compound command.
- **"Learning about the feed only raises a verdict."** 15,000 generated commands compared with the base, both origins: no lower class, no lost reason, no lost rejection. Root inputs without `bash -c` were unchanged.
- **Name lookup.** `for PATH in …`, `${PATH:=…}`, `$'\x50ATH'`, `set -a` with a `for` loop over `LD_PRELOAD`, `read`/`printf -v`/`declare` on `BASH_CMDS[which]`, and `exec -a which sudo ls` are all refused.
- **Hidden arguments and wrappers.** Escaped blanks, `$` and `{}` words, interposed redirects, `xargs -oa f`, `env -S 'xargs -a f' sudo ls` and `setsid xargs -a f sudo ls` gave no further leak.
- **B′ feeds.** Pipes, `0<<<y`, `<<< y <&0`, and feeds into `{ …; }` or `( … )` around `bash -c 'sudo ls $x'` are refused.

<!-- pdca:leaf-complete -->
