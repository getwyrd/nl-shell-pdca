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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): fail — C4 FAIL — bundle test red (or not importable) WITH the fix applied
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/policy-gate/v1.md src/nl_shell/gate/__in
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: fail — T3 FAIL — nl-shell suite red (pytest exit 1)
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

# Check review — issue 204 / gate-command-table-engine

**Task under review:** replace the command-layer stub (`rules.py:26-28` on base, every simple command `mutating`) with one generic engine reading a reviewed `targets/ubuntu-26.04/commands.toml` (loader, rows, inventory/harvester). It implements decisions A/C/D, path lookup, the stdin rule, classes 1/2/7 and the §4/§5 sudo rules, and writes the gaps into the spec and threat model.

Re-run evidence (mine, at `$PDCA_TARGET`, with the brief's interpreter, a `.venv` that has bashwalker 0.2.0):
- **Green leg (patch applied):** `pytest tests/test_gate_commands.py tests/test_policy_gate.py tests/test_targets.py` gives **3 failed**, 457 passed. These are the same failures as `gate-logs/C4-verify.log` (2) and `gate-logs/T3-suite.log` (3).
- **Red leg (`git stash -u`, bundle test kept):** 203 failed, 17 passed. The brief's repro gives `mutating`, not rejected, for all four commands (`rm -rf build`, `sudo -S true`, `/usr/bin/sud? -i`, `x=sudo; $x -i`). The red leg is real.
- **Root cause of the C4 red:** bashwalker 0.2.0 gives `Stdin.kind == "unknown"` for **every** invocation on a line that holds a non-literal command word. For example, `echo pw | $x tee /x` gives `[echo pw: unknown] [$x tee /x: unknown]`, and `echo pw | sudo tee /x` gives `pipe`. Bare `$x -i` is also `unknown`. So `rules.py:222` (`guarded and stdin in {"pipe","literal"}`) can never see a pipe into an unreadable word. The engine also cannot tell such a pipe from a bare typed `$x -i`, which the brief says must stay unrejected. Under the brief's scope, `__init__.py` may pass only stdin facts "already on the invocation", and this fact is not there.
- **Inventory drift (brief asks Check to do this):** I re-ran `scripts/harvest_inventory.py` on this host (`VERSION="26.04.1 LTS"`) and diffed it against the checked-in `inventory.toml`. They match: **no drift**.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief (re-plan v5) is specific and falsifiable: named case groups, a fixed load location and an explicit review contract (brief.md:182-305, 347-350). It has two internal conflicts, listed under C5 and T3. |
| C2 Reproduction (red pre-fix) | PASS | I re-ran it myself. With the fix stashed and the test kept, 203 of 220 tests fail. The brief's 4-command repro gives `mutating`, not rejected, for all four (matches brief.md:351-353). |
| C3 Change | PASS | Every touched path is in brief scope: `rules.py`, new `command_table.py`, `commands.toml`, `inventory.toml`, `harvest_inventory.py`, appended vectors 53-55, spec/threat model, and tests. `__init__.py` only gains `origin=` (`src/nl_shell/gate/__init__.py:201`). `parse.py` is untouched. The engine names only `sudo` (`rules.py:191`, required by decision D). Production code is about 30 KB, well under the 150 KB split line. |
| C4 Verification (red→green) | FAIL | The green leg is red, and I reproduce it. `test_decision_d_typed_pipe` fails for `cat <<E \| $x tee /x` and `git log \| $PAGER`: both come back typed `privileged` but `rejected=False` (`tests/test_gate_commands.py:247-249`, `gate-logs/C4-verify.log`). The cause is a walker fact, not the host: bashwalker 0.2.0 reports stdin `unknown` there (see C5). The human must decide how this criterion is met before any accept. |
| C5 Causal adequacy | NEEDS-HUMAN | **Decision owed:** decision D.3 ("a pipe or here-doc feeding an unreadable command word rejects, for every origin") cannot be built from the facts bashwalker 0.2.0 gives. A line with a `$x` command word gets stdin `unknown` for every stage, including bare `$x -i`, which must stay unrejected. The human must choose: (a) treat this as a walker gap, file it on getwyrd/bashwalker and record typed `\| $x` as a Known gap; (b) widen scope so the engine reads pipeline position from the layer; or (c) reject any typed unreadable word whose stdin is `unknown`, which over-rejects `$x -i`. Until then, typed `echo pw \| $x tee /x` is not rejected, which is the §5 password-pipe shape. Spec `v1.md:146,184` also claims the stdin rejection holds. |
| T1 Structure | PASS | One generic engine (`rules.py` `_Engine.visit`/`argv`) driven by data rows. The loader is in the `targets.py` style, takes no path argument, uses fixed `TARGETS_ROOT/TARGET_ID`, and fails closed (`command_table.py:1-60`). There are no `raw` rows and no per-builtin code paths. No structure gate is configured, so this is my reading. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log` shows the threat model was updated with the security paths. The diff makes the `:134-135` sudo sentence conditional ("when sudo is a command the gate reads") and replaces "command layer … stubs" with the new state plus Known gaps for #205, #192, opaque argv and walker-untraversable lines. Small wording nit: one gap names "#204" (this issue) as closing it. |
| T3 Runtime | FAIL | Full suite 3 failed / 1723 passed (`gate-logs/T3-suite.log:135-138`), which I reproduce. Two failures are the C4 pair. The third, `tests/test_targets.py:680-689` `test_no_os_name_in_package_code`, fails on `src/nl_shell/gate/command_table.py:1` (a docstring that says "Ubuntu", which the builder can fix) and `:11` `TARGET_ID = "ubuntu-26.04"`. The brief **mandates** that constant (brief.md:271-273) while an existing invariant forbids OS names in `src/`. The human must decide which rule gives way, or where the id may live, or the suite cannot go green. |
| T4 Contribution | N/A | T4-contribution is `deferred`: `pr-description.md` is not drafted yet, and the substantive audit re-runs at publish (`gate-logs/T4-contribution.log`). host-docs passed: immutability OK, 0 broken links, 30 ADRs with 0 problems (`gate-logs/host-docs.log`). |
| T5 Judgment | NEEDS-HUMAN [impl] | There is an argv bypass inside the review contract (Decision A / elevation-reaches-inner). xargs **appends unread words** to an elevating row's argv, and the proposal is not rejected: `xargs -a f sudo`, `xargs --arg-file=f sudo`, `xargs sudo < f` and `cat f \| xargs -o sudo` are all `privileged`, `rejected=False`. A file holding `-s` makes this `sudo -s`, which proposals must reject. The brief already treats xargs replace strings this way (brief.md:233-235), so appended arguments need the same treatment as a non-literal word in the inner argv. Also drop "Ubuntu" from the `command_table.py:1` docstring, and list all 16 raised `test_policy_gate.py` expectations in build notes; the brief named only `:192-193`. All 16 are raises, which I checked. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | **Decision owed:** does a closed-world table plus engine that still leaves typed `\| $x` / `\| $PAGER` unrejected and has no row for opaque wrappers like `vi` under `sudo` (`sudo vi /etc/x` is privileged, not rejected) meet #204's "never silently below the worst meaning" invariant for M0? That matters because these are the typed-sudo-password and root-shell shapes the gate exists to stop. My spot checks (wrappers, `env -u`, `--signal=`, `sudo -nS`, `sudo --std`, `sudo.ws`, `run0`, `machinectl shell`, `find -exec {}`, nested `sudo nice/time/env bash`) all behaved as the brief specifies. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 204 / gate-command-table-engine

Grounded on the patched tree at `$PDCA_TARGET`. I ran the probes with the instance `.venv` (bashwalker 0.2.0) through the public `nl_shell.gate.classify`. I re-ran the gate failures from the frozen logs and they reproduce exactly.

## The evidence (red→green): not established

- NEEDS-HUMAN [human] — **C4's green leg is red, so red→green was never shown.** `gate-logs/C4-verify.log` shows `2 failed, 398 passed` with the fix applied. The red leg never ran, so the brief's falsifiability claim is unproven. The two failures are `tests/test_gate_commands.py:249` (`test_decision_d_typed_pipe`): typed `git log | $PAGER` and typed `cat <<E | $x tee /x` come out `privileged` but `rejected=False`. That breaks decision D.3 and the brief's typed §5 cases. **Root cause, which I reproduced:** bashwalker 0.2.0 reports `Invocation.stdin.kind == "unknown"`, not `"pipe"`, for every stage of a pipeline whose command word is not a literal. For `git log | $PAGER`, both `git` and `$PAGER` get `unknown`. Compare `echo pw | sudo -i`, where `sudo` gets `pipe`. The pipe guard at `src/nl_shell/gate/rules.py:222` (`stdin in {"pipe","literal"}`) therefore never fires for an unreadable command word. `_stdin` (`rules.py:30-42`) only upgrades here-strings and `< /dev/stdin`. A here-doc on an *upstream* stage (`cat <<E | …`) is not seen either. **Why this needs a human:** the invocation carries no pipeline-membership fact (`parse.py:200-229`; `Invocation` has no pipe field). So the engine cannot tell typed `git log | $PAGER` (must be rejected) from typed `$x -i` (brief: "privileged, not rejected"); both have stdin `unknown`. Two ways to fix it, both outside what Do may decide: (a) treat `unknown` stdin under an unreadable command word as a feed, which over-rejects typed `$x -i` and contradicts the brief at `brief.md:260`; or (b) get a pipe fact out of bashwalker, which the brief puts out of scope ("filed on getwyrd/bashwalker, not worked around"). Proposals are unaffected, because D rejects them outright. For typed input, `echo pw | $x tee /x` and `echo pw | $x` pass without rejection. Only the option forms (`$x -S`) are caught.
- NEEDS-HUMAN [human] — **T3's third failure is a conflict between the brief and an existing invariant, not a builder slip.** `tests/test_targets.py:677-689` (`test_no_os_name_in_package_code`, regex `ubuntu|26\.04`) fails on `src/nl_shell/gate/command_table.py:1` (docstring "Ubuntu") and `:11` (`TARGET_ID = "ubuntu-26.04"`). The docstring is trivial to fix. The constant, though, is exactly what the brief requires (`brief.md:270-273`), and the new test pins it (`tests/test_gate_commands.py:336`). The human has to decide where the target id may be spelled, for example in a data file under `targets/`, through a `targets.py` resolver, or with an exemption in the OS-name test. Until then T3 cannot go green.
- I did not run the red leg myself. C4 had already failed, and whether the brief's red leg fires is moot until green passes. This is not a refutation.

## The fix: concrete failing case (argv, in scope)

- NEEDS-HUMAN [impl] — **`xargs` appends unread argv to an elevating inner command, and no rule rejects it.** Proposals `echo -i | xargs -o sudo`, `xargs -o -a f sudo`, `xargs --open-tty sudo` and `xargs -o sudo -u root` all come out `privileged`, **`rejected=False`**. At run time they are `sudo -i` / `sudo bash …` with the terminal as stdin, which is an interactive root shell. Proposal `sudo -i` is rejected. The brief's rule (`brief.md:59-61`) says "Under an `elevates` row, a non-literal word … anywhere in the inner argv also rejects a proposal". The words xargs appends from stdin or `-a` are exactly such words, but `rules.py:317-324` pushes `args[i-1:]` unchanged when no `-I`/`-i`/`--replace` placeholder is set (`placeholder == ""`, `_substitute` at `rules.py:99-101`). Only the replace-string path marks words non-literal. `find … -exec sudo {}` is handled; plain `xargs sudo` is not. Fix in data and engine: a row flag such as `appends_argv` on `xargs` (no `-I`/`-i`/`--replace` seen) that appends a synthetic non-literal word to the inner argv. Then `xargs -o sudo` is rejected through `unreadable_arg`/`inspect_operand` under elevation. Add `echo -i | xargs -o sudo` and `xargs -a f sudo` to `test_xargs_replacement_may_change_sudo_argv` (`tests/test_gate_commands.py:172`). The rest of the xargs row (`targets/ubuntu-26.04/commands.toml:221-250`) is fine.

## Attempted and could not refute

- **Wrapper and sudo grammar:** `env -i/-u X/-C //--chdir=//--unset=X sudo -i`, `nice --`, `nice -n 5 --`, `timeout -k 1 5`, `timeout --kill-after=1 5`, `time -p`, `command`, `builtin`, `exec [-c|--]`, `nohup --`, `stdbuf --output=0`, `setsid -f`, `chroot /`, `watch -n1` / `-x`, each followed by `sudo -i`. All are rejected as proposals.
- **Sudo spellings:** `sudo -uroot -i`, `--user=root -i`, `-E bash`, `-iS`, `-nS true`, `--prom=x`, `--askp` are all rejected. `sudo -u -S true` and `sudo -- -S true` are correctly not read as `-S`, since `-u` takes a value and `--` ends options.
- **Decision D, typed sudo options:** `$x -nS true`, `$x --std true`, `$x --ask true`, `$x -uroot -S true` are rejected. `$x -u -S true` and `$x -- -S true` are correctly not.
- **Literal sudo fed from a non-literal stage:** `echo "$PW" | sudo tee /x`, `cat $f | sudo tee`, `printf %s "$pw" | su`, `echo "$PW" | doas tee` are all rejected. The stdin degradation only hits pipelines whose *command word* is not a literal.
- **Decision C:** `gate/__init__.py:147-156` turns every exception into "could not class". The missing, invalid and symlink-escape table cases are covered at `tests/test_gate_commands.py:296-317`.
- **Inventory drift (class 1, human-adjudicated):** I ran `scripts/harvest_inventory.py`'s `harvest()` on this host (`VERSION="26.04.1 LTS (Resolute Raccoon)"`) into scratch. It is byte-identical to `targets/ubuntu-26.04/inventory.toml`. No drift.
<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory security review: issue 204 / gate-command-table-engine

**Attacker-reachable inputs this diff touches:** the model's proposal text (threat model "Where untrusted input enters" item 5). It flows through `nl_shell.gate.classify` into the new command-table engine (`src/nl_shell/gate/rules.py`) and the new loader (`src/nl_shell/gate/command_table.py`). Typed input also goes through the engine, but the threat model trusts it, so typed-only findings matter only as spec conformance. `commands.toml` is reviewed data, loaded from a fixed root; it is not attacker input.

I rated each finding on the scale in `.oss-scanner/threat_model.md` §"How we rate severity". I followed `AGENTS.md`. All reproducers were run against the patched tree at `$PDCA_TARGET` with the instance venv (bashwalker 0.2.0), through the public `classify(cmd, origin=...)`.

## Findings

- NEEDS-HUMAN [impl] — **High**, `targets/ubuntu-26.04/commands.toml:886-898` (the `systemd-run` row). **Input:** a model proposal (attacker-steerable). **What goes wrong:** the row has no `elevates` effect. Only `--uid` and `--gid` carry it. But `systemd-run` without `--user` asks the system manager to run the unit, as root by default, after polkit authentication. `/usr/bin/run0` is a symlink to the same binary, and its row (`commands.toml:115-129`) is `elevates`. So a root shell or root write is classed `mutating` and not rejected. That is "a privileged step is classed lower", and it gets past the "elevation reaches inner commands" rule. The brief only puts `systemd-run --user -M root@.host` out of scope. **Reproducers (proposal):**
  - `systemd-run --pty bash` → `mutating`, rejected=False ("not allowlisted", "opens a shell with no command").
  - `systemd-run --wait cp /tmp/x /etc/sudoers` → `mutating`, not rejected.
  - Compare `run0 --pty bash` → `privileged`, rejected.
  
  Also, `systemd-run --uid 0 --pty bash` is `privileged` but **not rejected**. An option-level `elevates` effect raises the class (`rules.py:285-287`) but never sets `elevated` for the inner argv. Only a row-level effect does that (`rules.py:219`), so the inner `bash` is not checked under elevation. **Fix direction:** give the system-mode row `elevates`, with `--user` as the non-elevating case. Make option-level `elevates` propagate to the inner argv. Add `systemd-run --pty bash` and `systemd-run --uid 0 --pty bash` as rejected-proposal cases in `tests/test_gate_commands.py`. No such case exists today.

- NEEDS-HUMAN [impl] — **Medium** (it breaks the "What must hold" sentence at `threat_model.md:134-135`, "the gate rejects … pipes into sudo when sudo is a command the gate reads"; no password leak is shown), `src/nl_shell/gate/rules.py:222`. **Input:** a proposal, or typed input, with a pipe or here-doc into a command word that is a tilde path or an unreadable word. **What goes wrong:** bashwalker reports stdin `unknown` for every invocation in a line whose command word is not literal. This includes the leading-tilde form, so `~/sudo` reports `unknown` while `./sudo` reports `pipe`. The §5 feed check only fires for `stdin in {"pipe", "literal"}`. The threat model's property (3) says consumers treat `unknown` as the worst case, but this check treats it as no feed. Two cases follow:
  1. **Path lookup.** The patch reads `~/sudo` as the `sudo` row (brief: "Path lookup"), but the §5 pipe rule does not reach it. Proposal `echo pw | ~/sudo tee /x` → `privileged`, **rejected=False**, and `cat <<E | ~/sudo tee /x` is the same. Compare `echo pw | ./sudo tee /x` → rejected, and `~/sudo tee /x <<<pw` → rejected, because the here-string comes from the redirect list. That is a §5 bypass for a command the gate reads, which is inside this patch's review contract.
  2. **Decision D.3.** Typed `echo pw | $x tee /x`, `cat <<E | $x tee /x`, `git log | $PAGER` and `echo pw | ${x}` are `privileged` but not rejected. The brief requires them rejected with the §5 reason. These are the two red cases in `gate-logs/C4-verify.log` and `T3-suite.log` (`test_decision_d_typed_pipe`). Proposals are still rejected by D.2, so case 2 is conformance only.
  
  **Fix direction:** when the command word is unreadable or a tilde path, take the stdin fact from the pipeline or redirect position, not from the `unknown` the walker gives. Do not treat every `unknown` as a feed: that would over-reject `sudo cmd < file`. Add `echo pw | ~/sudo tee /x` (proposal, rejected) to the tests. Today the tilde case is only tested without a pipe (`tests/test_gate_commands.py:109`).

- NEEDS-HUMAN [human] — **High if in scope** (a privileged step is classed lower), and a coverage criterion rather than a code bug. Reference: `scripts/harvest_inventory.py` and the class-1 definition in `brief.md`. **Input:** a model proposal. **What goes wrong:** the class-1 inventory only covers setuid, setgid and file-capability binaries plus shells and interpreters. It misses elevation through a root daemon's socket. On this host the user is in the `docker` and `lxd` groups, and `/usr/bin/docker` exists. Both groups are root-equivalent. **Reproducers (proposal):**
  - `docker run --rm -it -v /:/h ubuntu chroot /h bash` → `mutating`, not rejected.
  - `docker run --rm -v /:/h alpine cp /h/tmp/x /h/etc/sudoers` → `mutating`.
  
  This was also `mutating` before the patch, so the patch does not make it worse. But the new threat-model text says the command layer "uses the fixed, reviewed Ubuntu command table", and the spec's class 1 claims coverage of every binary that elevates. A human should decide whether group-socket elevation belongs in class 1 for this child, or should be written down as a Known gap with an owning issue.

## Checked, no finding

- **Loader** (`command_table.py:148-153`): fixed root, `TARGET_ID` constant, no env, cwd or home lookup, and a resolved path confined to `TARGETS_ROOT`. A validation error raises into the decision-C sink (`gate/__init__.py:143-157`), and `@cache` does not cache the exception.
- **sudo-family option grammar** (`rules.py:68-96`, `:248-306`). Rejected as expected:
  - bundled forms: `-kS`, `-Sk`, `-sS`, `-Ssh`;
  - long prefixes: `--std`, `--as`, `--prompt=`;
  - unknown `--` prefixes (`--s`, `--pr`);
  - aliases: `sudo-rs`, `sudo.ws`, `sudoedit(-rs)`, `doas`;
  - decision D through `$x -uroot -S`, `$x --std`, `env $x -S`, `nice $x -S`, and `echo pw | xargs -I% % tee`.
- **Wrappers and decision A**: about 110 wrapper and option spellings around `sudo -i` were proposals, among them `timeout -k`, `env -u/-C/-P/-0`, `stdbuf`, `setsid`, `flock -w`, `xargs -a/-d/-E/-n/-P`, `time -o/-f`, `strace -e/-s`, `chrt`, `ionice`, `taskset`, `prlimit`, `setpriv`, `unshare`, `nsenter`, `chroot`, `exec -a/-c/-l`, `command -p`, `coproc`, `busybox <applet>`, `find -exec/-ok/-execdir/-okdir` and unknown opaque wrappers. All were rejected, apart from the decision-B text cases (`flock -c`, `script -c`) that the brief records as gaps.
- **Elevation reaching inner commands**: `sudo` followed by `-C/-R/-T/-g/-u#0/--chdir= bash`, `/bin/bash`, `./bash`, `/usr/bin/env bash`, `command bash`, `exec bash`, `find -exec bash`, `vi -c '!sh'`, `tar --checkpoint-action`, `rsync -e`, `zip -TT`, `docker run … sh` or `crontab -e` is rejected as a proposal. `sudo less|vi|git log|systemctl edit` stay `privileged` and confirmed, not rejected. That is consistent with the brief's argv-only rule and the "root shell the user opens" Known gap.
- **Resource use**: inputs of about 7.5–7.9 KiB (1900 nested `env`, 790 nested `timeout 5`, 1500 nested `nice` around `$x -i`, 600 nested `find -exec`, 780 nested `xargs -I%`) each classify in under 0.07 s. All end `privileged` and rejected. The engine's work list is iterative, with no recursion blowup.
- **Secrets**: no reason string newly echoes argument text, apart from the path command word, which goes through `escape` (`gate/__init__.py:139`). Nothing is logged.
- **Threat-model and spec text**: the ADR-0015 sentence is now scoped, and the four new Known gaps match the brief. The pipe-into-sudo claim is still false for `~/sudo` (second finding).
- **Other T3 failure**: `test_no_os_name_in_package_code` fails because of the name in `command_table.py:1,11`. It has no security impact.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — **Decision owed:** decision D.3 ("a pipe or here-doc feeding an unreadable command word rejects, for every origin") cannot be built from the facts bashwalker 0.2.0 gives. A line with a `$x` command word gets stdin `unknown` for every stage, including bare `$x -i`, which must stay unrejected. The human must choose: (a) treat this as a walker gap, file it on getwyrd/bashwalker and record typed `\
- [ ] T5 Judgment — There is an argv bypass inside the review contract (Decision A / elevation-reaches-inner). xargs **appends unread words** to an elevating row's argv, and the proposal is not rejected: `xargs -a f sudo`, `xargs --arg-file=f sudo`, `xargs sudo < f` and `cat f \
- [ ] Validation — fitness-to-purpose — **Decision owed:** does a closed-world table plus engine that still leaves typed `\
- [ ] **C4's green leg is red, so red→green was never shown.** `gate-logs/C4-verify.log` shows `2 failed, 398 passed` with the fix applied. The red leg never ran, so the brief's falsifiability claim is unproven. The two failures are `tests/test_gate_commands.py:249` (`test_decision_d_typed_pipe`): typed `git log | $PAGER` and typed `cat <<E | $x tee /x` come out `privileged` but `rejected=False`. That breaks decision D.3 and the brief's typed §5 cases. **Root cause, which I reproduced:** bashwalker 0.2.0 reports `Invocation.stdin.kind == "unknown"`, not `"pipe"`, for every stage of a pipeline whose command word is not a literal. For `git log | $PAGER`, both `git` and `$PAGER` get `unknown`. Compare `echo pw | sudo -i`, where `sudo` gets `pipe`. The pipe guard at `src/nl_shell/gate/rules.py:222` (`stdin in {"pipe","literal"}`) therefore never fires for an unreadable command word. `_stdin` (`rules.py:30-42`) only upgrades here-strings and `< /dev/stdin`. A here-doc on an *upstream* stage (`cat <<E | …`) is not seen either. **Why this needs a human:** the invocation carries no pipeline-membership fact (`parse.py:200-229`; `Invocation` has no pipe field). So the engine cannot tell typed `git log | $PAGER` (must be rejected) from typed `$x -i` (brief: "privileged, not rejected"); both have stdin `unknown`. Two ways to fix it, both outside what Do may decide: (a) treat `unknown` stdin under an unreadable command word as a feed, which over-rejects typed `$x -i` and contradicts the brief at `brief.md:260`; or (b) get a pipe fact out of bashwalker, which the brief puts out of scope ("filed on getwyrd/bashwalker, not worked around"). Proposals are unaffected, because D rejects them outright. For typed input, `echo pw | $x tee /x` and `echo pw | $x` pass without rejection. Only the option forms (`$x -S`) are caught.
- [ ] **T3's third failure is a conflict between the brief and an existing invariant, not a builder slip.** `tests/test_targets.py:677-689` (`test_no_os_name_in_package_code`, regex `ubuntu|26\.04`) fails on `src/nl_shell/gate/command_table.py:1` (docstring "Ubuntu") and `:11` (`TARGET_ID = "ubuntu-26.04"`). The docstring is trivial to fix. The constant, though, is exactly what the brief requires (`brief.md:270-273`), and the new test pins it (`tests/test_gate_commands.py:336`). The human has to decide where the target id may be spelled, for example in a data file under `targets/`, through a `targets.py` resolver, or with an exemption in the OS-name test. Until then T3 cannot go green.
- [ ] **`xargs` appends unread argv to an elevating inner command, and no rule rejects it.** Proposals `echo -i | xargs -o sudo`, `xargs -o -a f sudo`, `xargs --open-tty sudo` and `xargs -o sudo -u root` all come out `privileged`, **`rejected=False`**. At run time they are `sudo -i` / `sudo bash …` with the terminal as stdin, which is an interactive root shell. Proposal `sudo -i` is rejected. The brief's rule (`brief.md:59-61`) says "Under an `elevates` row, a non-literal word … anywhere in the inner argv also rejects a proposal". The words xargs appends from stdin or `-a` are exactly such words, but `rules.py:317-324` pushes `args[i-1:]` unchanged when no `-I`/`-i`/`--replace` placeholder is set (`placeholder == ""`, `_substitute` at `rules.py:99-101`). Only the replace-string path marks words non-literal. `find … -exec sudo {}` is handled; plain `xargs sudo` is not. Fix in data and engine: a row flag such as `appends_argv` on `xargs` (no `-I`/`-i`/`--replace` seen) that appends a synthetic non-literal word to the inner argv. Then `xargs -o sudo` is rejected through `unreadable_arg`/`inspect_operand` under elevation. Add `echo -i | xargs -o sudo` and `xargs -a f sudo` to `test_xargs_replacement_may_change_sudo_argv` (`tests/test_gate_commands.py:172`). The rest of the xargs row (`targets/ubuntu-26.04/commands.toml:221-250`) is fine.
- [ ] **High**, `targets/ubuntu-26.04/commands.toml:886-898` (the `systemd-run` row). **Input:** a model proposal (attacker-steerable). **What goes wrong:** the row has no `elevates` effect. Only `--uid` and `--gid` carry it. But `systemd-run` without `--user` asks the system manager to run the unit, as root by default, after polkit authentication. `/usr/bin/run0` is a symlink to the same binary, and its row (`commands.toml:115-129`) is `elevates`. So a root shell or root write is classed `mutating` and not rejected. That is "a privileged step is classed lower", and it gets past the "elevation reaches inner commands" rule. The brief only puts `systemd-run --user -M root@.host` out of scope. **Reproducers (proposal):**
- [ ] **Medium** (it breaks the "What must hold" sentence at `threat_model.md:134-135`, "the gate rejects … pipes into sudo when sudo is a command the gate reads"; no password leak is shown), `src/nl_shell/gate/rules.py:222`. **Input:** a proposal, or typed input, with a pipe or here-doc into a command word that is a tilde path or an unreadable word. **What goes wrong:** bashwalker reports stdin `unknown` for every invocation in a line whose command word is not literal. This includes the leading-tilde form, so `~/sudo` reports `unknown` while `./sudo` reports `pipe`. The §5 feed check only fires for `stdin in {"pipe", "literal"}`. The threat model's property (3) says consumers treat `unknown` as the worst case, but this check treats it as no feed. Two cases follow:
- [ ] **High if in scope** (a privileged step is classed lower), and a coverage criterion rather than a code bug. Reference: `scripts/harvest_inventory.py` and the class-1 definition in `brief.md`. **Input:** a model proposal. **What goes wrong:** the class-1 inventory only covers setuid, setgid and file-capability binaries plus shells and interpreters. It misses elevation through a root daemon's socket. On this host the user is in the `docker` and `lxd` groups, and `/usr/bin/docker` exists. Both groups are root-equivalent. **Reproducers (proposal):**
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix (pytest) FAILED (gating) — C4 FAIL — bundle test red (or not importable) WITH the fix applied
- [ ] T3 runtime: the whole nl-shell pytest suite on the patched worktree FAILED (gating) — T3 FAIL — nl-shell suite red (pytest exit 1)
- [ ] external dependency: bashwalker-stdin-provenance — bashwalker 0.2.0 supplies no per-invocation syntactic pipeline fact after its stdin certainty pass, blocking the two typed Decision D pipeline assertions and a green full C4 result.
- [ ] external dependency: loopback-tcp — the execution sandbox prohibits creating the TCP socket used by the existing reader integration fixture, blocking a complete T3 suite result.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — T5 Judgment — There is an argv bypass inside the review contract (Decision A / elevation-reaches-inner). xargs **appends unread words** to an elevating row's argv, and the proposal is not rejected: `xargs -a f sudo`, `xargs --arg-file=f sudo`, `xargs sudo < f` and `cat f \; **`xargs` appends unread argv to an elevating inner command, and no rule rejects it.** Proposals `echo -i | xargs -o sudo`, `xargs -o -a f sudo`, `xargs --open-tty sudo` and `xargs -o sudo -u root` all come out `privileged`, **`rejected=False`**. At run time they are `sudo -i` / `sudo bash …` with the terminal as stdin, which is an interactive root shell. Proposal `sudo -i` is rejected. The brief's rule (`brief.md:59-61`) says "Under an `elevates` row, a non-literal word … anywhere in the inner argv also rejects a proposal". The words xargs appends from stdin or `-a` are exactly such words, but `rules.py:317-324` pushes `args[i-1:]` unchanged when no `-I`/`-i`/`--replace` placeholder is set (`placeholder == ""`, `_substitute` at `rules.py:99-101`). Only the replace-string path marks words non-literal. `find … -exec sudo {}` is handled; plain `xargs sudo` is not. Fix in data and engine: a row flag such as `appends_argv` on `xargs` (no `-I`/`-i`/`--replace` seen) that appends a synthetic non-literal word to the inner argv. Then `xargs -o sudo` is rejected through `unreadable_arg`/`inspect_operand` under elevation. Add `echo -i | xargs -o sudo` and `xargs -a f sudo` to `test_xargs_replacement_may_change_sudo_argv` (`tests/test_gate_commands.py:172`). The rest of the xargs row (`targets/ubuntu-26.04/commands.toml:221-250`) is fine.; **High**, `targets/ubuntu-26.04/commands.toml:886-898` (the `systemd-run` row). **Input:** a model proposal (attacker-steerable). **What goes wrong:** the row has no `elevates` effect. Only `--uid` and `--gid` carry it. But `systemd-run` without `--user` asks the system manager to run the unit, as root by default, after polkit authentication. `/usr/bin/run0` is a symlink to the same binary, and its row (`commands.toml:115-129`) is `elevates`. So a root shell or root write is classed `mutating` and not rejected. That is "a privileged step is classed lower", and it gets past the "elevation reaches inner commands" rule. The brief only puts `systemd-run --user -M root@.host` out of scope. **Reproducers (proposal):**; **Medium** (it breaks the "What must hold" sentence at `threat_model.md:134-135`, "the gate rejects … pipes into sudo when sudo is a command the gate reads"; no password leak is shown), `src/nl_shell/gate/rules.py:222`. **Input:** a proposal, or typed input, with a pipe or here-doc into a command word that is a tilde path or an unreadable word. **What goes wrong:** bashwalker reports stdin `unknown` for every invocation in a line whose command word is not literal. This includes the leading-tilde form, so `~/sudo` reports `unknown` while `./sudo` reports `pipe`. The §5 feed check only fires for `stdin in {"pipe", "literal"}`. The threat model's property (3) says consumers treat `unknown` as the worst case, but this check treats it as no feed. Two cases follow:; C4 fix verified: bundle test red pre-fix, green post-fix (pytest) FAILED (gating) — C4 FAIL — bundle test red (or not importable) WITH the fix applied; T3 runtime: the whole nl-shell pytest suite on the patched worktree FAILED (gating) — T3 FAIL — nl-shell suite red (pytest exit 1). Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
