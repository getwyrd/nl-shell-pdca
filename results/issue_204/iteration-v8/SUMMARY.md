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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (242 of 468 failed), green with it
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

**Task under review:** #204, gate-command-table-engine. Replace the command-layer stub (`rules.py`, which returned `mutating`/"not allowlisted" for every command) with a reviewed table, `targets/ubuntu-26.04/commands.toml`, plus a fixed-path loader and one generic argv engine. The work covers decisions A/C/D, the path-lookup and stdin rules, classes 1/2/7, and the recorded gaps in the spec and threat model. This is iteration 8. It must also close the carried-forward xargs-appended-argv, `systemd-run` elevation and tilde/unknown-stdin feed findings.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | `brief.md:9-181` sets the decisions, the per-group success cases and an explicit review contract (`:347-350`), so a defect can be told apart from a recorded gap. Nothing in it is ambiguous enough to block. |
| C2 Reproduction (red pre-fix) | PASS | I reproduced red myself at `$PDCA_TARGET`: `git stash -u`, then the bundle test against the base gives 226 of 228 `tests/test_gate_commands.py` failures. The brief's repro also holds: `rm -rf build`, `sudo -S true`, `/usr/bin/sud? -i` and `x=sudo; $x -i` all come out `mutating`, `rejected=False`. This matches `gate-logs/C4-verify.log`, where 242 of 468 failed. |
| C3 Change | PASS | The diff stays in the brief's scope: `rules.py`, the new `command_table.py`, `commands.toml`, `inventory.toml`, `harvest_inventory.py`, `__init__.py:201` (only `origin`/`source` passed), spec, threat model and vectors. It does not touch `parse.py`. Two edits go beyond the listed items, and both follow from the brief. `tests/test_targets.py:683-690` makes a one-line exemption to the "no OS name in package code" guard for the `TARGET_ID = "ubuntu-26.04"` constant the brief requires (`brief.md:271-272`). `tests/test_policy_gate.py` has about 15 changed expectations, not only the two at `:192-193` the brief lists. I checked every one: all raise a class or rejection and none lower one. |
| C4 Verification (red→green) | PASS | I re-ran it myself. With the patch, the three bundle files pass 468/468. With the fix stashed, `test_gate_commands.py` goes red (226/228). `gate-logs/C4-verify.log` agrees: green 468/0, red 242/468, PASS. |
| C5 Causal adequacy | PASS | The fix replaces the stub that caused the defect (`rules.py:448-522`) with a table-driven engine. It does not guard a symptom. The smell-test found no capability probe; the only `try` is the loader's decision-C sink at `command_table.py:296-298`. All carried-forward bypasses now reject as proposals: `echo -i \| xargs -o sudo`, `xargs -a f sudo`, `xargs --open-tty sudo` and `xargs -o sudo -u root` via `rules.py:338-339` appends-argv; `systemd-run bash`/`-t`/`--pty`/`-p User=root`; and `echo pw \| ~/sudo -S true` and `cat <<E \| ~/sudo tee` via the `_stdin` unknown-feed handling at `rules.py:111-130`. |
| T1 Structure | PASS | One data table and one generic reader, with no per-command code paths and no `raw` rows. The loader takes no path argument, its root is a module constant, and it refuses a resolved path outside that root (tests `test_loader_*`). Production code (`rules.py` 21 KB + `command_table.py` 10 KB + script 4 KB) is far below the 150 KB split threshold. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log`: the security-relevant paths changed and the threat model was updated. `threat_model.md:134-136` now limits the sudo-rejection sentence to "when sudo is a command the gate reads". The Known gaps (`:268-283`) and spec §4.1 (`v1.md:167-191`) record the #205/#192/#198 gaps, and the conformance rows (16 changed; 53-55 new) match the appended `gate-vectors.toml` rows. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: 1734 passed, 1 skipped, exit 0. Fixed since iteration 6's red. |
| T4 Contribution | N/A | The `T4-contribution` row is `deferred`: `pr-description.md` is not drafted yet, and the contribcheck gate re-runs at publish (`gate-logs/T4-contribution.log`). The other T4 row, `host-docs`, passes (`gate-logs/host-docs.log`: immutability OK, 0 broken links, 0 ADR problems). |
| T5 Judgment | PASS | I probed about 120 argv cases inside the review contract and found no bypass. Sudo-family option bundles and long prefixes, wrappers (`env -C/-u/-iC/`, `timeout -k`, `exec -c/-l`, `watch -x`, `busybox env`, `find -ok/-execdir/{} +`, `nice --`), decision D under wrappers (`timeout 5 $x -S true`, typed, rejected) and path/quote spellings (`\sudo`, `s\udo`, `/usr/bin/python3`) all class and reject as required. Things the human should know, none a contract defect: (a) `sudo vim f` and `sudo less f` are `privileged` but not rejected. Editors and pagers with shell escapes are outside the class-1 harvest definition (`brief.md:107-119`). (b) `env SUDO_ASKPASS=/x sudo true` is not rejected; env-operand protected variables belong to #206. (c) `sudo -e /etc/shadow` carries a misleading extra reason, "command word is a path outside the system directories: /etc/shadow". It only raises. (d) A bashwalker misread of `PATH=x >/dev/null; cat` makes the typed line rejected (shell-layer/walker issue, raise-only). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the accepted over-raises and remaining gaps fit M0. Why it matters: typed `git log \| $PAGER` and `$EDITOR -p a b` are now rejected, and `man sudo`/`echo su` are `privileged` (confirmed by probe). `watch sudo -i` and `bash -c 'sudo -i'` stay `destructive`, not rejected, until #205. `sudo vim`/`sudo less` (root shell via shell escape) is `privileged` but not rejected and is not recorded as a gap. My inventory re-harvest on this host (26.04.1 LTS, `scripts/harvest_inventory.py --output`) shows **no drift** from the checked-in `inventory.toml`. The external dependency `bashwalker==0.2.0` was present and exercised in the instance `.venv`. The prior-art check by path (`brief.md:361-366`) cannot be settled mechanically from this single-commit copy, so you need to confirm it at sign-off. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 204 / gate-command-table-engine (iteration 8)

I re-ran the evidence. C4: every test function in `tests/test_gate_commands.py` goes red before the fix (242 of 468 cases fail), except `test_command_query_exception`, which is a floor case and is fine. T3: green. Inventory drift: I ran `scripts/harvest_inventory.py --output` on this 26.04.1 host and diffed it against `targets/ubuntu-26.04/inventory.toml`. There is no drift.

I tried to get past the round-7 feed fix (`rules.py:111-130`) and could not. Inputs that went through pipes into subshells, `if`/`for`/`while`, `|&`, `0<<<`, `<&0`, `/dev//stdin`, `/proc/$$/fd/0`, `< <(…)`, `exec 0<f; …`, `~/sudo`, `$x` and wrappers (`env`/`nice`/`stdbuf`/`timeout`/`coproc`) all came back rejected.

