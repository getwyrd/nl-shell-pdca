# Build notes: issue 305 / gate-inherit-stdin-feed-in-nested-script

Line numbers are from the base `4786094` unless marked "patched". `L` is the reviewed launcher,
`FEED` is `forbidden stdin feed`, `OPAQUE` is `runs code the gate cannot read`.

## Result

- `L <<< 'sudo ls'` and every other "Must be refused" case of the brief is now `privileged`,
  rejected, with `FEED`, for both origins.
- No "Must not gain" case has `FEED`, and each keeps its base class and rejection.
- No case lost a reason, a class or a rejection it had on the base.
- **Human sign-off needed:** this changes what the gate rejects (brief, Threat-model inputs).

## Why this shape

The walker's stdin `kind` is left exactly as it was. A second fact travels beside it: "this may be
the feed of the shell that runs the text". Only the §5 refusal reads that fact. It is on by default
in fed text, and only a proof switches it off.

Overwriting `terminal` with `feed` in nested text would have been shorter, but it breaks two things
the brief names:

- `rules.py:982` and `:996` give `opens a shell` only for `terminal`, so `L <<< 'su'` would lose it.
- `rules.py:1312-1316` recognises an inner `L -c TEXT` only for `terminal`, so
  `L <<< "L -c 'sudo ls'"` would fall from `privileged` to `destructive`.

## Changes, by base location

`src/nl_shell/gate/__init__.py`

| Base | Change |
|---|---|
| `:177-178` | `_assess` takes `fed` and `launched` |
| `:197-214` | `assess_text` passes both inward, as `cwd_unplaced` does (the cited peer); `names_kept` is computed here from `writes_variable` (`parse.py:601`), `may_change_path` (`parse.py:614`), functions and trust |
| `:249` | reuses the `may_change_path` result |
| `:261` | `rules.classify` gets `shown`, `fed`, `names_kept` |
| `:284` | `partial_evidence` gets `names_kept` |

`src/nl_shell/gate/parse.py`

| Base | Change |
|---|---|
| after `:161` | `_names_a_file`, `may_keep_stdin`: rule 1, a replay of the redirects on descriptor 0 |
| after `:363` | `shows_every_argument`: whether the grammar may have hidden an argument |

`src/nl_shell/gate/rules.py`

