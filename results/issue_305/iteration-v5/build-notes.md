# Build notes: issue 305 / gate-inherit-stdin-feed-in-nested-script

Line numbers are from the base `4786094` unless marked "patched". `L` is the reviewed launcher,
`FEED` is `forbidden stdin feed`, `OPAQUE` is `runs code the gate cannot read`.

## Result

- Every "Must be refused" case of the brief is `privileged`, rejected, with `FEED`, in both origins.
- Every "Must not gain" and "Already refused" case equals its base verdict: class, rejection, reasons.
- On refused cases the feed adds exactly one reason, `FEED`. All base reasons stay.
- **Human sign-off needed:** this changes what the gate rejects (brief, Threat-model inputs).

I kept the design of iteration 4 (its findings were about the implementation) and fixed those
findings. Its patch was the starting point.

## The findings of the last round

| Finding | What I did |
|---|---|
| Tests do not compare with the base verdict | Each case now carries the class, rejection and full reason set that `4786094` returned for that same command and origin. Refused cases must equal that set plus `FEED`; the others must equal it exactly. The table was generated from the base source and checked against it: 500 of 500 verdicts match. |
| `find … {} +` lets the feed through | Fixed, and wider than reported: `{}"" +` also leaked in a plain statement, because bash passes `{}` there. The feed is now judged by a reading that ends an action where find does (patched `rules.py:1316`). The base reading (`rules.py:1166`) is untouched, because changing it would lose the rejection of some proposals. |
| Loader variable through `--property`; other machine or root | Names behind `systemd-run`, `run0`, `machinectl shell`, `snap-confine` and `busybox` now prove nothing (`names_unproven`). |
| Relative `stderr`, `1`, `2` as the feed | Added in `_names_a_file` (patched `parse.py:162`). Like its peer `_may_be_descriptor` (`parse.py:152`) it counts them only alone or in `dev`/`fd`, so `data/1` and `data/stdin` are ordinary files again. |

## Found on the way

- **An option's value can be the command.** `xargs -a $x -I sudo ls` with `x='f -E'`, and
  `xargs -a f -I \  sudo ls`, hand the pipe to the command in real bash. The gate read `sudo` as the
  value of `-I` and saw nothing. Now, when the words up to the command are not all known, every whole
  word counts as a possible command for the feed.
- The same inside `find`: `-samefile -name -exec sudo …`, and `$x='a ; -fprintf'`.
- `systemd-run -p StandardInput…` names a stdin itself, so rule 2 does not hold there.

## Changes, by base location

- `gate/__init__.py`: `:177` and `:197-214` pass `fed` and `launched` inward, as `cwd_unplaced` does
  (the cited peer); `:249`, `:261`, `:284` hand them to the rules.
- `gate/parse.py`: after `:161` rule 1 (`_names_a_file`, `may_keep_stdin`); after `:363`
  `shows_every_argument`.
- `gate/rules.py`:
  - `:154-295` decode and validate the new row fields and the `inherited_feed` table
  - `:442` `_Input`: the walker's kind, plus the separate fact "may be the feed of the shell"
  - `:585` `conservative` checks every whole word, and drops proofs that rest on a name
  - `:635` `feed_only`, `input_after` (rules 3 and 4), `input_of_command` (rule 2)
  - `:718-743` B′ text gets the feed, also past the end-of-options cutoff
  - `:824` the §5 rejection reads the new fact
  - `:899` the check on words that are not all known
  - `:978-996`, `:1315` same decisions as before, on `stdin.kind`
  - `:1146-1183` find actions
- `targets/ubuntu-26.04/commands.toml`: `[inherited_feed]` after `:33`; rows at `:175` (run0),
  `:186` (systemd-run), `:241` (env), `:259` (xargs), `:269` (find), `:356` (machinectl shell),
  `:533` (busybox), `:834` (snap-confine).
- Docs: `policy-gate/v1.md` §4.1 (`:155`, `:160`, after `:207`, `:278`, `:302`) and §5 (`:491`);
  `.oss-scanner/threat_model.md` `:237`, after `:282`; `08-crosscutting-concepts.md:70`.

## Ruled out

- **Overwriting `terminal` with `feed` in nested text.** It loses `opens a shell` (`rules.py:982`,
  `:996`) and the inner launcher (`rules.py:1315`), both named in the brief.
