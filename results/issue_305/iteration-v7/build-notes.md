# Build notes: issue 305 / gate-inherit-stdin-feed-in-nested-script, iteration 7

Line numbers are from the base `4786094` unless marked "patched". `L` is the reviewed launcher and
`FEED` is `forbidden stdin feed`.

## Result

- All five sign-off points are done. The iteration 6 patch was the starting point; its design stands
  and all its test cases still pass.
- Every form in points 1 and 2 is `privileged`, rejected, with `FEED`, in both origins, and keeps
  every base reason. The forms in point 3 equal their base verdict.
- **T3 is red in my sandbox**: 5 failures, all `PermissionError` on Unix sockets. The untouched base
  fails the same 5 here. The driver's run has to confirm T3.
- **Human sign-off needed:** this changes what the gate rejects.

## The five points

| Point | What I did |
|---|---|
| 1. Braces, `find` | The gate now makes the words bash makes of a brace list and judges the feed by those (patched `find_actions`, `rules.py:1407`; base `rules.py:1146`). |
| 2. Braces, wrappers | The same for a wrapper's own words up to its command (patched `rules.py:1127`; base `:898`) and for an unclassified command (patched `:888`; base `:679`). |
| 3. No overreach | All four forms are pinned to their exact base verdict, as is `find . -name $x sudo ls \;`. |
| 4. Docs | Gaps (a) and (b) are in the threat model (patched `:320-323`) and in §4.1 (patched `:330`). The sentence on expansions that become an action is rewritten. |
| 5. Work limit | Stated where the allowance is described (base `v1.md:471`, patched `:618`). Allowance and earlier readings are unchanged. |

The new file `gate/braces.py` (148 lines) does the expansion. It stops at 1,024 words or 32,768
characters read; beyond that the command is refused.

**Why not match the listed forms only.** I first considered looking for an action inside the brace
word. In real bash the same leak exists in `flock {f,sudo} ls`, `timeout {5,$y} ls`,
`timeout {5,env} A=1 $y ls` and `sh -c '"$@"' _ {timeout,5,sudo} ls`, none of which such a match
sees. Reading bash's own words covers them. It also keeps `find . -name {x,-ok} sudo ls \;` and
`apt install {vim,sudo}` free of the refusal, because the four proofs still apply.

## Where the sign-off text and the code differ

- It says `timeout {5,sudo} ls` has `requests elevation` today. It does not, neither on the base nor
  in iteration 6: the reasons are `not allowlisted`, `indeterminate inner command` and `OPAQUE`. I
  pinned what the base gives.

## Refuting my own test

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the production hunks: 445 of 798 tests fail, no
  collection errors. With the patch all 798 pass. Against the production code of iteration 6, 71 of
  them fail.
- **(b) Production path? Yes.** The acceptance cases call the public `nl_shell.gate.classify` for
  `ubuntu-26.04`: real parser, pinned walker, shipped `commands.toml`, no mock. Three small tests
  call `braces.expand` directly and import it inside the test, so the red leg still collects.
- **(c) Fixture includes the fault? Yes.** Each input is the feeding command itself, including the
  exact scripts of the sign-off. In real bash 5.3.9 and find 4.10.0 a harmless probe in place of
  `sudo` did receive the script as its stdin in the forms of points 1 and 2.

## Checks

| Check | Result |
|---|---|
| C4 `run-verify.sh` | PASS |
| T3 `run-suite.sh` | **exit 1**: 5 failed (see above), 7593 passed, 2 skipped |
| T2, host docs checks | pass |
| gitleaks on the 9 changed files | clean (8.21.2 installed; the hook pins 8.30.1) |
| Recorded "before" verdicts against the base source | 648 of 648 match |
| `braces.expand` against real bash, 13,577 random words, final code | no difference. Earlier seeds showed 2, both in words with an apostrophe inside `"${v:-…}"`; there the gate makes extra words, which can only add a refusal |
| 12,000 commands folded into brace lists, both origins, against the base | none lowered, no reason lost, only `FEED` added |
| The same against iteration 6 | no refusal lost |
| 22 mutants of this round's logic | all caught (4 survived at first; I added a case for each) |
| 5,000 folded scripts in real bash | the feed reached the stand-in in 1,116; 1,111 refused. The other 5 are gap (b) |

## To judge at sign-off

- **Gap (b) is wider than the one example.** It covers any variable behind a list that holds only
  options or values, such as `timeout {-k,5} 5 $y ls`. I left it open because point 4 says docs only.
  Also reading lists with a word that starts with `-` would be one more condition in `may_start`
  (patched `rules.py:788`). In a trial copy that refused `xargs -a {f,-E} x $y ls` and
  `timeout {-k,5} 5 $y ls`, but not `timeout -k {5,5} $y ls`. I did not measure what else it refuses.
- **Work limit.** The three documented forms still hold 125, 125 and 126 prefixes, as in iteration 6.
  Commands whose brace list needs the new reading hold fewer than before:

  | Form, with chained `env -i` | Iteration 6 | Now |
  |---|---|---|
  | `find . -exec … true \; -name {x,-exec} true \;` | 178 | 126 |
  | `find . -exec … echo {env,b} \;` | 178 | 125 |
  | `find . -name {x,-exec} … true \;` | over 260 | 178 |
  | nested `timeout {5,env}` | 103 | 30 |

  A brace list without an action or a command, as in `find /usr/{bin,sbin}`, costs nothing extra.
- **New false positives.** A name in a list counts like the written-out name, so
  `cp /usr/bin/{su,sudo} /x` is refused in a fed script, and so is a list of all two-letter words,
  which contains `su`. A list that ends a `find` action (`-exec which {sudo,\;}`) is refused too.
- **Not changed:** a command with a feed of its own, such as `timeout {5,sudo} ls <<< y`, keeps its
  base verdict. The brief puts the direct form out of scope.
- The false positives and the `systemd-run` deviation of earlier iterations stand as they were.
  `systemd-run` and `run0` were not run live.

## Changes from earlier iterations, by base location

- `gate/__init__.py`: `:177` and `:197-214` pass `fed` and `launched` inward, as `cwd_unplaced` does;
  `:249`, `:261`, `:284` hand them to the rules.
- `gate/parse.py`: rule 1 after `:161`; `shows_every_argument` after `:363`.
- `gate/rules.py`: policy fields `:154-295`; stdin model `:442`; proofs `:585`, `:635`; B′ text
  `:718-743`; §5 rejection `:824`; words that are not all known `:899`; `find` `:1146-1183`;
  `:978-996` and `:1315` keep their decisions on the walker's own value.
- `commands.toml`: the table after `:33`; rows at `:175`, `:186`, `:241`, `:259`, `:269`, `:356`,
  `:533`, `:834`.
- `policy-gate/v1.md` §4.1 and §5, `.oss-scanner/threat_model.md` after `:282`,
  `08-crosscutting-concepts.md:70`.

## Housekeeping

- Both listed external dependencies were present. No other one was needed.
- Untracked scratch is in `.pdca-scratch/` in the worktree, not in the patch.
- Nothing was committed to a branch, pushed or opened as a PR. The immutability check needs a commit,
  so I made one unreferenced commit object, as the driver's own gate does.