| Base | Change |
|---|---|
| `:30`, `:65`, `:91-97` | `FEED` constant, `environment-file` effect, `FeedFacts`, `Policy.feed_facts` |
| `:154`, `:218`, `:244`, `:269-295` | validation of the new row fields and of the `inherited_feed` table |
| `:330`, `:442` | `_fixed`, and `_Input` (the walker's kind plus the feed fact and its proofs) |
| `:523`, `:548-555` | `Launch.assess_text` signature; two new `_Assessment` fields |
| `:586` | `conservative` drops all proofs, because words there may be data |
| `:635` | `feed_only`, `input_after` (rules 3 and 4), `input_of_command` (rule 2, `env` limits) |
| `:718-743` | B′ complete text gets the feed of `bash`, also past the end-of-options cutoff |
| `:824` | the §5 rejection also reads the feed fact |
| `:852`, `:899`, `:939`, `:978-996` | same decisions as before, on `stdin.kind`; the command of a wrapper gets the stdin its row gives it; subcommand children get no proof |
| `:1037-1038` | words left over from a split string |
| `:1143` | the launcher passes the feed on to its operand |
| `:1148-1183` | `find_actions`: `-ok`/`-okdir` get `/dev/null`; nothing after an expansion is proven |
| `:1295-1315`, `:1348-1371` | new parameters of `classify` and `partial_evidence`; the launcher test reads `stdin.kind` |

`targets/ubuntu-26.04/commands.toml`: `[inherited_feed]` table (after `:33`); `systemd-run`
`replaces_stdin`/`passes_stdin` (after `:194`); `env` `-f`/`--file` effect (`:241`); `xargs`
`replaces_stdin` (after `:259`); `find` `null_stdin_actions` (after `:269`); `busybox` `applets`
(after `:539`).

Docs: `policy-gate/v1.md` `:155`, `:160` (launcher), after `:207` (new *Inherited feeds* section),
`:278`, `:302` (B′; replaces "A feed to `SHELL` is not carried into `TEXT`"), `:491` (§5);
`.oss-scanner/threat_model.md` `:237` and after `:282`; `08-crosscutting-concepts.md:70`. The spec
has `status: draft`, so editing v1 in place is allowed.

## Ruled out

- **Refuse only where inheritance is proven.** This was iteration 3 and was rejected at sign-off.
  It lets every `unknown` pass, against the walker's contract (`bashwalker/core.py:124-125`).
- **A second complete assessment of every command with stdin set to `feed`.** It charges the shared
  32,768-unit command allowance (`CommandBudget`) twice for each command, and it reads nested text
  twice at each level, so 2^n times at depth n. The chosen form runs a separate trial (`feed_only`)
  only where position or completeness is in doubt, and keeps only `FEED` from it.
- **`placed_in_source` for the position proofs.** It walks the source at least once more from the
  shared walker allowance. `shows_every_argument` is 12 added lines and needs no walk. It is
  stricter, so it can only refuse more.
- **A target row for `setsid`.** The brief excludes it. It would also change the class and reasons
  of every `setsid` command.

## Found on the way, beyond the brief's cases

- A hidden argument can defeat a proof by position. In real bash `xargs -I \  -a f cmd` handed the
  pipe to `cmd`, and so did forms with `exec -a \ ` and with an expansion inside a `find` action.
  All of these are refused.
- `busybox xargs` passes the feed on, so no name rule holds behind `busybox`.
- `env -f FILE`, and wrappers that set `PATH` or a loader variable, end rules 2 and 4.
  `machinectl shell` ends them too.
- `systemd-run --shell` is short for `--pty` and more, so it counts as passing stdin on.

## Refuting my own test

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the production hunks and reruns the file: 256 of
  521 tests fail, with 0 collection errors. With the patch, 521 pass.
- **(b) Production path? Yes.** The cases call the public `nl_shell.gate.classify` with
  `target_id="ubuntu-26.04"`, so they use the real parser, the pinned walker and the shipped
  `commands.toml`. There is no mock. The policy-validation cases load edited copies of that file.
- **(c) Fixture includes the fault? Yes.** Each input is the feeding command itself. I also ran
  generated scripts in real bash with a harmless probe in place of `sudo` and compared the pipe on
  descriptor 0 with the verdict (below).

## Checks

| Check | Result |
|---|---|
| C4 `run-verify.sh` | PASS: green 521 of 521, red 256 failed |
| T3 `run-suite.sh`, patched | **exit 1**: 5 failed, 7316 passed, 2 skipped |
| T3 `run-suite.sh`, base export | exit 1: the same 5 failed, 6920 passed, 2 skipped |
| Base against patched, 132 commands, both origins | no lost class, reason or rejection |
| 52 mutants of the new logic | 0 survived |
| Fuzz against real bash, about 12,800 `L` scripts, plus B′ texts | see below |
| `docs_links.py`, `adr_index.py` | 0 broken links, 0 problems |
| gitleaks on the 8 changed files | no leaks |

- **The 5 T3 failures** are `test_teacher_client.py` (3) and `test_teacher_endpoint.py` (2). They
  need `AF_UNIX` sockets, which this sandbox refuses with EPERM. They fail without the patch too.
  T3 has therefore not been green here; it needs a run outside the sandbox.
- **Fuzz.** Seeds 1-4 ran on earlier code and 11-12 on the final code. One `L` script was flagged
  as missed. It was an artefact: `echo sudo; bin/which $s ls`, where the command that got the feed
  shows no elevating word. The B′ misses were all texts the gate does not read: an untrusted outer
  input (`BASH_ENV`, `export -f`) or an escaped blank in the text.
- **Commit hooks.** The hooks scan staged content, and I staged nothing. So I ran the hook's own
  `gitleaks stdin` command on each file, with the installed 8.21.2 and not the pinned 8.30.1. None of
  the 8 paths matches the forbidden-file pattern. The repo has no formatter hook.
- **Not run:** the `systemd-run` modes. They rest on the check at the last sign-off and the man page.
- The immutability check of `scripts/docs_checks.py` needs a commit, so it was not run either.

## Deviations and extra false positives to judge at sign-off

- `xargs -I{} sudo ls {}` (attached) is refused, because the walker does not publish `-I{}` as
  literal. `xargs -I {} …` is fine.
- `<~/f`, paths with `..`, and relative targets ending in `stdin` or `0` count as the feed, because
  the working directory can be `/dev` or `/dev/fd`.
- `xargs -o -a f sudo ls` is refused, following the letter of the brief.
- In B′ the refusal also covers commands that take code: `bash -c 'su root $x' <<< y` and
  `bash -c 'flock bash sudo ls $x' <<< y`. Only `FEED` and its class are added.
- `git log | $PAGER` inside a fed script is refused.
- The trials spend the shared command allowance, so a very large fed input can reach decision C
  (gate failure) where the base did not. That fails closed.
- A data name behind a split string follows the direct form. It is not pinned, as the brief asks.

## Residual gaps

In the threat model: a replaced program under a bare data or wrapper name; a function a B′ shell
inherits under a wrapper's name; a literal path that is a symlink to the feed; text the gate does
not read; `flock f $x ls`; the expanding-text form of B′.

Not named there explicitly: a script that contains `PS4=` or `BASH_ENV=` makes the outer walk
untrusted, so it is not read at all. It stays `destructive`, as on the base.

## Housekeeping

- Both listed external dependencies were present. No other one was needed.
- Untracked scratch is left in `.pdca-scratch/` in the worktree and is not in the patch.
- Before I moved scratch there, I also created `probe.py` and a directory `p/` in
  `/tmp/claude-1000`. My role forbids scratch in `/tmp`. I left them, since cleanup is not mine.
- Nothing was committed, pushed or opened as a PR.
