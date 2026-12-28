# Build notes: issue 305 / gate-inherit-stdin-feed-in-nested-script, iteration 6

Line numbers are from the base `4786094` unless marked "patched". `L` is the reviewed launcher and
`FEED` is `forbidden stdin feed`.

## Result

- All four sign-off points are done. The design and tests of iteration 5 are kept; its patch was the
  starting point.
- Every "Must be refused" case is `privileged`, rejected, with `FEED`, in both origins. Every "Must
  not gain" and "Already refused" case equals its base verdict.
- **T3 is red in my sandbox**: 5 failures, all `PermissionError` on Unix sockets. The untouched base
  fails the same 5 here. The driver's run has to confirm T3.
- **Human sign-off needed:** this changes what the gate rejects.

## The four points

| Point | What I did |
|---|---|
| 1. `find`, unreadable command | Where an expansion may turn a word into an exec action, the words after it are now judged as a command, readable or not (patched `rules.py:1327`, `:1390-1399`, `:1409`; base `:1146-1183`). `find . $x -name -exec $y ls \;` is refused in both origins. |
| 2. `dpkg` | New list `data_without_long_options` (patched `commands.toml:43`; base after `:33`), checked at patched `rules.py:749-758`. Any `--` word or non-literal word ends the exemption. `dpkg --configure -a --pre-invoke su` is refused and keeps its base reasons; `dpkg -l sudo` does not gain `FEED`. |
| 3. Work limit | The second `find` reading runs only for a `{} +` that the first reading does not take for the end of an action (patched `rules.py:1332-1351`). Otherwise both readings are the same. The chain with 128 prefixes keeps its base verdict and reasons, with `\;` and with a plain `{} +`. |
| 4. Docs | A script with a backslash-newline is listed as a false positive in `policy-gate/v1.md` §4.1, with the `apt install` example, and in the threat model. |

Point 1 also covers two forms of the same fault that the sign-off did not name. I found them in real
bash, and a written-out `sudo` was already refused there:

- `find . -exec echo $x -exec $y ls \;` with `x=';'`: the expansion ends the first action.
- `find . $x -ok echo {} + -exec $y ls \;`: the expansion before the action does it.

## Other changes, by base location (unchanged from iteration 5)

- `gate/__init__.py`: `:177` and `:197-214` pass `fed` and `launched` inward, as `cwd_unplaced` does;
  `:249`, `:261`, `:284` hand them to the rules.
- `gate/parse.py`: rule 1 after `:161`; `shows_every_argument` after `:363`.
- `gate/rules.py`: policy fields `:154-295`; stdin model `:442`; proofs `:585`, `:635`; B′ text
  `:718-743`; §5 rejection `:824`; words that are not all known `:899`; `:978-996` and `:1315` keep
  their decisions on the walker's own value.
- `commands.toml`: rows at `:175`, `:186`, `:241`, `:259`, `:269`, `:356`, `:533`, `:834`.
- `policy-gate/v1.md` §4.1 and §5, `.oss-scanner/threat_model.md` after `:282`,
  `08-crosscutting-concepts.md:70`.

## Refuting my own test

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the production hunks: 368 of 681 tests fail, no
  collection errors. With the patch all 681 pass. The production code of iteration 5 fails 31 of
  them, covering points 1 to 3.
- **(b) Production path? Yes.** The cases call the public `nl_shell.gate.classify` for
  `ubuntu-26.04`: real parser, pinned walker, shipped `commands.toml`, no mock.
- **(c) Fixture includes the fault? Yes.** Each input is the feeding command itself, including the
  exact scripts of the sign-off. In real bash 5.3.9, find 4.10.0 and dpkg 1.23.7, a harmless probe in
  place of `sudo` or `su` did receive the script as its stdin.

## Checks

| Check | Result |
|---|---|
| C4 `run-verify.sh` | PASS |
| T3 `run-suite.sh` | **exit 1**: 5 failed (see above), 7476 passed, 2 skipped |
| T2, host docs checks | pass |
| gitleaks on the 8 changed files | clean (8.21.2 installed; the hook pins 8.30.1) |
| Recorded "before" verdicts against the base source | 548 of 548 match |
| Generated `find`/`dpkg` scripts, 4,881, both origins, against the base | none lowered, no reason lost, only `FEED` added |
| The same scripts against iteration 5 | no refusal lost |
| 13 mutants of this round's logic | all caught (2 survived at first; I added a case for each) |
| 11,682 generated scripts in real bash | the feed reached the stand-in in 1,096; all refused except 32, below |

The 32 are `setsid` scripts. 31 have a variable as the command (`setsid $y ls`), which is the
documented gap for unclassified commands. One is `setsid true`, which starts no `sudo`: a late write
by a detached earlier script. `dpkg` was a stub in this run.

## To judge at sign-off

- **Work limit, not fully gone.** Two forms with 128 `env -i` prefixes still exhaust the allowance,
  are refused and lose their base reasons: `(find . -exec … {} +)` in a compound command, which needs
  the second reading, and `setsid find . -exec … \;`, which has its own second reading at patched
  `rules.py:759-766`. Point 3 named only the `find` reading, so I left `setsid` alone.
- **Gaps I confirmed in real bash and left open.** They show no elevation on the base either. I added
  them to the threat model's list:
  - `find . -name $x sudo ls \;` with `x='a -exec'`: the variable holds the whole action. Refusing it
    would also refuse `find /usr/bin -name $x -o -name sudo`.
  - `xargs -a $x -I $y ls` with `x='f -E'`: the same fault as point 1, in `xargs`.
  - `dpkg --pre-invoke=su`: the name is inside a longer word.
- **New false positives** from the `dpkg` rule: `dpkg --list sudo`, `dpkg --status sudo`. The first is
  named in the spec.
- The false positives and the `systemd-run` deviation from iteration 5 stand as they were.
  `systemd-run` and `run0` were not run live.

## Ruled out

- **Moving `dpkg` to `data_without_options`:** it breaks the pinned `dpkg -l sudo` (a mutant shows it).
- **Skipping the second reading only when there is no `+` at all:** the check is one condition shorter,
  but `find . -exec <128 prefixes> true {} +` would still lose its base verdict (a mutant shows it).

## Housekeeping

- Both listed external dependencies were present. No other one was needed.
- Untracked scratch is in `.pdca-scratch/` in the worktree, not in the patch.
- Nothing was committed to a branch, pushed or opened as a PR. The immutability check needs a commit,
  so I made one unreferenced commit object, as the driver's own gate does.
