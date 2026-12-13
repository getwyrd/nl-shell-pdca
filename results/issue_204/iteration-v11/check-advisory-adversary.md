# Adversarial review: issue 204 / gate-command-table-engine (iteration 11)

**Evidence I re-ran.** I ran `tests/test_gate_commands.py` on the patched `$PDCA_TARGET` with the instance venv (bashwalker 0.2.0). Result: 244 passed. Every case goes through the public `nl_shell.gate.classify`, so the tests exercise the production path. The frozen C4 log shows the red leg: 260 of 684 failed with `src/`, `targets/` and `scripts/` reverted. The frozen T3 log is green (1750 passed). I re-ran `scripts/harvest_inventory.py --output` into my sandbox on this Ubuntu 26.04.1 host, and the diff against the checked-in `inventory.toml` is empty, so there is no drift. I accept the red→green evidence. The two refutations below are inputs that the tests never reach.

- NEEDS-HUMAN [impl] — **A bracket glob after a leading tilde gets past decision D and the path lookup, and reaches the real `/usr/bin/sudo`.** Location: `src/nl_shell/gate/rules.py:60-64` (`command_name`). bashwalker 0.2.0 folds the glob into the first, unresolved part: for `~/[s]udo` the parts are `('~/[s]' unresolved, 'udo' literal)`. That meets the tilde-exception test "first part unresolved, the rest literal". The word's text then goes to the row lookup with the glob still in it (`[s]udo`), matches no row, and lands on `rules.py:192`: `mutating`, "path outside the system directories". Reproduced:
  - `~/../../usr/bin/[s]udo -i` as a proposal: `mutating`, **rejected=False**. `bash -c 'echo ~/../../usr/bin/[s]udo'` on this host expands to `/home/eddie/../../usr/bin/sudo`, so at run time this is a root login shell.
  - `echo pw | ~/../../usr/bin/[s]udo -S true`, typed: `mutating`, **not rejected**. The §5 `-S` rule and the pipe rule both miss.
  - The same thing happens with `~/[s]udo -i`, `~/sud[o] -i` and `~root/../usr/bin/[b]ash -c "$v"` (no decision B).
  - For contrast: `~/sud? -i`, `./[s]udo -i` and `/usr/bin/[s]udo -i` are all decision D (`privileged`, rejected), and literal `~/sudo -i` is rejected through the row.

  Fix: apply the tilde exception only when `parts[0].source` is a bare tilde prefix (`^~[^/]*$`, or that prefix plus `/`), and/or when the word's text holds no unquoted `[`, `*`, `?` or `{`. Treat anything else as decision D. Add `~/../../usr/bin/[s]udo -i` (proposal), `~/sud[o] -i` and typed `echo pw | ~/../../usr/bin/[s]udo -S true` to the decision-D group. You could also report the part split to bashwalker, but the engine can close this without a parser change.

- NEEDS-HUMAN [impl] — **The class-1 coverage harvest finds aliases by `realpath`, so it misses hard links. That leaves `/usr/bin/coreutils`, the uutils multi-call binary, with no row, even though it is the same file as the `env`, `nice`, `nohup`, `timeout`, `stdbuf` and `chroot` rows.** Location: `scripts/harvest_inventory.py:183-191`.
  - On this host, `ls -li` shows `/usr/bin/coreutils` and `/usr/lib/cargo/bin/coreutils/{env,nice,…}` share inode 14287598 (116 links), and `coreutils env echo hi` runs `env`.
  - The brief's class 1 asks for "every alias name pointing at the same file" (`brief.md:107-109`). It also says multi-call binaries get an applet row: `busybox`, applet = inner command, `commands.toml:935-937`.
  - With no row, `coreutils` is treated as an opaque command, which leads to these results:
    - `coreutils env $x -i` as a proposal: `mutating`, **not rejected**. Decision D does not reach the inner command word, whereas `env $x -i` is rejected.
    - `printf pw | coreutils env sudo -S true`, typed: `privileged`, **not rejected**. The §5 `-S` and pipe rules both miss, whereas `env sudo -S true` is rejected.
    - `coreutils env bash -c "$v"`: `mutating`, below the decision-B `destructive`.

  Fix: in the harvest, also match on `(st_dev, st_ino)`, which would list `coreutils`. Add a `coreutils` row in the busybox style, where the applet is the inner command, and add the three cases above as regressions. This is a class-1 data and harvest gap, not the recorded "opaque wrapper with no row" gap (`brief.md:156-160`), because the binary is the same file as reviewed rows.

**Attacks that did not break the fix:**
- **Sudo-family option arity.** I swept every `-<letter>` followed by `-i`, `-s` or `bash` on sudo, sudo.ws, sudo-rs, su, su-rs, pkexec, run0, doas, runuser, `machinectl shell` and systemd-run. Every proposal that was not rejected involves a real value-taking option eating the next word (`sudo -u -i` means the user is named `-i`). That matches `sudo-rs --help` on this host.
- **§5 feeds through stdin redirects.** I tried `< /dev/stdin`, `<&0`, `/proc/thread-self/fd/0`, `..` spellings and `<>`. The forwarding rule or the redirect rules reject them all.
- **xargs appending words.** `echo -i | xargs -o sudo` and `xargs -a f sudo` are now rejected, so the iteration-6 finding holds.
- **About 40 wrapper and option spellings around `sudo -i`.** I tried timeout, nice, env, setsid, flock, stdbuf, xargs, watch, unshare, setpriv and strace, plus opaque wrappers through decision A. All were rejected as proposals.
- **Load location.** With `TARGET_ID` pinned, the table loads from the fixed location.

I found no unwarranted claim in `check-gates.json`: C4, T3 and host-docs pass with matching logs, and T4 is deferred to publish. The reviewer's verdict could only be over-confident where it relies on the tilde exception and on the harvest being complete. The two findings above are exactly those cases.

<!-- pdca:leaf-complete -->
