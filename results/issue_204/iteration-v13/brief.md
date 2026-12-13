# Brief — issue 204 / gate-command-table-engine

> The Plan artifact (docs 02 §PLAN). Human-authored. Do reads ONLY this file.
> Re-plan v5 (2026-12-10). The five earlier attempts are in `iteration-v1/` … `iteration-v5/`.
> Where this brief and the #204 tracker body differ, **this brief governs**.

- **Slug:** gate-command-table-engine
- **Kind:** enhancement
- **Defect:** On `main` (`ebac952`) the gate's command layer is a stub:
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
- **Success criterion:** `tests/test_gate_commands.py` passes. Every case goes through the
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
- **Falsifiability:** Plain pytest on this host (Ubuntu 26.04.1, bash 5.3.9, the instance
  `.venv` with bashwalker 0.2.0). C4 (`engine/scripts/run-verify.sh`) reverts `src/`,
  `targets/`, `scripts/` and keeps the test, which restores the stub at `rules.py:26-28`
  and removes `commands.toml`/`inventory.toml`. On `main` at Plan, `rm -rf build`,
  `sudo -S true`, `/usr/bin/sud? -i`, `x=sudo; $x -i` all come out `mutating`, not
  rejected, as proposals, so every non-gap group goes red. Read the inventory and table
  inside test functions; import `nl_shell.gate` and any new loader module inside test
  functions (a module-level import of a new API makes the red leg UNVERIFIABLE,
  `run-verify.sh:194-198`).
- **Invariant to restore:** Meaning is closed-world. A command gets a meaning only from
  reviewed data. An unknown command, an undeclared option, or a command word the gate cannot
  read is never silently below the worst meaning it could have at run time. ADR-0013,
  ADR-0015, ADR-0029; `policy-gate/v1` §1 step 4, §2, §4–§5, Versioning (`v1.md:248-254`);
  threat model "What must hold" (`.oss-scanner/threat_model.md:121`).
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Depends on:** 280
- **Ordering note:** Builds on #280 (bashwalker 0.2.0: `Word.parts` for the leading-tilde
  exception, `coproc` untrusted). #190, #192, #198, #205 and #206 depend on this. #205 and
  #206 are on hold for getwyrd/bashwalker#91 and #90 (milestone 0.2.1).
- **Surfaces:** data
- **Difficulty:** high
- **Size:** Not split (human's decision, 2026-12-10: split only if production code passes
  150 KB). Attempts 1–5 added 63–89 KB of `src/` + `scripts/`; the rest was table data
  (~80 KB) and tests. Without parser workarounds and the text scan, expect less. If the
  driver's size backstop flags the patch, that is expected; the human accepts it at
  sign-off.
