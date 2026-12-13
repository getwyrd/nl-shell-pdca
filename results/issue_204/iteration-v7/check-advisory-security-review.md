# Advisory security review: issue 204 / gate-command-table-engine

**Attacker-reachable inputs this diff touches:** model proposals (threat model input 5), handled by the new command engine (`src/nl_shell/gate/rules.py`) and the table (`targets/ubuntu-26.04/commands.toml`). Session-supplied word facts (input 4) reach the engine through unreadable command words. The table and inventory are reviewed, trusted data. The loader takes no path and refuses one that resolves outside `TARGETS_ROOT` (`src/nl_shell/gate/commands.py:333-341`).

Rated on the scale in `.oss-scanner/threat_model.md` ("How we rate severity"). I ran each probe through the public `nl_shell.gate.classify` on the patched tree at `$PDCA_TARGET`, using the instance venv's bashwalker.

## Findings

- NEEDS-HUMAN [impl] — **Medium** (this breaks a "What must hold" sentence; I showed no password leak). Locations: `src/nl_shell/gate/rules.py:386-392` and `.oss-scanner/threat_model.md:134-135`.
  - **Input:** a model proposal, or typed input, that sets `SUDO_PROMPT` or `SUDO_ASKPASS` with the `env` wrapper in front of `sudo`. The attacker steers it.
  - **What goes wrong:** the `env` row (and the `sudo` row) declare `assignments = true` (`commands.toml:30`, `:1075`). `_inner` then removes each `NAME=value` word and only raises to `mutating`, "sets a variable for the command". It never compares the name with `_SUDO_REJECTED` (`gate/__init__.py:78`, checked only for shell-layer assignments at `:241-242`). So the override reaches sudo and is not rejected. The patched threat model now says "The gate rejects … overrides of `SUDO_PROMPT` and `SUDO_ASKPASS` … when sudo is a command the gate reads". Here sudo is a command the gate reads (it reports "elevating command: sudo"), so that sentence claims more than the code does. Spec §5 (`v1.md:179`) also rejects "assignments … of `SUDO_PROMPT`". A custom `SUDO_PROMPT` is the condition ADR-0015 passthrough relies on not happening. Before this patch the stub classed the command `mutating` and the threat model made no "gate reads" claim, so the patch both creates the claim and ships the gap.
  - **Reproducers:**
    - Not rejected (proposal and typed): `env SUDO_PROMPT=x sudo true`, `env -i SUDO_PROMPT=x sudo true`, `env -- SUDO_PROMPT=x sudo true`, `env SUDO_ASKPASS=/tmp/x sudo true`. Each comes back `privileged`, `rejected=False`.
    - For comparison, rejected: `SUDO_PROMPT= sudo true` and `export SUDO_PROMPT=x`.
  - **Test gap:** `tests/test_gate_commands.py` has no `SUDO_PROMPT`/`SUDO_ASKPASS` case, so it covers only the prefix-assignment form.
  - **Fix (either one):** reject a `_SUDO_REJECTED` name in the `assignments` loop when an elevating row follows, and add these cases to the test. Or, if protected-variable names are #206's (brief scope), narrow the threat-model and spec sentence to shell-level assignments and add a Known-gaps entry naming #206.

- NEEDS-HUMAN [human] — **Low** (class 1 inventory drift, which the brief makes human-adjudicated). Location: `targets/ubuntu-26.04/inventory.toml`.
  - **What I did:** I re-ran `scripts/harvest_inventory.py --output <scratch>` on this host. It reports the same `host_version`, "26.04.1 LTS (Resolute Raccoon)".
  - **Two setuid-root binaries are missing from the checked-in inventory and have no row:** `/usr/bin/newuidmap` and `/usr/bin/newgidmap` (`table.lookup` returns `None`). As proposals they get only the decision A `mutating` floor. They do not give a root shell, so the impact is low, but the class 1 property ("every setuid binary has a row, even one that just says it does not elevate") does not hold on this host.
  - **Also missing from the inventory, but they have rows:** `newgrp` (setuid), `sg`, `machinectl`, `mkfs.bfs`, `mkfs.cramfs`, `mkfs.minix`.
  - **In the checked-in inventory but not on this host:** `ruby*`, `irb*`, `erb*`, `gem*`, `wish*`, `perltex`, `js`, `nvtop`.
  - **Decision needed:** the two hosts differ although both report the same version. A human should decide which host is the reference, then regenerate and add the missing rows. The coverage test only checks the checked-in file, so it cannot catch this.

## Checked, no finding

- **Last round's findings are fixed:**
  - xargs now appends an unread word (`rules.py:384-385`): `echo -i | xargs -o sudo`, `xargs -o -a f sudo`, `xargs --open-tty sudo`, `xargs sudo < f` and `xargs -0 sudo` are all rejected.
  - `systemd-run` now elevates: `-t bash`, `--pty bash`, `-S` and `--shell` are rejected as proposals.
  - Unknown stdin counts as a possible feed (`rules.py:79-85`): `echo pw | ~/sudo true`, `echo pw | $x true` and `cat <<E | ~/sudo tee /x` are rejected.
- **Sudo family and §5:**
  - Rejected: bundled and attached forms (`-iS`, `-uroot -S`, `-ARGH`), long options and their prefixes (`--stdin`, `--std`, `--pr=x`, `--askpass`), `"sudo" -S`, `\sudo`, `s''udo`, `./sudo-rs -S`, `~root/sudo`, `~+/sudo`.
  - Rejected as proposals: `doas -s`, `doas sh`, `run0`, `pkexec --user root bash`, `su -c`, `su - root`, `su -s /bin/bash`, `machinectl shell`, `busybox su`, `busybox sudo -i`.
- **Wrappers with their option forms** (`nice -n 1 --`, `--adjustment=`, `timeout -k 1 5`, `env -C`/`--chdir=`/`-vi`, `stdbuf -i0 --`, `setsid -w`, `time -o f`, `watch -x`/`--`, `nohup --`, `exec`, `command`, `find -exec/-okdir`): `sudo -i` inside is privileged and rejected as a proposal. `watch -n1 sudo -S id` is rejected.
- **Decision D:** `find . -exec $x {} \;` is rejected for both origins.
- **§4 destructive list** (`v1.md:116-120`): every listed form, including long, bundled and `kill -s KILL -1` spellings, comes out at least `destructive`. `pkill`/`killall` are `mutating`, but the spec does not list them.
- **Resource use:** I tried 2000 nested `env`, 600 nested `find -exec`, 800 `xargs -I%`, 2700 unreadable `-S` words, 1000 piped `$x -S` and 2000 unknown long options, each capped at 8 KiB. Every case finishes in under 0.1 s and comes back privileged and rejected (decision C for nesting or the work budget). No hang and no crash.
- **Loader:** fixed path with containment check (`commands.py:333-341`). It reads no environment, cwd or HOME.
- **Not raised (brief scope):**
  - Text-runner payloads, decision B (`ssh localhost sudo -i`, `env -S 'sudo -i'`, `flock -c`, `sg`), are #205.
  - Rowless wrappers (`chrt`, `nsenter`) are recorded gaps.
  - Over-raises such as `xargs -I{} rm -rf {}` → rejected fail closed and are not security defects.
<!-- pdca:leaf-complete -->
