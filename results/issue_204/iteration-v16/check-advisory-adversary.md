# Adversarial review — issue 204 / gate-command-table-engine (advisory)

Verdict: the red→green evidence holds, but the fix is **refuted on behaviour**. Six concrete inputs get a lower verdict than the brief or spec requires, and the tests do not pin the spec §4 destructive list. All probes called `nl_shell.gate.classify(..., target_id="ubuntu-26.04")` on the patched tree at `$PDCA_TARGET`; no classifier input string was executed.

## Refuted — the fix

- NEEDS-HUMAN [impl] — **`find --` switches off the whole find grammar.** `src/nl_shell/gate/rules.py:301` ends option scanning on `--` for every mode, and the find child/option branches at `rules.py:311` and `rules.py:323` both require `scan`. GNU find does not stop at `--`: on this host `find -- DIR -maxdepth 0 -exec /usr/bin/echo … \;` ran the `-exec` (findutils 4.10.0). Results:
  - typed `find -- . -delete` and `find -- . -exec rm -rf / \;` are `mutating`, "not allowlisted" (without `--`: `destructive`).
  - proposal `find -- / -exec sudo -i \;` is `mutating`, not rejected.
  - proposal `sudo -- find -- / -exec sh -c 'id' \;` is `privileged`, **not rejected**, with no B reason.
  - typed `find -- / -exec sudo -S true \;` and `printf pw | find -- . -exec sudo true \;` are `mutating`, not rejected.
  
  The only find cases in the tests are `tests/test_gate_commands.py:55-56`, neither with `--`.

- NEEDS-HUMAN [impl] — **An abbreviated sudo long option hides a later forbidden option on the proven path (typed).** On an undeclared option `rules.py:328-335` breaks out, and `rules.py:384-387` only runs `_opaque` on the rest. The "scan every later word for a forbidden option" loop (`rules.py:201-207`) is reached only from the conservative path. sudo.ws accepts unique long-option prefixes (`/usr/bin/sudo.ws --vers` printed the version here). Results:
  - typed `sudo --reset-time -S true`, `sudo.ws --reset-time -p x true` and `sudo --preserve-en -S true` are `privileged`, **not rejected**.
  - typed `setsid sudo --reset-time -S true` **is** rejected, so the proven path is weaker than the unproven one.
  
  This misses the brief's "conservative treatment of ambiguous long options where a sudo-family grammar could accept a rejecting spelling". Proposals are still rejected, through the unknown-option rule.

- NEEDS-HUMAN [impl] — **Ruling B (system-directory arguments) is evaded by path spelling.** `rules.py:80-81` compares `str(PurePosixPath(...).parent)` to `_SYSTEM_DIRS` without normalising `..` or a leading `//`. Results:
  - proposals `setsid /usr/bin/../bin/sudo -i`, `setsid //usr/bin/sudo -i` and `setsid /bin/../bin/su` are `mutating`, not rejected (`setsid /usr/bin/sudo -i` is rejected).
  - typed `setsid /usr/bin/../bin/sudo -S true` and `echo pw | setsid /usr/bin/../bin/sudo true` are `mutating`, not rejected.
  - typed `foo /bin/../bin/rm -rf /` is `mutating`.
  
  The host's real sudo-rs path, `/usr/lib/cargo/bin/sudo`, is also unmatched behind a wrapper. That follows ruling B's wording, so it is a human call, not a builder slip.

- NEEDS-HUMAN [impl] — **Spec promises `mkfs*`; the table lists ten names.** `docs/design/specs/policy-gate/v1.md:118` says `mkfs*` is at least destructive. `targets/ubuntu-26.04/commands.toml:1261-1326` covers `mkfs`, `mkfs.ext2/3/4`, `.minix`, `.bfs`, `.fat`, `.vfat`, `.msdos` and `mke2fs`. Installed on the reference host and absent from the table: `mkfs.ntfs`, `mkfs.exfat`, `mkfs.cramfs`, `mkntfs`, `mkdosfs`. Typed `mkfs.ntfs /dev/sdz1` and `mkfs.exfat /dev/sdz1` are `mutating`, "not allowlisted"; so are `mkfs.xfs` and `mkfs.btrfs`. Either add the rows or narrow the spec wording.

- NEEDS-HUMAN [impl] — **`sg` and `newgrp` are flagged `elevates` but model no shell or text.** `commands.toml:2020-2021` and `commands.toml:1865-1866` carry no `shell-default`, text option or `text-grammar`. `sg group command` runs the command through `/bin/sh`, and `newgrp` opens a shell. Proposals `sg adm 'rm -rf /'` and `newgrp adm` are `privileged`, **not rejected**, with no "runs code the gate cannot read" reason. `su`, the analogous row, has both. This breaks decision B under the table's own elevation flag.

