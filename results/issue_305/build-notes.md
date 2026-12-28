# Build notes: issue 305 / gate-inherit-stdin-feed-in-nested-script, iteration 10

Line numbers are from the base `4786094` unless marked "patched". `L` is the reviewed launcher and
`FEED` is `forbidden stdin feed`.

## Result

- All three sign-off points are done. I started from the iteration 9 patch and changed only what they
  name. All its test cases still pass.
- **T3 is red in my sandbox**: 5 failures, all on Unix sockets, which the sandbox blocks. The untouched
  base fails the same 5 here. The driver's run has to confirm T3.
- **Human sign-off needed:** this changes what the gate rejects. The sign-off also asked for a
  completed security review, which is a Check step.

## The three points

| Point | What I did |
|---|---|
| 1. Long range numbers | A range with an end or step of more than 18 digits now raises `Unfollowed`, so the command is refused (patched `braces.py:21-24`, `:160-166`). The four scripts from the sign-off are refused for both origins and keep their base reasons. |
| 2. Test | Two new comparisons with real bash (patched test `:1089`, `:1104`): ends and steps with 18, 19, 20, 41 and 5,001 digits, all signs, numbers and letters, plus values around bash's largest number. A list that is not followed passes. The tests also pin how many lists are followed, so refusing everything would fail. |
| 3. Docs | The gap is in the threat model (patched `:303-305`, `:336`) and in policy-gate v1 §4.1 (patched `:297`, `:370`). The sentence "A brace list cannot hide …" is gone. Both now name the 18-digit limit. |

**Why refuse instead of reading the number without its zeros:** the sign-off allowed both. Refusing is
one check and fails closed. It also covers numbers that are too large for bash. The price is the false
positive listed below.

## The example in point 3 is not caused by the sampling

`y=sudo; flock run{-10..10} $y ls` is documented as you asked, and the gate indeed does not see `run0`.
But it would not be refused with every number read either: the word after `run0` is `run1`, not `$y`.
`flock run{-3..3} $y ls`, where the gate reads all seven numbers, is not refused for the same reason. In
real bash, with harmless stand-ins, `flock` started `run-9`.

The sampling does decide `flock run{-10..10}{,$y} ls`, where bash makes `run0 run0$y`. With every number
read, that one is refused. I added it to both documents next to your example, and a test pins both as
documented gaps.

## Refuting my own test

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the production hunks: 578 of 989 tests fail, no
  collection errors. With the patch all 989 pass. With only this round's check undone, 13 fail: the four
  scripts for both origins and five of the six new comparisons. The sixth covers 18 digits, which
  already worked.
- **(b) Production path? Yes.** The acceptance cases call the public `nl_shell.gate.classify` for
  `ubuntu-26.04`: real parser, pinned walker, shipped `commands.toml`, no mock. The comparisons call the
  production `braces.expand` and import it inside the test, so the red leg still collects.
- **(c) Fixture includes the fault? Yes.** Each input is the feeding command itself, including every
  script named in the sign-off. The words are compared with what `/usr/bin/bash` 5.3.9 prints.

## Checks

| Check | Result |
|---|---|
| C4 `run-verify.sh` | PASS |
| T3 `run-suite.sh` | **exit 1**: 5 failed (see above), 7784 passed, 2 skipped |
| T2, host docs checks, gitleaks on the 9 files | pass |
| 12,000 random range words against real bash | no list taken for text. 3,931 the same, 7,256 not followed, 813 that bash itself rejects (unclosed backtick) |
| 36,000 verdicts on random commands with ranges, against the base | no class lowered, no rejection lost, only `FEED` added, input without a feed unchanged. One command lost its reasons to the budget error (below) |
| The same against iteration 9 | no refusal lost, 2,738 verdicts changed. 4 of them now get `FEED` instead of a budget error, the rest gained the refusal |
| Inputs of up to 8 KB full of long numbers | at most 0.02 s |
| 9 mutants of the new check and patterns | all caught |

## To judge at sign-off

- **New false positive:** in a fed script, a harmless command with a range number of more than 18 digits
  is refused, such as `touch {1..0000000000000000003}`. That includes numbers above 2^63-1, which bash
  leaves as text. `echo` with such a range is not refused.
- **Budget error on a short command, unchanged from iteration 9:** `find . }{b..A}{Z..Z..12}{z..a} \;`
  makes 884 words and ends in the budget error, without its base reasons. It fails closed and falls
  under the exception in *Work limits*, but it needs no nested `find`.
- The false positives and gaps of earlier iterations stand as they were. `systemd-run` and `run0` were
  not run live.

## Changes by base location

- This round: `gate/braces.py` (a new file); `policy-gate/v1.md` after `:207`;
  `.oss-scanner/threat_model.md` after `:282`; the test file.
- Earlier iterations, unchanged:
  - `gate/__init__.py`: `:177` and `:197-214` pass `fed` and `launched` inward, as `cwd_unplaced` does;
    `:249`, `:261`, `:284` hand them to the rules.
  - `gate/parse.py`: rule 1 after `:161`; `shows_every_argument` after `:363`.
  - `gate/rules.py`: policy fields `:154-295`; word helpers after `:377`; stdin model after `:442`;
    allowance after `:510`; proofs `:584-588`, `:635`; B′ text `:718-743`; §5 rejection `:824`; words
    that are not all known `:899`; `find` `:1143-1183`; `:978-996` and `:1315` keep their decisions on
    the walker's own value.
  - `commands.toml`: the table after `:33`; rows at `:183`, `:194`, `:241`, `:259`, `:269`, `:363`,
    `:539`, `:842`.
  - `policy-gate/v1.md`: `:155-163` and `:278-305` (§4.1), `:468` (*Work limits*), `:491` (§5);
    `08-crosscutting-concepts.md:70`.

## Housekeeping

- Both listed external dependencies were present. No other one was needed.
- Scratch files are in `.pdca-tool-cache/` in the output directory, not in the patch. A few went to the
  sandbox's `$TMPDIR`. I used one `rm -rf` on a scratch path in the output directory that did not exist
  yet, so it removed nothing.
- Nothing was committed to a branch, pushed or opened as a PR. The immutability check needs a commit,
  so I made one unreferenced commit object, as the driver's own gate does.
