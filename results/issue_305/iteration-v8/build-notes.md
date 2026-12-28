# Build notes: issue 305 / gate-inherit-stdin-feed-in-nested-script, iteration 8

Line numbers are from the base `4786094` unless marked "patched". `L` is the reviewed launcher and
`FEED` is `forbidden stdin feed`.

## Result

- All three sign-off points are done. I started from the iteration 7 patch and changed only its brace
  handling. All its test cases still pass.
- I found and closed one more hiding place in the same scan, which the sign-off did not name: a list
  with `..` right before a `}` (below).
- **T3 is red in my sandbox**: 5 failures, all `PermissionError` on Unix sockets. The untouched base
  fails the same 5 here. The driver's run has to confirm T3.
- **Human sign-off needed:** this changes what the gate rejects.

## The three points

| Point | What I did |
|---|---|
| 1. Stall | The input from the sign-off takes 0.02 s, as on the base (iteration 7: 20 s), and keeps its base reasons. Reading a list spends the shared allowance. Each list is read once, also one that is not followed (patched `rules.py:621`). Lists behind a wrapper's own words wait until one of its own lists shows a command (patched `rules.py:801`). |
| 2. Letter ranges | A range now gives bash's raw characters, so its backslash quotes the next character and disappears, also at the end of a word (`sudo{a..Z..5}`) (patched `braces.py:45`, `:157`). |
| 3. `find` | A word of a list that is not literal and may be an exec action counts as one, in every place where a written `-exec` does (patched `rules.py:402`, `:1438`, `:1479`, `:1517`, `:1525`). |

- **Linear scan.** Iteration 7 read the text after a list again for every word before it. The scan now
  reads it once and counts the words before it makes any. Without that, charging the scan would have
  used up the allowance for ordinary lists. The stall input leaves only 399 of 32,768 units on the base.
- **Test for point 1.** It counts Python calls, not time: about 120,000 now, over 3 million in
  iteration 7, limit 500,000.
- **`-ok$z` is refused** too. The brief accepts a wrapper as proof only when its words are literal, and
  `find x -ok$z sudo ls \;` without a list was refused already.

## Found on the way

`flock {x..},sudo} ls` and `find . -name {x..},-exec} sudo ls \;` were not refused. In bash 5.3.9 a
`..` right before a `}` starts no range, so the list goes on and `sudo` runs with the feed. Iteration 7
took the word for plain text. Fixed at patched `braces.py:96`, with a test for both.

`find . $'-exec' $y ls \;` is now refused as well. It has no list, but it follows from the same check.

## Refuting my own test

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the production hunks: 515 of 888 tests fail, no
  collection errors. With the patch all 888 pass. Against the production code of iteration 7, 69 fail.
- **(b) Production path? Yes.** The acceptance cases call the public `nl_shell.gate.classify` for
  `ubuntu-26.04`: real parser, pinned walker, shipped `commands.toml`, no mock. A few small tests call
  `braces.expand` directly and import it inside the test, so the red leg still collects.
- **(c) Fixture includes the fault? Yes.** Each input is the feeding command itself, including every
  script named in the sign-off.

## Checks

| Check | Result |
|---|---|
| C4 `run-verify.sh` | PASS |
| T3 `run-suite.sh` | **exit 1**: 5 failed (see above), 7683 passed, 2 skipped |
| T2, host docs checks, gitleaks on the 9 files | pass |
| Recorded "before" verdicts against the base source | 724 of 724 match |
| Brace words against real bash 5.3.9 | about 540,000 systematic words and 116,000 random ones with quotes and expansions. The only differences are long number ranges, which the gate samples on purpose |
| 30,000 random scripts, both origins, against the base | no class lowered, no reason or rejection lost, only `FEED` added |
| The same against iteration 7 | 4 scripts lost a refusal; I traced each, and all were wrong refusals (see below) |
| 15,000 random scripts in real bash with a harmless stand-in for `sudo` | the stand-in got the feed in 1,103; 1,050 refused. The other 53 all have an unreadable `$y` as the command, in a documented gap |
| 1,437 inputs built to be slow, up to 7.9 KB | slowest 0.11 s (base 0.05 s) |
| Documented prefix limits | unchanged: 125, 125, 126, and 30 nested `timeout {5,env}` |
| 25 mutants of this round's logic | all caught (11 survived at first; I added a case for each) |

The refusals that are gone: in one, a backslash made by a range escapes the following `$`, so bash gets
the literal name `sudo$z`. In the other three, `find` runs a program literally named `-exec`, `-k` or `-ok`.
`flock su{d..{d,e}}o ls` is also no longer refused, because bash makes no second list of it.

## To judge at sign-off

- **Harmless scripts with many large lists are now refused** with only the budget error, which costs
  them their base reasons. This follows from charging the scan. The limit is about ten different lists
  of 1,024 words. Short lists hardly matter: 308 commands with three names each still pass. Policy-gate
  v1 (*Work limits*) says so.
- **New false positive:** `find "$dir"{,/sub} -name x` in a fed script. `"$dir"` may be an action, and
  the word after it is then an unreadable command. `find "$HOME"/{src,doc} …` is not affected.
- **Open gap, now documented:** `find . -exec$z $y ls \;` without a list. A readable `sudo` there is
  refused, an unreadable command word is not. I left it because this round covers brace lists only. It
  would be a small change: drop the `_Listed` condition in `is_action` (patched `rules.py:1438`) for
  words that show part of the action.
- The false positives and gaps of earlier iterations stand as they were. `systemd-run` and `run0` were
  not run live.

## Changes from earlier iterations, by base location

- `gate/__init__.py`: `:177` and `:197-214` pass `fed` and `launched` inward, as `cwd_unplaced` does;
  `:249`, `:261`, `:284` hand them to the rules.
- `gate/parse.py`: rule 1 after `:161`; `shows_every_argument` after `:363`.
- `gate/rules.py`: policy fields `:154-295`; stdin model `:442`; allowance `:509`; proofs `:585`,
  `:635`; B′ text `:718-743`; §5 rejection `:824`; words that are not all known `:899`; `find`
  `:1146-1183`; `:978-996` and `:1315` keep their decisions on the walker's own value.
- `commands.toml`: the table after `:33`; rows at `:175`, `:186`, `:241`, `:259`, `:269`, `:356`,
  `:533`, `:834`.
- `policy-gate/v1.md` §4.1 and §5 (this round: *Brace lists*, *Open gaps*, *Work limits*),
  `.oss-scanner/threat_model.md` after `:282`, `08-crosscutting-concepts.md:70`.

## Housekeeping

- Both listed external dependencies were present. No other one was needed.
- One read of `iteration-v7/patch.diff` was denied by the permission check, and I did not open that file
  again. I had already applied the patch to the worktree, as the brief asks to keep that design, and
  read the code there.
- Scratch files are in `.pdca-tool-cache/probe/` in the output directory, not in the patch.
- Nothing was committed to a branch, pushed or opened as a PR. The immutability check needs a commit,
  so I made one unreferenced commit object, as the driver's own gate does.
