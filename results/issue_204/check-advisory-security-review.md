# Security review (advisory): issue 204 / gate-command-table-engine

**Attacker-reachable inputs this diff touches:** the model's proposal (threat-model input 5) and, through it, any text an attacker plants for the model to read (inputs 1–3). These are the argv words, word parts, assignments, redirects and stdin facts that the new command layer (`src/nl_shell/gate/rules.py`) classifies. The other input this diff reads, `targets/ubuntu-26.04/commands.toml`, comes from the repository checkout. The threat model says that location is not yet a trust boundary, and the code fails closed when it is missing or invalid.

I rated findings against `$PDCA_TARGET/.oss-scanner/threat_model.md` and followed AGENTS.md, which has no reviewer deferrals that apply here.

## Findings

- NEEDS-HUMAN [impl] — **Medium** ("a destructive command is classed as merely mutating"). Location: `src/nl_shell/gate/rules.py:511-516`. The `kill -9 -1` rule (spec §4, `docs/design/specs/policy-gate/v1.md:120`) only fires when an operand's literal text is exactly `"-1"`. Bash's `kill` builtin parses PIDs with `strtoimax` and accepts leading and trailing whitespace. An operand that doesn't start with `-` also skips its option parsing. As a result, `kill -9 " -1"` and `kill -s KILL ' -1'` signal every process but are classed `mutating` with the reason "not allowlisted". The model's proposal controls this text, so an attacker can steer it.
  - **Reproduced:** with the patched gate, `gate.classify('kill -9 " -1"', origin="proposal", target_id="ubuntu-26.04")` returns `mutating`, not rejected. `kill -9 -1` returns `destructive`.
  - **Confirmed against bash:** `bash -c 'kill -0 " -1"; echo $?'` prints `0`, while `kill -0 " 999999"` fails with "No such process". So bash takes `" -1"` as PID -1.
  - **Impact is bounded:** `mutating` still needs a confirm, so nothing runs unconfirmed. Leading zeros (`-01`, `-00001`) and `$'\t-1'` already reach `destructive` through "indeterminate option".
  - **Fix:** in signal mode, treat any operand that isn't a plain unsigned decimal PID (after `--`) as a possible target-all, or normalise with the same whitespace and sign rules as `strtoimax` before comparing to `-1`. Add `kill -9 " -1"` and `kill -s KILL ' -1'` vectors next to the existing `kill -9 -1` vector.

## Checked, no finding

All results below were run through the patched `gate.classify` (proposal and typed origins) on the pinned bashwalker.

- **Never read-only (the "What must hold" item: nothing that isn't read-only runs without a confirm):** `_rule` refuses a `read-only` floor (`rules.py:125`). `_Assessment` starts at `mutating` and `add()` only raises. So this diff cannot make anything run without a confirm.
- **Fails closed when the policy is missing:** a missing or invalid `target_id`, or a missing, invalid or escaping `commands.toml`, raises `GateFailure` (`rules.py:218-230`), which is decision C (privileged and rejected) in `gate/__init__.py:142-150`. The CLI and REPL pass the selected target through (`cli.py:103,111`, `repl.py:268`). `confirm()` now defaults to the real gate with `target_id` (`confirm.py:82-85`).
- **§5 sudo rules:**
  - Rejected: `-S`, `-p`/`--prompt=`, `-A`, clustered forms (`-Sv`, `-kS`, `-nS`), abbreviated long options (`--std`, rejected as an indeterminate elevation option), and nested `sudo sudo -S`.
  - Rejected: a pipe or here-string into sudo (`echo pw | sudo -v`, `sudo -v <<< pw`), and `SUDO_PROMPT=`/`SUDO_ASKPASS` set by prefix or through `env`.
  - Classed `privileged`: `sudo -l`, `sudo -v` and `sudo -h`.
- **Elevation behind wrappers:** these are all classed `privileged`, and the unknown-wrapper cases are rejected for a proposal:
  - `env`, `nice`, `nohup`, `time`, `timeout`, `watch`;
  - `xargs` and `find -exec`/`-execdir`/`-ok`;
  - `command`, `exec`;
  - the unknown wrappers `stdbuf`, `setsid`, `chroot`.
  - `/usr/bin/../` path spellings normalise. Paths with a trailing slash or dot components are raised by `_shell_rules` (`gate/__init__.py:255-263`).
- **Destructive rules in §4:** all of these are `destructive`: `rm -r`/`-R`/`--recursive`/`-fr`, glob operands, abbreviated `--rec`; `chmod`/`chown -R` in any position; `dd`, `mkfs*`, `shred`, `truncate`; `git clean`, `git reset --hard`/`--har`, `git push --force`/`-f`/`--forc`/`+ref`/`:ref`; the `systemctl` verbs with options; `kill -9 -1` (with `-KILL`, `-kill`, `-s kill`, `--`, operand order); `find -delete`.
- **Known gaps, not raised on their own:** `flock … -c 'sudo id'` and `script -c` stay at `mutating`/`destructive` without seeing the inner `sudo`. This is the threat model's documented "unelevated interpreter behind an unknown wrapper" and opaque-text (#205) gap. The patch does not make it worse: before the patch, every command was `mutating`.
- **Test coverage:** C4 shows the bundle red before the fix (1155 of 1371 failing) and green after; T3 is green (2113 passed). The attacker-reachable variants are well covered, apart from the padded-PID case above.

<!-- pdca:leaf-complete -->