- NEEDS-HUMAN [impl] — **Ordinary long argv now hits decision C.** The budget is 1024 (`rules.py:39`) and is charged `len(argv)` again at every nesting level (`rules.py:253`).
  - typed `touch f0 … f1099` (about 6 KB, under the 8 KiB cap) is `privileged`, rejected, "could not class".
  - typed `sudo apt-get install p0 … p519` is rejected the same way; 500 packages pass.
  
  Both were `mutating`, not rejected, before the patch. The brief says ordinary inputs must not report "could not class". Charge each word once, or size the budget to the input cap.

- NEEDS-HUMAN [human] — **An ANSI-C-quoted forbidden option or assignment is not rejected for typed input.** Typed `sudo $'-S' true`, `sudo -$'S' true` and `env $'SUDO_ASKPASS=/x' sudo true` are `privileged`, not rejected. The walker publishes the decoded text (`-S`, `literal=False`, one `ansi-c` part), and `_candidate` (`rules.py:71-77`) already uses that text to raise `foo $'\x73udo'`. The brief says the decoded text "does not establish a … flag", so the builder followed it. Whether §5 should use the decoded text for typed input, as the conservative raise does, is a scope decision.

## Refuted — the evidence

- NEEDS-HUMAN [impl] — **No test pins the spec §4 destructive list, so C4 and T3 cannot detect its loss.** In a scratch copy I removed from `commands.toml` the `delete` effect on `find -delete` (`:945`), the `destructive` effect on `git reset --hard` and on `--recursive` for chmod/chown/chgrp, and the destructive floors for `git clean`, every `systemctl` subcommand and every `dd`/`wipefs`/`shred`/`truncate`/`fdisk`/`mkfs` row. `find . -delete`, `dd if=/dev/zero of=/dev/sdz`, `git reset --hard`, `systemctl poweroff`, `mkfs.ext4 /dev/sdz` and `shred f` all dropped to `mutating`. `tests/test_gate_commands.py`, `test_policy_gate.py`, `test_gate_words.py` and `test_targets.py` stayed green (430 passed). The public cases at `tests/test_gate_commands.py:31-107` name none of these forms. `test_unknown_options_raise_in_all_reviewed_scopes` (`:316-330`) checks only the unknown-option floor. Add one public case per form listed at `v1.md:117-121`.

## Lower-confidence and nits (no adjudication requested)

- `kill -9 -01` and `kill -9 -- -01` are `mutating` (`rules.py:322` matches only the literal `-1`; `rules.py:325` treats `-01` as a signal). I believe bash's `kill` parses `-01` as pid −1. **Not executed and not verified**; the builder should check before acting.
- `src/nl_shell/gate/__init__.py:12-13` still describes the command layer as a stub where "every simple command is `mutating`".
- Several red-leg failures are `assert hasattr(rules, …)` guards (`tests/test_gate_commands.py:167`, `:189`) rather than behavioural assertions. The three repro verdicts and the live audit go red on real assertions, so the brief's falsifiability clause is met.

## Attempted and could not refute

- **C4 red→green.** Re-ran in scratch copies with the instance `.venv`. `tests/test_gate_commands.py` is 157 passed on the patched tree with `PDCA_WORKTREE` set and no skips, so the live audit ran. With `src/`, `targets/`, `docs/` and `.oss-scanner/` restored to the base and the four added production files removed, it is 149 failed, 8 passed. `rm -r build`, `sudo true` and `sudo -S true` fail on `('mutating', False) == …` through the public classifier, and the live audit fails on `inventory.toml` inside the test body. The 8 survivors are the common-floor and audit-helper tests the brief allows.
- **T3.** Full suite reproduced: 1664 passed, 1 skipped. The skip is `tests/test_command_provider.py:301` (VM marker), not the live audit.
- **Host independence (round-15 item 2).** A probe plugin recorded every gate table load with `target_id=None` across the full suite: zero, with the plugin confirmed live on a control test.
- **Inventory.** `scripts/harvest_inventory.py` regenerated to scratch is byte-identical to `targets/ubuntu-26.04/inventory.toml`.
- **Wrapper monotonicity.** 285 corpus commands × 48 declared wrapper prefixes × both origins: no wrapper lowered a class or dropped a rejection, and none produced decision C.
- **Other probes that held:** stdin-feed attribution (about 40 redirect, dup and pipeline forms), `SUDO_PROMPT`/`SUDO_ASKPASS` argv assignments through `env` and wrappers, sudo clusters and value-consuming options, `git push` refspecs, `systemd-run`/`run0` property keys, `machinectl`, elevated shells behind wrappers, and nested shell constructs (command and process substitution, groups, functions, `case`/`while`).

<!-- pdca:leaf-complete -->
