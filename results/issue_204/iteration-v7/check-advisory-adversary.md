# Adversarial review — issue 204 / gate-command-table-engine (iteration 7)

Toolchain was available: the instance `.venv` with bashwalker 0.2.0. Every claim below was
re-run against `$PDCA_TARGET` through the public `nl_shell.gate.classify`.

## Evidence (C4 red→green)

- I re-ran the red leg myself on a clean `git archive HEAD` copy of the target, with only
  `tests/test_gate_commands.py` added. Pre-fix, the only tests that pass are the
  recorded-gap groups (`test_class7_floor_documented_not_raised`,
  `test_class7_floor_path_gap_documented_not_raised`), the `[`-builtin negative
  (`tests/test_gate_commands.py:716`) and `test_spec4_wrappers_are_at_least_mutating`
  (`tests/test_gate_commands.py:475`, which only checks a floor). The "take the inner
  class" claim is checked separately, and that test does go red
  (`tests/test_gate_commands.py:489`). Every case goes through public `classify`; none
  goes through a parallel copy of the engine. **I could not refute the C4 evidence.**

## Findings

- NEEDS-HUMAN [human] — **The patch rejects more typed input than the brief allows.
  Typed `$x -i`, `$EDITOR f` and `$'\x72m' -rf build` are now rejected, but the brief says
  they are `privileged` and not rejected** (`brief.md:260-261`). The cause is
  `src/nl_shell/gate/rules.py:79-85`. `feed_reason` treats stdin `unknown` as "a pipe …
  cannot be ruled out", and `rules.py:164-165` rejects on that for every origin.
  bashwalker 0.2.0 reports stdin `unknown` for any invocation whose command word is not
  literal. I checked this with `parse.shell_layer('$x -i')`, which gives
  `Stdin(kind='unknown')`. So every typed unreadable command word is rejected, and the
  accepted cost in the brief (only `git log | $PAGER` and `$EDITOR -p a b`) becomes "every
  `$VAR …` line".
  - The tests were rewritten to match the code, not the brief:
    `tests/test_gate_commands.py:690-692` (`test_decision_d_typed_unproven_stdin`) asserts
    `rejected=True` for exactly the three commands the brief says are not rejected.
    `test_decision_d_typed_privileged` (`:695-697`) drops the `rejected=False` check.
  - `tests/test_policy_gate.py:192-193` change the typed `rejected` flag False→True. The
    brief (`brief.md:331-333`) allows only the raise to `privileged` there.
  - **The same rule reaches typed `sudo` with an ordinary file redirect.**
    `sudo tee /etc/hosts < hosts.new`, `sudo patch -p1 < fix.diff`,
    `sudo mysql < dump.sql` and `sudo apt install x < /dev/null` are all rejected typed,
    via `rules.py:253` (`rejects_feed` + `unknown`). The brief's stdin rule
    (`brief.md:97-99`) extends the §5 pipe rule only to `/dev/stdin`, `/dev/fd/0` and
    `/proc/self/fd/0`. Spec §5 lists pipe, here-doc and here-string.
  - The builder wrote this into the spec (`docs/design/specs/policy-gate/v1.md:182-184`,
    "Unknown stdin must be treated as a possible feed, even when it turns out to be a
    terminal or a regular file"). The threat model now records it as a known gap
    (`.oss-scanner/threat_model.md:272-275`).
  - Rejecting more is the fail-safe direction, and it closes the prior round's
    `~/sudo` / `$x` pipe finding. But it settles a conflict between that Check finding and
    the brief's explicit Success criterion by itself, without the human. The human must
    decide which one wins. One option is to keep the `unknown`-means-feed rule only for
    rejecting options and `rejects_feed` rows when a pipe or redirect is actually present
    in the line, rather than for every unknown.
- `echo pw | run0 true`, `echo pw | machinectl shell` and
  `echo pw | systemd-run --pty true` are typed `privileged` and not rejected. The `run0`
  row (`targets/ubuntu-26.04/commands.toml:169-177`) has no `rejects_feed`, but `pkexec`,
  another polkit front end, does (`:134`). This matches spec §5's list
  (`v1.md:180`: sudo/su/pkexec/doas), so it is not a defect here. It is an inconsistency
  for whoever owns §5 to note.
- `sudo vi`, `sudo vim.tiny`, `sudo less`, `sudo man` and `sudo journalctl` are
  `privileged` and not rejected as proposals. Their `!sh` / pager escapes give a root
  shell. These binaries are outside the brief's class-1 inventory definition
  (`brief.md:110-116`: shells, interpreters, setuid), so this is not a defect in this
  diff. I note it only because `rules.py:181` (`row.runs_code`) is the only rule for "a
  shell under elevation", and it sees only rows.

## Attempted, could not refute

All of the following hold as the brief requires:

- **Prior-round findings are fixed.** `xargs -o sudo`, `xargs -a f sudo`,
  `xargs --arg-file f sudo` and `xargs -o -- sudo` are rejected through `effect.appends`
  (`rules.py:384-385`). `systemd-run bash`, `--scope`, `--pty` and `-p User=root` now
  elevate and are rejected. `~/sudo -S true` and `echo pw | ~/sudo -S true` are rejected.
- **Wrapper option grammars.** Short, attached, long, `=`, abbreviated-unknown and `--`
  forms of `env`, `nice`, `timeout`, `stdbuf`, `setsid`, `flock`, `watch`, `nohup`,
  `time`, `command`, `builtin`, `exec`, `strace` and the `busybox` applets all reach
  `sudo -i` and reject it.
- **Opaque wrappers.** `chrt`, `ionice`, `taskset`, `nsenter` and `ltrace` are caught by
  decision A.
- **sudo-family rejecting options.** `-nS`, `-Su`, `-uroot -S`, `-kS`, `-lS`, `-vS`,
  `--std`, `--stdin=x`, `--prompt x` and `--prompt=x` are rejected, and so are the same
  forms under `$x`. The tilde variants (`~root/`, `~+/`, `~-/`, `~/bin/../sudo`) are
  rejected. Unreadable inner words under `env`, `nice`, `xargs`, `find -exec`, `busybox`,
  `command`, `exec` and `time` are rejected.
- **find inner commands.** Multiple `-exec`/`-ok` clauses, a `+` terminator, and a
  non-literal word before the terminator are all handled.
- **Elevated code-running options.** `tar -I`, `-F`, `--checkpoint-action`,
  `ssh -o`/`-F`, `rsync -e` and `crontab -e` are rejected under `sudo`.
- **Destructive rows.** `rm`, `chmod`, `chown`, `kill -1`, `find -delete`, `mkfs*`,
  `wipefs`, `systemctl` verbs, `git push` (`-f`, `+ref`, `:ref`, `--mirror`, `--delete`)
  and `git reset --hard` are all at least `destructive`.
- **Loader.** It uses a fixed path with an `is_relative_to` check
  (`src/nl_shell/gate/commands.py:334-341`). `functools.cache` does not cache a failure,
  so decision C repeats on every call.
- **Out of scope here.** `PATH=x >/dev/null; cat` is now rejected, but that is a
  bashwalker misparse (it treats `;` as the command word), so it belongs to bashwalker,
  not this patch.

<!-- pdca:leaf-complete -->