Wrapper arity was solid for `env`, `nice`, `timeout`, `stdbuf`, `setsid`, `flock`, `unshare`, `exec`, `xargs` and `find`. I checked it against the real `--help` output, and `xargs -o sudo` is now rejected. Decision D typed with `-S`/`-p`/`-A` and long prefixes, and the elevation lookahead (`sudo strace|setpriv|chrt|ionice bash`), also held.

Three findings remain: two concrete bypasses and one decision for a human.

- NEEDS-HUMAN [impl] — `targets/ubuntu-26.04/commands.toml:101-102`: the `systemd-run` row has the `-d`/`-D` options backwards.
  - **What is wrong.** On this host (systemd 259), `-d` is `--same-dir`, a flag that takes no value. `--working-directory` has no short form, and `-D` does not exist (`systemd-run --help`). The row declares `-d` as value-required. So the engine (`rules.py:260-263`) takes the real command word as the value of `-d`, and the inner argv comes out empty.
  - **Failing case.** The proposal `systemd-run -t -d bash` comes out `privileged` with `rejected=False`. So do `systemd-run -d bash`, `systemd-run -d python3` and `systemd-run -t -d sh`. At run time this is an interactive root shell on a pty, run by the system manager after polkit. `systemd-run -t bash` and `systemd-run --pty --same-dir bash` are both rejected.
  - **Why it matters.** This breaks "elevation reaches inner commands" (brief:56-61) for an argv command the gate reads, so it is inside the review contract.
  - **Fix.** Move `-d` into the flag group with `--same-dir`, and drop `-D` (or check every short option against `--help`). Add `systemd-run -t -d bash` to `test_systemd_run_system_manager_is_elevation` (`tests/test_gate_commands.py:142`).