- **A list of dangerous `systemd-run` options** instead of `names_unproven`. It needs at least
  `-p`, `-E`, `-M`, `-H`, `--root-directory` and, for run0, `--property`, `--setenv`, `--machine`,
  `--via-shell`, `-i`. No list catches that the service manager expands `${VAR}` in arguments:
  `systemd-run --pipe -E 'Y=-a f' xargs '$Y' sudo ls`. The flag is one line per row.
- **Accepting `{} +` everywhere in the base reading.** `(find … -exec echo {} + -exec sudo ls \;)`
  would then stop being rejected as a proposal in the root input.

## Refuting my own test

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the production hunks: 335 of 632 tests fail,
  with 0 collection errors. With the patch all 632 pass.
- **(b) Production path? Yes.** The cases call the public `nl_shell.gate.classify` with
  `target_id="ubuntu-26.04"`: real parser, pinned walker, shipped `commands.toml`, no mock. The
  policy-validation cases load edited copies of that file.
- **(c) Fixture includes the fault? Yes.** Each input is the feeding command itself, including every
  leak reported last round. The shapes were also run in real bash 5.3.9 and find 4.10.0 with a
  harmless probe in place of `sudo`.

## Checks

| Check | Result |
|---|---|
| C4 `run-verify.sh` | PASS |
| T3 `run-suite.sh`, patched | **exit 1**: 5 failed, 7427 passed, 2 skipped |
| T3 `run-suite.sh`, clean base export, same sandbox | exit 1: the same 5 failed, 6920 passed |
| T2 script, docs links, ADR index, immutability | pass |
| gitleaks on the 8 changed files | clean (8.21.2 installed; the hook pins 8.30.1) |
| Base against patched, 20,000 generated verdicts | nothing lowered; only `FEED` added, only where a shell has a feed |
| 33 mutants of the logic changed this round | 1 survived: the early exit in `feed_only`, which only saves work |

- **The 5 T3 failures** are in `test_teacher_client.py` and `test_teacher_endpoint.py`:
  `PermissionError` on Unix sockets, which my sandbox refuses. T3 has not been green here. The
  driver's run has to confirm it.
- **Fuzz against real bash**, final code: 12,000 `L` scripts and 5,000 B′ texts. No command that got
  the feed and shows an elevation escaped. As a control, on one seed of 3,000 scripts iteration 4
  has 11 misses and this code 0. What still escapes is text the gate does not read: an unclosed
  `[` that the walker cannot parse but bash runs, and B′ text that is not literal.
- **Not run:** `systemd-run` and `run0`. Those rules rest on the man pages (systemd 259) and on the
  check at the last sign-off.

## To judge at sign-off

- **Deviation from the brief:** it applies rules 2 and 4 behind any wrapper with a row. Behind
  `systemd-run`, `run0`, `machinectl shell`, `snap-confine` and `busybox` they do not hold here. So
  `systemd-run --pipe which sudo` in a script is refused. `systemd-run sudo ls` is not.
- Other false positives beyond the brief's list: `xargs -I{} sudo ls {}` (attached form),
  `<~/f`, a path with `..`, a relative file named exactly `stdin`, `stdout`, `stderr`, `0`, `1` or `2`,
  `xargs -o -a f sudo ls`, and `git log | $PAGER` inside a fed script.
- The feed trials spend the shared command allowance. A roughly 70-word nest of `find` commands
  reached the limit where the base used 17,867 of 32,768 units. That fails closed.

## Gaps in the direct form, not touched

The brief puts the direct form out of scope. These root inputs behave the same on the base and may
deserve an issue:

- `xargs -a f -I \  sudo ls` and `find . -samefile -name -exec sudo ls \;` show no elevation.
- `systemd-run -p Environment=SUDO_ASKPASS=/x sudo ls` is not rejected; the `-E` form is.
- `systemd-run -p StandardInputText=x sudo ls` gives sudo text and is not rejected.
- `[ x =; sudo ls` is a parse error to the walker, but bash runs `sudo`.

## Housekeeping

- Both listed external dependencies were present. No other one was needed.
- Untracked scratch is in `.pdca-scratch/` in the worktree, not in the patch.
- Nothing was committed to a branch, pushed or opened as a PR. The immutability check needs a commit,
  so I made one unreferenced commit object, as the driver's own gate does.
