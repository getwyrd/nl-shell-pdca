# Adversarial review — issue 204 / gate-command-table-engine

The red→green evidence holds, but the fix does not restore the brief's invariant: I found six
classifier inputs or rows that break it, plus one red gating row (T3). All classifier results
below were produced by calling `nl_shell.gate.classify` on the patched target with the pinned
walker; no input string was executed.

## Findings

- NEEDS-HUMAN [impl] — **T3 is red and the cause is structural.**
  `src/nl_shell/gate/command_table.py:1` and `:14` (`TARGET = "ubuntu-26.04"`) name the OS in
  package code, which `tests/test_targets.py:677-689` forbids. Reproduced here: 1 failed, same
  assertion as `gate-logs/T3-suite.log`. Rewording the docstring or splitting the string would
  only dodge the regex: the gate would still apply the Ubuntu table whatever target is selected.
  If "not selectable by cwd, user files, or environment" and "code names no OS" cannot both be
  met by deriving the folder from target data, that needs a maintainer call.

- NEEDS-HUMAN [impl] — **An unreadable option word silently lowers the class on plain rows.**
  `src/nl_shell/gate/rules.py:174-182` sets `uncertain` only for child, subcommand and expression
  grammars; otherwise `:241-242` files the word as an operand. Concrete cases, typed and proposal
  alike:
  - `rm -{r,f} build` (bash runs `rm -r -f build`) → `mutating`, not rejected.
  - `rm $'-r' build` → `mutating`, not rejected.
  - `chmod $'-R' 777 /`, `git push $'--force' origin main`, `git push origin $'+main'` and
    `kill $'-9' -1` → `mutating`.

  The literal spellings are all `destructive`. This is the brief's invariant ("an unreadable
  word … cannot silently erase a higher class"), and decision A already permits the walker's
  decoded ANSI-C text for a raise. No test covers a non-literal word in option position of a
  non-wrapper row.

- NEEDS-HUMAN [impl] — **ANSI-C quoting erases the typed §5 rejection.**
  Typed `sudo $'-S' true` → `privileged`, `rejected=False`, reason "unreadable command word";
  typed `sudo -S true` and `sudo "-S" true` are rejected. At `rules.py:333-340` the unreadable
  word becomes the inner head and `possible_sudo(args, …)` is given only the words after it;
  `rules.py:284` also skips every non-literal word. The walker publishes `text='-S'` with a single
  `ansi-c` part for this word.

- NEEDS-HUMAN [impl] — **The conservative path drops §5 for typed input, so an unproven
  boundary erases a rejection.**
  `rules.py:298-321` (`conservative`) raises on a sudo-family name but never calls
  `possible_sudo` or `sudo_feed`; `rules.py:388-389` applies them only when the row itself is
  sudo-family.

  | Typed input | Result |
  |---|---|
  | `nice -n 5 sudo -S true` | rejected |
  | `nice -5 sudo -S true` | `privileged`, not rejected |
  | `printf pw \| nice -5 sudo true` | `privileged`, not rejected |
  | `setsid sudo -S true` | `privileged`, not rejected |
  | `printf pw \| setsid sudo true` | `privileged`, not rejected |

  `nice -5` is a real form: `/usr/bin/nice -5 /usr/bin/true` and the `gnunice` equivalent both
  exit 0 on this host, and the row at `targets/ubuntu-26.04/commands.toml:657` does not declare
  it. `/usr/bin/setsid` is installed and has no row. The result is also inconsistent with decision
  D, where the less certain `$runner -S true` is rejected. A fix must keep the binding
  `foo sudo x` typed case unrejected.

- NEEDS-HUMAN [impl] — **The systemd property check is an open blocklist hard-coded in rules,
  and it is incomplete for the installed systemd.**
  `rules.py:404-410` lists seven `Exec*` keys. Proposed
  `systemd-run --pty --property=ExecStartPreEx=/usr/bin/true /usr/bin/true` → `privileged`,
  `rejected=False`, no B reason; the same input with `ExecStartPre` is rejected. The installed
  `libsystemd-shared` (systemd 259.9) also carries `ExecStartEx`, `ExecStartPostEx`,
  `ExecConditionEx`, `ExecReloadEx`, `ExecStopEx`, `ExecStopPostEx`, `ExecReloadPost` and
  `ExecReloadPostEx`. I confirmed the names by `strings` only and did not run `systemd-run`.
  The key list is also policy living in code rather than in the reviewed table
  (`commands.toml:1046`, `:1080`, `:1108`), against the brief's closed-world requirement.

- NEEDS-HUMAN [impl] — **`ruby -v` is tagged `query`, which removes the code floor.**
  `commands.toml:257` declares `"-v" = "flag query"`, and `rules.py:447` and `:457-459` then skip
  the file-as-code effect. Typed `ruby -v x.rb` → `mutating` (plain `ruby x.rb` is `destructive`);
  proposed `sudo ruby -v x.rb` → `privileged`, not rejected. Ruby's `-v` prints the version and
  then runs the script. Ruby is not installed on this host, so this rests on ruby(1), not a live
  check. The wider gap: the audit compares arities only (`tests/gate_help_audit.py:390-391`), so
  no `query` tag is checked against any evidence.

