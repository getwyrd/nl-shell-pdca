# Advisory security review — issue 284 (gate-classify-literal-bash-text)

**Attacker-reachable inputs touched:** the model's proposal (threat model input 5) and typed command text. Both now reach the shell layer and command layer twice: once as the outer command, and once as the literal `-c` operand, here-string or here-document script, or sole `eval` operand that `rules.py:468` `immediate()` queues. That nested text is classified in place of the old `runs code the gate cannot read` floor.

I checked every probe below with the patched `nl_shell.gate.classify` (target `ubuntu-26.04`, both origins). I also ran the same probes against the pre-patch `src/` + `targets/` from `HEAD`.

## Findings

- NEEDS-HUMAN [impl] — **High** ("a privileged or destructive step is classed lower"). The code path is `src/nl_shell/gate/rules.py:468-492` (`immediate`, which drops the opaque floor and queues the text) together with the `trap` row at `targets/ubuntu-26.04/commands.toml:550` (`operand_role = "stored-code"`, class `session-altering` only). The input is a model proposal (untrusted) or typed text whose clean-launcher `-c` operand sets a trap. In the live session, trap "stored code" is a known gap awaiting #206 because it runs later. In the fresh `env -i … bash --noprofile --norc` that this patch now trusts, an `EXIT` trap runs **immediately, as part of the same confirmed command**. Removing the opaque floor therefore pushes past the #206 gap instead of leaving it covered. Reproducer, proposal origin:
  - `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'trap "sudo rm -rf /" EXIT'` gives `session-altering`, reasons `('not allowlisted','session builtin')`, not rejected. Before the patch it was `destructive` / `runs code the gate cannot read`.
  - `… -c 'trap "rm -rf ~" EXIT'` and `… -c "eval 'trap \"rm -rf ~\" EXIT'"` give the same `session-altering` result. Note that the direct `eval 'trap …'` is still `destructive`.
  - `sudo /usr/bin/env -i … -c 'trap "rm -rf /" EXIT'` as a proposal: before the patch it was rejected (elevated proposal + opaque). Now it is `privileged` and **not rejected**.
  - `… -c 'trap "sudo -S true" EXIT'` also escapes the `forbidden stdin option` rejection that a direct `sudo -S` would get. That rejection exists because the password must stay in the PTY (ADR-0015). Whether a real password could leak this way is **unconfirmed**: no PTY run was done.

  A privileged step classed `session-altering` also skips clean-room re-derivation for a tainted proposal, which runs only at `privileged`. The new `tests/test_gate_text.py` has no stored-code payload (`grep trap` finds nothing), so it tests only friendly nested text. Fix options the builder can apply:
  - keep the opaque floor (and the elevated-proposal reject) when a nested fresh-shell text (`text.stdin is not None`) contains a stored-code operand row with operands. At minimum this covers `trap`, with `ERR`/`DEBUG`/`RETURN` included;
  - or treat those operands as immediate text.

  Either way, add these reproducers for both origins.

- Observation (not tagged; parity the brief asks for): nested text whose walk is untrusted under Rule 1 now gets direct-input parity instead of the opaque floor. Typed `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'hash -p /usr/bin/rm ls; ls -rf ~'` changes from `destructive` (before the patch) to `session-altering`. The direct top-level form already gets `session-altering`, so the gap existed before; proposals are still rejected (`unparseable proposal: hash -p …`). The brief explicitly asks for this parity (the `true &&` assertion), so I'm only noting it here, not filing it.

## Checked, no finding

- **Launcher identification (`rules.py:456-466`, `commands.toml:231,398`).** Each of these keeps the opaque floor:
  - bare `env`
  - bare `bash`
  - `rbash`
  - `env -i -i`
  - `BASH_ENV=` before bash (proposal also rejected)
  - `-O`, `--posix`, `--rcfile`, `-x`, `-s`, `-i`, a repeated `--norc`
  - extra `-c` positional words
  - `timeout` wrappers

  `/usr/bin/env -i LC_MESSAGES=C -- /usr/bin/bash …` and `-u X` / `-C /tmp` variants are classed by their real child (`--` or `-u`). I confirmed against real GNU `env` that it runs `--` and fails with exit 127, so nothing is hidden. The pre-patch code gives the same result.
- **Composition.** Elevation (`sudo` outside or inside) stays `privileged`. Each of these survives nesting:
  - `>&3` descriptor rejection
  - hidden-character check (runs on the decoded nested text)
  - `forbidden stdin feed` for a nested `sudo` reading an inherited literal or feed
  - `recursive removal`
  - `signals all processes`
  - `BASH_ENV`/`PS4` code-variable warnings
  - alias/function/`enable`/`shopt` untrusted-tree flags
- **Stdin-script integrity (`__init__.py:207-213`, `rules.py:290-358`, `:790`).** Each of these keeps `destructive` / opaque:
  - competing readers (`true; cat`, `read -r x; …`)
  - `exec 0<…`
  - `eval` in a stdin script
  - `>&0`, `1<&0`, `>>/dev/stdin`, `>/dev/fd/0`, `<>`
  - `source /dev/stdin` / `. /dev/stdin`
  - nested `bash` / clean launcher on an inherited feed

  An inner here-string supersedes the inherited stream as intended.
- **Budgets (`parse.py:262-271`, `rules.py:280-289`).** One `WalkBudget` and one `CommandWork` are created per top-level `_classify`, so they cannot leak across calls. bashwalker 0.2.1 returns `ParseRefused` for `max_work` of 0, 1 and -1, so an exhausted remainder fails closed (decision C) and never means "unlimited". `Limits(max_work=…)` keeps the 8 KiB input and depth-100 limits for each nested walk. The nested queue is bounded by both allowances.
- **Gates.** C4 passed (67/377 red before the fix, green after) and the T3 suite passed (see `gate-logs/`); I did not re-run them.

<!-- pdca:leaf-complete -->
