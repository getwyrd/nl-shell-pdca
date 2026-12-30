# Build notes: issue 339, stdin of opened shells (iteration 2)

Line numbers are those of the patched tree on the wave base `64f0207` (main `2ea4d5e` plus #171).
I started from the patch of iteration 1 and kept its design. Only the points below changed.

## The four findings of the last round

1. **`at -f FILE` with unrelated stdin.** The file is the job, so the floor stays and the text on
   stdin is no longer read. `at -f /dev/null now <<<'sudo ls'` is `destructive` and not rejected
   (`src/nl_shell/gate/rules.py:1122-1129`). This holds only when every word is literal and the last
   `-f` names a file that is not stdin itself. That test is the existing one for redirects,
   `names_a_file` (`src/nl_shell/gate/parse.py:166`; renamed because `rules.py` now uses it). So
   `at -f /dev/stdin now <<<'sudo ls'` is still rejected.
2. **`at -b -l`.** The last mode in the words counts (`rules.py:1106-1108`). Both orders are tested.
3. **`runuser -c TEXT`.** `-c`, `--command` and `--session-command` get the floor
   (`rules.py:1115-1121`, `targets/ubuntu-26.04/commands.toml:109-118`).
4. **`fakeroot-sysv` and `fakeroot-tcp`** are in the entry (`commands.toml:120-122`). `echo 'echo RAN'`
   piped into each printed `RAN` here.

Two minor notes of the adversary are fixed too: the wrong reason for `at -l -b`, and "below" in the
threat model, which should be "above".

## Closed as well, because it is the same hole

- `unshare script -c 'rm -rf ~'` was `mutating`, for the same reason as `unshare runuser -c …`.
- `runuser USER ARG…` passes the arguments to the shell (`runuser bob x.sh`): floor.
- `runuser -u USER COMMAND` was a documented gap. The command is now read, so
  `runuser -u bob -- bash <<<'ls'` has the floor. The gap lists no longer name it.

## What I checked in the source of at

I downloaded `at_3.2.5.orig.tar.gz` from `archive.ubuntu.com` and read `at.c`. Iteration 1 worked from
memory here and was wrong.

- `-l`, `-r`, `-d` and `-c` replace the option string by one without `-b` (`at.c:915-947`), and `-b` by
  an empty one. So a second mode ends in `usage()` in **both** orders, and nothing is queued.
- `-V` only prints the version (`at.c:967-972`). `-h` prints the usage; the man page does not list it.
- `-f` reopens stdin on the file (`freopen`, `at.c:396-397`).

Decision for you: `at -l -b now <<<'sudo -i'` is still rejected, as the review asked ("the final known
mode"), although at would refuse the command. `at -c "$id"` with a stdin that is not the terminal is
now `mutating`, as on the base. Iteration 1 raised it to `destructive`.

## Why a table `opens_shell` and not `[[command]]` rows (unchanged)

An `argv` row replaces the reading of an unclassified command, and the brief wants that reading kept. A
row would drop "undeclared elevated option" for `sudo unshare -r ls`, and a row with mode `text` for
`at` would reject `sudo echo look at this`. The table only adds: `open_shell` (`rules.py:1073`) runs
after the normal verdict. The other parts are the loader (`rules.py:336`), `_shown_script`
(`rules.py:694`), `shell_behind` (`rules.py:1149`) and the assessment of the text
(`src/nl_shell/gate/__init__.py:304`). Docs: `docs/design/specs/policy-gate/v1.md:390`,
`.oss-scanner/threat_model.md:471`, `docs/design/architecture/08-crosscutting-concepts.md:104`, and 17
vectors.

## Verdicts that rise beyond "Must be raised"

- A shell as the command of an opener: `unshare --fork bash <<<'ls'`, `unshare bash -c …`,
  `chroot /mnt sh x.sh`, `unshare env bash x` are `destructive` with `OPAQUE`. Other commands keep
  their verdict (`unshare python3 x.py`, `unshare watch ls`).
- `sudo unshare`, `sudo chroot /mnt`, `sudo setarch x86_64`, `sudo runuser - bob` and
  `sudo fakeroot` at the terminal: "opens a shell", rejected as proposals. `sudo script` and
  `sudo nsenter -t 1 -m` were rejected as proposals already and gain the reason.
- The same behind `sudo` with a file or unknown stdin: `OPAQUE`, rejected as proposals.
- A command that is not proven, when stdin is not the terminal: `chroot "$dir" ls </dev/null`, or the
  same in `while read …; done < list`, is `destructive`. **This is the most visible cost.** An
  expansion can be an option or no word at all, and `chroot X` alone opens a shell.
- For the same reason `at -f "$job" now <<<'sudo ls'` and `script -c "$x" <<<'sudo ls'` are rejected.
- `xargs unshare` and `xargs -I{} chroot {} ls`: `destructive`.
- `capsh -- …`, `at -f job now`, `runuser -c …` and `runuser USER ARG…`: `destructive`, also at the
  terminal.
- Nesting costs more of the command allowance. 181 chained `unshare`, or 12 chained `unshare sudo`,
  end in decision C.

## Gaps that stay (in the spec and the threat model)

An opener behind a wrapper without a row (`ionice unshare`), `systemd-nspawn --pipe` and `ssh`. The text
of a pipe and of `-c` is not read: `runuser -c bash <<<'sudo -i'` shows only the floor, like
`bash -c bash <<<'sudo -i'` on the base.

## Refuting the test

- (a) **Genuine red: yes.** `run-verify.sh` reverted the production hunks: 220 of 337 tests fail. With
  them all 337 pass. The new test file against the code of iteration 1: 50 fail, from all four
  findings.
- (b) **Production path: yes.** The tests call the public `nl_shell.gate.classify` with the shipped
  target files. The loader tests use a copy of the shipped `commands.toml` with one entry added.
- (c) **Fixture includes the fault: yes.** The inputs are the commands of the issue and of the
  findings, with the elevating text on stdin.

## Other checks

- Base against patched, on 20,000 random commands in both origins: no class, rejection or reason was
  lost, and there was no new "could not class".
- `run-suite.sh` on the final tree, in this sandbox: 8,795 passed, 12 skipped, **5 failed**. The five
  are in `test_teacher_client.py` and `test_teacher_endpoint.py` and stop on `PermissionError` for a
  socket. The same five fail on an unpatched copy of the base. Check has to confirm them outside the
  sandbox.
- The `reference_host` audits of the option tables pass on this host (10 tests, run with pytest
  directly and a timeout, because the gates skip them).
- gitleaks finds nothing in the changed files. The docs checks pass. The repository has no formatter.

Not checked by running: `unshare`, `chroot`, `nsenter` and `runuser` starting their shell (they need
root or user namespaces), and `at`, which is not installed.

## Left behind

- `.scratch339/` in the worktree: logs, comparison scripts, copies of the base and of iteration 1. It is
  untracked and not in the patch.
- Outside my two roots, by mistake before I moved to the worktree: `/tmp/claude-1000/issue339-at-src/`
  (the source of at) and `edit339.py`, `edit339b.py`, `probe339.py` and `cmds339.txt` in
  `/tmp/claude-1000/`. They can be deleted.
- A few unreferenced git objects from the docs check.
