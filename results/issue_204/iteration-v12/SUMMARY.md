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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (314 of 726 failed), green with it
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

# Check review — issue 204 / gate-command-table-engine (attempt 12)

**Task under review:** replace the gate's command-layer stub (`rules.py` used to return `mutating`, "not allowlisted" for every simple command) with one generic engine driven by a reviewed data table, `targets/ubuntu-26.04/commands.toml`. This round must also fix the three iteration-11 bypasses: tilde+glob getting past decision D, no row for the coreutils multi-call binary, and a §5 feed into sudo moved through another fd.

Reviewer environment: `$PDCA_TARGET` = disposable copy (base `3f24837` plus `patch.diff` uncommitted). Interpreter: the instance `.venv` the brief names (bashwalker **0.2.0** confirmed installed), with `PYTHONPATH=src`.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | brief.md:9-366 gives the defect (stub at `rules.py:26-28`), a falsifiable criterion (`tests/test_gate_commands.py`, case groups :182-296) and scope, and the iteration-11 carry-forward (:443-452) names three bounded fixes. The prior-art check by path is recorded at brief.md:361-366. No new decision owed on the spec. |
| C2 Reproduction (red pre-fix) | PASS | I re-ran it with `git stash -u` on the pre-fix tree: `rm -rf build`, `sudo -S true`, `/usr/bin/sud? -i` and `x=sudo; $x -i` as proposals all give `cls='mutating', rejected=False`. That matches the brief's repro (brief.md:351-353). |
| C3 Change | PASS | 17 files: engine `src/nl_shell/gate/rules.py`; fixed-location loader `src/nl_shell/gate/command_table.py:195-200` (only `TARGETS_ROOT/<selected target>/commands.toml`, `lru_cache`); 62 `[[commands]]` rows; inventory and harvester; spec §4.1 and threat-model text; tests. Every file is in the brief's scope (:323-334), plus the cli/session target passing that the iteration-9 item 6 sign-off allowed. |
| C4 Verification (red→green) | PASS | I re-ran it in place. With `src targets scripts` stashed and the test kept, `tests/test_gate_commands.py` gives **298 failed**; after unstashing, **298 passed**. With the patch applied, `test_gate_commands.py` plus `test_policy_gate.py` give 478 passed. The gate log `gate-logs/C4-verify.log` agrees: red 314/726, then green. |
| C5 Causal adequacy | PASS | The fix removes the cause: the stub is replaced by a generic table-driven engine, not guarded around. The capability-probe smell test does not fire: `patch.diff` adds no `hasattr`, `try: import` or fallback in `src/` (the only `try:` lines are in tests, patch.diff:2774/2829). The three iteration-11 bypasses each hold under my probes. (1) `~/[s]udo -i`, `~/sud[o] -i`, `~/sud{o,x} -i` and `~/../../usr/bin/[s]udo -i` are privileged and rejected with "command word the gate cannot read". (2) `coreutils env $x -i` is rejected, typed `printf pw \| coreutils env sudo -S true` is rejected with the feed reason, and `coreutils env bash -c "$v"` is destructive. (3) The fd-dup feeds `2<&0 <&2`, `2<&0 0<&2`, `1<&0 <&1`, `2>&0 <&2` and `2<&0- <&2` are rejected with "possible pipe … feeding"; the reversed `<&2 2<&0` is not rejected, as the brief asks. |
| T1 Structure | PASS | One generic engine, with no per-command code paths. A grep of `rules.py` finds no literal command names. The only names in `command_table.py:22-26` are the brief-sanctioned `class-7-gap` allow-set (git/tar/ssh, brief.md:127-130). `commands.toml` has no `raw` key. The loader mirrors the `targets.py` peer. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log`: security paths touched and the threat model updated. I checked the content myself. `threat_model.md:135-137` now qualifies "when sudo is a command the gate reads", Known gaps is at `:263-279` (with #205 and #192), and `:237` says §7/§8 are still stubs. Spec `v1.md:165` adds §4.1, `:343` raises row 16 to privileged/rejected, and new rows `:381`/`:383` have matching `gate-vectors.toml:82`/`:96`. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: whole suite **1804 passed, 1 skipped** (exit 0). This clears the T3 reds from iterations 9 and 10. The `test_teacher_endpoint` fixture target gets a valid table (no fail-closed relaxation). `conftest.py` pins the implicit target, so a non-26.04 CI host does not drop to "could not class". |
| T4 Contribution | PASS | `gate-logs/host-docs.log`: docs immutability OK, 0 broken links out of 91, ADR index 0 problems. The `T4-contribution` row is **deferred**, which counts as N/A for now: `pr-description.md` is drafted later, and the publish gate re-runs that audit. Test-expectation edits in `test_policy_gate.py` only raise (e.g. `$'\x72m' -rf ~` and `$(echo rm) -rf ~` mutating→privileged), per brief.md:330-333. |
| T5 Judgment | PASS | My independent sweep of about 120 argv cases (sudo-family option spellings, wrappers, coreutils/busybox applets, xargs `-a`/`-o`, systemd-run `-d`, machinectl `-E`, watch, capsh, sudo.ws `-N`, run0, pkexec, doas, nested `command`/`exec`/`builtin`) found no bypass inside the review contract. Every elevated non-reject is either a recorded §4.1 gap (`sudo vim` pager/editor escape, `nsenter`/`setpriv` with no row, `~/'[s]udo'`, which is a literal path) or not an elevation (`sudo -- -i`, `sudo -u -S true`). The inventory re-harvest on this Ubuntu 26.04.1 host (`scripts/harvest_inventory.py`) matches the checked-in `inventory.toml` byte for byte (**no drift**). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Four questions are still open from earlier sign-offs (brief.md:392, :438, :450). Rule on each, or carry it to a follow-up, before accept: (a) `env SUDO_PROMPT=x sudo true` through env's argv; (b) `git bisect run sudo -i` / `submodule foreach`; (c) the run0 / `systemd-run -P` / `machinectl shell` feed rule; (d) the group/subshell redirect attribution gap. They matter because each leaves a sudo path the gate reads as argv without the §5 rejection. Also confirm that the accepted over-raises (`man sudo`, `git log \| $PAGER`) and the decision-B text gaps (`bash -c 'sudo -i'` destructive, not rejected, until #205) are acceptable for M0. Prior art was checked by path in the brief only. I could not re-query the tracker from the one-commit target, so confirm there is no competing command-table PR. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 204 / gate-command-table-engine (iteration 12)

I re-ran the gate on the target with the instance venv (bashwalker 0.2.0) on this Ubuntu 26.04.1 host. Every case went through `nl_shell.gate.classify(cmd, origin=..., target_id="ubuntu-26.04")`. I checked real tool behaviour by running harmless commands (`printf`, `echo`) on this host's uutils and util-linux binaries.

**Evidence.** C4 (`gate-logs/C4-verify.log`): 314 of 726 tests fail without the fix and all pass with it. T3 (`gate-logs/T3-suite.log`): 1804 passed. The tests call the public `classify`, so they test the real code, not a copy. I could not refute the red→green evidence.

**This round's three fixes hold.**
- Tilde plus glob is caught by decision D (`rules.py:36-47`). I tried `~/[s]udo -i`, `~+/[s]udo -i`, `~-/sudo -i`, `~/"sud"o -i` and `~/sud\o -i`.
- The `coreutils` row works. I tried `coreutils nice $x -i`, `sudo coreutils chroot /`, `sudo coreutils env bash` and `coreutils --coreutils-prog=env sudo -i`.
- The fd 0-2 table works (`rules.py:61-93`). `2<&0 <&2`, `1>&0 <&1`, `2>&0 <&2` and `2<&0 <&2-` are rejected. The reversed order `<&2 2<&0` is not rejected, as intended. Descriptors 3 and up, `{fd}` and `<>` are already rejected by the shell layer.

I found three new holes in commands the gate reads as argv, which the review contract (`brief.md:347-350`) counts as defects here:

- NEEDS-HUMAN [impl] — **The `env` row has no `-f/--file <PATH>`, so `env` can hide `sudo` with no file to create.** Location: `targets/ubuntu-26.04/commands.toml:116` (the row's `value` list). This host's uutils env 0.10.0 lists `-f, --file <PATH>` in `env --help`. The engine treats an undeclared option as a flag (`rules.py:362-365`). The PATH word then becomes the inner command, and path lookup turns its last part into a row name.
  - I checked on the host: `env -f /usr/share/bash-completion/completions/kill printf 'argv1=%s\n' sudo` runs printf. So env parses that file without error and runs the next word.
  - Proposal `env -f /usr/share/bash-completion/completions/kill sudo -i` comes out `destructive`, `rejected=False`, with reasons only "not allowlisted" and "option the gate does not know: -f". At run time it is `sudo -i`, a root shell.
  - Typed `printf pw | env -f /usr/share/bash-completion/completions/kill sudo -S true` is `destructive` and not rejected. That breaks the §5 rule that a pipe into sudo and `-S` are rejected for every origin.
  - The same happens with `.../completions/git sudo bash`. It also happens with `touch rm; env -f rm sudo -i`.
  - Fix: declare `-f --file` as value-taking, plus `-h` and `-V`. Add regression tests.
  - A more general hardening is worth a look: under a `runs-command-at` row, an unknown option means the inner-command slot is unknown. Read the later words as opaque argv (decision A and D), not as the start of the inner command.
- NEEDS-HUMAN [impl] — **uutils `timeout` reads options after DURATION, but the row stops reading options there, so decision D, decision A and §5 are all bypassed.** Location: `targets/ubuntu-26.04/commands.toml:144-152` (no `scan = true`), and `rules.py:467-468` (option parsing ends at the first operand).
  - I checked on the host: `timeout 5 -v printf 'ran:%s\n' x` and `timeout 5 -k 1 printf 'ran:%s\n' x` both run printf. The `-v` and `-k 1` are taken as timeout's options.
  - The gate reads `-v` (or `-k`) as an opaque inner command. Decision A does not read non-literal words, so:
    - proposal `timeout 5 -v $x -i` is `mutating`, `rejected=False`. Decision D requires `privileged` and rejected.
    - proposal `timeout 5 -k 1 $x -i` is `mutating`, `rejected=False`.
    - proposal `timeout 5 -v /usr/bin/sud? -i` is `mutating`, `rejected=False`.
    - typed `printf pw | timeout 5 -v sudo -S true` is `privileged`, not rejected. §5 requires a rejection.
  - The wrapper property test (`tests/test_gate_commands.py:657`, prefix `timeout 5`) never puts an option after the duration, so it cannot catch this.
  - Fix: set `scan = true` on the row. Add the missing `-f` and `-p` short forms (as of uutils 0.10.0 they are `-f/--foreground` and `-p/--preserve-status`). Add the four cases above as tests.
  - `chroot` (`commands.toml:195-203`) has the same parsing: uutils `chroot /nonexistent-dir --version` prints the version. In practice it only matters under sudo, where the elevated operand check already rejects.
- NEEDS-HUMAN [impl] — **The `unshare` row has no value-taking `-l/--load-interp <file>` or `--owner <uid:gid>`.** Location: `targets/ubuntu-26.04/commands.toml:208-210`, checked against `unshare --help` on this host.
  - Same mechanism as `env -f`: proposal `unshare -l rm sudo -i` is `destructive`, not rejected. At run time unshare loads the file `rm` and runs `sudo -i`.
  - This one is less practical than `env -f`, because `-l` implies `--mount-binfmt` and needs a namespace that allows it.
  - The row also has no `--map-auto`, `--keep-caps` or `--mount-binfmt`.
- NEEDS-HUMAN [impl] — **The sudo row has no value-taking `-U/--other-user` and no flag `-B/--bell`.** Location: `targets/ubuntu-26.04/commands.toml:10-11`. Both appear in `sudo --help` (sudo-rs) and `sudo.ws -h` on this host.
  - Typed `sudo -U root -S true` and `sudo -l -U root -S true` are `privileged`, `rejected=False`. The gate reads `root` as the inner command, so it never sees `-S` as sudo's option. §5 rejects `-S` for every origin.
  - Low impact: no pipe, and `-U` only works in list mode.
  - In the safe direction, `-E --preserve-env` is declared as a plain flag, but sudo accepts `--preserve-env=list`. So typed `sudo --preserve-env=PATH apt update` is rejected as an "unknown `--` option" (an over-rejection the user will hit).
- NEEDS-HUMAN [human] — **The arity check keeps failing the same way, and the hand-maintained rows keep drifting from the real tools.** This is the fifth round in a row with option-arity drift: systemd-run `-d`, machinectl, watch `-q`, sudo.ws `-N`, and now env `-f`, timeout options after DURATION, unshare `-l` and sudo `-U`.
  - Iteration 10 item 6(b) asked to check the rows against each binary's `--help`. That check covers only the elevating rows, so the wrappers that can hide `sudo` (env, timeout, unshare) are not checked.
  - The human should decide whether to:
    - extend that check to every `runs-command-at` row, comparing each against `--help` on the target host, or
    - change the engine so an unknown option, or a gap between operand and inner command, on a wrapper row never lets a later word escape decisions A and D.

Attempted and not refuted: redirect moves through fds 3 and up, `{fd}`, `<>`, `/proc/$$/fd/0` and `/dev/fd/0/` (the shell layer rejects them). `coreutils --coreutils-prog=sudo` is harmless: coreutils has no sudo applet. `env -f ./echo sudo -i`, `env -f /dev/null …` and `unshare --owner 0:0 sudo -i` are caught by decision A, because the value word becomes an opaque command that names sudo.
<!-- pdca:leaf-complete -->

### Advisory — security-review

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

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] Validation — fitness-to-purpose — Four questions are still open from earlier sign-offs (brief.md:392, :438, :450). Rule on each, or carry it to a follow-up, before accept: (a) `env SUDO_PROMPT=x sudo true` through env's argv; (b) `git bisect run sudo -i` / `submodule foreach`; (c) the run0 / `systemd-run -P` / `machinectl shell` feed rule; (d) the group/subshell redirect attribution gap. They matter because each leaves a sudo path the gate reads as argv without the §5 rejection. Also confirm that the accepted over-raises (`man sudo`, `git log \
- [ ] **The `env` row has no `-f/--file <PATH>`, so `env` can hide `sudo` with no file to create.** Location: `targets/ubuntu-26.04/commands.toml:116` (the row's `value` list). This host's uutils env 0.10.0 lists `-f, --file <PATH>` in `env --help`. The engine treats an undeclared option as a flag (`rules.py:362-365`). The PATH word then becomes the inner command, and path lookup turns its last part into a row name.
- [ ] **uutils `timeout` reads options after DURATION, but the row stops reading options there, so decision D, decision A and §5 are all bypassed.** Location: `targets/ubuntu-26.04/commands.toml:144-152` (no `scan = true`), and `rules.py:467-468` (option parsing ends at the first operand).
- [ ] **The `unshare` row has no value-taking `-l/--load-interp <file>` or `--owner <uid:gid>`.** Location: `targets/ubuntu-26.04/commands.toml:208-210`, checked against `unshare --help` on this host.
- [ ] **The sudo row has no value-taking `-U/--other-user` and no flag `-B/--bell`.** Location: `targets/ubuntu-26.04/commands.toml:10-11`. Both appear in `sudo --help` (sudo-rs) and `sudo.ws -h` on this host.
- [ ] **The arity check keeps failing the same way, and the hand-maintained rows keep drifting from the real tools.** This is the fifth round in a row with option-arity drift: systemd-run `-d`, machinectl, watch `-q`, sudo.ws `-N`, and now env `-f`, timeout options after DURATION, unshare `-l` and sudo `-U`.
- [ ] **Medium** (same rating a previous round gave a §5 feed bypass: it breaks the "What must hold" sentence "the gate rejects … attributable pipes into sudo … when sudo is a command the gate reads", `.oss-scanner/threat_model.md`; I showed no password leak). **Where:** `src/nl_shell/gate/rules.py:71` together with `:91-92`. **Input and who controls it:** a model proposal, or a typed line pasted from untrusted text, that adds a `&>` / `&>>` redirect to an elevating command fed by a pipe. **What goes wrong:** `_stdin` picks the target fd with `"1" if op.startswith(">") else "0"`. The operators `&>` and `&>>` start with `&`, so they count as a redirect of fd **0**. The fall-through `else: fds[dest] = "closed"` then overwrites the walker's `pipe` fact for stdin. As a result, `feed-reject` (`rules.py:266`) never fires for sudo, su, doas, pkexec or the decision-D fallback. In bash, `&>` only redirects stdout and stderr, so the pipe still reaches the elevated process. I confirmed the walker reports `stdin.kind == "pipe"` and that `_stdin()` returns `"closed"` for `echo pw | sudo true &>/dev/null`. The same line without `&` (`>/dev/null`) is correctly rejected. **Reproducers** (run on the patched target with bashwalker 0.2.0, `target_id="ubuntu-26.04"`):
- [ ] external dependency: local-socket-tests — the builder sandbox denies Unix socket binding and loopback TCP listeners, blocking the live teacher-endpoint check and a green T3 run
- [ ] size backstop — this slice is behaving oversized: 6 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Keep the slice and design (the attempt-12 patch, including every earlier fix, which all hold). Close the five round-12 bypasses, each with regression tests (proposal and typed where the reviewers gave both): 1. `&>` / `&>>` erase the §5 feed (rules.py _stdin: `"1" if op.startswith(">") else "0"`). Map any operator starting with `&` to fds 1 and 2, never fd 0. Tests, rejected with the feed reason: typed `printf 'id\n' | sudo -s &>/dev/null`; `printf x | doas tee /etc/x &>/dev/null`; `printf x | pkexec tee /etc/x &>/dev/null`; `echo pw | sudo -k tee /etc/x &>/dev/null`; `echo pw | sudo tee /etc/x &>> log`; typed `echo pw | su -c id root &>/dev/null`. 2. env row lacks value-taking `-f/--file <PATH>` (uutils env 0.10.0), plus `-h`/`-V`. Tests: `env -f /usr/share/bash-completion/completions/kill sudo -i` rejected; typed `printf pw | env -f <same> sudo -S true` rejected; `touch rm; env -f rm sudo -i` rejected. 3. timeout row: uutils timeout reads options after DURATION. Set `scan = true`; add `-f/--foreground`, `-p/--preserve-status` short forms. Tests: `timeout 5 -v $x -i`, `timeout 5 -k 1 $x -i`, `timeout 5 -v /usr/bin/sud? -i` privileged+rejected; typed `printf pw | timeout 5 -v sudo -S true` rejected. Check chroot for the same option-after-operand parsing. 4. unshare row: declare value-taking `-l/--load-interp`, `--owner`, and flags `--map-auto`, `--keep-caps`, `--mount-binfmt`. Test: `unshare -l rm sudo -i` rejected. 5. sudo row: add value-taking `-U/--other-user`, flag `-B/--bell`; allow `--preserve-env[=list]`. Tests: typed `sudo -U root -S true`, `sudo -l -U root -S true` rejected; `sudo --preserve-env=PATH apt update` not rejected as unknown option. Stop the recurring option-arity class (5th round running): harden the engine so that, under a `runs-command-at` row, an undeclared option makes the inner-command slot unknown — read the remaining words as opaque argv under decisions A and D, never as the start of the inner command. That alone must make 2/4/5-style misses fail closed; add a property test for it. Also extend the --help arity check to every `runs-command-at` row, not just elevating ones. Not part of this round (not ruled at this sign-off; do not build): the fitness-to-purpose scope questions (env SUDO_PROMPT, git bisect run, run0/systemd-run -P/machinectl feed rule, group/subshell redirect attribution) and every finding carried over from earlier rounds.
- By / date: Eduard Ralph / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
