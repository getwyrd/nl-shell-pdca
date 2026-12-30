# Build notes: issue 339, stdin of opened shells (iteration 4)

Line numbers are those of the patched tree on the base `64f0207` (main `2ea4d5e` plus #171).
I started from the patch of iteration 3 and changed only what the five points need. The approach
(`opens_shell`, `possible_shell`, `command_starts`, `shell_behind`) is the same.

## The five points

1. **Ordinary commands are no longer refused.** `shows_command` (`src/nl_shell/gate/rules.py:1260`)
   finds the command behind words that are surely one argument (`_one_argument`, `:640`). When it is no
   shell and hides none, the floor stays and the feed is not assessed (`:1231-1233`). All five forms of
   the sign-off are now `destructive`, not rejected, in both origins.
   `chroot "$dir" <<<'sudo -i'` and `chroot "$dir" bash <<<'sudo -i'` are as in iteration 3.
2. **A proven listing mode counts.** `reads_no_script` (`:1248`) answers before the floor is added
   (`:1196`). Both orders of `-l` and `-q "$q"` stay `mutating` with every stdin.
3. **Elevation and rejections behind an opener are kept.** `shell_behind` (`:1406`) merges the trial
   when `refusal_seen` is set (`:946`). A command word that is only unreadable does not set it
   (`:993-996`), so `unshare env "$x"` keeps the floor and is not `privileged`.
4. **`capsh --shell=PATH`** is the command word (`_shell_named`, `:520`; key `shell_option`,
   `targets/ubuntu-26.04/commands.toml:132`). A value that is not literal gives the floor. I checked
   with `echo` and `cat` on this host: the last `--shell` counts, and it needs the `=`.
5. **Symlink to `/dev/stdin`**: named in the open gaps of `docs/design/specs/policy-gate/v1.md:513`
   and in the residual gaps of `.oss-scanner/threat_model.md`.

The spec also has *Visible command* (`v1.md:453`) with what is given up, and the corrected sentence and
`capsh` row. Architecture §8.3 has one new sentence. There are 7 new vectors.

## Decisions for you to check

- **A command without a row can be a wrapper.** The gate cannot tell `ionice bash` from
  `useradd -s /bin/bash bob`. If a later word names a shell, or an opener that starts a command, the
  feed is still assessed, as in iteration 3. So `chroot "$dir" ionice bash <<<'sudo -i'` stays rejected,
  and so does `chroot "$dir" useradd -s /bin/bash bob <<<'sudo ls'`. The other choice is to drop one line
  (`:1286`), and then the first one keeps only the floor.
- **`watch`, `newgrp` and `sg`** count as programs that open a shell, so their feed is still assessed.
- **A path below `~`** is one argument too, so `chroot ~/mnt ls <<<'sudo x'` is no longer rejected.
- **The same proof covers more than you listed**, because it is one rule: `at -f "$job" -l`,
  `at -q "$q" -c "$id"`, `nsenter -t "$pid" --help`.
- **Unquoted values are not proven.** `at -q $q -l <<<'sudo ls'` stays rejected. With `q='b -o'`,
  `at -q $q -l now` submits a job.

## Verdicts that change against iteration 3

Lower, all still at least as high as the base:

- a visible command behind a quoted word: from `privileged` or rejected to `destructive`
- a proven mode or `--help` behind a quoted value: to `mutating`
- `capsh --shell=/bin/echo -- hi`: from `destructive` to `mutating`

Higher:

- the forms of points 3 and 4, for example `unshare env -S 'sudo ls'` (`privileged`, not rejected)
- `unshare env SUDO_PROMPT=x ls` and `unshare xargs sudo -s`: rejected, also when typed. The direct
  forms are rejected on the base too.

The brief asks for a list of every rise against the base. Those of iteration 3 still hold:

- A shell as the command of an opener: `unshare --fork bash <<<'ls'`, `unshare bash -c …`,
  `chroot /mnt sh x.sh`.
- `sudo unshare`, `sudo chroot /mnt`, `sudo setarch x86_64`, `sudo runuser - bob`, `sudo fakeroot` at the
  terminal: "opens a shell", rejected as proposals. With a file or unknown stdin: `OPAQUE`, rejected as
  proposals.
- `capsh -- …`, `at -f job now`, `runuser -c …`, `runuser USER ARG…`, `xargs unshare`: `destructive`.
- `unshare $x ls`, `unshare timeout "$t" ls`, and `chroot "$dir" ls </dev/null`: `destructive`.

## Alternatives I rejected

- **Merge every trial that is `privileged`** (1 line instead of `refusal_seen`, about 6 lines). It makes
  `nsenter -t "$pid" -n timeout "$t" curl x` `privileged` and rejected as a proposal.
- **Return "no script" as `possible_shell` found it** (2 lines instead of the 11 of `reads_no_script`).
  It also accepts unquoted values, so `at -q $q -l now <<<'sudo -i'` with `q='b -o'` would lose the floor.

## Refuting the test

- **(a) Genuine red: yes.** `run-verify.sh` with the production hunks reverted: 594 of 857 tests fail.
  With them all 857 pass. Against the code of iteration 3, with the same runner, 159 fail, in the tests
  for points 1 to 4 (`tests/test_gate_opened_shell_stdin.py:183`, `:246`, `:253`, `:260`, `:279`, `:309`)
  and in the loader test. Point 5 is documentation only.
- **(b) Production path: yes.** The tests call the public `nl_shell.gate.classify` with the shipped
  target files. The loader test uses a copy of the shipped `commands.toml` with one entry added.
- **(c) Fixture includes the fault: yes.** The inputs are the commands of the issue and of the sign-off,
  with their shell text. The forms that must stay rejected are tested beside them (`:217`, `:327`).

One case moved: `chroot "$x" ls <<<'sudo -i'` was in the list of rejected forms of iteration 3. Point 1
asks for the opposite, so that list now has `chroot $x ls`.

## Other checks

- **Random commands against the base.** 60,000 commands in both origins: no class, rejection or reason
  was lost, and there was no new "could not class".
- **Random commands against iteration 3.** I read a sample of each kind of change. This found a hole in
  my first version (`chroot "$d" newgrp <<<'sudo -i'` had lost its rejection), which is closed and tested.
- **Quoted against literal.** 6,793 commands with each quoted word replaced by a plain value. In 44
  results the quoted form is lower. In 42 of them iteration 3 is lower too: `at`, `batch`, `script` or
  `runuser` with a later option that the program refuses. In the other 2 my plain value, `x86_64`, is
  itself the name of an opener.
- **Suite** (`run-suite.sh`): 9,315 passed, 12 skipped, **5 failed**, in `test_teacher_client.py` and
  `test_teacher_endpoint.py`. They stop on `PermissionError` for a socket in my sandbox. The same five
  fail on an untouched copy of the base. Check has to confirm them.
- The audit of the option tables passes on this host (10 tests, marker `reference_host`).
- gitleaks finds nothing in the patch, and `git diff --check` is clean. The repository has no formatter.
  I did not run the immutability check; the changed spec has `status: draft`.
- Work limits: about 10 chained `nsenter -t "$p"` end in decision C (iteration 3: 12). The slowest took
  0.1 s.

Not checked by running: `unshare`, `chroot`, `nsenter` and `runuser` starting their shell (root or user
namespaces), and `at`, which is not installed. What the notes say about `at -o` comes from the brief.

## For the harness owner

- The patch is 93 KB (iteration 3: 71 KB). About 8 KB of the growth is tests.
- `.scratch339/` stays in the worktree: logs, scripts and copies of the base and of iteration 3. It is
  untracked and not in the patch.
