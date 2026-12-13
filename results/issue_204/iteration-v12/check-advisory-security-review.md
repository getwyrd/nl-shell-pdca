# Advisory security review — issue 204 / gate-command-table-engine

**Attacker-reachable inputs this diff touches:** the model's proposal text (threat model "Where untrusted input enters" item 5). It also touches typed lines that hold text copied from untrusted output (items 1–2). Both flow through `nl_shell.gate.classify` → `rules.classify` (the new argv engine). The model reaches it with `origin="proposal"`; the user reaches it with `origin="typed"`. The `commands.toml` table is not attacker-reachable: `command_table.load` takes only a plain target id under `TARGETS_ROOT`, with no path, environment or cwd input (`src/nl_shell/gate/command_table.py:196-204`).

Rubric: `.oss-scanner/threat_model.md` (severity scale "How we rate severity"). Following the brief's review contract and earlier sign-offs, I did not re-raise these settled or deferred items: text effects / #205, `env SUDO_PROMPT=x sudo true`, `git bisect run`, group/subshell redirect attribution, pager/editor escapes, docker/lxd groups, and path-word resolution (#192).

## Findings

- NEEDS-HUMAN [impl] — **Medium** (same rating a previous round gave a §5 feed bypass: it breaks the "What must hold" sentence "the gate rejects … attributable pipes into sudo … when sudo is a command the gate reads", `.oss-scanner/threat_model.md`; I showed no password leak). **Where:** `src/nl_shell/gate/rules.py:71` together with `:91-92`. **Input and who controls it:** a model proposal, or a typed line pasted from untrusted text, that adds a `&>` / `&>>` redirect to an elevating command fed by a pipe. **What goes wrong:** `_stdin` picks the target fd with `"1" if op.startswith(">") else "0"`. The operators `&>` and `&>>` start with `&`, so they count as a redirect of fd **0**. The fall-through `else: fds[dest] = "closed"` then overwrites the walker's `pipe` fact for stdin. As a result, `feed-reject` (`rules.py:266`) never fires for sudo, su, doas, pkexec or the decision-D fallback. In bash, `&>` only redirects stdout and stderr, so the pipe still reaches the elevated process. I confirmed the walker reports `stdin.kind == "pipe"` and that `_stdin()` returns `"closed"` for `echo pw | sudo true &>/dev/null`. The same line without `&` (`>/dev/null`) is correctly rejected. **Reproducers** (run on the patched target with bashwalker 0.2.0, `target_id="ubuntu-26.04"`):
  - typed `printf 'id\n' | sudo -s &>/dev/null` → `privileged`, **rejected=False**. Without the `&>` it is rejected with the feed reason. This is a root shell fed commands from a pipe.
  - proposal and typed `printf x | doas tee /etc/x &>/dev/null` and `printf x | pkexec tee /etc/x &>/dev/null` → `privileged`, **rejected=False**.
  - proposal and typed `echo pw | sudo -k tee /etc/x &>/dev/null` and `echo pw | sudo tee /etc/x &>> log` → **rejected=False**.
  - typed `echo pw | su -c id root &>/dev/null` → rejected=False (the proposal is rejected only through other rules).

  **Fix:** map `&>` / `&>>` (and any operator starting with `&`) to fds 1 and 2, never to fd 0. **Tests:** `tests/test_gate_commands.py` has no `&>` case. The feed tests cover only the friendly redirect forms, so add the reproducers above (proposal and typed, each asserting rejection with the feed reason).

## What I checked with no finding

I probed both origins against the patched gate (bashwalker 0.2.0 from the instance `.venv`, loading `target/src` read-only). These all behave as the brief requires:
- **Sudo input options:** short, bundled, attached and long `=` forms (`-Su root`, `-kS`, `-uroot -S`, `--user=root --stdin`), unique long prefixes (`--std`, `--ask`), and an ambiguous `--pr`. All are rejected.
- **`-S` through wrappers:** `env`, `timeout -s KILL 5`, `nice -5`, `xargs`, `find -exec`/`-execdir … +`, `command -p`, `exec`, `builtin`, `time -p`, `stdbuf`, `setsid`, `flock`, `nohup`, `chroot`, `unshare`, `busybox`, `sudo sudo`, `sudo env sudo`. All are rejected.
- **Pipes into sudo through wrappers** (`env`, `timeout`, `nice`, `command`, `exec`, `time`, `stdbuf`, `setsid`, `nohup`, `xargs`): all rejected.
- **Stdin-path and dup forms:** `/dev/stdin`, `/dev//stdin`, `/dev/./fd/0`, `/proc/self/fd/0`, `0<&0`, `2<&0 <&2` are rejected. The reversed `<&2 2<&0` correctly comes out as no feed. The forms `>/dev/null`, `2>/dev/null`, `2>&1`, `>&2` and `2>&-` keep the feed fact.
- **Decision D:** `/usr/bin/sud? -i` and `x=sudo; $x -i` are rejected as proposals.
- **Elevation reaching inner shells and code runners:** `sudo -D / bash`, `sudo --user=root -- bash`, `doas -u root sh`, `pkexec --user root sh`, `run0 bash`, `sudo timeout 5 bash`, `sudo nice -n 1 python3`, `sudo xargs bash`, `sudo -u root -g root env -i bash` are all rejected as proposals.
- **Loader:** fixed root, plain target id, closed key set, and decision C when the table is missing or invalid (`gate/__init__.py` wraps any exception).

<!-- pdca:leaf-complete -->
