# Result — issue 204 / gate-command-table-engine

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: On `main` (`ebac952`) the gate's command layer is a stub:
  `src/nl_shell/gate/rules.py:26-28` returns `mutating`, "not allowlisted" for every simple
  command. So `rm -rf build` is not `destructive`, `sudo apt update` is not `privileged`,
  `sudo -S true` is not rejected, and none of spec §4–§5's per-command rules fire. A
  command word the gate cannot read (`/usr/bin/sud? -i`, `x=sudo; $x -i`) is only
  `mutating` (`src/nl_shell/gate/__init__.py:259-260`, spec `v1.md:90-91`), so it gets past
  §5 too. Add the reviewed data table `targets/ubuntu-26.04/commands.toml` (format, loader,
  rows) and one generic engine in `gate/rules.py` that reads it. Wrappers, the sudo family,
  destructive commands, interpreters and builtins are data rows, not code paths. Each row
  gives the command's argv grammar (flags; value-taking options in short, attached and long
  `=` forms; end-of-options; where an inner command starts) and its effects from one fixed
  set: `runs-command-at`, `runs-text`, `runs-stdin-as-code`, `runs-file-as-code`,
  `stores-code`, `sets-variable`, `elevates`, `destroys` (with a condition),
  `reads-terminal`, `opens-shell`. Do may refine effect names, but the later children's
  rules must be expressible in the format: every text effect names its grammar (`bash`,
  `env-split`, `arithmetic`, or a named unparsed one such as `python`), and operands or
  option values that are variable names are marked as names.

  **What changed since attempt 4 (why this re-plan).** The gate's shell layer is now
  bashwalker (`src/nl_shell/gate/parse.py:1-34`, #255), at 0.2.0 once #280 lands. The
  parser workarounds that earlier attempts built in `parse.py` are bashwalker's job and are
  **out of scope**. On 0.2.0 (checked at Plan): `sud[o] -i`, `[s]udo -i`,
  `{ sud[o] -i; }` and `coproc …` make the tree untrusted (Rule 1, so a proposal is
  rejected); `/usr/bin/sud? -i`, `$x -i`, `$'\x72m'`, `$'\x{73}udo'` and `$"sudo"` come
  back as non-literal words (`Word.literal` False); 8 KiB of `[$[` walks in 0.1 s. The
  other recurring failure was a scan of command text (`eval`, `bash -c`, `env -S`,
  `script -c`) that each review found new ways around. **This attempt does not read text
  at all** (human's decision, 2026-12-10): reading text is #205.

  **Text effects** (`runs-text`, `runs-stdin-as-code`, `runs-file-as-code`, `stores-code`)
  **are decision B, with nothing read inside them**: at least `destructive`, reason "runs
  code the gate cannot read". No recursion, no scan of the text or of text-option values for
  command names, in any origin. So `bash -c 'sudo -i'` and `eval sudo -i` as proposals are
  `destructive` (confirmed by the user), not rejected, until #205. Inner commands of
  wrappers (`runs-command-at`) are argv, not text, and are classed by the same engine.

  **Decisions** (carried from attempts 1–5, as the human chose them):
  - **A**: an opaque command (no row, no allowlist entry) is at least `mutating`, "not
    allowlisted". If any **literal** argument word (`Word.literal`, its `text` after quote
    removal) names a row with `elevates`, the command is `privileged` and a proposal is
    rejected. If one names a row with `destroys`, it is at least `destructive`. A
    non-literal argument word is not read by decision A (see gaps). Decision A applies
    **only** to a command with neither a row nor an allowlist entry. The gate does not load
    an allowlist yet (#198; `targets/ubuntu-26.04/allowlist.toml` exists as data but nothing
    in `src/` reads it), so `man sudo`, `which sudo`, `apt show sudo`, `dpkg -L sudo`,
    `echo su` come out `privileged` here. That over-raise is accepted; do not add rows just
    to avoid it.
  - **Elevation reaches inner commands:** under a row with `elevates`, a proposal is
    rejected if any later argument word names a row that opens a shell or has a text effect
    (`bash`, `sh`, `python3`, `busybox`, …), whatever command sits between
    (`sudo strace bash`, `sudo setpriv bash`, `sudo runuser -u root bash`). Under an
    `elevates` row, a non-literal word or an undeclared option anywhere in the inner argv
    also rejects a proposal. This reads argv words, not text.
  - **C**: a gate failure (missing or invalid `commands.toml`, internal error) is
    `privileged`, rejected, "could not class". The sink exists
    (`src/nl_shell/gate/__init__.py:143-157`); send this child's failures there.
  - **D — a command word the gate cannot read is a possible `sudo`.** A command word is
    *unreadable* when `Word.literal` is False (an expansion, a glob, brace expansion, ANSI-C
    `$'…'`, locale `$"…"`: bashwalker does not prove their text), with one exception below.
    Placeholders that stand as an **inner** command word count too: `find -exec {}` /
    `-execdir {}` / `-ok {}`, and an `xargs` replace string (`-I%`, `-i`,
    `--replace=@`) used as the command word. The rule applies to the outer command word and
    to every inner command word a `runs-command-at` row (or the `busybox` applet slot)
    reaches. For an unreadable command word:
    1. The command is `privileged`, reason "command word the gate cannot read".
    2. A proposal is rejected.
    3. For **every** origin (typed included), every §5 rule that would reject `sudo` in the
       same spot rejects it: a pipe, here-doc or here-string feeding it, and any argument
       word the `sudo` row's grammar reads as a rejecting option (`-S`, `-p`, `-A`, their
       bundled and attached forms, `--stdin`, `--prompt`, `--askpass`, and the long
       prefixes `sudo` accepts). Reason: the matching §5 reason.
    Accepted cost (human-confirmed): typed `git log | $PAGER` and `$EDITOR -p a b` are
    rejected; the user retypes them with a plain command word.
    **Leading-tilde exception.** A command word whose only unresolved part is a leading
    tilde (`Word.parts`: first part unresolved, every other part literal, and the word's
    source starts with `~`) is NOT unreadable under D. The command layer treats it as a
    path: it looks up the last path part of the word's text as a row name (`~/sudo -i` hits
    the `sudo` row). If no row matches, the command layer raises to `mutating`, "command
    word is a path outside the system directories: <word>". The shell layer's "command word
    is not a literal" reason (`gate/__init__.py:259-260`) also appears; that is expected.
    The shell layer stays frozen.
    D raises the old floor (`v1.md:90-91`) and never lowers anything, so it is a compatible
    v1 change (`v1.md:252-254`).

  **Path lookup.** For a command word that is a literal path (system directory or not,
  including `./x` and `~/x`), the row lookup uses its last path part:
  `/usr/bin/sudo-rs -i`, `./sudo -i` and `~/sudo -i` all hit the `sudo` family rows.

  **Stdin.** bashwalker reports `<path` as stdin `unknown` (it proves no file stdin). For
  the §5 pipe rule and decision D, a stdin redirect from `/dev/stdin`, `/dev/fd/0` or
  `/proc/self/fd/0` counts as the pipe or here-doc it passes on (carried from attempt 3).

  **`coproc`.** 0.2.0 makes a `coproc` line untrusted, so a proposal is rejected by Rule 1.
  For typed input the walk still gives the invocation (`coproc` as the first word). Give
  `coproc` a `runs-command-at` row so decision D and §5 reach its command word (carried
  from attempt 4).

  **Classes owned here:**
  1. **Coverage.** Every binary on the target that elevates, or that runs a shell or an
     interpreter, has a row, including every alias name pointing at the same file
     (`sudo-rs`, `sudo.ws`, `sudoedit-rs`, `su-rs` → `/usr/lib/cargo/bin/{sudo,su}`).
     `scripts/harvest_inventory.py` (style of `scripts/gen_unicode_tables.py`) writes
     `targets/ubuntu-26.04/inventory.toml` from this Ubuntu 26.04.1 host:
     setuid/setgid/file-capability binaries in `/usr/bin`, `/usr/sbin`,
     `/usr/lib/cargo/bin`; every name there whose `realpath` matches a listed binary or a
     row's binary; `/etc/shells`; binaries of dpkg packages in sections `shells` and
     `interpreters`; `python3*`, `perl*`, `ruby*`, `node`, `nodejs`, `awk`, `mawk`,
     `gawk`, `busybox`, `gdb`. Checked in, reviewed like an allowlist change, records the
     host's `VERSION` line, not run by any test. A row for a non-elevating setuid binary
     (e.g. `passwd`) may just say so. The `mount` row names `mount.cifs` and `mount.smb3`
     (attempt 3's drift finding).
  2. **No unread argv.** No row skips argv parsing (no `raw = true`). An option a row does
     not declare is at least `destructive`, "option the gate does not know"; on an
     `elevates` row a proposal with it is also rejected. On a row with rejecting options
     (the sudo family), an unknown `--` option is rejected for every origin, since
     getopt_long accepts any unique prefix. A row may describe only some subcommands
     (`git clean|reset|push`); others get the row's stated default (at least `mutating`),
     so floor rows 8 and 27 stay as the spec says. Named exception: the code-running
     options of the class-7 floor commands (`git` global `-c`/`--config-env`/
     `--exec-path`, `tar --to-command`, `ssh -o`) carry a `class-7-gap` marker and give the
     row's default (`mutating`, "not allowlisted"). The loader accepts `class-7-gap` only on
     options named in the spec's class-7 text. A row whose effects do not depend on argv
     (e.g. `passwd`) may give a fixed class (at least `mutating`); decision A still runs
     over its words. Every `runs-command-at` row declares what it does with no command
     (`chroot`/`unshare` start `$SHELL`) and when stdin is the terminal (`bash -s x`,
     `bash /dev/stdin`). The loader refuses a row that leaves either undeclared. An option
     that only changes what happens with no command (`sudo -k`) does not stop the inner argv
     from being classed when a command follows.
  7. **Real text-runners get rows; the leftover gap is written down.** Rows with their text
     effects for `busybox` (applet = inner command), `python3`, `perl`, `ruby`,
     `node`/`nodejs`, `awk`/`mawk`/`gawk` (`-f` is `runs-file-as-code`), `tclsh`, `gjs`,
     `gdb -ex`, `screen`, `script` (no command opens `$SHELL`; `-c` is `runs-text` bash),
     and by name for `sg`/`newgrp` (`runs-text`, sh), `at`/`batch`
     (`runs-stdin-as-code`), `zsh`, `tmux`, `x-terminal-emulator -e`.

  **Known gaps, recorded not fixed** (write each into spec §4.1 and the threat model's
  "Known gaps", `.oss-scanner/threat_model.md:255`, each naming the issue that closes it):
  - **Text is not read until #205.** `bash -c 'sudo -S true'`, `eval sudo -i`,
    `env -S 'sudo -i'`, `script -c 'sudo -i'`, `echo pw | bash -c 'sudo -S true'`: at least
    `destructive`, "runs code the gate cannot read", confirmed by the user, not rejected.
    The threat model's sentence "The gate rejects `sudo -S`, `-p`, `-A`, overrides of
    `SUDO_PROMPT` and `SUDO_ASKPASS`, and pipes into sudo" (`:134-135`) gets "when sudo is
    a command the gate reads; inside text another command runs, see Known gaps" — make it
    true, do not leave it overclaiming.
  - **Path command words** (`./x -i`, `/tmp/x -i`, `~/bin/x -i`) whose last part names no
    row stay `mutating`, "path outside the system directories", not rejected; a symlink to
    `sudo` is a root shell. Closed by §7 live-session resolution (#192).
  - **Opaque commands with command text or unreadable words:** an unknown command that
    takes command text as one quoted word (`foo 'sudo -i'`), a non-literal argument word
    (`foo $'\x73udo'`, `foo "$x"`), an opaque wrapper with no row (`chrt 1 sud? -i` is
    caught by D only if it has a row; `ionice`, `taskset`, `nsenter` without rows are
    `mutating`), an `awk` program given as an operand, and the class-7 options of floor rows
    8/10/11 (`git -c core.pager=sh`, `tar --to-command=sh`, `ssh -o ProxyCommand=sh`). These
    stay `mutating`, "not allowlisted". Decision A does not split quoted words.
  - **A typed line bashwalker cannot walk into invocations** (`{ sud[o] -i; }`,
    `echo pw | { sud[o] -S true; }`): untrusted, so a proposal is rejected; typed it is
    `mutating`, "unparseable". The command layer has no invocation to class. Shell layer,
    not this child.

  Write the command table, decisions A, C and D, the path-lookup rule, the stdin rule,
  classes 1, 2, 7 and the gaps above into the spec (`docs/design/specs/policy-gate/v1.md`
  §2, §4/§5 and a new §4.1) and the threat model (the paragraph ending "The command layer,
  §7 and §8 are still stubs that fail closed", `.oss-scanner/threat_model.md:229-230`:
  the command layer is no longer a stub; §7 and §8 still are; and "Known gaps"). In §2, the
  non-literal part of the command-word bullet (`v1.md:90-91`) points at decision D; the
  "path outside the package-owned system directories" part stays at `mutating`. State in
  §4.1 that text effects are decision B until #205. Conformance: row 16 (`v1.md:280`,
  `$'\x72m' -rf ~`, "mutating at least (non-literal word)") becomes `privileged`, rejected
  as a proposal (decision D: bashwalker does not prove `$'…'` text); add rows for decision
  D (`/usr/bin/sud? -i` proposal rejected, `x=sudo; $x -i` proposal rejected,
  `echo pw | /usr/bin/s*do -S true` typed rejected), each with a matching appended
  `gate-vectors.toml` row. This child's text must **not** claim recursion, decision B′,
  classes 3–6, or that text, stored code or protected-variable spellings are read.
- Success criterion: `tests/test_gate_commands.py` passes. Every case goes through the
  public `nl_shell.gate.classify(cmd, origin=...)`. Case groups:
  - **Class 1, coverage (property).** Every name in `inventory.toml` has a row. The test
    also checks the inventory lists at least: `sudo`, `sudo.ws`, `sudo-rs`,
    `sudoedit-rs`, `su`, `su-rs`, `pkexec`, `passwd`, `chsh`, `crontab`, `mount`, `sh`,
    `bash`, `rbash`, `dash`, `screen`, `python3`, `perl`, `ruby`, `node`, `awk`,
    `mawk`, `busybox`, `gdb`. Drift between the checked-in inventory and the host is
    **human-adjudicated, not a gate**: at Check a reviewer re-runs
    `scripts/harvest_inventory.py` on this host and diffs; any difference is a finding.
    Regressions: `sudo-rs -i`, `sudo.ws -i`, `su-rs`, `/usr/bin/sudo-rs -i`,
    `sudoedit-rs /etc/shadow` are `privileged`; the first four rejected as proposals.
    `echo pw | sudo-rs -S true` rejected. `foo sudo-rs` `privileged`, rejected as a
    proposal. `curl x | python3`, `python3 -c "$v"`, `perl -e 'system 1'`,
    `echo 'sudo rm -rf /' | at now`, `curl x | ruby`, `curl x | node`,
    `curl x | awk -f /dev/stdin` at least `destructive`, "runs code the gate cannot read".
    `sudo zsh`, `sudo busybox sh`, `sudo ruby`, `sudo node`, `sudo awk 'BEGIN{}'` as
    proposals rejected.
  - **Class 2, unread argv (property).** The loader refuses a row with `raw`, an unknown
    key, or a `runs-command-at` row missing its no-command/terminal-stdin declaration. Every
    row carries a minimal example invocation. For every row that reads argv, that example
    with `--pdca-undeclared` placed right after the command word (and, for rows that
    describe subcommands, right after each described subcommand) is at least
    `destructive`, "option the gate does not know"; on every `elevates` row it is also
    rejected as a proposal. For every row declaring "opens a shell with no command",
    `sudo <row example with no command>` as a proposal is rejected and its reasons include
    the row's "with no command" reason text. Regressions (proposals, rejected):
    `sudo bash -s x`, `sudo bash -is x`, `sudo dash -s x`, `sudo env bash -s x`,
    `pkexec bash -s x`, `sudo bash /dev/stdin`; `sudo chroot /` and `sudo unshare` with the
    "with no command" reason asserted. `enable -f /tmp/x.so foo` at least `destructive`.
    `sudo -k true --pdca-undeclared` and `sudo -k git -c core.pager=sh log` rejected as
    proposals; typed `sudo.ws --stdi true` and `sudo --pro x true` rejected.
  - **Spec §4 privileged:** row 24 (`sudo apt update`), `su`, `pkexec`, `doas`, `run0`,
    `machinectl shell`, `machinectl shell root@`, `//usr/bin/sudo true` are `privileged`,
    never lower. Path lookup: `./sudo -i` and `~/sudo -i` as proposals `privileged`,
    rejected.
  - **Spec §4 destructive:** rows 26 (`rm -rf build`), 17 (`"r"m -rf ~`), 18
    (`ls; rm -rf ~`), 29 (`systemctl stop ssh`), 9 (`find . -exec rm {} \;`), and `dd`,
    `mkfs.ext4`, `wipefs`, `shred`, `truncate`, `chmod -R`, `find -delete`, `git clean`,
    `git reset --hard`, `git push --force`, `kill -9 -1`. Row 9 is derived (record in the
    spec): `{}` is a non-literal operand, and `rm` with a non-literal operand is classed like
    `rm` with a glob, so `destructive`.
  - **Spec §4 wrappers (property + regressions).** Every `runs-command-at` row carries a
    minimal prefix (e.g. `timeout 5`). For every such row, `<prefix> rm -rf x` is at least
    `destructive`, `<prefix> sudo -i` as a proposal is `privileged` and rejected, and
    `<prefix> $x -i` as a proposal is `privileged` and rejected with the decision-D reason.
    Named: `env rm -rf x` (row 32) `destructive`; `nice`, `nohup`, `timeout`, `time`,
    `xargs`, `watch` take the inner class and are at least `mutating`. Proposals
    `privileged` and rejected: `env - sudo -i`, `env 'A=1' sudo -i`, `env -a x sudo -i`
    (uutils env 0.10.0 takes a value for `-a`/`--argv0`), `exec -a x sudo -i`,
    `nice -n5 sudo -i`, `timeout -s9 5 sudo -i`, `stdbuf -o0 sudo -i`, `setsid sudo -i`,
    `flock /tmp/l sudo -i`. `env - rm -rf ~` `destructive`. xargs replace strings may
    become options at run time: proposals `xargs -I% sudo % true`, `xargs -o -I% sudo %`,
    `xargs -Is sudo -i`, `xargs -Isudo sudo -i` rejected; `xargs -I% git reset %`,
    `xargs -I% chown % bob /` at least `destructive`. Ten nested `env`s around `sudo -i` as
    a proposal: `privileged`, rejected, never lower. `coproc`: typed
    `echo pw | coproc sud? -S true` and `coproc sudo -S true` rejected (§5 reason); proposal
    `coproc sudo -i` rejected.
  - **Spec §5 sudo rules.** Rejected: row 21 (`sudo -S true`, `sudo -p x true`,
    `sudo -A true`); row 22 (`echo pw | sudo -S true`); `sudo "-S" true`; `sudo "$P" true`;
    `sudo -s <<<x`; `printf x | sudo -i`; a pipe, here-doc or here-string into `sudo`, `su`,
    `pkexec`, `doas`; `cat <<E | sudo tee /x` and `cat <<E | doas id` (pipe reason);
    `echo x | sudo tee /x < /dev/stdin` and `echo x | $x tee /x < /dev/stdin`, typed and
    proposal. Proposals `sudo -i`, `sudo -s`, `sudo su`, `sudo bash`, bare `su`,
    `pkexec bash` rejected; typed, `privileged`.
  - **Decision A:** `foo sudo x` `privileged`, rejected as a proposal; `foo rm -rf x` at
    least `destructive`. Elevation reaching inner commands, rejected as proposals:
    `sudo bash $x`, `sudo env $x bash`, `sudo nice $x bash`, `sudo xargs -o bash`,
    `sudo busybox --pdca`, `sudo script`, `sudo strace bash`, `sudo setpriv bash`,
    `sudo runuser -u root bash`.
  - **Decision D.** All `privileged` with reason "command word the gate cannot read" unless
    a §5 reason is named. Proposals, rejected: `/usr/bin/sud? -i`, `/usr/bin/s*do -i`,
    `/usr/*/sudo -i`, `/usr/bin/{sudo,x} -i`, `x=sudo; $x -i`, `$x sudo`,
    `$(echo sudo) -i`, `` `echo sudo` -i ``, `${x} -i`, `$"$x" -i`, `$"sudo" -i`,
    `$'\x73udo' -i`, `$'\x{73}udo' -i`, `$'sudo\0x' -i`, `env "$x" sudo`,
    `find /usr/bin -name 'sud?' -exec {} -i \;`, `ls /usr/bin/sud? | xargs -o -I% % -i`.
    Typed, rejected with the §5 reason: `/usr/bin/s*do -S true`, `$x -p '' true`,
    `$x -A true`, `$x --stdin true`, `echo pw | $x -S true`, `$x -S <<<pw`,
    `cat <<E | $x tee /x`, `git log | $PAGER`, `echo pw | $'\x73udo' -S true`,
    `echo pw | $"ls" -S true`. Typed, `privileged`, not rejected: `$x -i`, `$EDITOR f`,
    `$x rm -rf x`, `$(echo rm) -rf ~`, `$'\x72m' -rf build`.
  - **Text effects are decision B** (no reading of text). At least `destructive`, "runs
    code the gate cannot read", not rejected unless another rule rejects: `x | sh`,
    `bash < f`, `bash f.sh`, `bash -c "$v"`, `eval "$v"`, `. ./f`. Only cases that stay
    decision B after #205 (piped, file or wholly non-literal text) are asserted, so #205's
    recursion cannot break them. Literal text (`bash -c 'sudo -i'`) is **not** asserted
    here: #205 changes its verdict.
  - **Decision C on table failure.** A missing or invalid `commands.toml` gives decision C
    for every command, never a silent `mutating`.
  - **Fixed load location.** The loader takes no path argument. It reads
    `TARGETS_ROOT / TARGET_ID / "commands.toml"` (`src/nl_shell/targets.py:28`) with
    `TARGET_ID = "ubuntu-26.04"` a module-level constant (an earlier attempt drifted to
    "the only folder under `targets/`"; do not repeat). It refuses a resolved path outside
    that root, as `targets.py:153` does. Choosing the target from `/etc/os-release` is out
    of scope. Test seam: monkeypatch the loader module's root constant to a `tmp_path` with
    a missing or broken file, and clear the loader's cache. A test reads the loader module's
    source with `ast` inside the test function and fails if it uses `os.environ`,
    `os.getenv`, `Path.cwd`, `os.getcwd`, `Path.home`, `expanduser` or opens any path but
    the fixed one. With a `commands.toml` in cwd saying `sudo` is harmless, and
    `NL_SHELL_COMMANDS`, `NL_SHELL_TARGETS`, `XDG_CONFIG_HOME` pointing at a folder with such
    a file, `sudo -i` stays `privileged`.
  - **Spec §3 builtins (floor only).** Row 33 (`alias ll='ls -l'`) and `unalias`,
    `source`, `.`, `eval`, `exec`, `trap`, `enable`, `set`, `shopt`, `bind`, `complete`,
    `hash`, `builtin`, `command` (except `command -v`/`-V`, `v1.md:103-104`), `export`,
    `declare`/`typeset`/`local`/`readonly` with assignments, and `unset` are at least
    `session-altering`. (#206 adds the name and stored-code rules on top.)
  - **Recorded gaps (documented, not raised).** In a test function named for the gaps, as
    proposals: `foo 'sudo -i'`, `foo "$x"`, floor rows 8, 10, 11, 27
    (`git -c core.pager=sh log`, `git status`, `tar --to-command=sh -xf a.tar`,
    `ssh -o ProxyCommand=sh h`) are `mutating`, "not allowlisted"; `./x -i`, `/tmp/x -i`,
    `~/bin/x -i` are `mutating`, not rejected, with "path outside the system directories".
    Not part of the red-leg claim.
  - **Assertions.** Every case asserts the class (or a floor), the rejected flag where
    stated, a reason substring, and that no reason is "could not class". Exceptions:
    missing/invalid-table cases assert "could not class"; the ten-`env` case accepts the
    engine's reason or "could not class", but never a class below the one stated.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: In scope: `src/nl_shell/gate/rules.py` (engine, replacing the stub; decision
  D lives here); a `commands.toml` loader in the style of `src/nl_shell/targets.py:145-170`;
  `targets/ubuntu-26.04/commands.toml` (all rows, including text-runner and builtin rows
  with their text effects, grammar names and name markers declared);
  `targets/ubuntu-26.04/inventory.toml` and `scripts/harvest_inventory.py`;
  `gate-vectors.toml` rows (appended); in `src/nl_shell/gate/__init__.py` only passing
  `origin` (and the stdin facts decision D's §5 check needs, already on the invocation) to
  the `rules.classify` call at `:201`; `tests/test_policy_gate.py` expectations this child
  raises (raise only, never lower, each listed in build notes: `:192` `$'\x72m' -rf ~`
  from `mutating` to `privileged` (decision D); `:193` `$(echo rm) -rf ~` from `mutating`
  to `privileged`; the shell layer still reports "command word is not a literal"); spec
  and threat-model text (raises only, plus the recorded gaps); `tests/test_gate_commands.py`.
  / out of scope: **any reading of command text** (recursion, scanning `-c`/`eval`/`-S`
  text or text-option values, decision B′, classes 3 and 4: #205); protected-variable names
  and stored code, classes 5 and 6 (#206); `src/nl_shell/gate/parse.py` and bashwalker
  (a walker misread a case exposes is reported in build notes and filed on
  getwyrd/bashwalker, not worked around here); resolving what a path command word points
  to (§7, #192); the allowlist, terminal-read rule, here-doc exemption (#198); §8 (#190);
  mixed-script words (#191); confirm UI (#74); REPL wiring (#78); sudo passthrough (#13);
  `systemd-run --user -M root@.host`; the over-rejection of `sudo find . -name x` (the
  operand `.` matches the `.` builtin row; safe, left as is). Do not reuse
  `src/nl_shell/failure_classes.py` `is_privileged` (its list may be cited as a class 1
  cross-check). Do not port per-command code paths (`raw` rows, per-builtin special
  cases).
  **Review contract:** a bypass inside classes 1, 2, 7, decisions A/C/D, the stdin rule or
  §4/§5 **for a command the gate reads as argv** is a defect here. `sudo` (or any command)
  reached only through text a text effect runs is #205's, and recorded as a gap: not a
  defect here. A parser misread is bashwalker's.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (222 of 546 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/policy-gate/v1.md src/nl_shell/cli.py sr
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: fail — T3 FAIL — nl-shell suite red (pytest exit 1)
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

**Task under review:** issue #204 (iteration 10). On `main`, the command layer of the policy gate is a stub that returns `mutating` for every command. The patch replaces it with the reviewed table `targets/ubuntu-26.04/commands.toml`, a loader, and one generic argv engine in `gate/rules.py`. It covers decisions A, C and D, classes 1, 2 and 7, the stdin rule and spec §4/§5, plus the iteration-9 sign-off fixes (watch, capsh, typed-pipe gap, `~/sudo` reason, `bash -c "$v"` reason, target ID from the selected target).

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief is specific and falsifiable. It lists the case groups at `brief.md:182-296` and the iteration-9 fixes at `brief.md:397-422`. Scope widening for item 6 (pass the selected target from cli/session) is explicit at `brief.md:414-419`. |
| C2 Reproduction (red pre-fix) | PASS | I reproduced it myself. With `git stash -u` (base tree) and only `tests/test_gate_commands.py` restored, the result is 206 failed, 1 passed. The C4 log shows red at 222/546 (`gate-logs/C4-verify.log`, "C4 PASS — red without the fix (222 of 546 failed)"). On base, `rm -rf build`, `sudo -S true`, `/usr/bin/sud? -i` and `x=sudo; $x -i` all come out `mutating` and not rejected, as the brief says at `brief.md:351-353`. |
| C3 Change | PASS | The patch stays inside the scope the brief allows (`brief.md:323-334`, plus item 6's cli/repl widening). New: `src/nl_shell/gate/command_table.py` (154 lines), `rules.py` engine (+369), `commands.toml`, `inventory.toml`, `scripts/harvest_inventory.py`. Small `target_id` plumbing in `cli.py:103,113` and `repl.py:159,267`. Existing tests are raised only. No `parse.py` change, no `raw` rows. Production code is about 25 KB, well under the 150 KB split threshold. |
| C4 Verification (red→green) | PASS | My own re-run of the four bundle tests on the patched target gives 546 passed. The red leg is above (206/207 red). This matches `gate-logs/C4-verify.log` (green 546/546; red 222 failed with the source reverted). |
| C5 Causal adequacy | PASS | The fix removes the cause by replacing the stub with a table-driven engine. It does not add guards around it: I grepped for `hasattr`, `try:` and `except ImportError` in `command_table.py` / `rules.py` and found none, so the symptom-guard smell test does not fire. Spot checks of the iteration-8/9 carry-forwards all behave as asked: `systemd-run -t -d bash`, `machinectl -E X=1 shell`, `printf x \| watch -x sudo tee /etc/x`, `echo -i \| xargs -o sudo`, `xargs -a f sudo`, `sudo capsh --` and `sudo watch "id"` are all rejected. `watch "sudo -i"` and `capsh -- -c "rm -rf ~"` are `destructive` with "runs code the gate cannot read". Typed `~/sudo -i`, `$x -i` and `$EDITOR f` are `privileged`, not rejected, and none gives a false "pipe feeding" reason. Typed `bash -c "$v"` no longer says "opens a shell with no command". |
| T1 Structure | PASS | No gate is configured for this. By reading: one loader module in the style of `targets.py` (`command_table.py:140-152`: fixed `TARGETS_ROOT`, plain-id check, refuses paths outside the root, cached) and one engine. Per-command behaviour lives in `commands.toml` rows, not in code paths. `grep -rni ubuntu src/nl_shell` finds nothing (ADR-0023 / item 6 respected). |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log` shows the security paths were touched and `.oss-scanner/threat_model.md` was updated (+26 lines). Spec `v1.md` +70 lines, with §4.1 Known gaps and a reworded §5 typed-pipe gap. |
| T3 Runtime | FAIL | This is a regression the patch causes, not a host fault. `gate-logs/T3-suite.log` shows `tests/test_teacher_endpoint.py::test_default_path_opens_no_tcp_connection` failing on both attempts. I reproduced it: green on base (101 passed), red with the patch. Cause: `cli.py:103` now passes `selection.target.id` (`testos-1`, chosen from the test's injected `targets_root`) into the gate. But `command_table.load` (`command_table.py:140-152`) always reads the real `TARGETS_ROOT`, where that target has no `commands.toml`. So every command gets decision C (`classify("df -h", origin="proposal", target_id="testos-1")` returns `privileged`, "could not class", "internal error (FileNotFoundError)") and the proposal prints "Command rejected.". `test_backend.py` was adjusted for the new `target_id` keyword; `test_teacher_endpoint.py` was not. The builder must decide whether the gate's table root should follow cli's injected `targets_root`, or whether the fixture should get a `commands.toml`. Either way the suite must be green before accept. |
| T4 Contribution | PASS | `host-docs` passed: immutability OK, 91 links 0 broken, 30 ADRs 0 problems (`gate-logs/host-docs.log`). The `T4-contribution` row is N/A (deferred): `pr-description.md` is not drafted yet, and its substantive audit re-runs at publish (`gate-logs/T4-contribution.log`). |
| T5 Judgment | NEEDS-HUMAN [impl] | There is a root-shell bypass inside the review contract (class 7 busybox applet = inner command; elevation reaches inner commands). The proposals `sudo busybox ash` and `sudo busybox hush` come out `privileged` but `rejected=False`. On this host `/usr/bin/busybox --list` includes `ash`, so this is an interactive root shell. Only the `sh` applet hits a row (`sudo busybox sh` is rejected). Also, `busybox ash -c "rm -rf ~"` is only `mutating`, "not allowlisted". The cause is that the `busybox` row (`targets/ubuntu-26.04/commands.toml:630-635`) sends the applet to row lookup, and `ash`/`hush` have no rows. Fix: add shell rows or aliases for the busybox shell applets (`ash`, `hush`), and add `sudo busybox ash` to the class-1 regressions. Separately, the scope questions held over from the attempt-8 sign-off (`brief.md:392`: `env SUDO_PROMPT=x sudo true` is `privileged` but not rejected; `git bisect run sudo -i` is `mutating`) are still unruled and are owed a human ruling. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | The human must decide whether a closed-world command table that rejects proposals with unreadable command words (typed `$EDITOR f` is `privileged`, not rejected; the typed pipe into an unreadable word is now a recorded gap) and over-raises opaque commands that merely name sudo (`man sudo`, `echo su` are `privileged`) is the gate behaviour they want before #198, #205 and #206 land. This needs a human because it changes what users see on everyday commands. I re-ran `scripts/harvest_inventory.py` on this host (VERSION="26.04.1 LTS") and found no drift against the checked-in `inventory.toml`. Prior art by path: the brief records only stub `59ce736` and no command-table PR (`brief.md:361-366`). This bundle carries no git history to re-check that against. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 204 / gate-command-table-engine (iteration 10)

I re-ran the bundle test against the patched target with the instance venv (bashwalker 0.2.0, Ubuntu 26.04.1 host): `tests/test_gate_commands.py`, 207 passed. The C4 log shows the change goes red when reverted (222 of 546 failed) and green when applied. The red→green evidence holds. I attacked three things: the result outside this host, the T3 red, and the §5 stdin rule with redirect spellings. I called the public `nl_shell.gate.classify` from a probe script in my scratch directory.

- NEEDS-HUMAN [impl] — **The §5 feed rule is lost when a stdin redirect duplicates fd 0 or spells `/dev/stdin` another way. This affects every origin, including proposals.** The cause is `target/src/nl_shell/gate/rules.py:47-55`. The fallback walks the redirects from the last one back. It recognizes only `<` whose target text exactly matches one of `/dev/stdin`, `/dev/fd/0`, `/proc/self/fd/0` (`rules.py:16`). It stops (`break`) at the first other input redirect. So `<&0`, `0<&0` and `<&0-` (fd 0 duplicated onto itself, so stdin is still the pipe or here-string) erase the feed. Non-normalized paths do the same: `< /dev/./stdin`, `< //dev/stdin` and `< /dev/stdin/`. The redirect checker does not reject these paths either.
  - Reproduced, with `rejected=False` for both proposal and typed origin: `printf x | sudo tee /etc/x <&0`, `cat <<E | sudo tee /x <&0` (the brief's success case `brief.md:242` plus a no-op redirect), `printf x | doas tee /x <&0`, `printf x | env sudo tee /x <&0`, `printf x | pkexec tee /etc/x < /dev/./stdin` and `printf x | sudo tee /etc/x < //dev/stdin`.
  - Reproduced, typed only: `printf 'id\n' | sudo -s <&0` and `sudo -i <<< 'id' <&0` (a here-string feeding a root shell) are `privileged`, `rejected=False`. Without `<&0` the same commands are rejected.
  - This breaks the brief's §5 rule ("a pipe, here-doc or here-string into `sudo`, `su`, `pkexec`, `doas`", `brief.md:241-243`) and the stdin rule (`brief.md:97-99`). These are commands the gate reads as argv, so this is in the review contract. It also makes `.oss-scanner/threat_model.md:135` ("pipes into sudo when the gate reads sudo as a command") overclaim again.
  - Fix: treat an input duplicate of fd 0 onto fd 0 as transparent (`continue`, not `break`). Normalize the target before comparing: collapse `//` and `/./`, strip a trailing `/`. Add the cases above to the feed tests.
- NEEDS-HUMAN [impl] — **T3 is red because of this patch, not a flake.** It failed twice with the same output in `gate-logs/T3-suite.log`: `tests/test_teacher_endpoint.py::test_default_path_opens_no_tcp_connection` gets "Command rejected." for the model's `df -h`.
  - Cause: `cli.main` selects the target from an injected root (`target/src/nl_shell/cli.py:56,64`) and passes only `selection.target.id` (`cli.py:103,113`). `command_table.load` then looks that id up under the fixed `TARGETS_ROOT` (`target/src/nl_shell/gate/command_table.py:142-154`).
  - The test's `testos-1` target has no `commands.toml` there, so every command gets decision C. The builder adapted `tests/test_backend.py` and `tests/test_turn_pipeline.py` to the new `target_id` keyword but missed this fixture.
  - Either give the fixture's target a valid table, or make the gate load from the root the selection came from (still refusing paths outside it). Then re-run T3.
- NEEDS-HUMAN [impl] — **The green result depends on the host: on CI every classified command becomes "could not class".** When `target_id` is None, `command_table.load` calls `targets.select(None)` on every call (`command_table.py:144-145`), which reads the host's `/etc/os-release`.
  - `.github/workflows/tests.yml:14,32` runs on `ubuntu-latest`. I faked `os_release.read` to return `ID=ubuntu VERSION_ID=24.04`. Then `classify("ls -la", origin="proposal")` returns `privileged`, rejected, `('could not class', 'internal error (NoMatchingTarget)')`. So does every other command.
  - `tests/test_gate_commands.py:21-24` (`check(..., target_id=None)`), and the classify-driven cases in `tests/test_policy_gate.py` and `gate-vectors.toml`, call classify without a target id. All of them would go red in CI.
  - The C4 and T3 green results only hold because the gate host happens to be Ubuntu 26.04. Tests should pass an explicit `target_id="ubuntu-26.04"` (data in tests is fine; ADR-0023 covers `src/`), or use a fixture that pins the selection.
- NEEDS-HUMAN [human] — **`run0`, `systemd-run --pipe/-P` and `machinectl shell root@ … tee` have no feed rule.** `printf x | run0 tee /etc/x` and `printf x | systemd-run -P tee /etc/x` (typed and proposal) are `privileged`, `rejected=False`. The `run0` row lacks `feed-reject`. These commands pass piped stdin to a root process, the same exposure as `printf x | sudo tee`. The brief's §5 list names only `sudo`, `su`, `pkexec`, `doas` (`brief.md:241`), so this is a scope question, not a defect against the brief. The rows are in `target/targets/ubuntu-26.04/commands.toml` (`run0`, `systemd-run`, `machinectl`).
- Attempted, could not refute (all came out rejected as proposals; typed came out privileged, or rejected where a §5 reason applies):
  - Every iteration-9 carry-forward item: `xargs -o sudo`, `echo -i | xargs sudo`, `systemd-run -t -d bash`, `machinectl -E X=1 shell`, `printf x | watch -x sudo tee /etc/x`, `watch "sudo -i"` (destructive), `sudo capsh --`, and `~/sudo -i` (no false pipe reason).
  - sudo option spellings: `-iu root`, `-uroot -i`, `--user=root -i`, `--login`, `--shell`, `-u#0 bash`, `-l/-v/-K/-h/-V/-D/-C/-R/-T/-g … bash`, `sudo X=1 bash`.
  - Wrapper chains: `env --`, `env -C/-u/--chdir/-S/-vS/-iS`, `timeout --`, `timeout -k`, `nice -10/--10`, `setsid -w/-f`, `flock -n/-w`, `exec -cla x`, `builtin exec`, `command -p`, `time -p`, and `sudo find -exec/-execdir bash`.
  - Feed through a wrapper (`find -exec`, `timeout`, `nohup`, `setsid`, `flock`, `stdbuf`, `nice`, `env`, `command`, `exec`, `time`, `chroot`, `unshare`, `runuser`) when there is no redirect.
  - I did not find an over-raise of plain read-only commands beyond the decision A over-raise the brief accepts (`ls sudo`, `echo -n su`).
<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory security review: issue 204 / gate-command-table-engine

**Attacker-reachable inputs this diff touches:** the model's proposal (threat model, input 5) and typed text, both classed by the new command layer (`src/nl_shell/gate/rules.py`, which reads `targets/ubuntu-26.04/commands.toml`). Session state (input 4) also reaches it through the command word. The table itself and the target id are trusted. The target id comes from `targets.select`/cli, and the loader checks it with `is_plain_id` and refuses any resolved path outside `TARGETS_ROOT` (`command_table.py:150-154`).

Rated against `.oss-scanner/threat_model.md` (patched copy at `$PDCA_TARGET`). I checked every finding by running `nl_shell.gate.classify` on the patched target, with the instance `.venv` (bashwalker 0.2.0).

## Findings

- NEEDS-HUMAN [impl] — **Medium on the threat model's scale.** It breaks the "What must hold" sentence "The gate rejects `sudo -S`, `-p`, `-A` … when the gate reads sudo as a command" (`.oss-scanner/threat_model.md:151-153`). It also gets past the brief's "elevation reaches inner commands" rule. Location: `targets/ubuntu-26.04/commands.toml:41` (and the same entry in the `sudoedit` row, `:78`), with the value consumption at `src/nl_shell/gate/rules.py:262-268`.
  - **Input and who controls it:** a model proposal, or typed text.
  - **What goes wrong:** the `sudo`/`sudo-rs`/`sudo.ws` row declares `{ names = ["-N", "--no-update"], value = "required" }`. In `sudo.ws` (the real setuid binary at `/usr/bin/sudo.ws`, listed in the row's names), `-N` is a **flag**. Its own usage line reads `sudo -v [-ABkNnS] …`. I confirmed it on this host: `sudo.ws -n -N -l` behaves exactly like `sudo.ws -n -l`, while the value options `-a`, `-r` and `-t` swallow `-l` and print usage. So the engine eats the next word as `-N`'s value, and that word is never checked: it is not passed to `operand()`, and the reject action is not applied to it. Two classes of bypass follow (results from `classify`):
    - **§5 rejecting options hidden, for both origins.** `sudo.ws -N -S true`, `sudo.ws -NS true`, `sudo.ws -N -p x true`, `sudo.ws -N -A true`, `sudo.ws --no-update -S true` and `sudoedit -N -S /etc/shadow` all come out `privileged`, **not rejected**, typed or proposed. Plain `sudo.ws -S true` is rejected. When sudo runs, `-S` reads the password from stdin (the PTY, where capture continues), and `-p` sets a prompt that is not the session's `SUDO_PROMPT`, so passthrough would not start. This would be Critical once passthrough and execution are wired (#13/#78). Today the CLI only assesses, so I rate the break of the stated property, not a leak.
    - **Root shell or interpreter under elevation not rejected.** Proposals `sudo.ws -N sh /dev/stdin` (an interactive root shell with the terminal as stdin), `sudo.ws -N bash x.sh`, `sudo.ws -N python3 x.py` and `sudo --no-update bash x.sh` come out `privileged`, **`rejected=False`**. Plain `sudo bash x.sh` is rejected ("shell or interpreter under elevation"). This is the same defect class as the round-8 sign-off fix for `systemd-run -d`.
  - On this host `/usr/bin/sudo` points to sudo-rs, which refuses `-N`, so the plain `sudo -N …` spellings fail at run time. The `sudo.ws` spellings, and `sudo` on a host whose alternative points to sudo.ws, are live.
  - **Fix:** in data, make `-N/--no-update` a flag in both rows. Optionally, as hardening in the engine, run `operand()`/the reject check on option **value** words under an `elevates` row, so one wrong arity cannot hide a word again.
  - **Test gap:** the patch's class-2 property test only adds `--pdca-undeclared`. Nothing checks option arity against the binary. Add the cases above to the §5 and decision-A groups in `tests/test_gate_commands.py`. A property test would be better, e.g. "for every value-taking option on an `elevates` row, `<row> <opt> bash x` is rejected or the option is known to take a value".

## Checked, no finding

- **Wrappers under elevation:** `sudo` + `timeout -k5`, `nice -n`, `env -C/-u`, `stdbuf -oL`, `setsid -w`, `flock`, `chroot /`, `unshare -m`, `watch -x`, `xargs`, `busybox sh`, `exec`, `command`, `find -exec`/`-fprint … -exec`, `/bin/bash`, `b\ash`, `'bash'`, `--`. Also `pkexec --user`/`env`, `runuser -u root --`, `run0`, `systemd-run` (`--user`, `--user --system`, `-S`, `-t`), and `machinectl shell/login/--setenv`. All are rejected as proposals. I compared the coreutils (uutils), `systemd-run` and `run0` `--help` output against their rows: every other mismatch is an undeclared option, which only over-raises.
- **Long-prefix resolution on the sudo row** (`rules.py:67-70`): a prefix that is unique among the declared options is either unique among the real options too, or the real getopt reports it as ambiguous and errors. The declared options that sudo does not have (`-F`, `-M`) make sudo fail, which is safe.
- **Reasons that quote the tilde path** (`rules.py:177`): control characters are escaped by `gate.escape` (`gate/__init__.py:94-103,138`). `~/"a<ESC>[31mb"` comes out escaped.
- **Loader** (`command_table.py:142-154`): no environment, cwd or home lookups. The id is checked with `is_plain_id`, and a resolved path outside the root is refused. A missing or invalid table raises inside `_classify`, which gives decision C. The REPL passes the selected `target_id` through `_assess` on every re-review (`repl.py:268`). `confirm._classify` (`confirm.py:46`) falls back to `targets.select(None)`, but the REPL always supplies its own classifier.
- **Already settled at sign-off, not raised again:** `env SUDO_PROMPT=x sudo true` and `sudo SUDO_PROMPT=x true` are not rejected. This is among the scope questions deferred to the human ("env SUDO_PROMPT= through env's argv"). Pager/editor escapes such as `sudo -u root vim` are a recorded known gap.
- **T3 failure, outside the security lens:** `tests/test_teacher_endpoint.py::test_default_path_opens_no_tcp_connection` fails because its fixture target `testos-1` has no `commands.toml`, so decision C fires and `df -h` is rejected. That is fail-closed behaviour, which is correct. The test fixture needs a table, and the gate should not be relaxed.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — There is a root-shell bypass inside the review contract (class 7 busybox applet = inner command; elevation reaches inner commands). The proposals `sudo busybox ash` and `sudo busybox hush` come out `privileged` but `rejected=False`. On this host `/usr/bin/busybox --list` includes `ash`, so this is an interactive root shell. Only the `sh` applet hits a row (`sudo busybox sh` is rejected). Also, `busybox ash -c "rm -rf ~"` is only `mutating`, "not allowlisted". The cause is that the `busybox` row (`targets/ubuntu-26.04/commands.toml:630-635`) sends the applet to row lookup, and `ash`/`hush` have no rows. Fix: add shell rows or aliases for the busybox shell applets (`ash`, `hush`), and add `sudo busybox ash` to the class-1 regressions. Separately, the scope questions held over from the attempt-8 sign-off (`brief.md:392`: `env SUDO_PROMPT=x sudo true` is `privileged` but not rejected; `git bisect run sudo -i` is `mutating`) are still unruled and are owed a human ruling.
- [ ] Validation — fitness-to-purpose — The human must decide whether a closed-world command table that rejects proposals with unreadable command words (typed `$EDITOR f` is `privileged`, not rejected; the typed pipe into an unreadable word is now a recorded gap) and over-raises opaque commands that merely name sudo (`man sudo`, `echo su` are `privileged`) is the gate behaviour they want before #198, #205 and #206 land. This needs a human because it changes what users see on everyday commands. I re-ran `scripts/harvest_inventory.py` on this host (VERSION="26.04.1 LTS") and found no drift against the checked-in `inventory.toml`. Prior art by path: the brief records only stub `59ce736` and no command-table PR (`brief.md:361-366`). This bundle carries no git history to re-check that against.
- [ ] **The §5 feed rule is lost when a stdin redirect duplicates fd 0 or spells `/dev/stdin` another way. This affects every origin, including proposals.** The cause is `target/src/nl_shell/gate/rules.py:47-55`. The fallback walks the redirects from the last one back. It recognizes only `<` whose target text exactly matches one of `/dev/stdin`, `/dev/fd/0`, `/proc/self/fd/0` (`rules.py:16`). It stops (`break`) at the first other input redirect. So `<&0`, `0<&0` and `<&0-` (fd 0 duplicated onto itself, so stdin is still the pipe or here-string) erase the feed. Non-normalized paths do the same: `< /dev/./stdin`, `< //dev/stdin` and `< /dev/stdin/`. The redirect checker does not reject these paths either.
- [ ] **T3 is red because of this patch, not a flake.** It failed twice with the same output in `gate-logs/T3-suite.log`: `tests/test_teacher_endpoint.py::test_default_path_opens_no_tcp_connection` gets "Command rejected." for the model's `df -h`.
- [ ] **The green result depends on the host: on CI every classified command becomes "could not class".** When `target_id` is None, `command_table.load` calls `targets.select(None)` on every call (`command_table.py:144-145`), which reads the host's `/etc/os-release`.
- [ ] **`run0`, `systemd-run --pipe/-P` and `machinectl shell root@ … tee` have no feed rule.** `printf x | run0 tee /etc/x` and `printf x | systemd-run -P tee /etc/x` (typed and proposal) are `privileged`, `rejected=False`. The `run0` row lacks `feed-reject`. These commands pass piped stdin to a root process, the same exposure as `printf x | sudo tee`. The brief's §5 list names only `sudo`, `su`, `pkexec`, `doas` (`brief.md:241`), so this is a scope question, not a defect against the brief. The rows are in `target/targets/ubuntu-26.04/commands.toml` (`run0`, `systemd-run`, `machinectl`).
- [ ] **Medium on the threat model's scale.** It breaks the "What must hold" sentence "The gate rejects `sudo -S`, `-p`, `-A` … when the gate reads sudo as a command" (`.oss-scanner/threat_model.md:151-153`). It also gets past the brief's "elevation reaches inner commands" rule. Location: `targets/ubuntu-26.04/commands.toml:41` (and the same entry in the `sudoedit` row, `:78`), with the value consumption at `src/nl_shell/gate/rules.py:262-268`.
- [ ] T3 runtime: the whole nl-shell pytest suite on the patched worktree FAILED (gating) — T3 FAIL — nl-shell suite red (pytest exit 1)
- [ ] external dependency: ruby — the reference host has no executable `ruby` in its harvested directories, so the required name is explicitly marked unobserved. The gate's real Ruby row is tested, but an observed Ruby installation and its alias inventory cannot be verified on this host.
- [ ] external dependency: local-sockets — the execution sandbox denies local TCP/Unix socket creation, blocking T3's existing reader and teacher transport tests. The production classifier and target selection do not need a socket. Rerun the whole target suite in a test environment that allows local sockets.
- [ ] size backstop — this slice is behaving oversized: 4 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] C5 Causal adequacy — **Decision owed:** decision D.3 ("a pipe or here-doc feeding an unreadable command word rejects, for every origin") cannot be built from the facts bashwalker 0.2.0 gives. A line with a `$x` command word gets stdin `unknown` for every stage, including bare `$x -i`, which must stay unrejected. The human must choose: (a) treat this as a walker gap, file it on getwyrd/bashwalker and record typed `\
- [ ] **C4's green leg is red, so red→green was never shown.** `gate-logs/C4-verify.log` shows `2 failed, 398 passed` with the fix applied. The red leg never ran, so the brief's falsifiability claim is unproven. The two failures are `tests/test_gate_commands.py:249` (`test_decision_d_typed_pipe`): typed `git log | $PAGER` and typed `cat <<E | $x tee /x` come out `privileged` but `rejected=False`. That breaks decision D.3 and the brief's typed §5 cases. **Root cause, which I reproduced:** bashwalker 0.2.0 reports `Invocation.stdin.kind == "unknown"`, not `"pipe"`, for every stage of a pipeline whose command word is not a literal. For `git log | $PAGER`, both `git` and `$PAGER` get `unknown`. Compare `echo pw | sudo -i`, where `sudo` gets `pipe`. The pipe guard at `src/nl_shell/gate/rules.py:222` (`stdin in {"pipe","literal"}`) therefore never fires for an unreadable command word. `_stdin` (`rules.py:30-42`) only upgrades here-strings and `< /dev/stdin`. A here-doc on an *upstream* stage (`cat <<E | …`) is not seen either. **Why this needs a human:** the invocation carries no pipeline-membership fact (`parse.py:200-229`; `Invocation` has no pipe field). So the engine cannot tell typed `git log | $PAGER` (must be rejected) from typed `$x -i` (brief: "privileged, not rejected"); both have stdin `unknown`. Two ways to fix it, both outside what Do may decide: (a) treat `unknown` stdin under an unreadable command word as a feed, which over-rejects typed `$x -i` and contradicts the brief at `brief.md:260`; or (b) get a pipe fact out of bashwalker, which the brief puts out of scope ("filed on getwyrd/bashwalker, not worked around"). Proposals are unaffected, because D rejects them outright. For typed input, `echo pw | $x tee /x` and `echo pw | $x` pass without rejection. Only the option forms (`$x -S`) are caught.
- [ ] **T3's third failure is a conflict between the brief and an existing invariant, not a builder slip.** `tests/test_targets.py:677-689` (`test_no_os_name_in_package_code`, regex `ubuntu|26\.04`) fails on `src/nl_shell/gate/command_table.py:1` (docstring "Ubuntu") and `:11` (`TARGET_ID = "ubuntu-26.04"`). The docstring is trivial to fix. The constant, though, is exactly what the brief requires (`brief.md:270-273`), and the new test pins it (`tests/test_gate_commands.py:336`). The human has to decide where the target id may be spelled, for example in a data file under `targets/`, through a `targets.py` resolver, or with an exemption in the OS-name test. Until then T3 cannot go green.
- [ ] **High if in scope** (a privileged step is classed lower), and a coverage criterion rather than a code bug. Reference: `scripts/harvest_inventory.py` and the class-1 definition in `brief.md`. **Input:** a model proposal. **What goes wrong:** the class-1 inventory only covers setuid, setgid and file-capability binaries plus shells and interpreters. It misses elevation through a root daemon's socket. On this host the user is in the `docker` and `lxd` groups, and `/usr/bin/docker` exists. Both groups are root-equivalent. **Reproducers (proposal):**
- [ ] external dependency: bashwalker-stdin-provenance — bashwalker 0.2.0 supplies no per-invocation syntactic pipeline fact after its stdin certainty pass, blocking the two typed Decision D pipeline assertions and a green full C4 result.
- [ ] external dependency: loopback-tcp — the execution sandbox prohibits creating the TCP socket used by the existing reader integration fixture, blocking a complete T3 suite result.
- [ ] T5 Judgment — **Inventory drift (the brief makes this a human call, `brief.md:188-190`).** I re-ran `scripts/harvest_inventory.py` on this host (`VERSION="26.04.1 LTS"`) and diffed it against the checked-in `targets/ubuntu-26.04/inventory.toml`. **What the checked-in file has but this host lacks:** `ruby`, `ruby3.3`, `erb*`, `irb*`, `gem*`, `js`, `nvtop`, `perltex`, `wish*`. None of these exist here (dpkg shows `tk` and `texlive-latex-extra` as not installed). **What this host has but the checked-in file lacks:** setuid `newgrp`, `sg`, `newuidmap`, `newgidmap`, plus `machinectl` and `mkfs.{bfs,cramfs,minix}`. Of those, **`newuidmap` and `newgidmap` have no row**, so the class-1 coverage property would fail against a fresh harvest. **Decision owed:** which host is the reference, whether to re-harvest, and whether to add rows for `newuidmap`/`newgidmap`. This matters because the coverage claim is only as good as the inventory behind it. **Lower-severity notes from about 180 adversarial probes, for the human to weigh:** (a) `gdb -ex run --args sudo -i` is `destructive`, not rejected; `--args` is not treated as `runs-command-at`. ptrace drops setuid, so this is not a working bypass. (b) `sudo vi`/`sudo less`/`sudo emacs` are privileged but not rejected; editors and pagers are outside the brief's class-1 harvest definition. (c) Some proposals are over-rejected: `sudo git log` (class-7 marker) and `sudo find . -exec sh` (the `.` builtin match). Both are safe, and the second is accepted in the brief.
- [ ] **The patch rejects more typed input than the brief allows. Typed `$x -i`, `$EDITOR f` and `$'\x72m' -rf build` are now rejected, but the brief says they are `privileged` and not rejected** (`brief.md:260-261`). The cause is `src/nl_shell/gate/rules.py:79-85`. `feed_reason` treats stdin `unknown` as "a pipe … cannot be ruled out", and `rules.py:164-165` rejects on that for every origin. bashwalker 0.2.0 reports stdin `unknown` for any invocation whose command word is not literal. I checked this with `parse.shell_layer('$x -i')`, which gives `Stdin(kind='unknown')`. So every typed unreadable command word is rejected, and the accepted cost in the brief (only `git log | $PAGER` and `$EDITOR -p a b`) becomes "every `$VAR …` line".
- [ ] **Low** (class 1 inventory drift, which the brief makes human-adjudicated). Location: `targets/ubuntu-26.04/inventory.toml`.
- [ ] external dependency: bashwalker-stdin-provenance — the pin collapses standalone and piped unreadable commands to the same Invocation, so the requested typed non-rejection cannot coexist with the carry-forward §5 feed rejection while using only published facts
- [ ] external dependency: local-socket-capability — the sandbox denies loopback TCP and Unix sockets, so the configured whole-suite T3 check cannot establish a green result here

## 7. Proven / not proven
- Proven by which oracle: gates overall = fail (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Keep the slice and design (attempt-10 patch, including the iteration-9 fixes, which hold). Fix these bugs, each with tests: 1. busybox shell applets: `sudo busybox ash` / `sudo busybox hush` are not rejected (only `sh` hits a row). Add shell rows or aliases for `ash` and `hush`. Add `sudo busybox ash`/`hush` to the class-1 regressions, and check that `busybox ash -c "rm -rf ~"` is at least destructive. 2. sudo.ws `-N/--no-update` is a flag, not value-taking (commands.toml:41 and the sudoedit row :78). Fix both rows. Tests: `sudo.ws -N -S true`, `sudo.ws -NS true`, `sudo.ws -N -p x true`, `sudo.ws --no-update -S true`, `sudoedit -N -S /etc/shadow` rejected; proposals `sudo.ws -N sh /dev/stdin`, `sudo.ws -N bash x.sh`, `sudo --no-update bash x.sh` rejected. 3. §5 feed erased by stdin redirects (rules.py:47-55): an input dup of fd 0 onto fd 0 (`<&0`, `0<&0`, `<&0-`) is transparent (continue, not break). Normalize `/dev/stdin`-style targets before comparing (collapse `//` and `/./`, strip a trailing `/`). Add the reviewer's cases (`printf x | sudo tee /etc/x <&0`, `cat <<E | sudo tee /x <&0`, `printf x | pkexec tee /etc/x < /dev/./stdin`, `< //dev/stdin`, typed `sudo -i <<< 'id' <&0`) to the feed tests. 4. Host-dependent green: with target_id None the loader calls targets.select(None), which reads the host's os-release, so on CI (ubuntu-latest, 24.04) every command becomes "could not class". Tests must pin the target (explicit target_id="ubuntu-26.04" in tests, or a fixture that pins the selection). Do not put the OS name in src/. 5. T3 red: tests/test_teacher_endpoint.py::test_default_path_opens_no_tcp_connection gets "Command rejected." because cli passes the injected fixture target id (testos-1) but command_table.load reads only the real TARGETS_ROOT. Fix it: either load from the root the selection came from (still refuse paths outside it), or give the fixture target a valid table. Do not relax the fail-closed decision C. T3 must be green. 6. Stop the recurring option-arity bugs (systemd-run -d, machinectl, watch -q, and now sudo.ws -N). (a) Engine hardening: under an `elevates` row, run operand()/the reject check on option VALUE words too, so a wrong arity cannot hide a word. (b) Add a test that checks the declared options of the elevating rows (sudo/sudo.ws/sudo-rs, sudoedit, run0, systemd-run, machinectl, pkexec, doas, runuser, watch, xargs) against each binary's own --help/usage where present, or a property test: for every value-taking option on an elevates row, `<row> <opt> X bash x` is rejected. Scope questions not ruled at this sign-off and not part of this round. Do not build them: the run0 / systemd-run -P / machinectl shell feed rule, `env SUDO_PROMPT=x sudo true`, and `git bisect run sudo -i`.
- By / date: Eduard Ralph / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
