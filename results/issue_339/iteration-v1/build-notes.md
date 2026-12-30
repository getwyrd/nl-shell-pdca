# Build notes: issue 339, stdin of opened shells

Line numbers are those of the patched tree on the wave base `64f0207` (main `2ea4d5e` plus #171).

## What changed

- `targets/ubuntu-26.04/commands.toml:47-129`: a new table `opens_shell`. It lists `unshare`,
  `nsenter`, `chroot`/`gnuchroot`, `setarch`, its aliases, `script`, `at`/`batch`, `runuser`,
  `fakeroot` and `capsh`, with their options.
- `src/nl_shell/gate/rules.py:108` (`Opener`), `:326` and `:393` (the fail-closed loader), `:1062`
  (`open_shell`: does the program have a command of its own?), `:1126` (`shell_behind`: the command is
  itself a shell), `:683` (`_shown_script`: the text of the feed).
- `src/nl_shell/gate/__init__.py:304`: assesses that text in full, with the origin, target and budgets
  of the line, and with the feed as the stdin of its commands.
- Policy-gate v1 §4.1 *Opened shells* (`v1.md:390`, with the review list), *Split strings*,
  *Work limits*, the "remains pending" paragraph and §5; the threat model (`:471` and the list of
  wrappers without a row); architecture §8.3 (`:104`); 12 vectors.

## Why a separate table and not `[[command]]` rows

The brief speaks of rows. An `argv` row replaces the reading of an unclassified command, and the
brief wants that reading kept. A row would drop "undeclared elevated option" for
`sudo unshare -r ls` (the check at `rules.py:1031-1038` runs only without a row), and a row with mode
`text` for `at` would reject `sudo echo look at this`. Each would need an exception of its own in
`command()` and `conservative()`. The table is additive: `open_shell` runs after the normal verdict
and can only add.

Evidence: a throwaway script (not in the patch) ran 6,000 random commands, in both origins, through
the base and the patched classifier. None lost a class, a rejection or a reason.

## Verdicts that rise beyond "Must be raised"

- A shell as the command of an opener: `unshare --fork bash <<<'ls'`, `unshare bash -c …`,
  `chroot /mnt sh x.sh`, `unshare env bash x` are now `destructive` with `OPAQUE`. Other commands
  keep their verdict (`unshare python3 x.py`).
- `sudo unshare`, `sudo chroot /mnt`, `sudo setarch x86_64`, `sudo runuser - bob` and
  `sudo fakeroot` at the terminal: "opens a shell", rejected as proposals. `sudo at now` does not
  change. `sudo script` and `sudo nsenter -t 1 -m` were rejected as proposals already and gain the
  reason.
- The same behind `sudo` with a file or unknown stdin: `OPAQUE`, rejected as proposals.
- A command that is not proven, when stdin is not the terminal: `chroot "$dir" ls </dev/null`, or the
  same in `while read …; done < list`, is now `destructive`. **This is the most visible cost.** An
  expansion can be an option or no word at all, and `chroot X` alone opens a shell.
- `xargs unshare` and `xargs -I{} chroot {} ls`: `destructive`, for the same reason.
- `capsh -- …`, and `at -f job now` also at the terminal.
- Nesting costs more of the command allowance. About 180 chained `unshare`, or 12 chained
  `unshare sudo`, end in decision C. The base allows 127 of the latter.

## Review list

The decisions are a table in the spec. `runuser` and `capsh` got entries because both open a local
shell and are cheap to describe. `systemd-nspawn`, `ssh` and `crontab -` got a written reason. I added
`fakeroot` and `gnuchroot`, which the brief does not name: both are on this host and work the same
way. `systemd-nspawn --pipe`, `ssh` and an opener behind an unknown wrapper stay as gaps; the spec and
the threat model name them.

## Checked against the real programs (harmless `echo` on stdin)

- `setarch x86_64 -R`, `setarch -R x86_64`, `capsh --`, `capsh -+`, `capsh == --` and
  `script -q /dev/null` run stdin.
- uutils `chroot` reads options after NEWROOT too (`chroot / --bogus` is a usage error), so the gate
  scans again after that operand.
- Short and long options differ in `unshare` (`-m` takes no value, `--mount=FILE` does) and in
  `nsenter` (`-S` needs one). The short ones come from the `getopt` strings in the binaries. A
  `reference_host` test compares the entries with `--help`. It passes on this host.

Not checked by running:

- `unshare`, `chroot`, `nsenter` and `runuser` starting their shell. The sandbox forbids user
  namespaces.
- `at` and `batch`, which are not installed. I used the facts in the brief. That a later `-b` undoes
  `-l` is from memory of `at.c`; it only makes the gate stricter.
- `fakeroot` starting its shell. I read its script (`/usr/bin/fakeroot`) instead.

## Refuting the test

- (a) **Genuine red: yes.** `run-verify.sh` reverted the production hunks: 166 of 263 tests fail. With
  them, all pass. None of the "must not change" tests is among the failures.
- (b) **Production path: yes.** The tests call the public `nl_shell.gate.classify` with the shipped
  target files. The loader tests use a copy of the shipped `commands.toml` with one entry added.
- (c) **Fixture includes the fault: yes.** The inputs are the commands of the issue, with the
  elevating text on stdin.

## Suite

- `run-suite.sh` in this sandbox: 8,721 passed, 12 skipped, **5 failed**, all in
  `test_teacher_client.py` and `test_teacher_endpoint.py`. They stop on `PermissionError` for a
  socket, which the sandbox forbids. The patch does not touch that code. I did not run them on the
  base, so Check has to confirm that they pass outside the sandbox.
- After that run I changed only wording in the spec.
- With `NL_SHELL_TEST_REFERENCE_HOST=1`, the existing `test_reference_live_usage` fails on this host.
  The errors I looked at are package versions newer than the recorded ones (`chage`, `chfn`:
  `4.17.4-2ubuntu3.2` against `3.1`). The gates do not run it.
- The repository has no formatter. Its commit hooks are a file-name guard and gitleaks. I did not run
  gitleaks.

## Left behind

- `v.log` in the output directory: my log of the verify run.
- `tests/test_gate_opened_shell_stdin.py` is marked intent-to-add in the worktree's index.
- Comparison scripts and a copy of the base sources in the sandbox's temporary directory.
