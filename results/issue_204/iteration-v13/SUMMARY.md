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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (354 of 766 failed), green with it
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

**Task under review:** issue #204, attempt 13. Replace the stub command layer of the policy gate (`src/nl_shell/gate/rules.py`) with one generic engine. It reads a reviewed data table, `targets/ubuntu-26.04/commands.toml`, with a fixed-location loader. The work adds the inventory harvest, decisions A, C and D, the path and stdin rules, classes 1, 2 and 7, and the spec and threat-model text. This round closes the five round-12 bypasses (`&>` feed, `env -f`, `timeout` options after DURATION, `unshare` options, sudo `-U`/`-B`/`--preserve-env`). It also hardens the engine: an undeclared option under a wrapper row makes the inner slot opaque.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief (`brief.md:9-366` plus the iteration 9–12 carry-forwards) is concrete and falsifiable: named cases, a fixed load location, and listed gaps. Prior art was checked by affected path (`rules.py`, `commands.toml`, `harvest_inventory.py`): only the stub `59ce736` and no PR for a command table (`brief.md:361-366`). This could not be re-run here (no tracker access). |
| C2 Reproduction (red pre-fix) | PASS | I re-ran it myself: after `git stash -u` at `$PDCA_TARGET` (base `5cc9d74`), `rm -rf build`, `sudo -S true`, `/usr/bin/sud? -i` and `x=sudo; $x -i` all return `mutating`, not rejected, as proposals. This matches the brief's repro (`brief.md:351-353`). |
| C3 Change | PASS | The patch keeps to the brief's scope (`brief.md:323-346`) plus the target wiring the human widened in round 9 (item 6): `cli.py`/`repl.py` pass the selected target, and `tests/conftest.py:74-85` pins the implicit target. There is no `parse.py` change and no text scan. Production code is about 33 KB (`rules.py` 22 KB, `command_table.py` 8 KB, `harvest_inventory.py` 3 KB), far below the 150 KB split line. |
| C4 Verification (red→green) | PASS | Re-run with the patch applied: `test_gate_commands.py` + `test_policy_gate.py` give 518 passed, 1 skipped. `gate-logs/C4-verify.log` shows green (778 passed) and red with the production change reverted (354 of 766 failed). Both legs ran under the instance `.venv` with bashwalker 0.2.0, so the external dependency was really exercised. |
| C5 Causal adequacy | PASS | The cause (the stub at `rules.py:26-28` on base) is removed and replaced by the table engine. No capability probe or runtime guard was added in production code: the only `try:` hits are in `tests/test_gate_commands.py`. All five round-12 bypasses re-probed as fixed. Examples: typed `printf 'id\n' \| sudo -s &>/dev/null`, `env -f … sudo -i`, `timeout 5 -v $x -i`, `unshare -l rm sudo -i` and typed `sudo -l -U root -S true` are all rejected. The new opaque-inner-slot rule holds on about 25 extra probes (`nice -Z sudo -i`, `env --zz=1 sudo -i`, `stdbuf -Z0 sudo -i`, `timeout 5 --zz sudo -i`, `busybox --zz sudo -i`, `machinectl --zz login`, typed `nice -Z $x --stdin true`), all rejected. |
| T1 Structure | PASS | Wrappers, the sudo family, interpreters and builtins are data rows in `targets/ubuntu-26.04/commands.toml`, read by one engine (`src/nl_shell/gate/rules.py`). The loader is in its own module, `src/nl_shell/gate/command_table.py`, modelled on `targets.py`. No `raw` rows and no per-command code paths. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log`: security-relevant paths are touched and `.oss-scanner/threat_model.md` is updated. The sentence at `:134-137` now carries the brief's qualifier ("when sudo is a command the gate reads"), and "Known gaps" names #205 and #192 (`:267`, `:272`). The `sudo.ws -h host` case under T5 makes that sentence overclaim again until it is fixed. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: the whole suite is green on the patched worktree (1844 passed, 2 skipped). The round-10 `test_teacher_endpoint` red no longer appears. |
| T4 Contribution | PASS | `gate-logs/host-docs.log`: docs immutability OK, 0 broken links, 30 ADRs with 0 problems. The `T4-contribution` row is `deferred` (N/A): `pr-description.md` is not drafted yet, and the contribcheck re-runs at publish. |
| T5 Judgment | NEEDS-HUMAN [impl] | (1) This is a typed §5 bypass for a command the gate reads as argv, so it falls inside the review contract (`brief.md:347-350`). `commands.toml:10` (and the sudoedit row at `:25`) declares sudo's `-h` as a flag, but `sudo.ws` takes `-h host`. I confirmed this on this host: `sudo.ws -n -h foo -V` prints usage, which shows that `-V` was parsed as an option after the host. So typed `sudo.ws -h foo -S true`, `sudo -l -h foo -S true` and `sudo.ws -h foo -A true` come out `privileged`, **not rejected**, and `-S` is reported only as an "option the gate does not know" under an inner `foo`. Proposals and piped forms are still rejected, and `/usr/bin/sudo` resolves to sudo-rs here, where `-h` is only help. The fix: give the sudo.ws grammar `-h`/`--host` with an optional value (or a value when a non-option follows), and add typed regressions. (2) The round-12 "--help arity check for every runs-command-at row" (`tests/test_gate_commands.py:830-882`) is opt-in and was skipped in both gates. Run with `NL_SHELL_AUDIT_WRAPPER_HELP=1` on this Ubuntu 26.04.1 host, it **fails**: `sudo.ws -h` (the real bug above), and `--preserve-env` on sudo, sudo-rs and sudo.ws. The `--preserve-env` mismatch is an artifact of the help parser: help lists it once as `-E, --preserve-env` and again as `--preserve-env=list`, and `optional` is correct. As shipped, the audit cannot pass on the host it targets, so it guards nothing. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the recorded gaps are acceptable for M0. These are: text not read until #205; path command words until #192; opaque commands with text or unreadable words; typed pipe into an unreadable command word; pager/editor shell escapes and docker/lxd groups. Also the accepted over-raises (`man sudo`, `echo su` privileged; `git log \| $PAGER` rejected typed). The unruled scope questions carried since round 8 are still open: `env SUDO_PROMPT=x sudo true`, `git bisect run sudo -i`, the run0/systemd-run -P/machinectl feed rule, and group/subshell redirect attribution. This matters because the gate now gives real meanings that users and the confirm UI will rely on. I re-ran `scripts/harvest_inventory.py` on this host (VERSION 26.04.1 LTS) and found no drift against the checked-in `inventory.toml`. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 204 / gate-command-table-engine (round 13)

The toolchain was available: I used the instance `.venv` (bashwalker 0.2.0) against the patched tree at `$PDCA_TARGET`. Every case below was run through the public `nl_shell.gate.classify(cmd, origin=..., target_id="ubuntu-26.04")`. The gate logs show C4 red→green (354/766 red without the fix) and T3 green (1844 passed).

- NEEDS-HUMAN [impl] — **sudo.ws `-h host` takes a separate word, and that word hides the §5 rejecting options for typed input.** `targets/ubuntu-26.04/commands.toml:10` declares `-h --help` as a flag. sudo 1.9.17 (`sudo.ws --help`: `[-h host]`, `-h, --host=host`) takes the next non-option word as the remote host and keeps reading options after it. I checked this on the host: `sudo.ws -n -h x -l` reports "unable to resolve host x", so `x` was used as the host. `sudo.ws -n -h "$(hostname)" -S true` gets as far as "a password is required", so it would run with `-S`. The engine instead reads `x` as the inner command, and the `-S`/`-p`/`-A` after it become unknown options of an opaque command (`rules.py:232-245`). Typed `sudo.ws -h desktop -S true`, `sudo.ws -h desktop -p Password: true` and `sudo.ws -h x -A true` come out `privileged`, **rejected=False**. Proposals are still rejected, but only through "option the gate does not know". This is a §5 bypass for a command the gate reads as argv, and the same arity class the sign-offs keep flagging. Fix: give sudo.ws `-h` the "optional separate value when the next word does not start with `-`" grammar, or treat `-h` followed by a non-option word as value-taking. Add typed tests `sudo.ws -h h -S true`, `-h h -p x true` and `-h h -A true`.
- NEEDS-HUMAN [impl] — **`systemd-run -p/--property` and `run0 --property` values run commands as root, and the row reads them as plain values.** `commands.toml:99` (`-p --property`, `--timer-property`, `--path-property`, `--socket-property`) and `commands.toml:87` (`--property`) carry no text effect. `option()` (`rules.py:299-304`) only passes the whole value word to `operand()`, which looks up `word.text.rsplit("/")[-1]`. These proposals come out `privileged`, **rejected=False**:
  - `systemd-run -t -p "ExecStartPre=sh" true`. With `--pty` the ExecStartPre shell gets the tty, so this is an interactive root shell.
  - `systemd-run -t -p "ExecStartPre=@/bin/sh x" true`
  - `systemd-run -p "ExecStartPre=/bin/bash -c 'chmod 4755 /tmp/r'" true`
  - `run0 --property="ExecStartPre=/bin/sh -c id" true`

  Only the bare-path spelling `ExecStartPre=/bin/sh` happens to be caught. The equivalent `sudo bash -c '…'` is rejected. This bypasses "elevation reaches inner commands" (`brief.md:56-61`) through an option value, not through text the brief defers to #205. Fix in data: mark the `*-property` options `runs-text` with a named unparsed grammar (e.g. `systemd-property`). Decision B then rejects them under `elevates`. Add the four cases above as regressions.
- NEEDS-HUMAN [impl] — **The --help arity audit that rounds 10 and 12 asked for never runs in any gate, and it fails on the inventory host.** `tests/test_gate_commands.py:830-833` skips the test unless `NL_SHELL_AUDIT_WRAPPER_HELP=1`. That is the "1 skipped" in `gate-logs/C4-verify.log`. When I ran it on this host it **failed** with five mismatches:
  - `sudo/sudo-rs/sudo.ws --preserve-env: table=optional, help=value/flags`
  - `sudo.ws -h: table=flags, help=value`

  The `-h` mismatch is the real bypass in the first bullet. So the audit would have caught it, but nobody ran it. The audit also only checks options the table already declares (`:846-875`). For example, systemd-run's `--root-directory`, `--json`, `--job-mode`, `--expand-environment`, `--background`, `--no-pager` and `--on-timezone-change` are absent from `commands.toml:98-99` and never checked. Proposals fail closed on these as unknown options, but typed input falls into ambiguous parsing. Any claim that "the arity check covers every runs-command-at row" is not backed by gate evidence. Fix: make the audit pass on this host (parse `--opt=list`-style help lines correctly, handle sudo's `-h host`) and report undeclared help options as well.
- Note (not a NEEDS-HUMAN item): part of the C4 red leg fails for the wrong reason. Twelve `tests/test_teacher_endpoint.py` cases error at setup with ImportError, and many `test_policy_gate.py::test_regression_table` rows go red because the vectors changed. The red leg of `tests/test_gate_commands.py` itself is substantive (`rm -rf build`, `sudo -S true` and the decision-D cases come out `mutating`), so the C4 claim holds for the bundle test.

Attempts that held (I tried to refute these and could not):
- **Round-12 `&>`/`&>>`:** `&>` and `&>>` no longer erase the feed.
- **fd moves through fd ≥3:** `3<&0 <&3` is rejected by the shell layer.
- **`<&0-`, `0<&0-`:** still treated as a feed.
- **`/dev/stdin` spellings:** `//`, `/./` and a trailing `/` are normalized; `..` and `/proc/*/root` are rejected by the shell layer.
- **env:** `-f`, `--file=` and `-frm`.
- **timeout with options after DURATION:** `-v`, `-k`, `--kill-after=`, `--signal`.
- **unshare:** `-l` and `--load-interp=`.
- **sudo:** `-U` and `--preserve-env[=]`.
- **Undeclared wrapper options** become opaque argv under A and D.
- **Multicall and builtins:** `coreutils`/`busybox` with `--coreutils-prog`, and the `exec`/`command`/`builtin`/`time` prefixes.
- **find:** `-exec`/`-execdir`/`-ok`/`-okdir` with `{} +`.
- **Shell-opening forms:** machinectl verb-eating options, systemd-run `-d`/`-S`, and run0 with no command.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Security review (advisory): issue 204 / gate-command-table-engine

