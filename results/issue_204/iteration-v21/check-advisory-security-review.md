# Advisory security review: issue 204 / gate-command-table-engine

**Attacker-reachable inputs this diff touches:** the model's proposal (threat-model input 5) and, through it, untrusted text that steers the proposal (inputs 1–3). Both now reach the new command layer `src/nl_shell/gate/rules.py` (`classify`, `_Assessment.command/evaluate/scan/conservative/find_actions`) through `gate._classify` (`src/nl_shell/gate/__init__.py:159,197`). Typed input and the policy file (`targets/ubuntu-26.04/commands.toml`) are trusted.

Rubric: `$PDCA_TARGET/.oss-scanner/threat_model.md` (as patched). Also checked `AGENTS.md` (no reviewer deferral list applies). The brief already settles the class-7 floors (Git config options, tar `--to-command`, ssh `-F`/`-o` stay `mutating`), executable text staying opaque (#205), `trap` stored code (#206) and the unknown-wrapper interpreter gap, so I did not raise them as findings.

## Findings

- NEEDS-HUMAN [human] — **No rated severity** (nothing is classed lower; this is a policy-scope question). `targets/ubuntu-26.04/commands.toml:241` (git `-c`/`--config-env`), `:645` (tar `--to-command`) and `:650` (ssh `-o`/`-F`), evaluated in `src/nl_shell/gate/rules.py:368-405`. **Input:** a model proposal that untrusted text can steer. **What goes wrong:** the class-7 exemption has no effect on these options, so it still applies when they run as root. The proposal `sudo git -c core.pager=sh log` gives `privileged`, **not rejected**. `sudo ssh -o ProxyCommand=sh h` and `sudo tar --to-command=sh` do the same. The elevated text-runner forms are rejected: `sudo bash -c x`, `sudo env -S …`, and `sudo tar --to-command=sh -xf a`, which is rejected only because `-xf` is undeclared. Brief §B says "an elevated proposal … invoking a text runner … rejects", and it limits the class-7 exemption to the `mutating` floor "absent an independent effect". It does not say whether elevation counts as such an effect. The impact is bounded: the verdict stays `privileged`, so it always needs a confirm, and a tainted proposal still goes through clean-room re-derivation. **Reproducer:** `gate.classify("sudo git -c core.pager=sh log", origin="proposal", target_id="ubuntu-26.04")` returns `('privileged', rejected=False)`. The existing control `tests/test_gate_commands.py:144-146` covers only the unelevated form. A human should decide whether the class-7 exemption also covers elevated proposals. If it should not, give these options a `text` effect only under elevation and add elevated regression cases.

## Checked, no finding

I ran about 250 proposal and typed probes against the patched gate, using the pinned bashwalker 0.2.0 / tree-sitter venv on this host:

- **§5 sudo rules.** These are all rejected for both origins:
  - clustered `-S`/`-p`/`-A` (`-kS`, `-Sk`, `-px`, `-uroot -S`, `-C3 -S`, `-hhost -S`);
  - long and `=` forms, and ambiguous abbreviations (`--std`, `--pro=x`), which reject as indeterminate;
  - `--preserve-env` union arity;
  - `SUDO_PROMPT`/`SUDO_ASKPASS` set by prefix, `env`, `sudo VAR=`, `systemd-run -E`, `export`, `declare`, `readonly`, `local` or `typeset`;
  - pipe and here-string feeds, including through wrappers (`echo pw | nice sudo …`);
  - `sudo` behind `nice`/`nohup`/`time -p`/`timeout -k`/`env -C`/`command -p`/`exec -a`/`xargs -a|-o`/`find -exec|-okdir`, nested `sudo`, unknown wrappers (`strace`, `stdbuf`, `setsid`, `flock`, `chroot`, `unbuffer`), quoted, escaped, `$'…'` and non-literal spellings, and system-directory or tilde paths.
- **Shell opening and §B opaque code.** `sudo -i/-s/--login/-Es`, `su -`, `doas -s`, `pkexec bash`, `run0 bash`, `systemd-run --shell` and `machinectl shell` reject proposals. `bash -c su`, `sh -c su`, `script -c su`, `sg users -c su`, `tmux -c su` and `watch su` are privileged and rejected (round-20 item 3). Interpreters, `eval`, `source`, `mapfile -C`, `complete -C`, `bind -x`, `bash --rcfile` and `env -S` are at least `destructive`.
- **§4 destructive cases.** These are all `destructive`:
  - `rm` recursion in every spelling (clusters, after operands, `--recursive`, quoted `'-rf'`) and non-literal operands or options;
  - `chmod`/`chown -R` after operands;
  - `find -delete`/`-exec`, also behind `stdbuf`/`ionice`;
  - `git push -f`/`--prune`/`+ref`/`:ref`, `git reset --hard`, `git clean`;
  - the `systemctl stop|mask|…` family;
  - `dd`/`mkfs*`/`shred`/`truncate`;
  - every SIGKILL spelling at `-1`.

  `rm -- -r` and `kill -TERM -1` correctly stay `mutating`.
- **Early exits.** The `query-names` return (`rules.py:374-376`) is reached only by `command -v/-V`, which runs nothing. The `query` return (`rules.py:443`) comes after the floor and the feed check, so `sudo -l -S` still rejects.
- **Resource exhaustion and hangs.** Adversarial 8 KiB inputs fail closed in under 40 ms with decision C ("command work budget exhausted"). I tried 40× `sudo --preserve-env`, which doubles the work at each level through the union arity at `rules.py:600-603`, as well as 1500× `nice`, 800× `foo sudo`, 600× `find -exec find` and 1000× `xargs`. Deep recursion is also caught as an internal error, which is decision C.
- **Trust boundary for loading.** `rules.load` (`rules.py:202-214`) takes only a plain ID under the package-relative `TARGETS_ROOT`, with resolved-path containment. A missing or None `target_id` gives decision C through `confirm.py:82-83` and `repl.py:267`, which fails closed. This matches the patched threat-model text that checkout selection does not establish live trust.
- **Live audit (`tests/gate_usage.py:31-50`).** It runs fixed helper paths with fixed `--help`/`-h` arguments, `stdin=DEVNULL`, a scrubbed environment and a 5 s timeout. No classifier or attacker input reaches it, so it is not attacker-reachable. The C4/T3 failures (`EACCES` on `/usr/libexec/sssd/*`, `gate-logs/C4-verify.log`) are a gate and correctness matter for the reviewer, not a security finding.
- **Test coverage of the attacker path.** `tests/test_gate_commands.py` checks proposal and typed origins, rejection flags and reasons for the §5 and elevation cases above. The only uncovered attacker-shaped case I found is the elevated class-7 form in the finding above.

<!-- pdca:leaf-complete -->