- NEEDS-HUMAN [impl] — **The "recursive removal" reason is attached to every `rm`, which makes
  the wrapper test weaker than it reads.**
  `rules.py:356-357` adds the row reason at any floor and `commands.toml:172` gives `rm` that
  reason with a `mutating` floor, so typed `rm build` → `mutating` with reason "recursive
  removal". Two consequences for `tests/test_gate_commands.py:203-217`:
  - The first assertion still passes with non-recursive `rm build` for 10 of 28 wrappers
    (sudo.ws, sudo, sudo-rs, pkexec, doas, chroot, gnuchroot, systemd-run, run0, machinectl),
    because the wrapper's own floor supplies the class.
  - The second assertion passes on the conservative fallback: `sudo setsid eval 'true'` and
    `sudo nice -5 eval 'true'` both yield "elevated opaque code". It cannot tell a proven child
    from an unproven one.

- NEEDS-HUMAN [impl] — **The patch deletes backslashes from two unrelated doc lines.**
  `.oss-scanner/threat_model.md:20` now reads "input modes (`` raw bash" (was `` `\` ``), and
  `docs/design/specs/policy-gate/v1.md:414` now reads "`` ` ``, `` and newline" (was `` `\` ``).
  Both change the meaning of normative text.

- NEEDS-HUMAN [human] — **The §4 rewrite removes normative requirements instead of extending
  them.**
  `docs/design/specs/policy-gate/v1.md:120-124` replaces the enumerated destructive list with
  prose and drops "redirection that truncates an existing file (`>`) outside the cwd" (base
  `v1.md:121`). That rule is still unimplemented: typed `echo x > /etc/passwd` → `mutating`.
  `v1.md:171` also adds "does not apply to arbitrary nonliteral arguments", which writes the
  second finding into the spec. Whether this slice may retire those requirements is a scope
  decision.

- NEEDS-HUMAN [human] — **The common unquoted `find … -exec cmd {} +` form never reaches its
  inner command.**
  The walker reports unquoted `{}` as non-literal and `rules.py:158-162` requires a literal
  placeholder. Typed and proposed `find . -name x -exec grep -l foo {} +` → `destructive`,
  "option the gate does not know"; `find . -exec rm {} +` gets the same reason. This is an
  over-raise, not a hole, but the binding find case passes only because the brief quoted the
  placeholder. Accepting that for M0 is a fitness call.

- NEEDS-HUMAN [human] — **`sudo` shares the sudo-rs row, where `-h` is a query that returns
  early.**
  Typed `sudo -h localhost -S true` → `privileged`, not rejected (`commands.toml:457`,
  `rules.py:457-459`). That is correct while `/usr/bin/sudo` resolves to sudo-rs, as it does
  here. `update-alternatives --list sudo` shows `/usr/bin/sudo.ws` as a registered alternative,
  and under it the same line runs `sudo -S`. Only the live audit notices the switch; nothing
  does at classification time. The brief puts live resolution out of scope, so this is a
  recorded-gap decision.

## Attempted and could not refute

- **C4 red→green.** Re-ran the green leg on the target: `tests/test_gate_commands.py` and
  `tests/test_policy_gate.py` pass. I did not re-run the red leg (the target is read-only);
  `gate-logs/C4-verify.log` shows 113 failures, all `AssertionError`, with no import, setup or
  collection errors. The three repro strings fail on the public `nl_shell.gate.classify` verdict
  (`Result(cls='mutating', reasons=('not allowlisted',))`), so the proof exercises the production
  path, not a copy.
- **Live audit.** It executes rather than skips, in C4, in T3 (the one skip there is
  `test_real_lookup_finds_htop`) and here. `/etc/os-release` matches the recorded `VERSION`.
- **Inventory.** `scripts/harvest_inventory.py` run read-only on this host reproduces
  `targets/ubuntu-26.04/inventory.toml` byte for byte.
- **Decision C.** Missing, malformed, escaped, invalid and non-file tables all fail closed. The
  budget-exhaustion path named in the brief has no test.
- **Shell-opening proposals.** `sudo su`, `sudo -k bash`, `sudo env bash`, `sudo xargs bash`,
  `sudo find / -exec bash \;`, `run0`, `machinectl shell`, `pkexec`, `chroot /mnt` and
  `systemd-run --shell` are all rejected.
- **Stdin attribution.** Group, subshell, `0<f`, `</dev/stdin` and fd-copy ordering all behave
  conservatively.
- **Quoting of the command word.** `\sudo`, `s\udo`, `"sudo"` and `s'u'do` all resolve to the
  sudo row and keep the `-S` rejection.

<!-- pdca:leaf-complete -->