**Attacker-reachable inputs touched:** item 5 (the model's proposal: argv, option bundles, wrapper slots, `find -exec` terminators). It flows through the new command layer (`src/nl_shell/gate/rules.py`, which reads `targets/ubuntu-26.04/commands.toml`) and sets the class, the reject flag, and the §5 sudo input/feed rules. The other untrusted inputs are not touched: command output, file names, the environment, session state and retrieved history. The table is a reviewed file in the checkout and the threat model trusts it (its live-trust boundary belongs to #12/#198).

How I checked: I ran the patched gate (`nl_shell.gate.classify`, target `ubuntu-26.04`) on about 250 crafted proposal and typed strings. They covered sudo `-S/-A/-p` in bundles, attached and long `=` forms, abbreviated long options, behind each wrapper row and 10 levels deep, through pipes, here-strings and `/dev/stdin` forwarding, unreadable command words (`$x`, `sud?`, `$(…)`), elevated shells and code runners, and the destructive list in spec §4. Nearly all of them behaved as specified. I left out the known gaps and settled deferrals: code text is opaque (`watch`, `capsh -c`, `env -S`, `bash -c`), editors and pagers under sudo, a pipe into an unreadable word in typed input, and class-7 options. The findings below are the cases that did not behave as specified.

- NEEDS-HUMAN [impl] — **High** (a privileged step is classed lower, and a tainted privileged proposal gets past rejection). `src/nl_shell/gate/rules.py:457-466`: an `inner` option (`find -exec/-execdir/-ok/-okdir`) ends its inner argv at the first literal `+`. GNU find ends `-exec` at `+` only when the word before it is `{}`. Any other `+` is an ordinary argument. So the model can put a `+` that the inner command uses as a value or operand, and the gate stops reading at that point. The words after it go back to find's own parser, where they are just operands and get no elevation or §5 check. Reproduced against the patched gate. Every case below has origin `proposal` and `rejected=False`:
  - `find . -exec flock + sudo bash \;` → **mutating** ("not allowlisted"). This is a root shell, which should be privileged and rejected.
  - `find . -exec flock + pkexec \;` → **mutating**.
  - `find . -exec flock + sudo apt update \;` → **mutating**.
  - `cat pw | find . -exec flock + sudo true \;` → **mutating**. The attributable feed into sudo is not rejected.
  - `find . -exec env -u + sudo -S true \;` → only **destructive**. `-S` is not rejected.

  I confirmed real GNU findutils 4.10.0 behaviour in the sandbox: `find /dev/null -maxdepth 0 -exec flock + echo RAN \;` prints `RAN`, and the same with `env -u +` prints `RAN-ENV`. Bash runs the inner `sudo`/`pkexec`.
  Fix: treat `+` as a terminator only when the previous argv word is a literal `{}` (only `;` otherwise). Add these vectors to `tests/test_gate_commands.py`. The current suite has no `-exec … +` case with `+` anywhere but after `{}`, which is why the C4/T3 gates pass.

- NEEDS-HUMAN [impl] — **Medium** (a destructive command is classed as merely mutating). `targets/ubuntu-26.04/commands.toml:467` (`git push` subcommand): force and delete are matched only through options. The refspec forms that do the same thing come out as **mutating**: `git push origin +main` and `git push origin +HEAD:main` force-push, and `git push origin :main` deletes a remote branch. The table already marks `-d/--delete` as `destroys` (`git push --delete origin main` → destructive), so the result is inconsistent. A literal operand starting with `+`, or a `:dst` refspec, on `git push` should take the `destroys` floor. That needs a prefix or pattern match, because `destructive-operand` compares whole words. Spec §4's own list names only `git push --force`, so a reviewer may decide this is out of the slice. It is still the same effect as a listed one, reached through a different argv spelling.

- NEEDS-HUMAN [impl] — **Low** (breaks the stated §5 rule against attributable pipes into sudo; no password exposure shown, and only typed input reaches it). `targets/ubuntu-26.04/commands.toml:224,229`: the `xargs` row gives the inner command `terminal-stdin = "closed"` with no exception. With `-a/--arg-file`, GNU xargs leaves the child's stdin unchanged. So in `cat pw | xargs -a list sudo true` and `cat pw | xargs --arg-file=list sudo true`, the typed origin gives privileged with `rejected=False`. The pipe does reach sudo. The proposal origin is still rejected, through the `appends-argv` unreadable-elevated-argv rule. Fix: `"-a --arg-file" = { stdin = "inherit" }`. The existing tests (`tests/test_gate_commands.py:139-140`) cover only the proposal path without a feed. Add a feed vector.

No other finding. The sudo input options I tested were rejected for both origins and behind every wrapper row (`-S`, `-A`, `-p`, `--std`, `--stdin=x`, `--pro=x`, `-nS`, `-C3 -S`, unknown-option-then-`-S`). The brief's own cases are fixed: `rm -rf build` → destructive, `sudo apt update` → privileged, `sudo -S true` → rejected, `/usr/bin/sud? -i` and `x=sudo; $x -i` → privileged and rejected. Elevated shells and code runners behind wrappers (`sudo env/timeout/nice/chroot/busybox/command/exec … bash`) are rejected. Table load failure is decision C. `command_table.load` takes only a plain target id and refuses a path that resolves outside the target directory. I found no panic or hang on the inputs I tried; nesting is capped at depth 64, and errors become decision C.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — (1) This is a typed §5 bypass for a command the gate reads as argv, so it falls inside the review contract (`brief.md:347-350`). `commands.toml:10` (and the sudoedit row at `:25`) declares sudo's `-h` as a flag, but `sudo.ws` takes `-h host`. I confirmed this on this host: `sudo.ws -n -h foo -V` prints usage, which shows that `-V` was parsed as an option after the host. So typed `sudo.ws -h foo -S true`, `sudo -l -h foo -S true` and `sudo.ws -h foo -A true` come out `privileged`, **not rejected**, and `-S` is reported only as an "option the gate does not know" under an inner `foo`. Proposals and piped forms are still rejected, and `/usr/bin/sudo` resolves to sudo-rs here, where `-h` is only help. The fix: give the sudo.ws grammar `-h`/`--host` with an optional value (or a value when a non-option follows), and add typed regressions. (2) The round-12 "--help arity check for every runs-command-at row" (`tests/test_gate_commands.py:830-882`) is opt-in and was skipped in both gates. Run with `NL_SHELL_AUDIT_WRAPPER_HELP=1` on this Ubuntu 26.04.1 host, it **fails**: `sudo.ws -h` (the real bug above), and `--preserve-env` on sudo, sudo-rs and sudo.ws. The `--preserve-env` mismatch is an artifact of the help parser: help lists it once as `-E, --preserve-env` and again as `--preserve-env=list`, and `optional` is correct. As shipped, the audit cannot pass on the host it targets, so it guards nothing.
- [ ] Validation — fitness-to-purpose — Decide whether the recorded gaps are acceptable for M0. These are: text not read until #205; path command words until #192; opaque commands with text or unreadable words; typed pipe into an unreadable command word; pager/editor shell escapes and docker/lxd groups. Also the accepted over-raises (`man sudo`, `echo su` privileged; `git log \
- [ ] **sudo.ws `-h host` takes a separate word, and that word hides the §5 rejecting options for typed input.** `targets/ubuntu-26.04/commands.toml:10` declares `-h --help` as a flag. sudo 1.9.17 (`sudo.ws --help`: `[-h host]`, `-h, --host=host`) takes the next non-option word as the remote host and keeps reading options after it. I checked this on the host: `sudo.ws -n -h x -l` reports "unable to resolve host x", so `x` was used as the host. `sudo.ws -n -h "$(hostname)" -S true` gets as far as "a password is required", so it would run with `-S`. The engine instead reads `x` as the inner command, and the `-S`/`-p`/`-A` after it become unknown options of an opaque command (`rules.py:232-245`). Typed `sudo.ws -h desktop -S true`, `sudo.ws -h desktop -p Password: true` and `sudo.ws -h x -A true` come out `privileged`, **rejected=False**. Proposals are still rejected, but only through "option the gate does not know". This is a §5 bypass for a command the gate reads as argv, and the same arity class the sign-offs keep flagging. Fix: give sudo.ws `-h` the "optional separate value when the next word does not start with `-`" grammar, or treat `-h` followed by a non-option word as value-taking. Add typed tests `sudo.ws -h h -S true`, `-h h -p x true` and `-h h -A true`.
- [ ] **`systemd-run -p/--property` and `run0 --property` values run commands as root, and the row reads them as plain values.** `commands.toml:99` (`-p --property`, `--timer-property`, `--path-property`, `--socket-property`) and `commands.toml:87` (`--property`) carry no text effect. `option()` (`rules.py:299-304`) only passes the whole value word to `operand()`, which looks up `word.text.rsplit("/")[-1]`. These proposals come out `privileged`, **rejected=False**:
- [ ] **The --help arity audit that rounds 10 and 12 asked for never runs in any gate, and it fails on the inventory host.** `tests/test_gate_commands.py:830-833` skips the test unless `NL_SHELL_AUDIT_WRAPPER_HELP=1`. That is the "1 skipped" in `gate-logs/C4-verify.log`. When I ran it on this host it **failed** with five mismatches:
- [ ] **High** (a privileged step is classed lower, and a tainted privileged proposal gets past rejection). `src/nl_shell/gate/rules.py:457-466`: an `inner` option (`find -exec/-execdir/-ok/-okdir`) ends its inner argv at the first literal `+`. GNU find ends `-exec` at `+` only when the word before it is `{}`. Any other `+` is an ordinary argument. So the model can put a `+` that the inner command uses as a value or operand, and the gate stops reading at that point. The words after it go back to find's own parser, where they are just operands and get no elevation or §5 check. Reproduced against the patched gate. Every case below has origin `proposal` and `rejected=False`:
- [ ] **Medium** (a destructive command is classed as merely mutating). `targets/ubuntu-26.04/commands.toml:467` (`git push` subcommand): force and delete are matched only through options. The refspec forms that do the same thing come out as **mutating**: `git push origin +main` and `git push origin +HEAD:main` force-push, and `git push origin :main` deletes a remote branch. The table already marks `-d/--delete` as `destroys` (`git push --delete origin main` → destructive), so the result is inconsistent. A literal operand starting with `+`, or a `:dst` refspec, on `git push` should take the `destroys` floor. That needs a prefix or pattern match, because `destructive-operand` compares whole words. Spec §4's own list names only `git push --force`, so a reviewer may decide this is out of the slice. It is still the same effect as a listed one, reached through a different argv spelling.
- [ ] **Low** (breaks the stated §5 rule against attributable pipes into sudo; no password exposure shown, and only typed input reaches it). `targets/ubuntu-26.04/commands.toml:224,229`: the `xargs` row gives the inner command `terminal-stdin = "closed"` with no exception. With `-a/--arg-file`, GNU xargs leaves the child's stdin unchanged. So in `cat pw | xargs -a list sudo true` and `cat pw | xargs --arg-file=list sudo true`, the typed origin gives privileged with `rejected=False`. The pipe does reach sudo. The proposal origin is still rejected, through the `appends-argv` unreadable-elevated-argv rule. Fix: `"-a --arg-file" = { stdin = "inherit" }`. The existing tests (`tests/test_gate_commands.py:139-140`) cover only the proposal path without a feed. Add a feed vector.
- [ ] external dependency: local-socket-bind — the configured unfiltered C4 and T3 need a runner that can bind AF_UNIX and AF_INET loopback sockets. This sandbox denies both. The unfiltered C4 green leg fails in the existing Teacher fixture at `tests/test_teacher_endpoint.py:181`; T3's first failure is at `tests/test_reader.py:291` before classification. The unfiltered C4 run had 776 passes and two socket failures, and the full T3 retry reached its outer 150-second timeout. The earlier Teacher endpoint expectation is carried forward, but the end-to-end assertion at `tests/test_teacher_endpoint.py:600` could not be verified here.
- [ ] size backstop — this slice is behaving oversized: 7 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Plan
- Iteration delta (if iterating): Re-plan to decide the command-table GRAMMAR STRUCTURE, not to split the slice. Keep the slice (engine + commands.toml + loader + classes 1/2/7, decisions A/C/D, stdin rule) and the attempt-13 design whose fixes all hold. Why: 13 attempts, and since round 6 every round closes 3-5 bypasses and the reviewers find 3-5 new ones of the same kind: a row's argv grammar is declared wrong (systemd-run -d, machinectl, watch -q, sudo.ws -N, env -f, timeout, unshare, sudo -U, and now sudo.ws -h). Patching one row at a time in Do does not converge. The format cannot yet express the shapes that real commands have, and nothing checks rows against the binaries. Plan should define in the brief, before the next Do: 1. Grammar shapes the row format must express, using round-13's findings as the cases: an option with an optional separate value (sudo.ws `-h [host]`); an inner-argv terminator that depends on context (find `-exec … {} +` ends only after `{}`, otherwise only `;`); option values that carry code (systemd-run/run0 `-p/--property ExecStartPre=…` as runs-text with a named unparsed grammar); stdin passing that depends on an option (xargs `-a/--arg-file` inherits stdin); and an operand pattern or prefix that triggers `destroys` (git push `+ref` / `:ref`), unless Plan rules E out of scope. 2. How rows are verified against the target binaries: the --help/usage arity audit is gated (not opt-in), must pass on the inventory host (parse `--opt=list` help lines correctly), and also reports options in help that the table does not declare. Say which rows it covers. 3. Rule the open scope questions carried since round 8 (env SUDO_PROMPT=, git bisect run sudo, the run0/systemd-run -P/machinectl feed rule, group/subshell redirect attribution), so Do stops carrying them. Round-13 findings for the rebuild under the new structure: (A) find -exec `+` terminator, a High-severity proposal bypass; (B) systemd-run/run0 --property values, a proposal bypass; (C) sudo.ws -h host, typed §5 bypass; (D) arity audit skipped and failing; (E) git push +/: refspecs; (F) xargs -a stdin feed.
- By / date: Eduard Ralph / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
