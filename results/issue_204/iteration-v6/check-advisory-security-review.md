# Advisory security review: issue 204 / gate-command-table-engine

**Attacker-reachable inputs this diff touches:** the model's proposal text (threat model "Where untrusted input enters" item 5). It flows through `nl_shell.gate.classify` into the new command-table engine (`src/nl_shell/gate/rules.py`) and the new loader (`src/nl_shell/gate/command_table.py`). Typed input also goes through the engine, but the threat model trusts it, so typed-only findings matter only as spec conformance. `commands.toml` is reviewed data, loaded from a fixed root; it is not attacker input.

I rated each finding on the scale in `.oss-scanner/threat_model.md` §"How we rate severity". I followed `AGENTS.md`. All reproducers were run against the patched tree at `$PDCA_TARGET` with the instance venv (bashwalker 0.2.0), through the public `classify(cmd, origin=...)`.

## Findings

- NEEDS-HUMAN [impl] — **High**, `targets/ubuntu-26.04/commands.toml:886-898` (the `systemd-run` row). **Input:** a model proposal (attacker-steerable). **What goes wrong:** the row has no `elevates` effect. Only `--uid` and `--gid` carry it. But `systemd-run` without `--user` asks the system manager to run the unit, as root by default, after polkit authentication. `/usr/bin/run0` is a symlink to the same binary, and its row (`commands.toml:115-129`) is `elevates`. So a root shell or root write is classed `mutating` and not rejected. That is "a privileged step is classed lower", and it gets past the "elevation reaches inner commands" rule. The brief only puts `systemd-run --user -M root@.host` out of scope. **Reproducers (proposal):**
  - `systemd-run --pty bash` → `mutating`, rejected=False ("not allowlisted", "opens a shell with no command").
  - `systemd-run --wait cp /tmp/x /etc/sudoers` → `mutating`, not rejected.
  - Compare `run0 --pty bash` → `privileged`, rejected.
  
  Also, `systemd-run --uid 0 --pty bash` is `privileged` but **not rejected**. An option-level `elevates` effect raises the class (`rules.py:285-287`) but never sets `elevated` for the inner argv. Only a row-level effect does that (`rules.py:219`), so the inner `bash` is not checked under elevation. **Fix direction:** give the system-mode row `elevates`, with `--user` as the non-elevating case. Make option-level `elevates` propagate to the inner argv. Add `systemd-run --pty bash` and `systemd-run --uid 0 --pty bash` as rejected-proposal cases in `tests/test_gate_commands.py`. No such case exists today.

- NEEDS-HUMAN [impl] — **Medium** (it breaks the "What must hold" sentence at `threat_model.md:134-135`, "the gate rejects … pipes into sudo when sudo is a command the gate reads"; no password leak is shown), `src/nl_shell/gate/rules.py:222`. **Input:** a proposal, or typed input, with a pipe or here-doc into a command word that is a tilde path or an unreadable word. **What goes wrong:** bashwalker reports stdin `unknown` for every invocation in a line whose command word is not literal. This includes the leading-tilde form, so `~/sudo` reports `unknown` while `./sudo` reports `pipe`. The §5 feed check only fires for `stdin in {"pipe", "literal"}`. The threat model's property (3) says consumers treat `unknown` as the worst case, but this check treats it as no feed. Two cases follow:
  1. **Path lookup.** The patch reads `~/sudo` as the `sudo` row (brief: "Path lookup"), but the §5 pipe rule does not reach it. Proposal `echo pw | ~/sudo tee /x` → `privileged`, **rejected=False**, and `cat <<E | ~/sudo tee /x` is the same. Compare `echo pw | ./sudo tee /x` → rejected, and `~/sudo tee /x <<<pw` → rejected, because the here-string comes from the redirect list. That is a §5 bypass for a command the gate reads, which is inside this patch's review contract.
  2. **Decision D.3.** Typed `echo pw | $x tee /x`, `cat <<E | $x tee /x`, `git log | $PAGER` and `echo pw | ${x}` are `privileged` but not rejected. The brief requires them rejected with the §5 reason. These are the two red cases in `gate-logs/C4-verify.log` and `T3-suite.log` (`test_decision_d_typed_pipe`). Proposals are still rejected by D.2, so case 2 is conformance only.
  
  **Fix direction:** when the command word is unreadable or a tilde path, take the stdin fact from the pipeline or redirect position, not from the `unknown` the walker gives. Do not treat every `unknown` as a feed: that would over-reject `sudo cmd < file`. Add `echo pw | ~/sudo tee /x` (proposal, rejected) to the tests. Today the tilde case is only tested without a pipe (`tests/test_gate_commands.py:109`).

