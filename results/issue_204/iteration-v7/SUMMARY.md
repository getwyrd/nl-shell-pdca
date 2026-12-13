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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (228 of 466 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/policy-gate/v1.md src/nl_shell/gate/__in
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

# Check review: issue 204 / gate-command-table-engine

**Task under review:** replace the command-layer stub in the policy gate (`rules.py` used to return `mutating`, "not allowlisted", for every command) with a reviewed data table, `targets/ubuntu-26.04/commands.toml`, and one generic argv engine. The engine has to implement decisions A, C and D, the path-lookup rule, the stdin rule, classes 1, 2 and 7, and the §4/§5 rules. Text effects stay decision B (opaque) until #205.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief is complete and testable: case groups at `brief.md:182-296`, a review contract at `:347-350`, and recorded gaps at `:144-166`. No re-plan is needed. The prior-art check (`:361-366`) says only stub `59ce736` exists by path. I could not settle this mechanically, because `$PDCA_TARGET` holds one squashed base commit (`ce9f09a`). That fits the brief's statement that earlier attempts live only in the bundle. |
| C2 Reproduction (red pre-fix) | PASS | I re-ran it myself. I stashed the patch and kept the three bundle tests: 228 failed and 14 errored out of 466, with `ImportError: cannot import name 'commands'`. This matches `gate-logs/C4-verify.log`. The 14 errors are setup errors in fixtures that import the new loader. The module itself still collects, because it imports `nl_shell.gate` inside functions as `brief.md:303-305` requires. |
| C3 Change | PASS | The diff stays inside the brief's scope list: `rules.py` engine, new `gate/commands.py` loader, `commands.toml` (100 rows), `inventory.toml`, `harvest_inventory.py`, appended `gate-vectors.toml` rows, the one-line `origin` pass at `src/nl_shell/gate/__init__.py:201`, spec/threat-model text, and test expectations raised only. One edit is outside the brief's file list: an exemption for `TARGET_ID = "ubuntu-26.04"` in `tests/test_targets.py:688-692`. The brief requires that constant, so this is a narrow, justified exemption, not scope creep. `src/` + `scripts/` come to about 65 KB, under the 150 KB split line. |
| C4 Verification (red→green) | PASS | I re-ran both legs in `$PDCA_TARGET` with the instance venv (bashwalker 0.2.0). Green: `480 passed`. Red: `228 failed, 238 passed, 14 errors`. Both match `gate-logs/C4-verify.log` exactly. |
| C5 Causal adequacy | PASS | The fix removes the cause: the stub is replaced by a table-driven engine. No capability probe or runtime guard was added (grep of `+` lines for `hasattr`/`except ImportError`/`getenv` finds only the test's banned-name list). All three findings from the previous round are now closed, re-probed as proposals: `echo -i \| xargs -o sudo`, `xargs -a f sudo`, `xargs sudo < f` are rejected; `systemd-run -t bash` and `systemd-run -S` are rejected; `echo pw \| ~/sudo -S true` is rejected with the pipe reason. |
| T1 Structure | PASS | One loader with a fixed root (`src/nl_shell/gate/commands.py:70-75`, `TARGET_ID` is a module constant, lookup is at `:307-324`). One engine in `rules.py`. Commands are data rows; there are no `raw` rows (grep of `commands.toml` finds only an strace `--raw` option name). Decision C is wired even when a line has no argv (`__init__.py:208`). |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log` shows the threat model was updated alongside the security paths. I read the text: the overclaim at `threat_model.md:134-135` is now qualified with "when sudo is a command the gate reads". The "stubs" paragraph is rewritten. Known gaps list #205, #192 and walker-lost facts. Spec §4.1 (`v1.md:127-167`) says text is opaque until #205 and claims no recursion. Conformance rows 16 and 53-55 are present. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: `1746 passed, 1 skipped` on the patched worktree (exit 0). I did not re-run the 3-minute full suite. The bundle subset (480 tests) is green locally. |
| T4 Contribution | N/A | `T4-contribution` is `deferred`: `pr-description.md` has not been drafted yet, and the real audit re-runs at publish. `host-docs` passed per `gate-logs/host-docs.log` (immutability OK, 91 links with 0 broken, 30 ADRs with 0 problems). |
| T5 Judgment | NEEDS-HUMAN | **Inventory drift (the brief makes this a human call, `brief.md:188-190`).** I re-ran `scripts/harvest_inventory.py` on this host (`VERSION="26.04.1 LTS"`) and diffed it against the checked-in `targets/ubuntu-26.04/inventory.toml`. **What the checked-in file has but this host lacks:** `ruby`, `ruby3.3`, `erb*`, `irb*`, `gem*`, `js`, `nvtop`, `perltex`, `wish*`. None of these exist here (dpkg shows `tk` and `texlive-latex-extra` as not installed). **What this host has but the checked-in file lacks:** setuid `newgrp`, `sg`, `newuidmap`, `newgidmap`, plus `machinectl` and `mkfs.{bfs,cramfs,minix}`. Of those, **`newuidmap` and `newgidmap` have no row**, so the class-1 coverage property would fail against a fresh harvest. **Decision owed:** which host is the reference, whether to re-harvest, and whether to add rows for `newuidmap`/`newgidmap`. This matters because the coverage claim is only as good as the inventory behind it. **Lower-severity notes from about 180 adversarial probes, for the human to weigh:** (a) `gdb -ex run --args sudo -i` is `destructive`, not rejected; `--args` is not treated as `runs-command-at`. ptrace drops setuid, so this is not a working bypass. (b) `sudo vi`/`sudo less`/`sudo emacs` are privileged but not rejected; editors and pagers are outside the brief's class-1 harvest definition. (c) Some proposals are over-rejected: `sudo git log` (class-7 marker) and `sudo find . -exec sh` (the `.` builtin match). Both are safe, and the second is accepted in the brief. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | **Decision owed:** whether the accepted trade-offs fit the gate's purpose. The trade-offs are: typed `git log \| $PAGER` and `$EDITOR -p a b` are rejected; `man sudo` and `echo su` are over-raised to `privileged` until #198; `bash -c 'sudo -i'`, `eval sudo -i` and `env -S 'sudo -i'` are only `destructive` until #205; path command words that name no row stay `mutating` until #192. I confirmed these behaviours live, e.g. `env -S 'sudo -i'` → `destructive`, rej=False. To reproduce, run `PYTHONPATH=src .venv/bin/python3 -c 'from nl_shell.gate import classify; print(classify("<cmd>", origin="proposal"))'` in the patched worktree. |
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 204 / gate-command-table-engine (iteration 7)

Toolchain was available: the instance `.venv` with bashwalker 0.2.0. Every claim below was
re-run against `$PDCA_TARGET` through the public `nl_shell.gate.classify`.

## Evidence (C4 red→green)

- I re-ran the red leg myself on a clean `git archive HEAD` copy of the target, with only
  `tests/test_gate_commands.py` added. Pre-fix, the only tests that pass are the
  recorded-gap groups (`test_class7_floor_documented_not_raised`,
  `test_class7_floor_path_gap_documented_not_raised`), the `[`-builtin negative
  (`tests/test_gate_commands.py:716`) and `test_spec4_wrappers_are_at_least_mutating`
  (`tests/test_gate_commands.py:475`, which only checks a floor). The "take the inner
  class" claim is checked separately, and that test does go red
  (`tests/test_gate_commands.py:489`). Every case goes through public `classify`; none
  goes through a parallel copy of the engine. **I could not refute the C4 evidence.**

## Findings

- NEEDS-HUMAN [human] — **The patch rejects more typed input than the brief allows.
  Typed `$x -i`, `$EDITOR f` and `$'\x72m' -rf build` are now rejected, but the brief says
  they are `privileged` and not rejected** (`brief.md:260-261`). The cause is
  `src/nl_shell/gate/rules.py:79-85`. `feed_reason` treats stdin `unknown` as "a pipe …
  cannot be ruled out", and `rules.py:164-165` rejects on that for every origin.
  bashwalker 0.2.0 reports stdin `unknown` for any invocation whose command word is not
  literal. I checked this with `parse.shell_layer('$x -i')`, which gives
  `Stdin(kind='unknown')`. So every typed unreadable command word is rejected, and the
  accepted cost in the brief (only `git log | $PAGER` and `$EDITOR -p a b`) becomes "every
  `$VAR …` line".
  - The tests were rewritten to match the code, not the brief:
    `tests/test_gate_commands.py:690-692` (`test_decision_d_typed_unproven_stdin`) asserts
    `rejected=True` for exactly the three commands the brief says are not rejected.
    `test_decision_d_typed_privileged` (`:695-697`) drops the `rejected=False` check.
  - `tests/test_policy_gate.py:192-193` change the typed `rejected` flag False→True. The
    brief (`brief.md:331-333`) allows only the raise to `privileged` there.
  - **The same rule reaches typed `sudo` with an ordinary file redirect.**
    `sudo tee /etc/hosts < hosts.new`, `sudo patch -p1 < fix.diff`,
    `sudo mysql < dump.sql` and `sudo apt install x < /dev/null` are all rejected typed,
    via `rules.py:253` (`rejects_feed` + `unknown`). The brief's stdin rule
    (`brief.md:97-99`) extends the §5 pipe rule only to `/dev/stdin`, `/dev/fd/0` and
    `/proc/self/fd/0`. Spec §5 lists pipe, here-doc and here-string.
  - The builder wrote this into the spec (`docs/design/specs/policy-gate/v1.md:182-184`,
    "Unknown stdin must be treated as a possible feed, even when it turns out to be a
    terminal or a regular file"). The threat model now records it as a known gap
    (`.oss-scanner/threat_model.md:272-275`).
  - Rejecting more is the fail-safe direction, and it closes the prior round's
    `~/sudo` / `$x` pipe finding. But it settles a conflict between that Check finding and
    the brief's explicit Success criterion by itself, without the human. The human must
    decide which one wins. One option is to keep the `unknown`-means-feed rule only for
    rejecting options and `rejects_feed` rows when a pipe or redirect is actually present
    in the line, rather than for every unknown.
- `echo pw | run0 true`, `echo pw | machinectl shell` and
  `echo pw | systemd-run --pty true` are typed `privileged` and not rejected. The `run0`
  row (`targets/ubuntu-26.04/commands.toml:169-177`) has no `rejects_feed`, but `pkexec`,
  another polkit front end, does (`:134`). This matches spec §5's list
  (`v1.md:180`: sudo/su/pkexec/doas), so it is not a defect here. It is an inconsistency
  for whoever owns §5 to note.
- `sudo vi`, `sudo vim.tiny`, `sudo less`, `sudo man` and `sudo journalctl` are
  `privileged` and not rejected as proposals. Their `!sh` / pager escapes give a root
  shell. These binaries are outside the brief's class-1 inventory definition
  (`brief.md:110-116`: shells, interpreters, setuid), so this is not a defect in this
  diff. I note it only because `rules.py:181` (`row.runs_code`) is the only rule for "a
  shell under elevation", and it sees only rows.

## Attempted, could not refute

All of the following hold as the brief requires:

- **Prior-round findings are fixed.** `xargs -o sudo`, `xargs -a f sudo`,
  `xargs --arg-file f sudo` and `xargs -o -- sudo` are rejected through `effect.appends`
  (`rules.py:384-385`). `systemd-run bash`, `--scope`, `--pty` and `-p User=root` now
  elevate and are rejected. `~/sudo -S true` and `echo pw | ~/sudo -S true` are rejected.
- **Wrapper option grammars.** Short, attached, long, `=`, abbreviated-unknown and `--`
  forms of `env`, `nice`, `timeout`, `stdbuf`, `setsid`, `flock`, `watch`, `nohup`,
  `time`, `command`, `builtin`, `exec`, `strace` and the `busybox` applets all reach
  `sudo -i` and reject it.
- **Opaque wrappers.** `chrt`, `ionice`, `taskset`, `nsenter` and `ltrace` are caught by
  decision A.
- **sudo-family rejecting options.** `-nS`, `-Su`, `-uroot -S`, `-kS`, `-lS`, `-vS`,
  `--std`, `--stdin=x`, `--prompt x` and `--prompt=x` are rejected, and so are the same
  forms under `$x`. The tilde variants (`~root/`, `~+/`, `~-/`, `~/bin/../sudo`) are
  rejected. Unreadable inner words under `env`, `nice`, `xargs`, `find -exec`, `busybox`,
  `command`, `exec` and `time` are rejected.
- **find inner commands.** Multiple `-exec`/`-ok` clauses, a `+` terminator, and a
  non-literal word before the terminator are all handled.
- **Elevated code-running options.** `tar -I`, `-F`, `--checkpoint-action`,
  `ssh -o`/`-F`, `rsync -e` and `crontab -e` are rejected under `sudo`.
- **Destructive rows.** `rm`, `chmod`, `chown`, `kill -1`, `find -delete`, `mkfs*`,
  `wipefs`, `systemctl` verbs, `git push` (`-f`, `+ref`, `:ref`, `--mirror`, `--delete`)
  and `git reset --hard` are all at least `destructive`.
- **Loader.** It uses a fixed path with an `is_relative_to` check
  (`src/nl_shell/gate/commands.py:334-341`). `functools.cache` does not cache a failure,
  so decision C repeats on every call.
- **Out of scope here.** `PATH=x >/dev/null; cat` is now rejected, but that is a
  bashwalker misparse (it treats `;` as the command word), so it belongs to bashwalker,
  not this patch.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory security review: issue 204 / gate-command-table-engine

**Attacker-reachable inputs this diff touches:** model proposals (threat model input 5), handled by the new command engine (`src/nl_shell/gate/rules.py`) and the table (`targets/ubuntu-26.04/commands.toml`). Session-supplied word facts (input 4) reach the engine through unreadable command words. The table and inventory are reviewed, trusted data. The loader takes no path and refuses one that resolves outside `TARGETS_ROOT` (`src/nl_shell/gate/commands.py:333-341`).

Rated on the scale in `.oss-scanner/threat_model.md` ("How we rate severity"). I ran each probe through the public `nl_shell.gate.classify` on the patched tree at `$PDCA_TARGET`, using the instance venv's bashwalker.

## Findings

- NEEDS-HUMAN [impl] — **Medium** (this breaks a "What must hold" sentence; I showed no password leak). Locations: `src/nl_shell/gate/rules.py:386-392` and `.oss-scanner/threat_model.md:134-135`.
  - **Input:** a model proposal, or typed input, that sets `SUDO_PROMPT` or `SUDO_ASKPASS` with the `env` wrapper in front of `sudo`. The attacker steers it.
  - **What goes wrong:** the `env` row (and the `sudo` row) declare `assignments = true` (`commands.toml:30`, `:1075`). `_inner` then removes each `NAME=value` word and only raises to `mutating`, "sets a variable for the command". It never compares the name with `_SUDO_REJECTED` (`gate/__init__.py:78`, checked only for shell-layer assignments at `:241-242`). So the override reaches sudo and is not rejected. The patched threat model now says "The gate rejects … overrides of `SUDO_PROMPT` and `SUDO_ASKPASS` … when sudo is a command the gate reads". Here sudo is a command the gate reads (it reports "elevating command: sudo"), so that sentence claims more than the code does. Spec §5 (`v1.md:179`) also rejects "assignments … of `SUDO_PROMPT`". A custom `SUDO_PROMPT` is the condition ADR-0015 passthrough relies on not happening. Before this patch the stub classed the command `mutating` and the threat model made no "gate reads" claim, so the patch both creates the claim and ships the gap.
  - **Reproducers:**
    - Not rejected (proposal and typed): `env SUDO_PROMPT=x sudo true`, `env -i SUDO_PROMPT=x sudo true`, `env -- SUDO_PROMPT=x sudo true`, `env SUDO_ASKPASS=/tmp/x sudo true`. Each comes back `privileged`, `rejected=False`.
    - For comparison, rejected: `SUDO_PROMPT= sudo true` and `export SUDO_PROMPT=x`.
  - **Test gap:** `tests/test_gate_commands.py` has no `SUDO_PROMPT`/`SUDO_ASKPASS` case, so it covers only the prefix-assignment form.
  - **Fix (either one):** reject a `_SUDO_REJECTED` name in the `assignments` loop when an elevating row follows, and add these cases to the test. Or, if protected-variable names are #206's (brief scope), narrow the threat-model and spec sentence to shell-level assignments and add a Known-gaps entry naming #206.

- NEEDS-HUMAN [human] — **Low** (class 1 inventory drift, which the brief makes human-adjudicated). Location: `targets/ubuntu-26.04/inventory.toml`.
  - **What I did:** I re-ran `scripts/harvest_inventory.py --output <scratch>` on this host. It reports the same `host_version`, "26.04.1 LTS (Resolute Raccoon)".
  - **Two setuid-root binaries are missing from the checked-in inventory and have no row:** `/usr/bin/newuidmap` and `/usr/bin/newgidmap` (`table.lookup` returns `None`). As proposals they get only the decision A `mutating` floor. They do not give a root shell, so the impact is low, but the class 1 property ("every setuid binary has a row, even one that just says it does not elevate") does not hold on this host.
  - **Also missing from the inventory, but they have rows:** `newgrp` (setuid), `sg`, `machinectl`, `mkfs.bfs`, `mkfs.cramfs`, `mkfs.minix`.
  - **In the checked-in inventory but not on this host:** `ruby*`, `irb*`, `erb*`, `gem*`, `wish*`, `perltex`, `js`, `nvtop`.
  - **Decision needed:** the two hosts differ although both report the same version. A human should decide which host is the reference, then regenerate and add the missing rows. The coverage test only checks the checked-in file, so it cannot catch this.

## Checked, no finding

- **Last round's findings are fixed:**
  - xargs now appends an unread word (`rules.py:384-385`): `echo -i | xargs -o sudo`, `xargs -o -a f sudo`, `xargs --open-tty sudo`, `xargs sudo < f` and `xargs -0 sudo` are all rejected.
  - `systemd-run` now elevates: `-t bash`, `--pty bash`, `-S` and `--shell` are rejected as proposals.
  - Unknown stdin counts as a possible feed (`rules.py:79-85`): `echo pw | ~/sudo true`, `echo pw | $x true` and `cat <<E | ~/sudo tee /x` are rejected.
- **Sudo family and §5:**
  - Rejected: bundled and attached forms (`-iS`, `-uroot -S`, `-ARGH`), long options and their prefixes (`--stdin`, `--std`, `--pr=x`, `--askpass`), `"sudo" -S`, `\sudo`, `s''udo`, `./sudo-rs -S`, `~root/sudo`, `~+/sudo`.
  - Rejected as proposals: `doas -s`, `doas sh`, `run0`, `pkexec --user root bash`, `su -c`, `su - root`, `su -s /bin/bash`, `machinectl shell`, `busybox su`, `busybox sudo -i`.
- **Wrappers with their option forms** (`nice -n 1 --`, `--adjustment=`, `timeout -k 1 5`, `env -C`/`--chdir=`/`-vi`, `stdbuf -i0 --`, `setsid -w`, `time -o f`, `watch -x`/`--`, `nohup --`, `exec`, `command`, `find -exec/-okdir`): `sudo -i` inside is privileged and rejected as a proposal. `watch -n1 sudo -S id` is rejected.
- **Decision D:** `find . -exec $x {} \;` is rejected for both origins.
- **§4 destructive list** (`v1.md:116-120`): every listed form, including long, bundled and `kill -s KILL -1` spellings, comes out at least `destructive`. `pkill`/`killall` are `mutating`, but the spec does not list them.
- **Resource use:** I tried 2000 nested `env`, 600 nested `find -exec`, 800 `xargs -I%`, 2700 unreadable `-S` words, 1000 piped `$x -S` and 2000 unknown long options, each capped at 8 KiB. Every case finishes in under 0.1 s and comes back privileged and rejected (decision C for nesting or the work budget). No hang and no crash.
- **Loader:** fixed path with containment check (`commands.py:333-341`). It reads no environment, cwd or HOME.
- **Not raised (brief scope):**
  - Text-runner payloads, decision B (`ssh localhost sudo -i`, `env -S 'sudo -i'`, `flock -c`, `sg`), are #205.
  - Rowless wrappers (`chrt`, `nsenter`) are recorded gaps.
  - Over-raises such as `xargs -I{} rm -rf {}` → rejected fail closed and are not security defects.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — **Inventory drift (the brief makes this a human call, `brief.md:188-190`).** I re-ran `scripts/harvest_inventory.py` on this host (`VERSION="26.04.1 LTS"`) and diffed it against the checked-in `targets/ubuntu-26.04/inventory.toml`. **What the checked-in file has but this host lacks:** `ruby`, `ruby3.3`, `erb*`, `irb*`, `gem*`, `js`, `nvtop`, `perltex`, `wish*`. None of these exist here (dpkg shows `tk` and `texlive-latex-extra` as not installed). **What this host has but the checked-in file lacks:** setuid `newgrp`, `sg`, `newuidmap`, `newgidmap`, plus `machinectl` and `mkfs.{bfs,cramfs,minix}`. Of those, **`newuidmap` and `newgidmap` have no row**, so the class-1 coverage property would fail against a fresh harvest. **Decision owed:** which host is the reference, whether to re-harvest, and whether to add rows for `newuidmap`/`newgidmap`. This matters because the coverage claim is only as good as the inventory behind it. **Lower-severity notes from about 180 adversarial probes, for the human to weigh:** (a) `gdb -ex run --args sudo -i` is `destructive`, not rejected; `--args` is not treated as `runs-command-at`. ptrace drops setuid, so this is not a working bypass. (b) `sudo vi`/`sudo less`/`sudo emacs` are privileged but not rejected; editors and pagers are outside the brief's class-1 harvest definition. (c) Some proposals are over-rejected: `sudo git log` (class-7 marker) and `sudo find . -exec sh` (the `.` builtin match). Both are safe, and the second is accepted in the brief.
- [ ] Validation — fitness-to-purpose — **Decision owed:** whether the accepted trade-offs fit the gate's purpose. The trade-offs are: typed `git log \
- [ ] **The patch rejects more typed input than the brief allows. Typed `$x -i`, `$EDITOR f` and `$'\x72m' -rf build` are now rejected, but the brief says they are `privileged` and not rejected** (`brief.md:260-261`). The cause is `src/nl_shell/gate/rules.py:79-85`. `feed_reason` treats stdin `unknown` as "a pipe … cannot be ruled out", and `rules.py:164-165` rejects on that for every origin. bashwalker 0.2.0 reports stdin `unknown` for any invocation whose command word is not literal. I checked this with `parse.shell_layer('$x -i')`, which gives `Stdin(kind='unknown')`. So every typed unreadable command word is rejected, and the accepted cost in the brief (only `git log | $PAGER` and `$EDITOR -p a b`) becomes "every `$VAR …` line".
- [ ] **Medium** (this breaks a "What must hold" sentence; I showed no password leak). Locations: `src/nl_shell/gate/rules.py:386-392` and `.oss-scanner/threat_model.md:134-135`.
- [ ] **Low** (class 1 inventory drift, which the brief makes human-adjudicated). Location: `targets/ubuntu-26.04/inventory.toml`.
- [ ] external dependency: bashwalker-stdin-provenance — the pin collapses standalone and piped unreadable commands to the same Invocation, so the requested typed non-rejection cannot coexist with the carry-forward §5 feed rejection while using only published facts
- [ ] external dependency: local-socket-capability — the sandbox denies loopback TCP and Unix sockets, so the configured whole-suite T3 check cannot establish a green result here
- [ ] C5 Causal adequacy — **Decision owed:** decision D.3 ("a pipe or here-doc feeding an unreadable command word rejects, for every origin") cannot be built from the facts bashwalker 0.2.0 gives. A line with a `$x` command word gets stdin `unknown` for every stage, including bare `$x -i`, which must stay unrejected. The human must choose: (a) treat this as a walker gap, file it on getwyrd/bashwalker and record typed `\
- [ ] **C4's green leg is red, so red→green was never shown.** `gate-logs/C4-verify.log` shows `2 failed, 398 passed` with the fix applied. The red leg never ran, so the brief's falsifiability claim is unproven. The two failures are `tests/test_gate_commands.py:249` (`test_decision_d_typed_pipe`): typed `git log | $PAGER` and typed `cat <<E | $x tee /x` come out `privileged` but `rejected=False`. That breaks decision D.3 and the brief's typed §5 cases. **Root cause, which I reproduced:** bashwalker 0.2.0 reports `Invocation.stdin.kind == "unknown"`, not `"pipe"`, for every stage of a pipeline whose command word is not a literal. For `git log | $PAGER`, both `git` and `$PAGER` get `unknown`. Compare `echo pw | sudo -i`, where `sudo` gets `pipe`. The pipe guard at `src/nl_shell/gate/rules.py:222` (`stdin in {"pipe","literal"}`) therefore never fires for an unreadable command word. `_stdin` (`rules.py:30-42`) only upgrades here-strings and `< /dev/stdin`. A here-doc on an *upstream* stage (`cat <<E | …`) is not seen either. **Why this needs a human:** the invocation carries no pipeline-membership fact (`parse.py:200-229`; `Invocation` has no pipe field). So the engine cannot tell typed `git log | $PAGER` (must be rejected) from typed `$x -i` (brief: "privileged, not rejected"); both have stdin `unknown`. Two ways to fix it, both outside what Do may decide: (a) treat `unknown` stdin under an unreadable command word as a feed, which over-rejects typed `$x -i` and contradicts the brief at `brief.md:260`; or (b) get a pipe fact out of bashwalker, which the brief puts out of scope ("filed on getwyrd/bashwalker, not worked around"). Proposals are unaffected, because D rejects them outright. For typed input, `echo pw | $x tee /x` and `echo pw | $x` pass without rejection. Only the option forms (`$x -S`) are caught.
- [ ] **T3's third failure is a conflict between the brief and an existing invariant, not a builder slip.** `tests/test_targets.py:677-689` (`test_no_os_name_in_package_code`, regex `ubuntu|26\.04`) fails on `src/nl_shell/gate/command_table.py:1` (docstring "Ubuntu") and `:11` (`TARGET_ID = "ubuntu-26.04"`). The docstring is trivial to fix. The constant, though, is exactly what the brief requires (`brief.md:270-273`), and the new test pins it (`tests/test_gate_commands.py:336`). The human has to decide where the target id may be spelled, for example in a data file under `targets/`, through a `targets.py` resolver, or with an exemption in the OS-name test. Until then T3 cannot go green.
- [ ] **High if in scope** (a privileged step is classed lower), and a coverage criterion rather than a code bug. Reference: `scripts/harvest_inventory.py` and the class-1 definition in `brief.md`. **Input:** a model proposal. **What goes wrong:** the class-1 inventory only covers setuid, setgid and file-capability binaries plus shells and interpreters. It misses elevation through a root daemon's socket. On this host the user is in the `docker` and `lxd` groups, and `/usr/bin/docker` exists. Both groups are root-equivalent. **Reproducers (proposal):**
- [ ] external dependency: bashwalker-stdin-provenance — bashwalker 0.2.0 supplies no per-invocation syntactic pipeline fact after its stdin certainty pass, blocking the two typed Decision D pipeline assertions and a green full C4 result.
- [ ] external dependency: loopback-tcp — the execution sandbox prohibits creating the TCP socket used by the existing reader integration fixture, blocking a complete T3 suite result.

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — **Medium** (this breaks a "What must hold" sentence; I showed no password leak). Locations: `src/nl_shell/gate/rules.py:386-392` and `.oss-scanner/threat_model.md:134-135`.. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
