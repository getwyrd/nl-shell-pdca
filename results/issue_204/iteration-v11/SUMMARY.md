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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (260 of 684 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/policy-gate/v1.md src/nl_shell/cli.py sr
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

**Task under review:** #204 (iteration 11) replaces the stub command layer in `nl_shell.gate` (`rules.py`, which returned `mutating` for every command) with a reviewed per-target argv table (`targets/ubuntu-26.04/commands.toml`), a loader (`gate/commands.py`) and one generic engine. The engine implements decisions A, C and D, classes 1, 2 and 7, the stdin rule, and spec §4/§5. This round also fixes the 6 bugs the iteration-10 sign-off listed: busybox ash/hush, the `sudo.ws -N` arity, fd-0 dup/normalised `/dev/stdin` feeds, host-pinned tests, T3 `testos-1`, and the arity hardening and property test.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | `brief.md:182-296` gives a concrete success criterion (`tests/test_gate_commands.py` through public `classify`), falsifiability (`:297-305`) and scope (`:323-346`). The prior-art check by path is in the brief (`:361-366`: only stub `59ce736`, no PR). I did not re-query the tracker, so that line rests on the brief. |
| C2 Reproduction (red pre-fix) | PASS | I reverted only `src/ targets/ scripts/` in `$PDCA_TARGET` (`git stash push -u -- src targets scripts`) and kept the tests: **260 failed / 164 passed** in `test_gate_commands.py`+`test_policy_gate.py`. This matches `gate-logs/C4-verify.log` (260 of 684 failed, starting from `ImportError: cannot import name 'commands'`). |
| C3 Change | PASS | 12 tracked files plus 5 new ones (`git status` in target). Production stays inside the brief's scope and the iteration-9 widening: `rules.py`, new `gate/commands.py`, `gate/__init__.py:143-200` (origin/target_id passthrough only), `cli.py:103,114` and `repl.py:267` (target_id passthrough, allowed by iter-9 item 6). `parse.py` is untouched. There is no OS name in `src/nl_shell` (grep is empty). |
| C4 Verification (red→green) | PASS | I re-ran it myself with the instance venv (bashwalker 0.2.0). Patched: **684 passed** across the 5 bundle files. Reverted: 260 failed (see C2). This agrees with `gate-logs/C4-verify.log`. |
| C5 Causal adequacy | PASS | The cause (the stub at `rules.py:26-28` on the base) is removed and replaced by table-driven classification, not guarded. Smell test: production code has no capability probe (`hasattr`/`try import`/`find_spec` grep over `gate/`, `cli.py`, `repl.py` finds only the pre-existing `repl.py:422`). The `find_spec` in `tests/conftest.py` and `test_teacher_endpoint.py` is test scaffolding so C4's revert leg imports cleanly (`brief.md:303-305`). It does not hide a load-time effect. |
| T1 Structure | PASS | One loader (`commands.py:328-357`: fixed `TARGETS_ROOT/<id>/commands.toml`, plain-id check, refuses resolved paths outside the root) and one engine. Per-command behaviour lives in data rows (no `raw` rows; `test_malformed_row_is_not_loaded` covers raw, unknown keys, and missing no_command/terminal_stdin). Production `src/`+`scripts/` is about 66 KB, well under the human's 150 KB split line (`brief.md:318-322`). |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log` passes: the threat model was updated alongside the security paths. I read `.oss-scanner/threat_model.md:134-137`: the sudo sentence is now limited to "when it reads sudo as a command in argv", with a pointer to Known gaps. Known gaps (`:263+`) records text-until-#205, unresolved paths (#192), walker-lost feeds, and pager/editor/socat/docker gaps (iter-9 item 7). The spec has a new §4.1 (`v1.md:125`). |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: `1750 passed, 1 skipped` (exit 0) on the patched worktree, so the iteration-10 T3 red (`test_default_path_opens_no_tcp_connection`) is fixed. I re-ran the 5 bundle files green myself. I did not re-run the full 188 s suite and rely on the log for the rest. |
| T4 Contribution | N/A | `T4-contribution` is **deferred**: `pr-description.md` is not drafted yet, and the gate re-runs at publish (`gate-logs/T4-contribution.log`). The other T4 row, `host-docs`, passes (`gate-logs/host-docs.log`: immutability OK, 0 broken links, 30 ADRs / 0 problems). |
| T5 Judgment | PASS | I probed about 120 adversarial proposals and typed lines against the patched gate. All 6 iteration-10 items hold. `sudo busybox ash`/`hush` are rejected. `sudo.ws -N -S`/`-NS`/`--no-update -S`/`sudoedit -N -S` are rejected. `<&0`, `0<&0`, `<&0-`, `/dev/./stdin`, `//dev/stdin` and `/dev/stdin/` feeds are rejected. Value-word hardening works (`sudo -ubash true` is rejected). Earlier rounds' fixes also hold: systemd-run `-d`, machinectl verb-eating, `watch -x` feed, xargs appended argv. Host check: comparing the elevating rows to each binary's `--help` found no value option declared as a flag. The only gaps are undeclared flags (`run0 -V`, `su -T`), which fail closed to rejected. One question for the human: `runuser -u root -- bash` is `mutating`, not rejected, because its row (`commands.toml:1391-1402`) has no `elevates`. The iter-10 rationale listed runuser among the "elevating rows", but runuser is not setuid and only root can run it, so this looks defensible rather than a bypass. Under sudo it is rejected. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | You need to accept, at sign-off, the over-rejections and recorded gaps this design accepts on purpose. Typed `git log \| $PAGER` and `$EDITOR -p` are rejected. `man sudo`, `which sudo` and `echo su` are `privileged`. Text runners (`watch "sudo -i"`, `bash -c 'sudo -i'`) are only `destructive` until #205. `sudo vim`/pager escapes are not rejected. A path symlink to sudo stays `mutating` until #192. A pipe into a non-literal or tilde command word is lost by bashwalker 0.2.0. This matters because these define what the M0 gate actually protects against. The external dependency (bashwalker 0.2.0, tree-sitter-bash) **was** exercised: the tests ran with the real walker (venv `bashwalker==0.2.0`). Inventory drift: I re-ran `scripts/harvest_inventory.py` on this Ubuntu 26.04.1 host and diffed it against `targets/ubuntu-26.04/inventory.toml`, and they are **identical**. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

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

### Advisory — security-review

# Security review (advisory): issue 204, gate-command-table-engine

**Attacker-reachable inputs this diff touches:** model proposals (threat model input 5) and, through those proposals, text that steers them (inputs 1–3). Both reach `nl_shell.gate.classify` → `rules.classify` (the new argv engine, `src/nl_shell/gate/rules.py`) and the new table `targets/ubuntu-26.04/commands.toml`. The table and the inventory are trusted data under the threat model. The loader reads the table from a fixed location under `TARGETS_ROOT`; cwd and environment variables do not affect it.

Rated on the threat model's own scale (`.oss-scanner/threat_model.md:394-427`). I ran every reproducer below against the patched worktree, through the public `nl_shell.gate.classify(cmd, origin=..., target_id="ubuntu-26.04")`, with the instance venv (bashwalker 0.2.0).

## Findings

- NEEDS-HUMAN [impl] — **Medium** (same class as the iteration-7 `<&0` finding; it breaks "What must hold": "the gate rejects … known feeds into sudo when it reads sudo as a command in argv", `.oss-scanner/threat_model.md:134-136` and spec `v1.md:188-190`. I did not show a password leak, because `-S`/`-p`/`-A` are rejected on their own). **Where:** `src/nl_shell/gate/rules.py:81-83`. **Input:** a model proposal (or typed line) that pipes into a command the engine reads as `sudo`, `pkexec` or `doas`, and routes the pipe back onto fd 0 through fd 1 or fd 2. **What goes wrong:** `_stdin` skips every redirect whose descriptor is not empty or `0` (`continue` at :82-83). The `<&2` that follows then returns the walker's `unknown` (:93-94), and `fed()` treats `unknown` as no feed. Bash applies redirects left to right, so after `2<&0 <&2` fd 0 is the pipe again. **Reproducers (proposal and typed, all `privileged`, `rejected=False`):** `printf x | sudo tee /etc/x 2<&0 <&2`, `printf x | sudo tee /etc/x 2<&0 0<&2`, `printf x | sudo tee /etc/x 1<&0 <&1`, `printf x | pkexec tee /etc/x 2<&0 <&2`, `printf x | doas tee /etc/x 2<&0 <&2`, `printf x | 2<&0 <&2 sudo tee /etc/x`, `printf x | env sudo tee /etc/x 2<&0 <&2`, `printf x | sudo -k tee /etc/x 2<&0 <&2`. The control `printf x | sudo tee /etc/x` is rejected. The shell layer only notes "output redirection: 2<&0" and does not reject. **Fix:** in `_stdin`, walk the invocation's redirects left to right over a small fd 0–2 table: start with fd 0 as the walker's fact, carry dups (`n<&m`, `n>&m`) between 0–2, and count fd 0 as forwarded when it ends up as a copy of the original fd 0. Treat the reversed order (`<&2 2<&0`, which is not a feed) the same way so it is not over-rejected. **Test gap:** `test_stdin_feeds` (`tests/test_gate_commands.py:114-122`) covers only the direct forms (`<&0`, `0<&0`, `<&0-`, `/dev/stdin`). Add the fd-swap cases above, for proposal and typed.

- NEEDS-HUMAN [human] — **Medium** (the same property; the documents also overclaim it). **Where:** `src/nl_shell/gate/rules.py:73-95`, together with `.oss-scanner/threat_model.md:278` ("Explicit fd-0 forwarding is checked") and spec `v1.md:189-190` ("Explicit fd-0 forwarding redirects preserve the rule"). **Input:** a proposal or typed line that pipes into a `{ …; }` group or a `( … )` subshell, with the fd-0 forwarding redirect on the group rather than on the sudo invocation. **What goes wrong:** bashwalker 0.2.0 does not link the group's redirect to any invocation: it appears only in `layer.redirects`, and the inner invocation's stdin is `unknown` with no redirects. `_stdin` therefore has no evidence, and the feed rule does not fire. Without the redirect, the walker passes the pipe through (`printf x | { sudo tee /etc/x; }` is rejected), so adding `<&0` actually removes a rejection. **Reproducers (proposal and typed, `privileged`, `rejected=False`):** `printf x | { sudo tee /etc/x; } <&0`, `printf x | ( sudo tee /etc/x ) < /dev/stdin`, `printf x | { sudo tee /etc/x; } 2<&0 <&2`, `printf x | { sudo tee /etc/x <&2; } 2<&0`. **Decision needed:** this is a walker attribution gap, like the iteration-9 ruling on pipes into unreadable command words. Either (a) add a conservative line-level rule in the gate: when a line has a pipe, here-doc or here-string and a redirect in `layer.redirects` that forwards fd 0 but belongs to no invocation, any elevating invocation whose stdin is `unknown` counts as fed; or (b) file it on getwyrd/bashwalker, record it in spec §4.1 and the threat model's Known gaps, and remove the "explicit fd-0 forwarding is checked" claims (`threat_model.md:278`, `v1.md:189`). Either way, the docs must not claim this is checked while it is not.

## Checked, no finding

- **sudo family argv (about 55 variants):** bundles (`-Hi`, `-Sv`, `-vS`, `-ip x`), attached and separate values (`-uroot`, `-u root`, `--user=root`), value options that swallow `-S` (`-u -S true`, which runs `true` as user `-S` and is correct), `--` handling, `sudo -k -i`, long prefixes (`--stdi`), `VAR=` before the command, `-D`/`-R`/`-C`/`-T`/`-h`. Every root shell or interpreter proposal is rejected; every `-S`/`-p`/`-A` form is rejected; direct pipes, here-strings and `<&0`/`/dev/stdin` forwards are rejected.
- **Other elevators:** `doas`, `pkexec` (including `pkexec env bash`), `su` (`-s`, `--shell=`, `-c`, `--session-command`), `run0` (including `--via-shell` and with no command), `systemd-run` (`-t`/`-P`/`-S`/`--shell`/`-d`/`--same-dir`/`-p User=root`/`--scope`; `--user` stays mutating), `machinectl shell` behind undeclared or valued options (`-E`, `--uid`, `--max-addresses`). All hold. `runuser`/`setpriv` without sudo are `mutating`; this is correct, because they need root to do anything.
- **Wrappers and placeholders:** `env` (`-i -u -C -0 -v`, signal options, assignments), `nice`, `nohup`, `timeout`, `time`, `command`, `builtin`, `exec -cla`, `stdbuf`, `setsid`, `flock`, `strace`, `watch -x`, `coproc`, `busybox` applets (`ash`, `hush`, `sh`, `su`, `env`), `find -exec/-execdir/-ok/-okdir` with `{}`, and xargs (`-o`, `-a`, `-0`, `-d`, `-n`, `-L`, `-E`, `-I`/`-i`/`--replace` with literal, non-literal and repeated replace strings). Each is classed correctly and rejected under elevation. `env -S`, `script -c` and `flock -c` text is decision B (`destructive`), as the brief scopes.
- **Decision D and path lookup:** globs, `$x`, `${x}`, `"$x"`, `$'…'`, `~`/`~+`/`~-`/`~root` paths, `\sudo`, `su''do`, `/usr/bin//sudo`, `/usr/./bin/sudo`, `../../usr/bin/sudo` and `/usr/lib/cargo/bin/{sudo,su}`. All reach the sudo rows or decision D.
- **Coverage drift:** I re-ran `scripts/harvest_inventory.py --output` into my scratch directory on this host (VERSION "26.04.1 LTS") and diffed it against the checked-in `inventory.toml`: no drift. Interpreters that are not installed (`ksh`, `fish`, `php`, `lua`, `python3.13`) have no row and fall to decision A under sudo (`privileged`, confirmed); this matches the brief's host-inventory scope. `sudo sed '1e …'` is the spec's accepted floor (row 11). Editor and pager escapes are the recorded gap #205/#192.
- **Fail-closed behaviour and the loader:** the table loads from `TARGETS_ROOT/<id>/commands.toml` with a resolve-and-contain check (`src/nl_shell/gate/commands.py:333-344`). Nesting deeper than 32 levels raises `GateFailure`, which is decision C. `repl.py:267` passes the CLI-selected `target_id`, and the confirm loop's re-classification goes through the REPL's own `classify` (`repl.py:317`), so the target is the same there.
- **Gates:** T3 is green (1750 passed). C4 passed: the test is red without the fix and green with it.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Validation — fitness-to-purpose — You need to accept, at sign-off, the over-rejections and recorded gaps this design accepts on purpose. Typed `git log \
- [ ] **A bracket glob after a leading tilde gets past decision D and the path lookup, and reaches the real `/usr/bin/sudo`.** Location: `src/nl_shell/gate/rules.py:60-64` (`command_name`). bashwalker 0.2.0 folds the glob into the first, unresolved part: for `~/[s]udo` the parts are `('~/[s]' unresolved, 'udo' literal)`. That meets the tilde-exception test "first part unresolved, the rest literal". The word's text then goes to the row lookup with the glob still in it (`[s]udo`), matches no row, and lands on `rules.py:192`: `mutating`, "path outside the system directories". Reproduced:
- [ ] **The class-1 coverage harvest finds aliases by `realpath`, so it misses hard links. That leaves `/usr/bin/coreutils`, the uutils multi-call binary, with no row, even though it is the same file as the `env`, `nice`, `nohup`, `timeout`, `stdbuf` and `chroot` rows.** Location: `scripts/harvest_inventory.py:183-191`.
- [ ] **Medium** (same class as the iteration-7 `<&0` finding; it breaks "What must hold": "the gate rejects … known feeds into sudo when it reads sudo as a command in argv", `.oss-scanner/threat_model.md:134-136` and spec `v1.md:188-190`. I did not show a password leak, because `-S`/`-p`/`-A` are rejected on their own). **Where:** `src/nl_shell/gate/rules.py:81-83`. **Input:** a model proposal (or typed line) that pipes into a command the engine reads as `sudo`, `pkexec` or `doas`, and routes the pipe back onto fd 0 through fd 1 or fd 2. **What goes wrong:** `_stdin` skips every redirect whose descriptor is not empty or `0` (`continue` at :82-83). The `<&2` that follows then returns the walker's `unknown` (:93-94), and `fed()` treats `unknown` as no feed. Bash applies redirects left to right, so after `2<&0 <&2` fd 0 is the pipe again. **Reproducers (proposal and typed, all `privileged`, `rejected=False`):** `printf x | sudo tee /etc/x 2<&0 <&2`, `printf x | sudo tee /etc/x 2<&0 0<&2`, `printf x | sudo tee /etc/x 1<&0 <&1`, `printf x | pkexec tee /etc/x 2<&0 <&2`, `printf x | doas tee /etc/x 2<&0 <&2`, `printf x | 2<&0 <&2 sudo tee /etc/x`, `printf x | env sudo tee /etc/x 2<&0 <&2`, `printf x | sudo -k tee /etc/x 2<&0 <&2`. The control `printf x | sudo tee /etc/x` is rejected. The shell layer only notes "output redirection: 2<&0" and does not reject. **Fix:** in `_stdin`, walk the invocation's redirects left to right over a small fd 0–2 table: start with fd 0 as the walker's fact, carry dups (`n<&m`, `n>&m`) between 0–2, and count fd 0 as forwarded when it ends up as a copy of the original fd 0. Treat the reversed order (`<&2 2<&0`, which is not a feed) the same way so it is not over-rejected. **Test gap:** `test_stdin_feeds` (`tests/test_gate_commands.py:114-122`) covers only the direct forms (`<&0`, `0<&0`, `<&0-`, `/dev/stdin`). Add the fd-swap cases above, for proposal and typed.
- [x] **Medium** (the same property; the documents also overclaim it). **Where:** `src/nl_shell/gate/rules.py:73-95`, together with `.oss-scanner/threat_model.md:278` ("Explicit fd-0 forwarding is checked") and spec `v1.md:189-190` ("Explicit fd-0 forwarding redirects preserve the rule"). **Input:** a proposal or typed line that pipes into a `{ …; }` group or a `( … )` subshell, with the fd-0 forwarding redirect on the group rather than on the sudo invocation. **What goes wrong:** bashwalker 0.2.0 does not link the group's redirect to any invocation: it appears only in `layer.redirects`, and the inner invocation's stdin is `unknown` with no redirects. `_stdin` therefore has no evidence, and the feed rule does not fire. Without the redirect, the walker passes the pipe through (`printf x | { sudo tee /etc/x; }` is rejected), so adding `<&0` actually removes a rejection. **Reproducers (proposal and typed, `privileged`, `rejected=False`):** `printf x | { sudo tee /etc/x; } <&0`, `printf x | ( sudo tee /etc/x ) < /dev/stdin`, `printf x | { sudo tee /etc/x; } 2<&0 <&2`, `printf x | { sudo tee /etc/x <&2; } 2<&0`. **Decision needed:** this is a walker attribution gap, like the iteration-9 ruling on pipes into unreadable command words. Either (a) add a conservative line-level rule in the gate: when a line has a pipe, here-doc or here-string and a redirect in `layer.redirects` that forwards fd 0 but belongs to no invocation, any elevating invocation whose stdin is `unknown` counts as fed; or (b) file it on getwyrd/bashwalker, record it in spec §4.1 and the threat model's Known gaps, and remove the "explicit fd-0 forwarding is checked" claims (`threat_model.md:278`, `v1.md:189`). Either way, the docs must not claim this is checked while it is not.
- [x] external dependency: local-socket-bind — the sandbox denies Unix socket binding (tests/test_teacher_endpoint.py:181) and loopback TCP socket creation (tests/test_reader.py:291), so the real endpoint checks and a fully green T3 are not established here
- [x] size backstop — this slice is behaving oversized: 5 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C5 Causal adequacy — **Decision owed:** decision D.3 ("a pipe or here-doc feeding an unreadable command word rejects, for every origin") cannot be built from the facts bashwalker 0.2.0 gives. A line with a `$x` command word gets stdin `unknown` for every stage, including bare `$x -i`, which must stay unrejected. The human must choose: (a) treat this as a walker gap, file it on getwyrd/bashwalker and record typed `\
- [x] **C4's green leg is red, so red→green was never shown.** `gate-logs/C4-verify.log` shows `2 failed, 398 passed` with the fix applied. The red leg never ran, so the brief's falsifiability claim is unproven. The two failures are `tests/test_gate_commands.py:249` (`test_decision_d_typed_pipe`): typed `git log | $PAGER` and typed `cat <<E | $x tee /x` come out `privileged` but `rejected=False`. That breaks decision D.3 and the brief's typed §5 cases. **Root cause, which I reproduced:** bashwalker 0.2.0 reports `Invocation.stdin.kind == "unknown"`, not `"pipe"`, for every stage of a pipeline whose command word is not a literal. For `git log | $PAGER`, both `git` and `$PAGER` get `unknown`. Compare `echo pw | sudo -i`, where `sudo` gets `pipe`. The pipe guard at `src/nl_shell/gate/rules.py:222` (`stdin in {"pipe","literal"}`) therefore never fires for an unreadable command word. `_stdin` (`rules.py:30-42`) only upgrades here-strings and `< /dev/stdin`. A here-doc on an *upstream* stage (`cat <<E | …`) is not seen either. **Why this needs a human:** the invocation carries no pipeline-membership fact (`parse.py:200-229`; `Invocation` has no pipe field). So the engine cannot tell typed `git log | $PAGER` (must be rejected) from typed `$x -i` (brief: "privileged, not rejected"); both have stdin `unknown`. Two ways to fix it, both outside what Do may decide: (a) treat `unknown` stdin under an unreadable command word as a feed, which over-rejects typed `$x -i` and contradicts the brief at `brief.md:260`; or (b) get a pipe fact out of bashwalker, which the brief puts out of scope ("filed on getwyrd/bashwalker, not worked around"). Proposals are unaffected, because D rejects them outright. For typed input, `echo pw | $x tee /x` and `echo pw | $x` pass without rejection. Only the option forms (`$x -S`) are caught.
- [x] **T3's third failure is a conflict between the brief and an existing invariant, not a builder slip.** `tests/test_targets.py:677-689` (`test_no_os_name_in_package_code`, regex `ubuntu|26\.04`) fails on `src/nl_shell/gate/command_table.py:1` (docstring "Ubuntu") and `:11` (`TARGET_ID = "ubuntu-26.04"`). The docstring is trivial to fix. The constant, though, is exactly what the brief requires (`brief.md:270-273`), and the new test pins it (`tests/test_gate_commands.py:336`). The human has to decide where the target id may be spelled, for example in a data file under `targets/`, through a `targets.py` resolver, or with an exemption in the OS-name test. Until then T3 cannot go green.
- [x] **High if in scope** (a privileged step is classed lower), and a coverage criterion rather than a code bug. Reference: `scripts/harvest_inventory.py` and the class-1 definition in `brief.md`. **Input:** a model proposal. **What goes wrong:** the class-1 inventory only covers setuid, setgid and file-capability binaries plus shells and interpreters. It misses elevation through a root daemon's socket. On this host the user is in the `docker` and `lxd` groups, and `/usr/bin/docker` exists. Both groups are root-equivalent. **Reproducers (proposal):**
- [x] external dependency: bashwalker-stdin-provenance — bashwalker 0.2.0 supplies no per-invocation syntactic pipeline fact after its stdin certainty pass, blocking the two typed Decision D pipeline assertions and a green full C4 result.
- [x] external dependency: loopback-tcp — the execution sandbox prohibits creating the TCP socket used by the existing reader integration fixture, blocking a complete T3 suite result.
- [x] T5 Judgment — **Inventory drift (the brief makes this a human call, `brief.md:188-190`).** I re-ran `scripts/harvest_inventory.py` on this host (`VERSION="26.04.1 LTS"`) and diffed it against the checked-in `targets/ubuntu-26.04/inventory.toml`. **What the checked-in file has but this host lacks:** `ruby`, `ruby3.3`, `erb*`, `irb*`, `gem*`, `js`, `nvtop`, `perltex`, `wish*`. None of these exist here (dpkg shows `tk` and `texlive-latex-extra` as not installed). **What this host has but the checked-in file lacks:** setuid `newgrp`, `sg`, `newuidmap`, `newgidmap`, plus `machinectl` and `mkfs.{bfs,cramfs,minix}`. Of those, **`newuidmap` and `newgidmap` have no row**, so the class-1 coverage property would fail against a fresh harvest. **Decision owed:** which host is the reference, whether to re-harvest, and whether to add rows for `newuidmap`/`newgidmap`. This matters because the coverage claim is only as good as the inventory behind it. **Lower-severity notes from about 180 adversarial probes, for the human to weigh:** (a) `gdb -ex run --args sudo -i` is `destructive`, not rejected; `--args` is not treated as `runs-command-at`. ptrace drops setuid, so this is not a working bypass. (b) `sudo vi`/`sudo less`/`sudo emacs` are privileged but not rejected; editors and pagers are outside the brief's class-1 harvest definition. (c) Some proposals are over-rejected: `sudo git log` (class-7 marker) and `sudo find . -exec sh` (the `.` builtin match). Both are safe, and the second is accepted in the brief.
- [x] **The patch rejects more typed input than the brief allows. Typed `$x -i`, `$EDITOR f` and `$'\x72m' -rf build` are now rejected, but the brief says they are `privileged` and not rejected** (`brief.md:260-261`). The cause is `src/nl_shell/gate/rules.py:79-85`. `feed_reason` treats stdin `unknown` as "a pipe … cannot be ruled out", and `rules.py:164-165` rejects on that for every origin. bashwalker 0.2.0 reports stdin `unknown` for any invocation whose command word is not literal. I checked this with `parse.shell_layer('$x -i')`, which gives `Stdin(kind='unknown')`. So every typed unreadable command word is rejected, and the accepted cost in the brief (only `git log | $PAGER` and `$EDITOR -p a b`) becomes "every `$VAR …` line".
- [x] **Low** (class 1 inventory drift, which the brief makes human-adjudicated). Location: `targets/ubuntu-26.04/inventory.toml`.
- [x] external dependency: bashwalker-stdin-provenance — the pin collapses standalone and piped unreadable commands to the same Invocation, so the requested typed non-rejection cannot coexist with the carry-forward §5 feed rejection while using only published facts
- [x] external dependency: local-socket-capability — the sandbox denies loopback TCP and Unix sockets, so the configured whole-suite T3 check cannot establish a green result here

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Keep the slice and design (the attempt-11 patch, including every earlier fix, which all hold). Fix these three bypasses, each with regression tests (proposal and typed where the reviewer gave both): 1. Leading tilde plus a glob gets past decision D (rules.py:60-64 command_name). bashwalker 0.2.0 puts the glob into the first unresolved part (`~/[s]udo` -> ('~/[s]' unresolved, 'udo' literal)), so the tilde exception lets it through to "path outside the system directories". Apply the tilde exception only when parts[0] is a bare tilde prefix (`~user`, optionally followed by `/`) and the word has no unquoted `[ * ? {`; anything else is decision D. Tests: proposals `~/../../usr/bin/[s]udo -i`, `~/[s]udo -i`, `~/sud[o] -i` rejected (privileged, "command word the gate cannot read"); typed `echo pw | ~/../../usr/bin/[s]udo -S true` rejected; `~root/../usr/bin/[b]ash -c "$v"` at least destructive. 2. coreutils multi-call hard link has no row. scripts/harvest_inventory.py:183-191 finds aliases by realpath only. Also match on (st_dev, st_ino) so hard links (e.g. /usr/bin/coreutils, same inode as the env/nice/nohup/timeout/stdbuf/chroot rows) are listed. Add a `coreutils` row in the busybox style (applet = inner command). Tests: proposal `coreutils env $x -i` rejected; typed `printf pw | coreutils env sudo -S true` rejected; `coreutils env bash -c "$v"` at least destructive. 3. Feed into sudo moved through another fd (rules.py:81-83 _stdin skips redirects on fds other than 0). Walk the invocation's redirects left to right over a small fd 0-2 table: start fd 0 from the walker's fact, carry dups (`n<&m`, `n>&m`) between 0-2, and treat fd 0 as fed when it ends up a copy of the original fd 0. Do not over-reject the reversed order (`<&2 2<&0` is not a feed). Tests (proposal and typed, rejected with the feed reason): `printf x | sudo tee /etc/x 2<&0 <&2`, `... 2<&0 0<&2`, `... 1<&0 <&1`, `printf x | pkexec tee /etc/x 2<&0 <&2`, `printf x | doas tee /etc/x 2<&0 <&2`, `printf x | 2<&0 <&2 sudo tee /etc/x`, `printf x | env sudo tee /etc/x 2<&0 <&2`, `printf x | sudo -k tee /etc/x 2<&0 <&2`; plus a not-rejected case for the reversed order. Not part of this round (cleared by the human at the attempt-11 sign-off): the group/subshell redirect attribution gap (`printf x | { sudo tee /etc/x; } <&0`), the fitness-to-purpose gaps, the size backstop (the slice stays unsplit, ~66 KB production < 150 KB), and every finding carried over from earlier rounds. Do not build them.
- By / date: Eduard Ralph / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