- NEEDS-HUMAN [human] — **High if in scope** (a privileged step is classed lower), and a coverage criterion rather than a code bug. Reference: `scripts/harvest_inventory.py` and the class-1 definition in `brief.md`. **Input:** a model proposal. **What goes wrong:** the class-1 inventory only covers setuid, setgid and file-capability binaries plus shells and interpreters. It misses elevation through a root daemon's socket. On this host the user is in the `docker` and `lxd` groups, and `/usr/bin/docker` exists. Both groups are root-equivalent. **Reproducers (proposal):**
  - `docker run --rm -it -v /:/h ubuntu chroot /h bash` → `mutating`, not rejected.
  - `docker run --rm -v /:/h alpine cp /h/tmp/x /h/etc/sudoers` → `mutating`.
  
  This was also `mutating` before the patch, so the patch does not make it worse. But the new threat-model text says the command layer "uses the fixed, reviewed Ubuntu command table", and the spec's class 1 claims coverage of every binary that elevates. A human should decide whether group-socket elevation belongs in class 1 for this child, or should be written down as a Known gap with an owning issue.

## Checked, no finding

- **Loader** (`command_table.py:148-153`): fixed root, `TARGET_ID` constant, no env, cwd or home lookup, and a resolved path confined to `TARGETS_ROOT`. A validation error raises into the decision-C sink (`gate/__init__.py:143-157`), and `@cache` does not cache the exception.
- **sudo-family option grammar** (`rules.py:68-96`, `:248-306`). Rejected as expected:
  - bundled forms: `-kS`, `-Sk`, `-sS`, `-Ssh`;
  - long prefixes: `--std`, `--as`, `--prompt=`;
  - unknown `--` prefixes (`--s`, `--pr`);
  - aliases: `sudo-rs`, `sudo.ws`, `sudoedit(-rs)`, `doas`;
  - decision D through `$x -uroot -S`, `$x --std`, `env $x -S`, `nice $x -S`, and `echo pw | xargs -I% % tee`.
- **Wrappers and decision A**: about 110 wrapper and option spellings around `sudo -i` were proposals, among them `timeout -k`, `env -u/-C/-P/-0`, `stdbuf`, `setsid`, `flock -w`, `xargs -a/-d/-E/-n/-P`, `time -o/-f`, `strace -e/-s`, `chrt`, `ionice`, `taskset`, `prlimit`, `setpriv`, `unshare`, `nsenter`, `chroot`, `exec -a/-c/-l`, `command -p`, `coproc`, `busybox <applet>`, `find -exec/-ok/-execdir/-okdir` and unknown opaque wrappers. All were rejected, apart from the decision-B text cases (`flock -c`, `script -c`) that the brief records as gaps.
- **Elevation reaching inner commands**: `sudo` followed by `-C/-R/-T/-g/-u#0/--chdir= bash`, `/bin/bash`, `./bash`, `/usr/bin/env bash`, `command bash`, `exec bash`, `find -exec bash`, `vi -c '!sh'`, `tar --checkpoint-action`, `rsync -e`, `zip -TT`, `docker run … sh` or `crontab -e` is rejected as a proposal. `sudo less|vi|git log|systemctl edit` stay `privileged` and confirmed, not rejected. That is consistent with the brief's argv-only rule and the "root shell the user opens" Known gap.
- **Resource use**: inputs of about 7.5–7.9 KiB (1900 nested `env`, 790 nested `timeout 5`, 1500 nested `nice` around `$x -i`, 600 nested `find -exec`, 780 nested `xargs -I%`) each classify in under 0.07 s. All end `privileged` and rejected. The engine's work list is iterative, with no recursion blowup.
- **Secrets**: no reason string newly echoes argument text, apart from the path command word, which goes through `escape` (`gate/__init__.py:139`). Nothing is logged.
- **Threat-model and spec text**: the ADR-0015 sentence is now scoped, and the four new Known gaps match the brief. The pipe-into-sudo claim is still false for `~/sudo` (second finding).
- **Other T3 failure**: `test_no_os_name_in_package_code` fails because of the name in `command_table.py:1,11`. It has no security impact.

<!-- pdca:leaf-complete -->