- **Scope:** In scope: `src/nl_shell/gate/rules.py` (engine, replacing the stub; decision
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
- **Repro instruction:** In `/home/eddie/development/nl-shell/nl-shell` on `main`:
  `PYTHONPATH=src /home/eddie/development/nl-shell/nl-shell-pdca/.venv/bin/python3 -c 'from nl_shell.gate import classify; [print(c, classify(c, origin="proposal")) for c in ["rm -rf build", "sudo -S true", "/usr/bin/sud? -i", "x=sudo; $x -i"]]'`
  gives `mutating`, not rejected, for all four.
- **External dependencies:** `tree-sitter-bash` `bashwalker-0.2.0`
- **Test file:** tests/test_gate_commands.py
- **Milestone / ADRs:** M0 — REPL prototype. ADR-0013, ADR-0015, ADR-0023, ADR-0029.
- **Citations expected:** path:line on `main` (with #280 applied) for every change. Loader
  peer: `src/nl_shell/targets.py:145-170`. Decision C peer:
  `src/nl_shell/gate/__init__.py:143-157`. Word facts: bashwalker 0.2.0 `Word`,
  `WordPart`, `Invocation`, `Stdin` (`bashwalker.core`).
- **Prior-art check (triage cycles):** By path (`src/nl_shell/gate/rules.py`,
  `targets/ubuntu-26.04/commands.toml`, `scripts/harvest_inventory.py`): only the stub
  (`59ce736`, the shell layer). No open or closed-unmerged PR for a command table. Earlier
  attempts live only in this bundle (`iteration-v1/` … `iteration-v5/`); attempt 5's patch
  is `iteration-v5/patch.diff` (rows and engine may be reused where they read argv; drop its
  `parse.py` workarounds and its text scan).
- **Disposition hint:** new-feature

## STOP discipline

Draft only until Check sign-off. The PR MUST NOT be marked ready before sign-off accepts.

## Iteration 6 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — T5 Judgment — There is an argv bypass inside the review contract (Decision A / elevation-reaches-inner). xargs **appends unread words** to an elevating row's argv, and the proposal is not rejected: `xargs -a f sudo`, `xargs --arg-file=f sudo`, `xargs sudo < f` and `cat f \; **`xargs` appends unread argv to an elevating inner command, and no rule rejects it.** Proposals `echo -i | xargs -o sudo`, `xargs -o -a f sudo`, `xargs --open-tty sudo` and `xargs -o sudo -u root` all come out `privileged`, **`rejected=False`**. At run time they are `sudo -i` / `sudo bash …` with the terminal as stdin, which is an interactive root shell. Proposal `sudo -i` is rejected. The brief's rule (`brief.md:59-61`) says "Under an `elevates` row, a non-literal word … anywhere in the inner argv also rejects a proposal". The words xargs appends from stdin or `-a` are exactly such words, but `rules.py:317-324` pushes `args[i-1:]` unchanged when no `-I`/`-i`/`--replace` placeholder is set (`placeholder == ""`, `_substitute` at `rules.py:99-101`). Only the replace-string path marks words non-literal. `find … -exec sudo {}` is handled; plain `xargs sudo` is not. Fix in data and engine: a row flag such as `appends_argv` on `xargs` (no `-I`/`-i`/`--replace` seen) that appends a synthetic non-literal word to the inner argv. Then `xargs -o sudo` is rejected through `unreadable_arg`/`inspect_operand` under elevation. Add `echo -i | xargs -o sudo` and `xargs -a f sudo` to `test_xargs_replacement_may_change_sudo_argv` (`tests/test_gate_commands.py:172`). The rest of the xargs row (`targets/ubuntu-26.04/commands.toml:221-250`) is fine.; **High**, `targets/ubuntu-26.04/commands.toml:886-898` (the `systemd-run` row). **Input:** a model proposal (attacker-steerable). **What goes wrong:** the row has no `elevates` effect. Only `--uid` and `--gid` carry it. But `systemd-run` without `--user` asks the system manager to run the unit, as root by default, after polkit authentication. `/usr/bin/run0` is a symlink to the same binary, and its row (`commands.toml:115-129`) is `elevates`. So a root shell or root write is classed `mutating` and not rejected. That is "a privileged step is classed lower", and it gets past the "elevation reaches inner commands" rule. The brief only puts `systemd-run --user -M root@.host` out of scope. **Reproducers (proposal):**; **Medium** (it breaks the "What must hold" sentence at `threat_model.md:134-135`, "the gate rejects … pipes into sudo when sudo is a command the gate reads"; no password leak is shown), `src/nl_shell/gate/rules.py:222`. **Input:** a proposal, or typed input, with a pipe or here-doc into a command word that is a tilde path or an unreadable word. **What goes wrong:** bashwalker reports stdin `unknown` for every invocation in a line whose command word is not literal. This includes the leading-tilde form, so `~/sudo` reports `unknown` while `./sudo` reports `pipe`. The §5 feed check only fires for `stdin in {"pipe", "literal"}`. The threat model's property (3) says consumers treat `unknown` as the worst case, but this check treats it as no feed. Two cases follow:; C4 fix verified: bundle test red pre-fix, green post-fix (pytest) FAILED (gating) — C4 FAIL — bundle test red (or not importable) WITH the fix applied; T3 runtime: the whole nl-shell pytest suite on the patched worktree FAILED (gating) — T3 FAIL — nl-shell suite red (pytest exit 1). Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Failing gate: C4 fix verified: bundle test red pre-fix, green post-fix (pytest) — C4 FAIL — bundle test red (or not importable) WITH the fix applied
- Failing gate: T3 runtime: the whole nl-shell pytest suite on the patched worktree — T3 FAIL — nl-shell suite red (pytest exit 1)
- Full previous attempt preserved in `iteration-v6/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 7 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — **Medium** (this breaks a "What must hold" sentence; I showed no password leak). Locations: `src/nl_shell/gate/rules.py:386-392` and `.oss-scanner/threat_model.md:134-135`.. Deferred, not addressed here: 5 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v7/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 8 — carry-forward (from the previous attempt)
- Sign-off rationale: Fix three root-shell bypasses found in a command the gate reads as argv (all reproduced at sign-off on the attempt-8 patch). Keep everything else as it is: 1. systemd-run: `-d` is `--same-dir`, a flag with no value. There is no `-D`, and `--working-directory` has no short form. The row (commands.toml:101-102) declares `-d` as value-taking, so `systemd-run -t -d bash` (also `systemd-run -d bash` / `-d python3` / `-t -d sh`) comes out privileged and not rejected. Check every short option against `systemd-run --help`. Add these cases to test_systemd_run_system_manager_is_elevation. 2. machinectl: options that are not declared before the verb (`-E/--setenv`, `--uid`, `-s`, `-n`, `-o`, `-P`, `--kill-whom`, `--max-addresses`) eat the verb. So `machinectl -E X=1 shell` / `--setenv X=1 shell` / `--uid 0 shell` / `--max-addresses 1 shell` come out destructive and not rejected. Declare these options with their values. In a row whose subcommands elevate, an unknown option before the subcommand should assume the worst subcommand (privileged, and a proposal is rejected). 3. watch: the row declares `terminal-stdin = "closed"`, but procps `watch` passes stdin through to its child. So `printf x | watch -x sudo tee /etc/x` (and `watch -x doas`/`sudo.ws`, and typed `printf 'id\n' | watch -x sudo -s`) is not rejected. Set the row to `inherit`. Add wrapper tests for proposal and typed input, both rejected with the feed reason. The scope-level questions the reviewers raised (env SUDO_PROMPT= through env's argv; git bisect run / submodule foreach; decision D on unreadable option words in typed input; docker/lxd group elevation) were not ruled at this sign-off. They will be decided at the next sign-off and are not part of this round's fix.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Fix three root-shell bypasses found in a command the gate reads as argv (all reproduced at sign-off on the attempt-8 patch). Keep everything else as it is:
  1. systemd-run: `-d` is `--same-dir`, a flag with no value. There is no `-D`, and `--working-directory` has no short form. The row (commands.toml:101-102) declares `-d` as value-taking, so `systemd-run -t -d bash` (also `systemd-run -d bash` / `-d python3` / `-t -d sh`) comes out privileged and not rejected. Check every short option against `systemd-run --help`. Add these cases to test_systemd_run_system_manager_is_elevation.
  2. machinectl: options that are not declared before the verb (`-E/--setenv`, `--uid`, `-s`, `-n`, `-o`, `-P`, `--kill-whom`, `--max-addresses`) eat the verb. So `machinectl -E X=1 shell` / `--setenv X=1 shell` / `--uid 0 shell` / `--max-addresses 1 shell` come out destructive and not rejected. Declare these options with their values. In a row whose subcommands elevate, an unknown option before the subcommand should assume the worst subcommand (privileged, and a proposal is rejected).
  3. watch: the row declares `terminal-stdin = "closed"`, but procps `watch` passes stdin through to its child. So `printf x | watch -x sudo tee /etc/x` (and `watch -x doas`/`sudo.ws`, and typed `printf 'id\n' | watch -x sudo -s`) is not rejected. Set the row to `inherit`. Add wrapper tests for proposal and typed input, both rejected with the feed reason.
  The scope-level questions the reviewers raised (env SUDO_PROMPT= through env's argv; git bisect run / submodule foreach; decision D on unreadable option words in typed input; docker/lxd group elevation) were not ruled at this sign-off. They will be decided at the next sign-off and are not part of this round's fix.
- Full previous attempt preserved in `iteration-v8/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 9 — carry-forward (from the previous attempt)
- Sign-off rationale: Keep the slice and design; fix these bugs, each with tests: 1. watch row: without -x/--exec, watch runs its args as sh -c text -> add a runs-text (sh) effect (decision B, >= destructive; rejected under elevation). Tests: watch "sudo -i", watch -n1 "sudo -S true", watch "rm -rf ~" (proposal), sudo watch "id". Also -q/--equexit takes a required <cycles> value (watch --help); add -C/--no-color. 2. capsh: add a row (no command / `--` opens a shell; `-- -c …` is runs-text bash) and name it in harvest_inventory.py. Tests: `sudo capsh --` rejected; `capsh -- -c "rm -rf ~"` >= destructive. 3. Typed pipe into an unreadable command word (D.3: `echo x | $x tee /x`, `git log | $PAGER`, `cat <<E | $x tee /x`) needs a bashwalker fix (follow-up issue, see SUMMARY §10). Record it as a known gap; remove those 3 assertions from test_feed_erased_by_walker; reword the spec §5 bullet so it points to the §4.1 gap and matches the threat model. Typed `$x -i` / `$EDITOR f` stay privileged, not rejected. 4. `~/sudo -i` (typed, no pipe) is rejected with a false "pipe feeding" reason: apply the same unknown-stdin policy as item 3 and give a truthful reason. 5. `bash -c "$v"` reports "opens a shell with no command"; fix the reason text. 6. TARGET_ID: no OS name in src/nl_shell (ADR-0023; test_no_os_name_in_package_code stays as is). Follow the target.toml pattern: code holds only generic constants (e.g. COMMANDS_FILE = "commands.toml"); the per-OS value comes from the active target that cli already selects (targets.select), optionally overridden by a key in that target's target.toml. Passing the selected target from cli/session into the gate is allowed (scope widened for this). Still no free path argument; refuse paths outside TARGETS_ROOT; no "only folder" guessing. 7. Pager/editor shell escapes under sudo (vi, less, man, nano, systemctl edit, visudo, journalctl, git -p), socat/ssh, and docker/lxd group membership: out of scope here; record them as a §4.1 known gap (spec and threat model), do not build rows for them.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Keep the slice and design; fix these bugs, each with tests:
  1. watch row: without -x/--exec, watch runs its args as sh -c text -> add a runs-text (sh) effect
     (decision B, >= destructive; rejected under elevation). Tests: watch "sudo -i",
     watch -n1 "sudo -S true", watch "rm -rf ~" (proposal), sudo watch "id".
     Also -q/--equexit takes a required <cycles> value (watch --help); add -C/--no-color.
  2. capsh: add a row (no command / `--` opens a shell; `-- -c …` is runs-text bash) and name it
     in harvest_inventory.py. Tests: `sudo capsh --` rejected; `capsh -- -c "rm -rf ~"` >= destructive.
  3. Typed pipe into an unreadable command word (D.3: `echo x | $x tee /x`, `git log | $PAGER`,
     `cat <<E | $x tee /x`) needs a bashwalker fix (follow-up issue, see SUMMARY §10). Record it as
     a known gap; remove those 3 assertions from test_feed_erased_by_walker; reword the spec §5
     bullet so it points to the §4.1 gap and matches the threat model. Typed `$x -i` / `$EDITOR f`
     stay privileged, not rejected.
  4. `~/sudo -i` (typed, no pipe) is rejected with a false "pipe feeding" reason: apply the same
     unknown-stdin policy as item 3 and give a truthful reason.
  5. `bash -c "$v"` reports "opens a shell with no command"; fix the reason text.
  6. TARGET_ID: no OS name in src/nl_shell (ADR-0023; test_no_os_name_in_package_code stays as is).
     Follow the target.toml pattern: code holds only generic constants (e.g. COMMANDS_FILE =
     "commands.toml"); the per-OS value comes from the active target that cli already selects
     (targets.select), optionally overridden by a key in that target's target.toml. Passing the
     selected target from cli/session into the gate is allowed (scope widened for this). Still no
     free path argument; refuse paths outside TARGETS_ROOT; no "only folder" guessing.
  7. Pager/editor shell escapes under sudo (vi, less, man, nano, systemctl edit, visudo, journalctl,
     git -p), socat/ssh, and docker/lxd group membership: out of scope here; record them as a
     §4.1 known gap (spec and threat model), do not build rows for them.
- Failing gate: C4 fix verified: bundle test red pre-fix, green post-fix (pytest) — C4 FAIL — bundle test red (or not importable) WITH the fix applied
- Failing gate: T3 runtime: the whole nl-shell pytest suite on the patched worktree — T3 FAIL — nl-shell suite red (pytest exit 1)
- Full previous attempt preserved in `iteration-v9/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 10 — carry-forward (from the previous attempt)
- Sign-off rationale: Keep the slice and design (attempt-10 patch, including the iteration-9 fixes, which hold). Fix these bugs, each with tests: 1. busybox shell applets: `sudo busybox ash` / `sudo busybox hush` are not rejected (only `sh` hits a row). Add shell rows or aliases for `ash` and `hush`. Add `sudo busybox ash`/`hush` to the class-1 regressions, and check that `busybox ash -c "rm -rf ~"` is at least destructive. 2. sudo.ws `-N/--no-update` is a flag, not value-taking (commands.toml:41 and the sudoedit row :78). Fix both rows. Tests: `sudo.ws -N -S true`, `sudo.ws -NS true`, `sudo.ws -N -p x true`, `sudo.ws --no-update -S true`, `sudoedit -N -S /etc/shadow` rejected; proposals `sudo.ws -N sh /dev/stdin`, `sudo.ws -N bash x.sh`, `sudo --no-update bash x.sh` rejected. 3. §5 feed erased by stdin redirects (rules.py:47-55): an input dup of fd 0 onto fd 0 (`<&0`, `0<&0`, `<&0-`) is transparent (continue, not break). Normalize `/dev/stdin`-style targets before comparing (collapse `//` and `/./`, strip a trailing `/`). Add the reviewer's cases (`printf x | sudo tee /etc/x <&0`, `cat <<E | sudo tee /x <&0`, `printf x | pkexec tee /etc/x < /dev/./stdin`, `< //dev/stdin`, typed `sudo -i <<< 'id' <&0`) to the feed tests. 4. Host-dependent green: with target_id None the loader calls targets.select(None), which reads the host's os-release, so on CI (ubuntu-latest, 24.04) every command becomes "could not class". Tests must pin the target (explicit target_id="ubuntu-26.04" in tests, or a fixture that pins the selection). Do not put the OS name in src/. 5. T3 red: tests/test_teacher_endpoint.py::test_default_path_opens_no_tcp_connection gets "Command rejected." because cli passes the injected fixture target id (testos-1) but command_table.load reads only the real TARGETS_ROOT. Fix it: either load from the root the selection came from (still refuse paths outside it), or give the fixture target a valid table. Do not relax the fail-closed decision C. T3 must be green. 6. Stop the recurring option-arity bugs (systemd-run -d, machinectl, watch -q, and now sudo.ws -N). (a) Engine hardening: under an `elevates` row, run operand()/the reject check on option VALUE words too, so a wrong arity cannot hide a word. (b) Add a test that checks the declared options of the elevating rows (sudo/sudo.ws/sudo-rs, sudoedit, run0, systemd-run, machinectl, pkexec, doas, runuser, watch, xargs) against each binary's own --help/usage where present, or a property test: for every value-taking option on an elevates row, `<row> <opt> X bash x` is rejected. Scope questions not ruled at this sign-off and not part of this round. Do not build them: the run0 / systemd-run -P / machinectl shell feed rule, `env SUDO_PROMPT=x sudo true`, and `git bisect run sudo -i`.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Keep the slice and design (attempt-10 patch, including the iteration-9 fixes, which hold). Fix these bugs, each with tests:
  1. busybox shell applets: `sudo busybox ash` / `sudo busybox hush` are not rejected (only `sh` hits a row). Add shell rows or aliases for `ash` and `hush`. Add `sudo busybox ash`/`hush` to the class-1 regressions, and check that `busybox ash -c "rm -rf ~"` is at least destructive.
  2. sudo.ws `-N/--no-update` is a flag, not value-taking (commands.toml:41 and the sudoedit row :78). Fix both rows. Tests: `sudo.ws -N -S true`, `sudo.ws -NS true`, `sudo.ws -N -p x true`, `sudo.ws --no-update -S true`, `sudoedit -N -S /etc/shadow` rejected; proposals `sudo.ws -N sh /dev/stdin`, `sudo.ws -N bash x.sh`, `sudo --no-update bash x.sh` rejected.
  3. §5 feed erased by stdin redirects (rules.py:47-55): an input dup of fd 0 onto fd 0 (`<&0`, `0<&0`, `<&0-`) is transparent (continue, not break). Normalize `/dev/stdin`-style targets before comparing (collapse `//` and `/./`, strip a trailing `/`). Add the reviewer's cases (`printf x | sudo tee /etc/x <&0`, `cat <<E | sudo tee /x <&0`, `printf x | pkexec tee /etc/x < /dev/./stdin`, `< //dev/stdin`, typed `sudo -i <<< 'id' <&0`) to the feed tests.
  4. Host-dependent green: with target_id None the loader calls targets.select(None), which reads the host's os-release, so on CI (ubuntu-latest, 24.04) every command becomes "could not class". Tests must pin the target (explicit target_id="ubuntu-26.04" in tests, or a fixture that pins the selection). Do not put the OS name in src/.
  5. T3 red: tests/test_teacher_endpoint.py::test_default_path_opens_no_tcp_connection gets "Command rejected." because cli passes the injected fixture target id (testos-1) but command_table.load reads only the real TARGETS_ROOT. Fix it: either load from the root the selection came from (still refuse paths outside it), or give the fixture target a valid table. Do not relax the fail-closed decision C. T3 must be green.
  6. Stop the recurring option-arity bugs (systemd-run -d, machinectl, watch -q, and now sudo.ws -N). (a) Engine hardening: under an `elevates` row, run operand()/the reject check on option VALUE words too, so a wrong arity cannot hide a word. (b) Add a test that checks the declared options of the elevating rows (sudo/sudo.ws/sudo-rs, sudoedit, run0, systemd-run, machinectl, pkexec, doas, runuser, watch, xargs) against each binary's own --help/usage where present, or a property test: for every value-taking option on an elevates row, `<row> <opt> X bash x` is rejected.
  Scope questions not ruled at this sign-off and not part of this round. Do not build them: the run0 / systemd-run -P / machinectl shell feed rule, `env SUDO_PROMPT=x sudo true`, and `git bisect run sudo -i`.
- Failing gate: T3 runtime: the whole nl-shell pytest suite on the patched worktree — T3 FAIL — nl-shell suite red (pytest exit 1)
- Full previous attempt preserved in `iteration-v10/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 11 — carry-forward (from the previous attempt)
- Sign-off rationale: Keep the slice and design (the attempt-11 patch, including every earlier fix, which all hold). Fix these three bypasses, each with regression tests (proposal and typed where the reviewer gave both): 1. Leading tilde plus a glob gets past decision D (rules.py:60-64 command_name). bashwalker 0.2.0 puts the glob into the first unresolved part (`~/[s]udo` -> ('~/[s]' unresolved, 'udo' literal)), so the tilde exception lets it through to "path outside the system directories". Apply the tilde exception only when parts[0] is a bare tilde prefix (`~user`, optionally followed by `/`) and the word has no unquoted `[ * ? {`; anything else is decision D. Tests: proposals `~/../../usr/bin/[s]udo -i`, `~/[s]udo -i`, `~/sud[o] -i` rejected (privileged, "command word the gate cannot read"); typed `echo pw | ~/../../usr/bin/[s]udo -S true` rejected; `~root/../usr/bin/[b]ash -c "$v"` at least destructive. 2. coreutils multi-call hard link has no row. scripts/harvest_inventory.py:183-191 finds aliases by realpath only. Also match on (st_dev, st_ino) so hard links (e.g. /usr/bin/coreutils, same inode as the env/nice/nohup/timeout/stdbuf/chroot rows) are listed. Add a `coreutils` row in the busybox style (applet = inner command). Tests: proposal `coreutils env $x -i` rejected; typed `printf pw | coreutils env sudo -S true` rejected; `coreutils env bash -c "$v"` at least destructive. 3. Feed into sudo moved through another fd (rules.py:81-83 _stdin skips redirects on fds other than 0). Walk the invocation's redirects left to right over a small fd 0-2 table: start fd 0 from the walker's fact, carry dups (`n<&m`, `n>&m`) between 0-2, and treat fd 0 as fed when it ends up a copy of the original fd 0. Do not over-reject the reversed order (`<&2 2<&0` is not a feed). Tests (proposal and typed, rejected with the feed reason): `printf x | sudo tee /etc/x 2<&0 <&2`, `... 2<&0 0<&2`, `... 1<&0 <&1`, `printf x | pkexec tee /etc/x 2<&0 <&2`, `printf x | doas tee /etc/x 2<&0 <&2`, `printf x | 2<&0 <&2 sudo tee /etc/x`, `printf x | env sudo tee /etc/x 2<&0 <&2`, `printf x | sudo -k tee /etc/x 2<&0 <&2`; plus a not-rejected case for the reversed order. Not part of this round (cleared by the human at the attempt-11 sign-off): the group/subshell redirect attribution gap (`printf x | { sudo tee /etc/x; } <&0`), the fitness-to-purpose gaps, the size backstop (the slice stays unsplit, ~66 KB production < 150 KB), and every finding carried over from earlier rounds. Do not build them.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Keep the slice and design (the attempt-11 patch, including every earlier fix, which all hold). Fix these three bypasses, each with regression tests (proposal and typed where the reviewer gave both):
  1. Leading tilde plus a glob gets past decision D (rules.py:60-64 command_name). bashwalker 0.2.0 puts the glob into the first unresolved part (`~/[s]udo` -> ('~/[s]' unresolved, 'udo' literal)), so the tilde exception lets it through to "path outside the system directories". Apply the tilde exception only when parts[0] is a bare tilde prefix (`~user`, optionally followed by `/`) and the word has no unquoted `[ * ? {`; anything else is decision D. Tests: proposals `~/../../usr/bin/[s]udo -i`, `~/[s]udo -i`, `~/sud[o] -i` rejected (privileged, "command word the gate cannot read"); typed `echo pw | ~/../../usr/bin/[s]udo -S true` rejected; `~root/../usr/bin/[b]ash -c "$v"` at least destructive.
  2. coreutils multi-call hard link has no row. scripts/harvest_inventory.py:183-191 finds aliases by realpath only. Also match on (st_dev, st_ino) so hard links (e.g. /usr/bin/coreutils, same inode as the env/nice/nohup/timeout/stdbuf/chroot rows) are listed. Add a `coreutils` row in the busybox style (applet = inner command). Tests: proposal `coreutils env $x -i` rejected; typed `printf pw | coreutils env sudo -S true` rejected; `coreutils env bash -c "$v"` at least destructive.
  3. Feed into sudo moved through another fd (rules.py:81-83 _stdin skips redirects on fds other than 0). Walk the invocation's redirects left to right over a small fd 0-2 table: start fd 0 from the walker's fact, carry dups (`n<&m`, `n>&m`) between 0-2, and treat fd 0 as fed when it ends up a copy of the original fd 0. Do not over-reject the reversed order (`<&2 2<&0` is not a feed). Tests (proposal and typed, rejected with the feed reason): `printf x | sudo tee /etc/x 2<&0 <&2`, `... 2<&0 0<&2`, `... 1<&0 <&1`, `printf x | pkexec tee /etc/x 2<&0 <&2`, `printf x | doas tee /etc/x 2<&0 <&2`, `printf x | 2<&0 <&2 sudo tee /etc/x`, `printf x | env sudo tee /etc/x 2<&0 <&2`, `printf x | sudo -k tee /etc/x 2<&0 <&2`; plus a not-rejected case for the reversed order.
  Not part of this round (cleared by the human at the attempt-11 sign-off): the group/subshell redirect attribution gap (`printf x | { sudo tee /etc/x; } <&0`), the fitness-to-purpose gaps, the size backstop (the slice stays unsplit, ~66 KB production < 150 KB), and every finding carried over from earlier rounds. Do not build them.
- Full previous attempt preserved in `iteration-v11/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 12 — carry-forward (from the previous attempt)
- Sign-off rationale: Keep the slice and design (the attempt-12 patch, including every earlier fix, which all hold). Close the five round-12 bypasses, each with regression tests (proposal and typed where the reviewers gave both): 1. `&>` / `&>>` erase the §5 feed (rules.py _stdin: `"1" if op.startswith(">") else "0"`). Map any operator starting with `&` to fds 1 and 2, never fd 0. Tests, rejected with the feed reason: typed `printf 'id\n' | sudo -s &>/dev/null`; `printf x | doas tee /etc/x &>/dev/null`; `printf x | pkexec tee /etc/x &>/dev/null`; `echo pw | sudo -k tee /etc/x &>/dev/null`; `echo pw | sudo tee /etc/x &>> log`; typed `echo pw | su -c id root &>/dev/null`. 2. env row lacks value-taking `-f/--file <PATH>` (uutils env 0.10.0), plus `-h`/`-V`. Tests: `env -f /usr/share/bash-completion/completions/kill sudo -i` rejected; typed `printf pw | env -f <same> sudo -S true` rejected; `touch rm; env -f rm sudo -i` rejected. 3. timeout row: uutils timeout reads options after DURATION. Set `scan = true`; add `-f/--foreground`, `-p/--preserve-status` short forms. Tests: `timeout 5 -v $x -i`, `timeout 5 -k 1 $x -i`, `timeout 5 -v /usr/bin/sud? -i` privileged+rejected; typed `printf pw | timeout 5 -v sudo -S true` rejected. Check chroot for the same option-after-operand parsing. 4. unshare row: declare value-taking `-l/--load-interp`, `--owner`, and flags `--map-auto`, `--keep-caps`, `--mount-binfmt`. Test: `unshare -l rm sudo -i` rejected. 5. sudo row: add value-taking `-U/--other-user`, flag `-B/--bell`; allow `--preserve-env[=list]`. Tests: typed `sudo -U root -S true`, `sudo -l -U root -S true` rejected; `sudo --preserve-env=PATH apt update` not rejected as unknown option. Stop the recurring option-arity class (5th round running): harden the engine so that, under a `runs-command-at` row, an undeclared option makes the inner-command slot unknown — read the remaining words as opaque argv under decisions A and D, never as the start of the inner command. That alone must make 2/4/5-style misses fail closed; add a property test for it. Also extend the --help arity check to every `runs-command-at` row, not just elevating ones. Not part of this round (not ruled at this sign-off; do not build): the fitness-to-purpose scope questions (env SUDO_PROMPT, git bisect run, run0/systemd-run -P/machinectl feed rule, group/subshell redirect attribution) and every finding carried over from earlier rounds.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Keep the slice and design (the attempt-12 patch, including every earlier fix, which all hold). Close the five round-12 bypasses, each with regression tests (proposal and typed where the reviewers gave both):
  1. `&>` / `&>>` erase the §5 feed (rules.py _stdin: `"1" if op.startswith(">") else "0"`). Map any operator starting with `&` to fds 1 and 2, never fd 0. Tests, rejected with the feed reason: typed `printf 'id\n' | sudo -s &>/dev/null`; `printf x | doas tee /etc/x &>/dev/null`; `printf x | pkexec tee /etc/x &>/dev/null`; `echo pw | sudo -k tee /etc/x &>/dev/null`; `echo pw | sudo tee /etc/x &>> log`; typed `echo pw | su -c id root &>/dev/null`.
  2. env row lacks value-taking `-f/--file <PATH>` (uutils env 0.10.0), plus `-h`/`-V`. Tests: `env -f /usr/share/bash-completion/completions/kill sudo -i` rejected; typed `printf pw | env -f <same> sudo -S true` rejected; `touch rm; env -f rm sudo -i` rejected.
  3. timeout row: uutils timeout reads options after DURATION. Set `scan = true`; add `-f/--foreground`, `-p/--preserve-status` short forms. Tests: `timeout 5 -v $x -i`, `timeout 5 -k 1 $x -i`, `timeout 5 -v /usr/bin/sud? -i` privileged+rejected; typed `printf pw | timeout 5 -v sudo -S true` rejected. Check chroot for the same option-after-operand parsing.
  4. unshare row: declare value-taking `-l/--load-interp`, `--owner`, and flags `--map-auto`, `--keep-caps`, `--mount-binfmt`. Test: `unshare -l rm sudo -i` rejected.
  5. sudo row: add value-taking `-U/--other-user`, flag `-B/--bell`; allow `--preserve-env[=list]`. Tests: typed `sudo -U root -S true`, `sudo -l -U root -S true` rejected; `sudo --preserve-env=PATH apt update` not rejected as unknown option.
  Stop the recurring option-arity class (5th round running): harden the engine so that, under a `runs-command-at` row, an undeclared option makes the inner-command slot unknown — read the remaining words as opaque argv under decisions A and D, never as the start of the inner command. That alone must make 2/4/5-style misses fail closed; add a property test for it. Also extend the --help arity check to every `runs-command-at` row, not just elevating ones.
  Not part of this round (not ruled at this sign-off; do not build): the fitness-to-purpose scope questions (env SUDO_PROMPT, git bisect run, run0/systemd-run -P/machinectl feed rule, group/subshell redirect attribution) and every finding carried over from earlier rounds.
- Full previous attempt preserved in `iteration-v12/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 13 — carry-forward (from the previous attempt)
- Sign-off rationale: Re-plan to decide the command-table GRAMMAR STRUCTURE, not to split the slice. Keep the slice (engine + commands.toml + loader + classes 1/2/7, decisions A/C/D, stdin rule) and the attempt-13 design whose fixes all hold. Why: 13 attempts, and since round 6 every round closes 3-5 bypasses and the reviewers find 3-5 new ones of the same kind: a row's argv grammar is declared wrong (systemd-run -d, machinectl, watch -q, sudo.ws -N, env -f, timeout, unshare, sudo -U, and now sudo.ws -h). Patching one row at a time in Do does not converge. The format cannot yet express the shapes that real commands have, and nothing checks rows against the binaries. Plan should define in the brief, before the next Do: 1. Grammar shapes the row format must express, using round-13's findings as the cases: an option with an optional separate value (sudo.ws `-h [host]`); an inner-argv terminator that depends on context (find `-exec … {} +` ends only after `{}`, otherwise only `;`); option values that carry code (systemd-run/run0 `-p/--property ExecStartPre=…` as runs-text with a named unparsed grammar); stdin passing that depends on an option (xargs `-a/--arg-file` inherits stdin); and an operand pattern or prefix that triggers `destroys` (git push `+ref` / `:ref`), unless Plan rules E out of scope. 2. How rows are verified against the target binaries: the --help/usage arity audit is gated (not opt-in), must pass on the inventory host (parse `--opt=list` help lines correctly), and also reports options in help that the table does not declare. Say which rows it covers. 3. Rule the open scope questions carried since round 8 (env SUDO_PROMPT=, git bisect run sudo, the run0/systemd-run -P/machinectl feed rule, group/subshell redirect attribution), so Do stops carrying them. Round-13 findings for the rebuild under the new structure: (A) find -exec `+` terminator, a High-severity proposal bypass; (B) systemd-run/run0 --property values, a proposal bypass; (C) sudo.ws -h host, typed §5 bypass; (D) arity audit skipped and failing; (E) git push +/: refspecs; (F) xargs -a stdin feed.
- Sign-off session carry-forward (captured live, before §9 flattened it):
  Re-plan to decide the command-table GRAMMAR STRUCTURE, not to split the slice. Keep the slice (engine + commands.toml + loader + classes 1/2/7, decisions A/C/D, stdin rule) and the attempt-13 design whose fixes all hold.
  Why: 13 attempts, and since round 6 every round closes 3-5 bypasses and the reviewers find 3-5 new ones of the same kind: a row's argv grammar is declared wrong (systemd-run -d, machinectl, watch -q, sudo.ws -N, env -f, timeout, unshare, sudo -U, and now sudo.ws -h). Patching one row at a time in Do does not converge. The format cannot yet express the shapes that real commands have, and nothing checks rows against the binaries.
  Plan should define in the brief, before the next Do:
  1. Grammar shapes the row format must express, using round-13's findings as the cases: an option with an optional separate value (sudo.ws `-h [host]`); an inner-argv terminator that depends on context (find `-exec … {} +` ends only after `{}`, otherwise only `;`); option values that carry code (systemd-run/run0 `-p/--property ExecStartPre=…` as runs-text with a named unparsed grammar); stdin passing that depends on an option (xargs `-a/--arg-file` inherits stdin); and an operand pattern or prefix that triggers `destroys` (git push `+ref` / `:ref`), unless Plan rules E out of scope.
  2. How rows are verified against the target binaries: the --help/usage arity audit is gated (not opt-in), must pass on the inventory host (parse `--opt=list` help lines correctly), and also reports options in help that the table does not declare. Say which rows it covers.
  3. Rule the open scope questions carried since round 8 (env SUDO_PROMPT=, git bisect run sudo, the run0/systemd-run -P/machinectl feed rule, group/subshell redirect attribution), so Do stops carrying them.
  Round-13 findings for the rebuild under the new structure: (A) find -exec `+` terminator, a High-severity proposal bypass; (B) systemd-run/run0 --property values, a proposal bypass; (C) sudo.ws -h host, typed §5 bypass; (D) arity audit skipped and failing; (E) git push +/: refspecs; (F) xargs -a stdin feed.
- Full previous attempt preserved in `iteration-v13/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
