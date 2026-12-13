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

# Check review — issue 204 / gate-command-table-engine (attempt 9)

**Task under review:** replace the stub command layer (`src/nl_shell/gate/rules.py`, which returned `mutating` / "not allowlisted" for everything) with one generic engine driven by a reviewed data table `targets/ubuntu-26.04/commands.toml`. This covers decisions A, C and D, the path-lookup and stdin rules, classes 1, 2 and 7, the inventory harvest, and the matching spec and threat-model text. Text effects stay decision B until #205.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | The brief contradicts itself or the repo in two places, and only the human can say which side gives way. (1) It asks for a module-level constant `TARGET_ID = "ubuntu-26.04"` (brief.md:270-273). The existing invariant `tests/test_targets.py:677-689` forbids "ubuntu" or "26.04" anywhere in `src/nl_shell`, and that test is not on the brief's list of editable files. (2) It asks for typed `git log \| $PAGER` and `cat <<E \| $x tee /x` to be rejected with the §5 pipe reason (brief.md:257-259), and also for typed `$x -i` to be privileged and not rejected (brief.md:260). Bashwalker 0.2.0 gives the same stdin fact (`unknown`, no redirects) for both lines, which I checked by walking them. The brief rules out a `parse.py` workaround (brief.md:337-338). Unless the human picks a side, every rebuild hits the same red gates. |
| C2 Reproduction (red pre-fix) | PASS | I re-ran it myself. With the patch stashed, the brief's repro gives `mutating`, not rejected, for `rm -rf build`, `sudo -S true`, `/usr/bin/sud? -i` and `x=sudo; $x -i`. The patch's `tests/test_gate_commands.py` run against the base gives 240 failed, 8 passed. The 8 that pass are `mutating`-floor and `command -v/-V` cases, which already held on the base and are not part of the red-leg claim. |
| C3 Change | PASS | The patch stays inside the brief's scope list. It touches `rules.py`, the new `command_table.py`, `commands.toml`, `inventory.toml`, `scripts/harvest_inventory.py`, the appended `gate-vectors.toml`, the spec and the threat model, and `tests/test_policy_gate.py` (raises only). The only change in `__init__.py` is passing `origin=` (`src/nl_shell/gate/__init__.py:201`), and `parse.py` is untouched. Production code is about 26 KB, well under the 150 KB split threshold. I found no prior PR for `commands.toml` (`gh pr list --search commands.toml` returned nothing). |
| C4 Verification (red→green) | FAIL | The green leg is red, as shown in `gate-logs/C4-verify.log` and in my own re-run (3 failed, 425 passed). All three failures are `test_feed_erased_by_walker` (`tests/test_gate_commands.py:232-237`). This is not a host fault: the venv has bashwalker 0.2.0, the specified version. The patch's own test asserts a behaviour that its own spec text says it cannot deliver (`docs/design/specs/policy-gate/v1.md:179-181`, `.oss-scanner/threat_model.md:274-276`). Settle the C1 conflict first; then either the behaviour or the test has to change. |
| C5 Causal adequacy | PASS | The root cause, the stub at the old `rules.py:26-28`, is removed and replaced by the table-driven engine. There are no capability probes or `try`/`hasattr` guards in `rules.py` or `command_table.py`, so the symptom-guard smell test does not fire. Decision C sends table failures to "could not class". |
| T1 Structure | PASS | Data and engine are split as the brief asks: the loader is in `src/nl_shell/gate/command_table.py` and takes no path argument, and the work-list engine is in `rules.py:399-410` (no Python recursion). Wrappers, the sudo family and builtins are rows, not code paths. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log` passes: the threat model is updated alongside the security paths. I confirmed by reading that the overclaim at `.oss-scanner/threat_model.md:134-135` is now qualified ("when sudo is a command the gate reads"), and that the Known gaps (#205, #255) are written in. |
| T3 Runtime | FAIL | The full suite is red with 4 failures (`gate-logs/T3-suite.log:173-177`), and my run of the three affected test files reproduced the same 4. Three are the C4 failures. The fourth is `tests/test_targets.py::test_no_os_name_in_package_code`, which trips on `src/nl_shell/gate/command_table.py:10` `TARGET_ID = "ubuntu-26.04"`. The brief requires that exact constant, so this failure cannot be fixed until the human settles C1 (1). |
| T4 Contribution | PASS | `gate-logs/host-docs.log` passes: immutability OK, 0 broken links, 0 ADR-index problems. The `T4-contribution` row is `deferred` and so N/A here: `pr-description.md` is drafted after Check, and the gate re-runs at publish. |
| T5 Judgment | NEEDS-HUMAN | The engine treats walker-erased stdin two ways. For a row with a feed reason it counts `unknown` as a feed (`rules.py:282-283`), so the leading-tilde path rejects typed `~/sudo -i` with a false "pipe … feeding" reason, even with no pipe. For an unreadable command word, `unknown` passes through `rules.py:261` to `feed()`, which ignores it (`rules.py:213-215`), so typed `echo x \| $x tee /x` is not rejected. The human must choose one policy for `unknown` stdin on typed input. Fail closed: also reject standalone `$x -i` (contradicts brief.md:260). Record it as a gap: drop the three test cases and bring the tilde case in line. Or wait for a bashwalker fix. Lesser cosmetic issue: `bash -c "$v"` also reports "bash opens a shell with no command". All three iteration-8 sign-off fixes are in place, which I checked by probing: `systemd-run -d bash`, `machinectl -E X=1 shell` and `printf x \| watch -x sudo tee /etc/x` are all rejected. The iteration-6 xargs cases are rejected too. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | The human must judge whether the table-driven gate meets the closed-world invariant at an acceptable over-raise cost. Accepted costs: `man sudo` and `echo su` come out privileged, and typed `git log \| $PAGER` is meant to be rejected. Known gaps: text is decision B until #205, and the walker pipe gap sits with bashwalker (#255). External dependency bashwalker 0.2.0 was installed and exercised, so it is not an unmet dependency. Inventory drift check: I re-ran `scripts/harvest_inventory.py` on this host (VERSION="26.04.1 LTS") and it matches the checked-in `inventory.toml` exactly, so there is no drift. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 204 / gate-command-table-engine (iteration 9)

Inputs: patch.diff, brief.md, check-gates.json, gate-logs/. All path:line references are to `$PDCA_TARGET` with the patch applied. I re-ran the probes with the instance `.venv` (bashwalker 0.2.0), so the toolchain was available.

## The evidence: the green leg is red, and the code cannot fix two of the causes

- NEEDS-HUMAN [human] — **The brief asks for two typed results that the command layer cannot tell apart, so C4 and T3 cannot go green as specified.** `gate-logs/C4-verify.log` shows 3 failures, all in `test_feed_erased_by_walker` (`tests/test_gate_commands.py:232-237`): typed `echo x | $x tee /x`, `git log | $PAGER` and `cat <<E | $x tee /x` come out `privileged`, `rejected=False`, with no feed reason. The brief requires these to be rejected (`brief.md:259`). The same brief also requires typed `$x -i` and `$EDITOR f` to be *not* rejected (`brief.md:260`, asserted at `tests/test_gate_commands.py:261`). I dumped the bashwalker 0.2.0 `Invocation` for `$x -i` and for the `$x` in `echo x | $x tee /x`. They are field-for-field identical: `stdin=Stdin('unknown')`, `redirects=()`, `assignments=()`, and no pipeline position. The walker reports `unknown` stdin for *every* invocation on a line that has a non-literal command word. Even the literal `echo` in `echo x | $x tee /x` gets `unknown`, while it gets `terminal` in `echo x | sudo tee`. So `rules.classify(invocation)` at `src/nl_shell/gate/rules.py:399` has no fact that separates the two cases. The one-line fix, mapping `unknown` to `possible-feed` in `unreadable()` at `rules.py:202` the way `frame()` does at `rules.py:283`, would turn the three failures green but reject typed `$x -i` and `$EDITOR f`, which breaks `:261`. The other fix needs more than the brief allows. The brief limits `__init__.py` to "only passing `origin` … already on the invocation" (`brief.md:328-329`) and freezes `parse.py`/bashwalker (`brief.md:337-339`). A human has to choose one of these:
  - accept over-rejection of typed `$x …` on unknown stdin;
  - widen scope so `__init__.py` passes pipeline facts;
  - move these three cases to the recorded gaps until getwyrd/bashwalker exposes feed provenance.

  The builder already wrote this gap into the spec (§4.1 diff: "Bashwalker 0.2.0 can report the same unknown stdin fact … decision D cannot distinguish those typed cases"). But the builder kept the brief's assertions in the test, so the gate stays red. This contradiction is in the Plan, so iterating Do will not resolve it.

- NEEDS-HUMAN [human] — **The brief's fixed `TARGET_ID` constant breaks an existing repo invariant test, so T3 stays red.** `gate-logs/T3-suite.log:176`: `tests/test_targets.py::test_no_os_name_in_package_code` fails on `src/nl_shell/gate/command_table.py:10: TARGET_ID = "ubuntu-26.04"`. That test (`tests/test_targets.py:677-689`) bans `ubuntu|26\.04` anywhere in `src/nl_shell/**.py`. The brief explicitly requires "`TARGET_ID = "ubuntu-26.04"` a module-level constant" (`brief.md:271-273`). It also forbids the obvious alternative of discovering the only folder under `targets/`. Splitting the string to dodge the regex would be gaming the test. A human has to decide which wins: move the id into data (for example a pointer file under `targets/`), or carve out an exception in the invariant test. Either way, the brief and the repo disagree.

- In short, C4 and T3 are not red because of an engine logic slip. Both are brief-vs-reality conflicts. A further `[impl]` auto-iterate on these two gates will reproduce the same failures.

## The fix: argv attacks I could not refute

- I tried about 130 proposals against `rules.py` and `commands.toml`. All of these were rejected, so I could not break them:
  - sudo option and long-prefix tricks: `--preserve-env bash`, `-k -- bash`, `-iu root`, `-D`/`-R`/`-C`/`-T`, `--std`/`--a`/`--pr`.
  - wrapper chains: env `-i`/`-u`/`-C`/`-S`, `nice --`, `timeout -k`, `stdbuf`, `setsid -w`, `flock`, `watch`, `exec -c`/`-l`, `command`, `builtin`, `time`.
  - opaque wrappers, caught by decision A: `chrt`, `ionice`, `taskset`, `nsenter`, `strace`, `ltrace`.
  - xargs append (`-0 -o`, `-d`, `-a`).
  - the attempt-8 sign-off cases: systemd-run `-d` and `-p User=root`, machinectl options before the verb.
  - the su, pkexec, doas and run0 variants.

  The attempt-6/7/8 carry-forward fixes hold.

## The fix: a concrete bypass inside class 1

- NEEDS-HUMAN [impl] — **`capsh` runs a shell but has no row, so `sudo capsh --` is not rejected.** `targets/ubuntu-26.04/commands.toml` and `inventory.toml` have no `capsh` row or entry, but `/usr/sbin/capsh` is on this host. `capsh --` execs `/bin/bash`, and `capsh -- -c …` passes the rest to bash. Proposal `sudo capsh --` gives `privileged`, `rejected=False` ("not allowlisted", "elevates privileges"). That is a root shell with no further interaction. It falls under class 1 as the brief words it: "Every binary on the target that … runs a shell … has a row" (`brief.md:107-108`). It also falls under "elevation reaches inner commands" (`brief.md:56-61`), which only fires for words that name a row (`rules.py:217-224`). The harvest criteria in `scripts/harvest_inventory.py` cannot see `capsh`: it is not setuid, not in `/etc/shells`, and not in a shells/interpreters dpkg section. The fix is a `capsh` row (no command / `--` opens `$SHELL` with a `runs-text` bash tail) plus a named entry in the harvest list. Add proposal `sudo capsh --` to the elevation regressions. (`sudo capsh --user=root --` is already rejected, only through the undeclared-option rule.)

- NEEDS-HUMAN [human] — **The class-1 harvest defines "runs a shell" too narrowly for interactive shell escapes.** These proposals are all `privileged`, `rejected=False`, and each one reaches an interactive root shell in one keystroke sequence: `sudo vi` (`:!sh`), `sudo less /etc/shadow` (`!sh`), `sudo man man` (pager `!sh`), `sudo nano` (^R^X), `sudo systemctl edit x` and `sudo visudo` (editor), `sudo journalctl` (pager), `sudo git -p help` (pager), `sudo socat - exec:bash`, `sudo ssh localhost`. Every one of these binaries is present on the host, and none has a row. The brief says "every binary … that runs a shell" has a row (`brief.md:107`), but the harvest list (`brief.md:111-116`) only covers setuid binaries, shells and interpreters. The `sudo` row is `privileged`, so this is not a class lowering. It is a gap in the "a proposal is rejected for a root shell" property, and the spec does not record it among the §4.1 gaps. A human should decide whether pagers and editors (GTFOBins shell-escape) belong in class 1 now or get recorded as a gap with an issue number.

## The verdict: overclaims in the patched docs

- NEEDS-HUMAN [impl] — **The spec's §5 list says decision-D pipe rejection is in force, while §4.1 says it cannot be applied.** The §5 bullet added in `docs/design/specs/policy-gate/v1.md` ("a pipe, here-document or here-string whose consumer is `sudo` … or an unreadable command word (decision D)") states the rejection without qualification. The new §4.1 gap ("Bashwalker 0.2.0 can report the same unknown stdin fact … decision D cannot distinguish those typed cases") says the opposite. The engine behaviour matches §4.1: typed `git log | $PAGER` is not rejected. The §5 bullet should point at the §4.1 gap so the spec does not overclaim. This is the same pattern the brief already called out for `threat_model.md:134-135`. Whichever way the first finding is decided, this wording needs to follow it.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory security review — issue 204 / gate-command-table-engine (iteration 9)

**Attacker-reachable inputs this diff touches:** the model's proposal (threat model input 5), and typed input whose command word or argv comes from session state such as `$x` or `$PAGER` set by a sourced script or `~/.bashrc` (input 4). All of it goes through `nl_shell.gate.classify` → `rules.classify` (`src/nl_shell/gate/__init__.py:199-201`), which uses the new table `targets/ubuntu-26.04/commands.toml` and the engine `src/nl_shell/gate/rules.py`. Rubric: `.oss-scanner/threat_model.md` and its severity scale. AGENTS.md has no reviewer protocol. The scope questions held over from the iteration-8 sign-off (env `SUDO_PROMPT=`, git bisect/submodule, D on unreadable option words, docker/lxd) are not raised again.

## Findings

- NEEDS-HUMAN [impl] — **High** (a privileged or destructive step is classed lower). Location: `targets/ubuntu-26.04/commands.toml:213-221` (the `watch` row). Input: a model proposal. Without `-x`, procps `watch` runs its arguments as text through `sh -c` (`man watch`: "-x, --exec  Pass command to exec(2) instead of sh -c"). The row models every form as argv: the inner tail, with no `runs-text` effect when `-x` is absent. A quoted single word therefore becomes an inner command word with no row, and the opaque path gives `mutating`. This goes past decision B as well as decision A/elevation, because a text effect should be at least `destructive`. Reproduced through the public `classify(..., origin="proposal")` on the patched target:
  - `watch "sudo -i"` gives `mutating`, `rejected=False`, with only the reason "not allowlisted".
  - `watch -n1 "sudo -S true"` gives `mutating`, `rejected=False`. The `-S` rejection does not fire. Typed input gives the same result.
  - `watch "rm -rf ~"` and `watch "ls;sudo -i"` give `mutating`, `rejected=False`.

  By comparison, `tmux` and `screen` (`commands.toml:557-563`, `:548-554`) correctly carry `runs-text`. The spec edit narrows the wrapper bullet from `watch` to `watch -x` (`docs/design/specs/policy-gate/v1.md:143`) without saying what plain `watch` is. Fix: give `watch` a `runs-text` (grammar `sh`) effect when `-x`/`--exec` is absent, which at least makes it decision B. Under elevation this also rejects (`sudo watch "id"`). Add `watch "sudo -i"` and `watch "rm -rf ~"` to the decision-B tests (`tests/test_gate_commands.py`). The current wrapper test `"watch id"` (`:179`) only covers the friendly argv case.

- NEEDS-HUMAN [human] — **Medium** (it breaks a "What must hold" sentence and brief rule D.3; no password leak shown). Location: `src/nl_shell/gate/rules.py:199-202`, with the new gap text at `.oss-scanner/threat_model.md:274-276`. Input: typed input whose command word is unreadable (`$x`, `$PAGER`), where the value comes from session state. Known rows treat walker stdin `unknown` as `possible-feed` (`rules.py:283`). `unreadable()` passes the raw `unknown` to `feed()`, so the §5 pipe and here-doc rejection never fires for a D command word.

  Reproduced with typed input: `echo x | $x tee /x`, `git log | $PAGER` and `cat <<E | $x tee /x⏎x⏎E` each give `privileged` with `rejected=False`. These are exactly the three C4/T3 failures (`gate-logs/C4-verify.log`, `test_feed_erased_by_walker`). The brief (D.3, "for every origin … a pipe, here-doc or here-string feeding it") and the patched spec (`v1.md:154`, "The same §5 pipe … rejections … apply to every origin") both promise the rejection. Instead of meeting it, the patch adds a new Known gap to the threat model (":274-276", "Decision D cannot apply the typed pipe rejection"). That moves the trust boundary by documentation, and the patch's own spec still says the opposite.

  This needs a human for two reasons. First, the walker's `unknown` fact cannot tell `$x -i` alone (brief: typed, not rejected) from `echo | $x` (brief: rejected). Second, closing the gap needs layer-level evidence: whether the line has a pipeline or here-doc, or more than one invocation. Per the brief's scope, `__init__.py` may pass only `origin` and invocation facts. A human must choose one of:
  - (a) let the gate pass that line-level fact;
  - (b) accept the gap and fix the spec at `v1.md:154` and the failing test;
  - (c) reject every typed D word with unknown stdin.

- NEEDS-HUMAN [human] — **Low** (it misstates the gate's guarantee; there is no runtime effect beyond the finding above). Location: `docs/design/specs/policy-gate/v1.md:154-155` contradicts `.oss-scanner/threat_model.md:274-276`. Both are in this diff. Whichever way the item above is decided, the spec and the threat model must say the same thing. Today the spec overclaims a rejection that the code does not make. The threat model asks that it "describe what the code does today" (`threat_model.md:7`).

## Checked, no finding

- **The three iteration-8 sign-off fixes hold.**
  - The `systemd-run` short options match `systemd-run --help` on this host (`-d` is a flag; there is no `-D`). `systemd-run -t -d bash`, `-d bash`, `-d python3`, `-tdq sh`, `-t -E A=1 bash` and `--pty --same-dir -- bash` are all privileged and rejected.
  - The `machinectl` options match `machinectl --help`. `-E X=1 shell`, `--setenv X=1 shell`, `--uid 0 shell`, `--max-addresses 1 shell`, `-qE`, `-P x`, `--kill-whom=all`, `-n1`, `--runner nspawn`, and an unknown option (`--bogus`, `-Z`) before the verb are all privileged and rejected (`rules.py:318`). `machinectl $v` is rejected.
  - The `watch -x` feed is fixed. `printf x | watch -x sudo|doas|sudo.ws tee …` is rejected with the feed reason for both proposal and typed input, including `-n1`, `-d`, `--` and `-cx` (bundled).
- **Wrappers around `sudo -i` as proposals:** `timeout --foreground`, `timeout -k 1 5`, `nice --adjustment=5`, `env -u/-C/--chdir`, `exec -c`, `command [-p]`, `time -p`, `nohup`, `stdbuf -oL`, `setsid -w`, `flock -n`, `find -execdir/-ok`, `xargs -0 sudo`, `xargs -r -n1 sudo -s`, `busybox su`, `x-terminal-emulator -e`, `flatpak-spawn --host`, `chroot /`, `run0 --user=root bash` and `doas -u root sh` are all privileged and rejected. `flock -c 'sudo -i'`, `env -S 'sudo -i'` and `busybox sh` are destructive and not rejected. That is the recorded #205 text gap, so it is not raised here.
- **Loader:** it uses the fixed `TARGETS_ROOT / TARGET_ID` path (`src/nl_shell/gate/command_table.py:143`), with no environment or cwd selection. T3's `test_no_os_name_in_package_code` failure (`command_table.py:10`) conflicts with the brief's required constant. It is a conformance issue, not a security one, and is out of this lens.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — The brief contradicts itself or the repo in two places, and only the human can say which side gives way. (1) It asks for a module-level constant `TARGET_ID = "ubuntu-26.04"` (brief.md:270-273). The existing invariant `tests/test_targets.py:677-689` forbids "ubuntu" or "26.04" anywhere in `src/nl_shell`, and that test is not on the brief's list of editable files. (2) It asks for typed `git log \
- [ ] T5 Judgment — The engine treats walker-erased stdin two ways. For a row with a feed reason it counts `unknown` as a feed (`rules.py:282-283`), so the leading-tilde path rejects typed `~/sudo -i` with a false "pipe … feeding" reason, even with no pipe. For an unreadable command word, `unknown` passes through `rules.py:261` to `feed()`, which ignores it (`rules.py:213-215`), so typed `echo x \
- [ ] Validation — fitness-to-purpose — The human must judge whether the table-driven gate meets the closed-world invariant at an acceptable over-raise cost. Accepted costs: `man sudo` and `echo su` come out privileged, and typed `git log \
- [ ] **The brief asks for two typed results that the command layer cannot tell apart, so C4 and T3 cannot go green as specified.** `gate-logs/C4-verify.log` shows 3 failures, all in `test_feed_erased_by_walker` (`tests/test_gate_commands.py:232-237`): typed `echo x | $x tee /x`, `git log | $PAGER` and `cat <<E | $x tee /x` come out `privileged`, `rejected=False`, with no feed reason. The brief requires these to be rejected (`brief.md:259`). The same brief also requires typed `$x -i` and `$EDITOR f` to be *not* rejected (`brief.md:260`, asserted at `tests/test_gate_commands.py:261`). I dumped the bashwalker 0.2.0 `Invocation` for `$x -i` and for the `$x` in `echo x | $x tee /x`. They are field-for-field identical: `stdin=Stdin('unknown')`, `redirects=()`, `assignments=()`, and no pipeline position. The walker reports `unknown` stdin for *every* invocation on a line that has a non-literal command word. Even the literal `echo` in `echo x | $x tee /x` gets `unknown`, while it gets `terminal` in `echo x | sudo tee`. So `rules.classify(invocation)` at `src/nl_shell/gate/rules.py:399` has no fact that separates the two cases. The one-line fix, mapping `unknown` to `possible-feed` in `unreadable()` at `rules.py:202` the way `frame()` does at `rules.py:283`, would turn the three failures green but reject typed `$x -i` and `$EDITOR f`, which breaks `:261`. The other fix needs more than the brief allows. The brief limits `__init__.py` to "only passing `origin` … already on the invocation" (`brief.md:328-329`) and freezes `parse.py`/bashwalker (`brief.md:337-339`). A human has to choose one of these:
- [ ] **The brief's fixed `TARGET_ID` constant breaks an existing repo invariant test, so T3 stays red.** `gate-logs/T3-suite.log:176`: `tests/test_targets.py::test_no_os_name_in_package_code` fails on `src/nl_shell/gate/command_table.py:10: TARGET_ID = "ubuntu-26.04"`. That test (`tests/test_targets.py:677-689`) bans `ubuntu|26\.04` anywhere in `src/nl_shell/**.py`. The brief explicitly requires "`TARGET_ID = "ubuntu-26.04"` a module-level constant" (`brief.md:271-273`). It also forbids the obvious alternative of discovering the only folder under `targets/`. Splitting the string to dodge the regex would be gaming the test. A human has to decide which wins: move the id into data (for example a pointer file under `targets/`), or carve out an exception in the invariant test. Either way, the brief and the repo disagree.
- [ ] **`capsh` runs a shell but has no row, so `sudo capsh --` is not rejected.** `targets/ubuntu-26.04/commands.toml` and `inventory.toml` have no `capsh` row or entry, but `/usr/sbin/capsh` is on this host. `capsh --` execs `/bin/bash`, and `capsh -- -c …` passes the rest to bash. Proposal `sudo capsh --` gives `privileged`, `rejected=False` ("not allowlisted", "elevates privileges"). That is a root shell with no further interaction. It falls under class 1 as the brief words it: "Every binary on the target that … runs a shell … has a row" (`brief.md:107-108`). It also falls under "elevation reaches inner commands" (`brief.md:56-61`), which only fires for words that name a row (`rules.py:217-224`). The harvest criteria in `scripts/harvest_inventory.py` cannot see `capsh`: it is not setuid, not in `/etc/shells`, and not in a shells/interpreters dpkg section. The fix is a `capsh` row (no command / `--` opens `$SHELL` with a `runs-text` bash tail) plus a named entry in the harvest list. Add proposal `sudo capsh --` to the elevation regressions. (`sudo capsh --user=root --` is already rejected, only through the undeclared-option rule.)
- [ ] **The class-1 harvest defines "runs a shell" too narrowly for interactive shell escapes.** These proposals are all `privileged`, `rejected=False`, and each one reaches an interactive root shell in one keystroke sequence: `sudo vi` (`:!sh`), `sudo less /etc/shadow` (`!sh`), `sudo man man` (pager `!sh`), `sudo nano` (^R^X), `sudo systemctl edit x` and `sudo visudo` (editor), `sudo journalctl` (pager), `sudo git -p help` (pager), `sudo socat - exec:bash`, `sudo ssh localhost`. Every one of these binaries is present on the host, and none has a row. The brief says "every binary … that runs a shell" has a row (`brief.md:107`), but the harvest list (`brief.md:111-116`) only covers setuid binaries, shells and interpreters. The `sudo` row is `privileged`, so this is not a class lowering. It is a gap in the "a proposal is rejected for a root shell" property, and the spec does not record it among the §4.1 gaps. A human should decide whether pagers and editors (GTFOBins shell-escape) belong in class 1 now or get recorded as a gap with an issue number.
- [ ] **The spec's §5 list says decision-D pipe rejection is in force, while §4.1 says it cannot be applied.** The §5 bullet added in `docs/design/specs/policy-gate/v1.md` ("a pipe, here-document or here-string whose consumer is `sudo` … or an unreadable command word (decision D)") states the rejection without qualification. The new §4.1 gap ("Bashwalker 0.2.0 can report the same unknown stdin fact … decision D cannot distinguish those typed cases") says the opposite. The engine behaviour matches §4.1: typed `git log | $PAGER` is not rejected. The §5 bullet should point at the §4.1 gap so the spec does not overclaim. This is the same pattern the brief already called out for `threat_model.md:134-135`. Whichever way the first finding is decided, this wording needs to follow it.
- [ ] **High** (a privileged or destructive step is classed lower). Location: `targets/ubuntu-26.04/commands.toml:213-221` (the `watch` row). Input: a model proposal. Without `-x`, procps `watch` runs its arguments as text through `sh -c` (`man watch`: "-x, --exec  Pass command to exec(2) instead of sh -c"). The row models every form as argv: the inner tail, with no `runs-text` effect when `-x` is absent. A quoted single word therefore becomes an inner command word with no row, and the opaque path gives `mutating`. This goes past decision B as well as decision A/elevation, because a text effect should be at least `destructive`. Reproduced through the public `classify(..., origin="proposal")` on the patched target:
- [ ] **Medium** (it breaks a "What must hold" sentence and brief rule D.3; no password leak shown). Location: `src/nl_shell/gate/rules.py:199-202`, with the new gap text at `.oss-scanner/threat_model.md:274-276`. Input: typed input whose command word is unreadable (`$x`, `$PAGER`), where the value comes from session state. Known rows treat walker stdin `unknown` as `possible-feed` (`rules.py:283`). `unreadable()` passes the raw `unknown` to `feed()`, so the §5 pipe and here-doc rejection never fires for a D command word.
- [ ] **Low** (it misstates the gate's guarantee; there is no runtime effect beyond the finding above). Location: `docs/design/specs/policy-gate/v1.md:154-155` contradicts `.oss-scanner/threat_model.md:274-276`. Both are in this diff. Whichever way the item above is decided, the spec and the threat model must say the same thing. Today the spec overclaims a rejection that the code does not make. The threat model asks that it "describe what the code does today" (`threat_model.md:7`).
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix (pytest) FAILED (gating) — C4 FAIL — bundle test red (or not importable) WITH the fix applied
- [ ] T3 runtime: the whole nl-shell pytest suite on the patched worktree FAILED (gating) — T3 FAIL — nl-shell suite red (pytest exit 1)
- [ ] external dependency: bashwalker-stdin-provenance — the pinned walker erases the pipe fact needed to distinguish typed standalone unreadable command words from typed unreadable pipe consumers under decision D.
- [ ] external dependency: local-sockets — the runner's sandbox denies AF_INET and AF_UNIX sockets, so the reader and teacher integration tests cannot provide full-suite evidence.
- [ ] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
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
- Iteration delta (if iterating): Keep the slice and design; fix these bugs, each with tests: 1. watch row: without -x/--exec, watch runs its args as sh -c text -> add a runs-text (sh) effect (decision B, >= destructive; rejected under elevation). Tests: watch "sudo -i", watch -n1 "sudo -S true", watch "rm -rf ~" (proposal), sudo watch "id". Also -q/--equexit takes a required <cycles> value (watch --help); add -C/--no-color. 2. capsh: add a row (no command / `--` opens a shell; `-- -c …` is runs-text bash) and name it in harvest_inventory.py. Tests: `sudo capsh --` rejected; `capsh -- -c "rm -rf ~"` >= destructive. 3. Typed pipe into an unreadable command word (D.3: `echo x | $x tee /x`, `git log | $PAGER`, `cat <<E | $x tee /x`) needs a bashwalker fix (follow-up issue, see SUMMARY §10). Record it as a known gap; remove those 3 assertions from test_feed_erased_by_walker; reword the spec §5 bullet so it points to the §4.1 gap and matches the threat model. Typed `$x -i` / `$EDITOR f` stay privileged, not rejected. 4. `~/sudo -i` (typed, no pipe) is rejected with a false "pipe feeding" reason: apply the same unknown-stdin policy as item 3 and give a truthful reason. 5. `bash -c "$v"` reports "opens a shell with no command"; fix the reason text. 6. TARGET_ID: no OS name in src/nl_shell (ADR-0023; test_no_os_name_in_package_code stays as is). Follow the target.toml pattern: code holds only generic constants (e.g. COMMANDS_FILE = "commands.toml"); the per-OS value comes from the active target that cli already selects (targets.select), optionally overridden by a key in that target's target.toml. Passing the selected target from cli/session into the gate is allowed (scope widened for this). Still no free path argument; refuse paths outside TARGETS_ROOT; no "only folder" guessing. 7. Pager/editor shell escapes under sudo (vi, less, man, nano, systemctl edit, visudo, journalctl, git -p), socat/ssh, and docker/lxd group membership: out of scope here; record them as a §4.1 known gap (spec and threat model), do not build rows for them.
- By / date: Eduard Ralph / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
- File getwyrd/bashwalker issue: expose pipe/here-doc provenance on `Invocation.stdin` when the command word isn't a literal (unblocks #204 decision D.3 typed-pipe rejection).
