# Build notes: issue 339, stdin of opened shells (iteration 3)

Line numbers are those of the patched tree on the base `64f0207` (main `2ea4d5e` plus #171).
I started from the patch of iteration 2. The table `opens_shell`, the reading of stdin and the proof
of "a command of its own" are unchanged. Only the rejected point is new.

## The finding, and what I changed

In iteration 2 one non-literal word ended the reading of the words. That is right for the *proof* of a
command. It was wrong for the *search for shell text*: `runuser "$u" -c 'rm -rf ~'` lost the floor at
the terminal. The two are now separate:

- `open_shell` (`src/nl_shell/gate/rules.py:1110`) still proves a command only from literal words.
- `possible_shell` (`:1184`) reads all words and only raises.
- `command_starts` (`:1226`) gives each place where the command can start when a word is not read.
- `shell_behind` (`:1272`) adds the floor when a wrapper hides its command (`unshare env "$x"`).

The same hole was open for forms the finding did not list. They are closed too:

- options cut short, which getopt accepts: `--comm=…`, `--roo /srv bash …`, `--for --moun bash …`
- options whose end is not literal: `--command="rm -rf $d"`, `-f"$job"`
- the command word itself: `unshare "$SHELL" -c …`
- brace lists: `runuser bob {-c,'…'}`
- split strings: `unshare env -S 'bash -c ls'` (`rules.py:1669`)

Docs: `docs/design/specs/policy-gate/v1.md:426`, `.oss-scanner/threat_model.md:482`,
`docs/design/architecture/08-crosscutting-concepts.md:104`. Vectors: 22, of which 5 are new.

## Alternatives I rejected

- **Floor for every command that is not proven, also at the terminal** (1 line: drop the return for a
  terminal stdin). It makes `nsenter -t $(pidof x) -n ss` and `chroot "$d" ls` destructive.
- **Any later word that names a shell counts** (about 5 lines in place of the 45 of
  `command_starts`). It makes `chroot "$d" useradd -m -s /bin/bash bob` and
  `chroot "$d" apt-get install -y bash curl` destructive. Both stay `mutating` now, and are tested.

## Verdicts that rise

New in this iteration, all to `destructive` and not rejected, unless behind `sudo`:

- the forms above
- `unshare $x ls` and `unshare $opts`, because the command word is not readable
- `runuser bob $x`
- a wrapper with a row whose command is unclear, behind an opener: `unshare timeout "$t" ls`. The
  direct form `timeout "$t" ls` is `privileged` and rejected as a proposal on the base.
- a false alarm that stays: `chroot "$d" ls /bin/bash /bin/sh`, because `$d` could be an option

From before, unchanged:

- A shell as the command of an opener: `unshare --fork bash <<<'ls'`, `unshare bash -c …`,
  `chroot /mnt sh x.sh`.
- `sudo unshare`, `sudo chroot /mnt`, `sudo setarch x86_64`, `sudo runuser - bob` and `sudo fakeroot`
  at the terminal: "opens a shell", rejected as proposals. The same with a file or unknown stdin:
  `OPAQUE`, rejected as proposals.
- `capsh -- …`, `at -f job now`, `runuser -c …`, `runuser USER ARG…`, `xargs unshare`: `destructive`.
- A command that is not proven, with a stdin that is not the terminal: `chroot "$dir" ls </dev/null`
  is `destructive`. With literal text that mentions `sudo` it is rejected, also when typed. **This is
  the open question for you in the deferred findings; I did not change it.**

## Gaps that stay (in the spec and the threat model)

- A word whose value is itself the option or the shell: `at "$x" job now` with `x=-f`, or
  `chroot $d` with `d='/ sh x.sh'`. Nothing in the text shows it.
- An opener behind a wrapper without a row (`ionice unshare`), `systemd-nspawn --pipe`, and `ssh`.
- The text of a pipe and of `-c` is not read, so only the floor shows there.
- `at -f job` where `job` is a symlink to `/dev/stdin` (a deferred finding). `names_a_file` judges the
  path as text, as it does for redirects on the base. This one is not in the spec.

## Refuting the test

- **(a) Genuine red: yes.** `run-verify.sh` with the production hunks reverted: 460 of 613 tests fail.
  With them all 613 pass. The new test file against the code of iteration 2: 184 fail, all in the two
  new tests (`tests/test_gate_opened_shell_stdin.py:233` and `:275`).
- **(b) Production path: yes.** The tests call the public `nl_shell.gate.classify` with the shipped
  target files. The loader tests use a copy of the shipped `commands.toml` with one entry added.
- **(c) Fixture includes the fault: yes.** The inputs are the commands of the issue and of the finding,
  with the shell text in them. Each literal spelling runs beside its non-literal ones.

## Other checks

- **One word replaced.** 9,096 checks: commands that have the floor, with one word made non-literal.
  Iteration 2 lost the floor in 5,406 of 9,012. Now 240 do (120 commands, both origins). In 228 the
  replaced word is itself the option that marks the code (`at "$v" job now` for `-f`,
  `unshare script "$v" ls` for `-c`). In the other 12 `runuser` should refuse the command, because it
  has no option `-n` (`runuser -u bob nice -n 5 "$v" x`).
- **Random commands against the base.** 32,000 commands in both origins: no class, rejection or reason
  was lost, and there was no new "could not class".
- **Random commands against iteration 2.** 24,000 commands: class and rejection never fell. Five `capsh`
  commands lost the extra reason "indeterminate option", because their brace list is now read.
- **Suite** (`run-suite.sh`): 9,071 passed, 12 skipped, **5 failed**. The five are in
  `test_teacher_client.py` and `test_teacher_endpoint.py`. They stop on `PermissionError` for a socket
  in my sandbox, and the same five fail on an untouched copy of the base. Check has to confirm them.
- The audit of the option tables passes on this host (10 tests, marker `reference_host`).
- Docs links, ADR index and the docs-check tests pass. gitleaks finds nothing. There is no formatter. I
  did not run the immutability check; the changed spec has `status: draft`.
- Work limits: 181 chained `unshare`, 12 chained `unshare sudo` or 13 chained `nsenter -t $p` end in
  decision C. The slowest took 0.1 s.

Not checked by running: `unshare`, `chroot`, `nsenter` and `runuser` starting their shell (root or user
namespaces), and `at`, which is not installed. The facts about the source of at in the spec come from
iteration 2; I did not read that source again.

## For the harness owner

- One command of mine was refused by an Edit deny rule. It copied the brief into my scratch directory,
  used `git add -N` and `git reset` on the worktree index, and started the C4 runner. I then built the
  diff without the index and without the copy, and started the runner on its own. Nothing was written
  to the instance or the bundle.
- `.scratch339/` stays in the worktree: logs, scripts and copies of the base and of iteration 2. It is
  untracked and not in the patch.