- NEEDS-HUMAN [impl] — `targets/ubuntu-26.04/commands.toml:104-114` and `src/nl_shell/gate/rules.py:344-357`: `machinectl shell` gets past the gate when an undeclared value option comes before the verb.
  - **What is wrong.** systemd's getopt permutes argv, and `machinectl` takes `-E/--setenv=`, `--uid=`, `-s`, `-n`, `-o`, `-P NAME`, `--kill-whom` and `--max-addresses`. The row declares none of these. The engine treats the unknown option as a flag, so its value (`X=1`, `0`) is read as the subcommand. That lookup fails, and the loop breaks before it reaches `shell`.
  - **Failing case.** The proposals `machinectl -E X=1 shell`, `machinectl --setenv X=1 shell`, `machinectl --uid 0 shell` and `machinectl --max-addresses 1 shell` all come out `destructive` with `rejected=False`. At run time each one is a root shell on `.host`.
  - **Why it matters.** Spec §4 (`docs/design/specs/policy-gate/v1.md:118`) says `machinectl shell` is `privileged`, never lower. The brief's invariant says an undeclared option is never below the worst meaning the command could have. `--uid=0 shell` (attached form) is rejected, which shows the gap is only about arity.
  - **Fix.** Declare these options with their values. Also, in a row whose subcommands elevate, an unknown option before the subcommand selector should assume the worst subcommand (raise to `privileged` and reject a proposal), not stop at the row default.
- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:258,322,331`: should decision D reject unreadable option words in typed input?
  - **What happens.** `decision_d=True` turns off the sudo row's "sudo option the gate cannot read" rejection for an unreadable command word. So the typed `sudo "$P" true` is rejected (the test expects it, `tests/test_gate_commands.py:377`), but the typed `$x "$P" true`, `/usr/bin/sud? "$P" true` and `$x -$y true` come out `privileged` and not rejected.
  - **The conflict.** Decision D item 3 (brief:75-79) and spec §4 decision D ("use the sudo grammar … at that position") say that every §5 rule that would reject `sudo` in the same spot also rejects an unreadable command word. With `x=sudo y=A` this is `sudo -A`. If D is applied literally, the typed `$EDITOR "$f"` would also be rejected, and the brief lists only `git log | $PAGER` and `$EDITOR -p a b` as accepted costs.
  - **Decision needed.** Either accept this narrower reading and record it in spec §4.1 and the threat model's Known gaps, or remove the `decision_d` exemption and accept the extra typed-input rejections.
- Low, no action needed for safety — `targets/ubuntu-26.04/commands.toml:10,26`: with `sudoedit`/`sudo -e`, the file operands are read as an inner command.
  - **What happens.** `sudo -e /etc/shadow` gets the reason "command word is a path outside the system directories: /etc/shadow". `sudo -e /usr/bin/bash` is rejected as "may open a shell", which is an over-rejection.
  - **Impact.** This only raises the class (the safe direction), and the reason text is wrong. I found no input where it lowers a class, so I have not tagged it.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Security review (advisory): issue 204, gate command-table engine

**Attacker-reachable inputs this diff touches:** model proposals (threat model "Where untrusted input enters" item 5). Every proposal now goes through the new argv engine in `src/nl_shell/gate/rules.py` and `targets/ubuntu-26.04/commands.toml`. Typed input also reaches the same §5 rules. The table itself is trusted target data, loaded from a fixed root (`command_table.py:290-299`).

I used the threat model's severity scale. Each reproducer below was run through the public `nl_shell.gate.classify` on the patched tree at `$PDCA_TARGET`, using the bashwalker 0.2.0 venv the brief names.

## Findings

- NEEDS-HUMAN [impl] — **Medium** (it breaks the "What must hold" sentence at `.oss-scanner/threat_model.md:134-136`, "the gate rejects … pipes into sudo when sudo is a command the gate reads". No password leak is shown.) The location is `targets/ubuntu-26.04/commands.toml:209`: the `watch` row declares `terminal-stdin = "closed"`, and `rules.py:517` then hands the inner argv stdin `closed`. `_feed_rejection` (`rules.py:411-413`) skips `closed`, so the §5 pipe rule never fires for `sudo`, `su` or `doas` run through `watch -x`. **Input:** a model proposal (or typed line) that pipes into `watch -x <elevator>`. **What goes wrong:** procps `watch` does not touch its child's stdin, so the pipe reaches the inner `sudo`. I checked this on this host: `echo hello-from-pipe | watch -n0.5 -x sh -c 'cat >> wout2'` (under `script` for a tty) wrote `hello-from-pipe` into `wout2`. **Reproducers:** the proposal `printf x | watch -x sudo tee /etc/x` comes out `privileged`, `rejected=False`, but `printf x | timeout 5 sudo -s` is rejected with the feed reason. The proposals `printf x | watch -x doas tee /x` and `printf x | watch -x sudo.ws -v` are also not rejected. Typed `printf 'id\n' | watch -x sudo -s` is not rejected, which makes `sudo -s` read root commands from the pipe. **Fix (data):** set the `watch` row to `terminal-stdin = "inherit"`, then add `printf x | watch -x sudo tee /x` (proposal and typed, rejected with the feed reason) to the wrapper tests. Today `tests/test_gate_commands.py` only checks `watch` for the friendly cases at `:291` and `:323`.

- NEEDS-HUMAN [impl] — **Medium** (same "What must hold" sentence, `.oss-scanner/threat_model.md:134-136`, which this patch rewrote, together with spec §5 `docs/design/specs/policy-gate/v1.md:199`). The location is `targets/ubuntu-26.04/commands.toml:117-125` (the `env` row has `skip-assignments = true`) and `rules.py:333-334`, which skips an assignment word without checking its name. **Input:** a model proposal that sets `SUDO_PROMPT` or `SUDO_ASKPASS` through `env`'s argv rather than a shell assignment. **What goes wrong:** the inner `sudo` is a command the gate reads, yet the override is not rejected. With a foreign `SUDO_PROMPT`, passthrough cannot recognise the session's prompt (ADR-0015). **Reproducers (proposal and typed, all `privileged`, `rejected=False`):** `env SUDO_PROMPT=x sudo -v`, `env -i SUDO_PROMPT=x sudo -v`, `nice env SUDO_PROMPT=x sudo -v`, `env SUDO_ASKPASS=/x sudo true`. Spec row 23's shell form, `SUDO_PROMPT=x sudo true`, is rejected. **Fix:** do one of two things:
  - reject a skipped `SUDO_PROMPT=`/`SUDO_ASKPASS=` assignment word on `skip-assignments` rows (the row already carries `assignment-names = true`); or
  - if the human counts this as #206's protected-variable work, which the brief keeps out of scope, reword `threat_model.md:134-136` and spec §4.1 so they name `env SUDO_PROMPT=… sudo` as a #206 gap.

  Related, but not caused by this diff: `read SUDO_PROMPT <<<x`, `printf -v SUDO_PROMPT x` and `unset SUDO_PROMPT` are also not rejected. These are clearly #206's, and only the wording above needs to cover them.

- NEEDS-HUMAN [human] — **High on the scale** ("a privileged step is classed lower"), but it follows from a design call the brief made. The location is `rules.py:344-357` (an undescribed subcommand keeps the row's default) together with `rules.py:476-479` (decision A runs only when there is no row). **Input:** a model proposal. **What goes wrong:** the `git` row (`commands.toml:711-725`) describes only `clean`, `reset` and `push`. So `git bisect run …` and `git submodule foreach …`, which run their trailing words as a command, take the row default. Decision A, which would have caught a literal `sudo` operand, is switched off because `git` has a row. **Reproducers (proposal):** `git bisect run sudo -s`, `git bisect run sudo -i` and `git submodule foreach sudo -i` all come out `mutating`, "not allowlisted", `rejected=False`. The opaque peer `foo sudo -i` is `privileged` and rejected. `ssh -t localhost sudo -i` is the same shape (`ssh` row, `stop-at-operand`) and also comes out `mutating`. It only bites with a local sshd. The brief (class 2) accepts undescribed subcommands at the row default, and the spec's §4.1 gaps list only `git -c`/`--config-env`/`--exec-path`. A human should decide between two options:
  - run decision A over the unread words that follow an undescribed subcommand, or a fixed row; or
  - add these command-running subcommands to the recorded gaps.

## Checked, no finding

- The previous iterations' findings are closed:
  - `xargs -o sudo`, `xargs -a f sudo`, `xargs sudo true` and `busybox xargs sudo` are rejected as proposals.
  - `systemd-run bash` and `systemd-run -t bash` are `privileged` and rejected.
  - `echo x | ~/sudo -S true` is rejected. `echo x | ~/x -S true` stays `mutating`, which is the recorded path gap.
- The sudo family's rejecting options come in many spellings, and every one I tried was rejected for typed input: bundled (`-nS`, `-kS`, `-Su root`, `-iS`), long prefixes (`--st`, `--stdi`, `--askp`, `--pr x`, `--prompt=x`), and the same options under `sudo-rs`, `sudo.ws`, `sudoedit`, `env`, `nice` and nested `sudo env sudo`.
- §5 feeds into `sudo -v` were rejected for each of these: here-string, here-doc, `< /dev/stdin`, `0<&0`, `/dev/fd/0`, `/proc/self/fd/0`, and a brace group, subshell, `if`, `while`, `for`, `case` or function. The same holds through each of these wrappers: `env`, `nice`, `timeout`, `exec`, `command`, `builtin`, `busybox`, `nohup`, `stdbuf`, `setsid`, `time`, `flock`, `chroot`, `find -exec`.
- I tried about 80 wrapper grammars with `sudo -i` as the inner command (`env -u/-C/--chdir/-i/-0`, `nice -5/--5/-n -5/--adjustment`, `timeout -k/-s/--signal/--foreground`, `time -p/-f`, `stdbuf`, `setsid -w/--fork`, `flock -o/-w/-E/fd`, `exec -c/-l/-cla`, `command -p`, `watch -x/--exec`, `find -exec/-execdir/-ok/-okdir`, `screen`, `xterm -e`, `ptyxis --`, `busybox` applets). All are `privileged` and rejected as proposals.
- Text runners (`watch` without `-x`, `tmux new`, `x-terminal-emulator -e`, `flock -c`, `script -c`, `gdb --args/-ex`, `sg`, `at`) come out at least `destructive` with "runs code the gate cannot read". That is the recorded decision B (#205).
- The loader takes no environment or cwd input, refuses a resolved path outside `TARGETS_ROOT` (`command_table.py:293-295`) and fails closed through `GateFailure` (decision C). Wrapper nesting is bounded at depth 64 (`rules.py:456-457`).
- Low, not filed: in `sudo X=1 cmd`, the `sudo` row treats `X=1` as the inner command word, so the inner `cmd` is read through decision A rather than its own row. A proposal is still rejected by the elevation lookahead, and anything under `sudo` is already `privileged`.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] Validation — fitness-to-purpose — Decide whether the accepted over-raises and remaining gaps fit M0. Why it matters: typed `git log \
- [ ] `targets/ubuntu-26.04/commands.toml:101-102`: the `systemd-run` row has the `-d`/`-D` options backwards.
- [ ] `targets/ubuntu-26.04/commands.toml:104-114` and `src/nl_shell/gate/rules.py:344-357`: `machinectl shell` gets past the gate when an undeclared value option comes before the verb.
- [ ] `src/nl_shell/gate/rules.py:258,322,331`: should decision D reject unreadable option words in typed input?
- [ ] **Medium** (it breaks the "What must hold" sentence at `.oss-scanner/threat_model.md:134-136`, "the gate rejects … pipes into sudo when sudo is a command the gate reads". No password leak is shown.) The location is `targets/ubuntu-26.04/commands.toml:209`: the `watch` row declares `terminal-stdin = "closed"`, and `rules.py:517` then hands the inner argv stdin `closed`. `_feed_rejection` (`rules.py:411-413`) skips `closed`, so the §5 pipe rule never fires for `sudo`, `su` or `doas` run through `watch -x`. **Input:** a model proposal (or typed line) that pipes into `watch -x <elevator>`. **What goes wrong:** procps `watch` does not touch its child's stdin, so the pipe reaches the inner `sudo`. I checked this on this host: `echo hello-from-pipe | watch -n0.5 -x sh -c 'cat >> wout2'` (under `script` for a tty) wrote `hello-from-pipe` into `wout2`. **Reproducers:** the proposal `printf x | watch -x sudo tee /etc/x` comes out `privileged`, `rejected=False`, but `printf x | timeout 5 sudo -s` is rejected with the feed reason. The proposals `printf x | watch -x doas tee /x` and `printf x | watch -x sudo.ws -v` are also not rejected. Typed `printf 'id\n' | watch -x sudo -s` is not rejected, which makes `sudo -s` read root commands from the pipe. **Fix (data):** set the `watch` row to `terminal-stdin = "inherit"`, then add `printf x | watch -x sudo tee /x` (proposal and typed, rejected with the feed reason) to the wrapper tests. Today `tests/test_gate_commands.py` only checks `watch` for the friendly cases at `:291` and `:323`.
- [ ] **Medium** (same "What must hold" sentence, `.oss-scanner/threat_model.md:134-136`, which this patch rewrote, together with spec §5 `docs/design/specs/policy-gate/v1.md:199`). The location is `targets/ubuntu-26.04/commands.toml:117-125` (the `env` row has `skip-assignments = true`) and `rules.py:333-334`, which skips an assignment word without checking its name. **Input:** a model proposal that sets `SUDO_PROMPT` or `SUDO_ASKPASS` through `env`'s argv rather than a shell assignment. **What goes wrong:** the inner `sudo` is a command the gate reads, yet the override is not rejected. With a foreign `SUDO_PROMPT`, passthrough cannot recognise the session's prompt (ADR-0015). **Reproducers (proposal and typed, all `privileged`, `rejected=False`):** `env SUDO_PROMPT=x sudo -v`, `env -i SUDO_PROMPT=x sudo -v`, `nice env SUDO_PROMPT=x sudo -v`, `env SUDO_ASKPASS=/x sudo true`. Spec row 23's shell form, `SUDO_PROMPT=x sudo true`, is rejected. **Fix:** do one of two things:
- [ ] **High on the scale** ("a privileged step is classed lower"), but it follows from a design call the brief made. The location is `rules.py:344-357` (an undescribed subcommand keeps the row's default) together with `rules.py:476-479` (decision A runs only when there is no row). **Input:** a model proposal. **What goes wrong:** the `git` row (`commands.toml:711-725`) describes only `clean`, `reset` and `push`. So `git bisect run …` and `git submodule foreach …`, which run their trailing words as a command, take the row default. Decision A, which would have caught a literal `sudo` operand, is switched off because `git` has a row. **Reproducers (proposal):** `git bisect run sudo -s`, `git bisect run sudo -i` and `git submodule foreach sudo -i` all come out `mutating`, "not allowlisted", `rejected=False`. The opaque peer `foo sudo -i` is `privileged` and rejected. `ssh -t localhost sudo -i` is the same shape (`ssh` row, `stop-at-operand`) and also comes out `mutating`. It only bites with a local sshd. The brief (class 2) accepts undescribed subcommands at the row default, and the spec's §4.1 gaps list only `git -c`/`--config-env`/`--exec-path`. A human should decide between two options:
- [ ] external dependency: local-test-sockets — The full T3 runner needs permission to open and bind AF_INET loopback and AF_UNIX sockets. The sandbox denied both with EPERM on the patched tree and on the reverted baseline, blocking end-to-end Reader and Teacher suite evidence (base `tests/test_reader.py:291`, `tests/test_teacher_client.py:153-162`).
- [ ] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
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
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Fix three root-shell bypasses found in a command the gate reads as argv (all reproduced at sign-off on the attempt-8 patch). Keep everything else as it is: 1. systemd-run: `-d` is `--same-dir`, a flag with no value. There is no `-D`, and `--working-directory` has no short form. The row (commands.toml:101-102) declares `-d` as value-taking, so `systemd-run -t -d bash` (also `systemd-run -d bash` / `-d python3` / `-t -d sh`) comes out privileged and not rejected. Check every short option against `systemd-run --help`. Add these cases to test_systemd_run_system_manager_is_elevation. 2. machinectl: options that are not declared before the verb (`-E/--setenv`, `--uid`, `-s`, `-n`, `-o`, `-P`, `--kill-whom`, `--max-addresses`) eat the verb. So `machinectl -E X=1 shell` / `--setenv X=1 shell` / `--uid 0 shell` / `--max-addresses 1 shell` come out destructive and not rejected. Declare these options with their values. In a row whose subcommands elevate, an unknown option before the subcommand should assume the worst subcommand (privileged, and a proposal is rejected). 3. watch: the row declares `terminal-stdin = "closed"`, but procps `watch` passes stdin through to its child. So `printf x | watch -x sudo tee /etc/x` (and `watch -x doas`/`sudo.ws`, and typed `printf 'id\n' | watch -x sudo -s`) is not rejected. Set the row to `inherit`. Add wrapper tests for proposal and typed input, both rejected with the feed reason. The scope-level questions the reviewers raised (env SUDO_PROMPT= through env's argv; git bisect run / submodule foreach; decision D on unreadable option words in typed input; docker/lxd group elevation) were not ruled at this sign-off. They will be decided at the next sign-off and are not part of this round's fix.
- By / date: Eduard Ralph / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
