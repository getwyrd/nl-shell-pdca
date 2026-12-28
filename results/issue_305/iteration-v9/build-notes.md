# Build notes: issue 305 / gate-inherit-stdin-feed-in-nested-script, iteration 9

Line numbers are from the base `4786094` unless marked "patched". `L` is the reviewed launcher and
`FEED` is `forbidden stdin feed`.

## Result

- All three sign-off points are done. I started from the iteration 8 patch and changed only what they
  name. All its test cases still pass.
- **T3 is red in my sandbox**: 5 failures, all on Unix sockets, which the sandbox blocks. The untouched
  base fails the same 5 here. The driver's run has to confirm T3.
- **Human sign-off needed:** this changes what the gate rejects.

## The three points

| Point | What I did |
|---|---|
| 1. Plus-sign ranges | Only a zero at the start or after a `-` pads a range (patched `braces.py:162`). `flock run{+00..+00} $y ls` is refused, and `{+01..05}` stays padded. The test compares every pair of sign and zeros with real bash. |
| 2. Word splitting | A word of a brace list counts as an action when it shows the whole action beside an expansion (patched `rules.py:469`, `:1451`, `:1464`, `:1474`). The script from the sign-off is refused, also with `-execdir`, `-ok` and `-okdir`. |
| 3. Docs | Policy-gate v1 (*Brace lists*, *Open gaps*, *Work limits*) and the threat model name the gap inside a brace list and the eight nested `find $x -exec`. The allowance is unchanged. A test pins 7 as kept and 8 as refused. |

Three things about point 2 that the sign-off did not spell out:

- **The command can be in the same word.** `find . -name {.,-exec${z}sudo} ls \;` runs `sudo ls` with
  the feed when `z=" "`. What the word shows after the action now counts as the start of an unreadable
  command, so this is refused.
- **Quoted expansions count too.** In bash 5.3.9 `-true"$@"-exec` gives `-exec` as its own word, and so
  does a quoted name reference to `a[@]`.
- **An action inside the expansion counts**, as in `-true${z:- -exec}`, because the source shows it.

The check reads the text of the word and not the walker's parts, because the walker makes one part of
`$z-exec$w` and the action would stay hidden.

## Refuting my own test

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the production hunks: 564 of 971 tests fail, no
  collection errors. With the patch all 971 pass. Against the production code of iteration 8, 43 fail.
- **(b) Production path? Yes.** The acceptance cases call the public `nl_shell.gate.classify` for
  `ubuntu-26.04`: real parser, pinned walker, shipped `commands.toml`, no mock. A few small tests call
  `braces.expand` directly and import it inside the test, so the red leg still collects.
- **(c) Fixture includes the fault? Yes.** Each input is the feeding command itself, including every
  script named in the sign-off.

## Checks

| Check | Result |
|---|---|
| C4 `run-verify.sh` | PASS |
| T3 `run-suite.sh` | **exit 1**: 5 failed (see above), 7766 passed, 2 skipped |
| T2, host docs checks, gitleaks on the 9 files | pass |
| Recorded "before" verdicts against the base source | 804 of 804 match |
| Number ranges against real bash 5.3.9 | 6,480 words, no difference (iteration 8: 1,280 wrong). Of long ranges only both ends are compared, as the gate samples them |
| 40,000 random commands, both origins, against the base | no class lowered, no reason or rejection lost, only `FEED` added, root input unchanged |
| The same against iteration 8 | no refusal lost, 1,278 verdicts gained one |
| Random `find` scripts in real bash with a harmless stand-in for `sudo` | 50,000 scripts on the final code. The stand-in got the feed in 1,300, and 1,299 were refused. The other one is the gap of point 3: `find … -name {.$z,…} env $y ls` with `z=" -exec"` |
| Slow inputs up to 8 KB | slowest 1.0 s (iteration 8: 0.9 s). Nearly all of it is the walker's `lex_word`, as before |
| Documented work limits | unchanged: 125, 125, 126, 30 and 7. The stall input still takes 0.02 s |
| 30 mutants of this round's logic | all caught (5 survived at first; I removed a redundant check and added cases) |

The random `find` scripts are built around visible actions, so they do not measure how often a harmless
command is refused.

## To judge at sign-off

- **Partly visible action: not refused, now documented.** `{.,-ex${z}x}` with `z="ec "` falls between
  "visible" and "wholly inside a variable". I took the narrow reading, because the iteration 8 case
  `find . -name {a$z,-e$z.c} -name sudo` must keep its verdict and has the same shape.
- **Command wholly in the value beside the action: not refused, now documented.**
  `{.,-exec$z} ls` with `z=" sudo"`. The iteration 8 case `{x,-exec$z} true` must keep its verdict.
- **Outside a brace list nothing changed.** `find . -name .$z-exec sudo ls \;` with `z=" "` is still not
  refused, although `sudo` is written out. This round covers brace lists only. The gap is now
  documented; it would make a sensible follow-up issue.
- **New false positives**, all in a list in a fed `find`: text right after an expansion that follows an
  action (`{a,-exec$z.c} true`), and a quoted expansion that in fact gives one word
  (`-true"$z"-exec`) before an unreadable command.
- The false positives and gaps of earlier iterations stand as they were. `systemd-run` and `run0` were
  not run live.

## Changes by base location

- This round: `gate/rules.py` after `:377` (the helper) and `find` at `:1146-1183`; `gate/braces.py` is
  a new file; `policy-gate/v1.md` after `:207` and `:467`; `.oss-scanner/threat_model.md` after `:282`.
- Earlier iterations, unchanged:
  - `gate/__init__.py`: `:177` and `:197-214` pass `fed` and `launched` inward, as `cwd_unplaced` does;
    `:249`, `:261`, `:284` hand them to the rules.
  - `gate/parse.py`: rule 1 after `:161`; `shows_every_argument` after `:363`.
  - `gate/rules.py`: policy fields `:154-295`; stdin model `:442`; allowance `:509`; proofs `:585`,
    `:635`; B′ text `:718-743`; §5 rejection `:824`; words that are not all known `:899`; `:978-996`
    and `:1315` keep their decisions on the walker's own value.
  - `commands.toml`: the table after `:33`; rows at `:175`, `:186`, `:241`, `:259`, `:269`, `:356`,
    `:533`, `:834`.
  - `policy-gate/v1.md` §4.1 and §5, `08-crosscutting-concepts.md:70`.

## Housekeeping

- Both listed external dependencies were present. No other one was needed.
- One `sed` over the instance's `pdca.toml` was denied by the permission rules. I had read the file
  with `cat` just before and did not need the rest.
- Scratch files are in `.pdca-tool-cache/probe/` in the output directory, not in the patch. Two small
  bash scripts went to the sandbox's `$TMPDIR` first.
- Nothing was committed to a branch, pushed or opened as a PR. The immutability check needs a commit,
  so I made one unreferenced commit object, as the driver's own gate does.
