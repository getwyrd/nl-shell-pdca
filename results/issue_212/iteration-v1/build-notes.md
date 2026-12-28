# Build notes: issue 212 / refuse-feed-behind-stdin-redirect

Base `main` @ `91ff99f`. "base" lines are on that commit, "new" lines are in the patched tree.

## Cause

§5 refuses a feed at `src/nl_shell/gate/rules.py:1095-1096` (base) only when `_stdin`
(`rules.py:563`, base) says `feed`. For `echo hi | sudo tee /etc/y </dev/stdin` the walker gives
`unknown`, and so does the plain `sudo tee /etc/y </dev/stdin`. The rule had no way to tell them apart.

## Change

- `parse.py:311` (new) `walk_without_unproven_stdin`: walks the line once more. File redirects of a
  command or group that may keep stdin are written as ` 1<TARGET`, so bashwalker itself reports what
  was arriving on descriptor 0. No stdin is worked out here from shell text (ADR-0029).
- `parse.py:187` (new; the peer `may_keep_stdin`, base `:182`) is split so that the same §4.1 rule 1
  proof also judges the redirects of a group.
- `rules.py` `with_kept_feeds` (new, before `_literal_stdin`, base `:585`): a command whose stdin
  is `unknown`, whose own redirects prove nothing, and that has a feed in the second walk gets
  `Stdin("pipe")`. It is then judged exactly like the same line without the redirect.
- `rules.py:563-582` (base) `_stdin`: replays a path such as `/dev/stderr` as a possible copy of an own
  here-feed. The second walk cannot cover `sudo true 2<<E 0<&2 </dev/stdin`, because it also moves
  the copy `0<&2` that makes it a feed. A move of a descriptor onto itself (`0<&0-`) keeps the feed.
- `gate/__init__.py:262` (base) `_assess`: the call. It runs only for a trusted tree with an `unknown`
  stdin and one of `|`, `<<`, `>(` in the input, so a line without a feed pays nothing.
- Docs: policy-gate v1 §5 (base `:690-696`) and *Work limits* (`:650`), threat model (base `:283`),
  architecture §8.2 (base `:74`).

**Tie to the same invocation:** each redirect is moved, never removed. Every command, word and
substitution stays, so the Nth command of both walks is the same one. Kinds and literal words are
compared. On a mismatch, every unproven stdin counts as a feed (fail closed).

**Budget:** the second walk spends the shared walker allowance. Running out stays "could not class".

## For the human at sign-off

1. **Policy decision.** This extends the §4.1 rule 1 presumption to commands and groups on the line
   itself. v1 did not say that before.
2. **Versioning.** v1 §Versioning (`:810-815`) lists allowlist entries and class raises as compatible,
   not new rejections. This only makes verdicts stricter, so it stays in v1 here. Your decision
   (`docs/design/adr/0013-policy-gate-v2.md:115-116`).
3. **Inputs whose verdict changes** (all gain `FEED` and, if not yet rejected, the rejection):
   - every input under "Must be refused" in the brief;
   - after a feed, any redirect §4.1 rule 1 does not take as proof: `<$f`, `<~/f`, `<../f`,
     `< <(cmd)`, `<&1`, `<&2`, `0>&1`, `0<&0-`, `<1`, `</etc/hostname </dev/stdin`. Some of these do
     give `sudo` another stdin (`echo x | sudo tee f <~/f`). The rule accepts that, as §4.1 does;
   - an own here-document on descriptor 2 that a path may name: `sudo true 2<<E </dev/stderr`;
   - the same forms inside text the gate already reads (`-c` text of the clean launcher), and the
     feed of a B′ text (`bash -c 'sudo ls $x' <<<hi </dev/stdin`). The brief puts such scripts out of
     scope. The shared path covers them without extra code, and excluding them would need some;
   - a line with a pipe or here-feed and an unproven redirect that takes more than about half of the
     4,096 walker units is now "could not class", also without `sudo`. Example:
     `echo hi | sudo ls </dev/stdin` plus 700 times `; ls` (2,829 bytes); 600 times still passes.

## Not covered (stated in the threat model)

- `{ sudo ls; } <<E`: the walker reports `unknown` and `main` does not refuse it with or without a
  redirect. Real bash does feed `sudo`. This older gap may deserve an issue.
- `echo x | { sudo ls </dev/stderr; } 2<&0 </dev/null`: rule 1 takes the group's `</dev/null` as proof,
  but descriptor 2 still holds the feed (checked in bash with `cat`).
- Stdin unknown for another reason (`exec`, `eval`, function body, `$x`): out of scope in the brief.

## Ruled out

- Refusing these redirects on `sudo` outright: changes `sudo ls <&0` and two more controls.
- Looking for a feed anywhere on the line: refuses `echo hi | cat; sudo ls </dev/stdin`.
- Removing the redirects in the second walk: `echo hi | </dev/stdin` stops parsing, and a target like
  `<"$(cmd)"` takes its commands with it, so the two walks no longer line up.

## Refute your own test

- **(a) Genuine red?** Yes. `run-verify.sh` with the production hunks reverted: 62 of 287 tests fail, all
  through assertions on the verdict except the one that patches the new function. The controls and
  "Already right" cases pass on the base, as the brief says.
- **(b) Production path?** Yes. The cases call the public `nl_shell.gate.classify`, which runs the
  pinned bashwalker, the real target policy and the changed code. One case
  (`test_a_failed_second_look_counts_as_a_feed`) replaces the second walk by a failure to reach the
  fail-closed branch. It proves only that branch.
- **(c) Fixture includes the fault?** Yes. Each refused input holds the feed, the elevating command and
  the redirect. The controls have the same redirects without the feed, or the feed at another command.

Further checks, not shipped: about 8,300 random lines (feeds, groups, loops, substitutions, 20
redirect forms) in both origins, base against patch. 702 verdicts changed, each only by adding `FEED`;
none lowered and no reason lost. The first version had 62 lines where the walks did not line up, all
`x=1 0<&0` forms, now fixed and pinned by a test. Extra bash forms were run with `cat` in place of `sudo`.

## Gates run here

- C4 (`engine/scripts/run-verify.sh`, bundle set to the Do output): PASS.
- T3 (`engine/scripts/run-suite.sh`): 7881 passed, 2 skipped, **5 failed**. The five are in
  `tests/test_teacher_client.py` (3) and `tests/test_teacher_endpoint.py` (2). They fail the same way on
  an unpatched copy of the base with `PermissionError: Operation not permitted`: the Do sandbox blocks
  their sockets. They need Check's own T3 run, outside this sandbox, to show green.
- `gitleaks` on the diff and `git diff --check`: clean. The repo has no code formatter hook.

Scratch files (a copy of the base and the fuzz script) are in `$TMPDIR/base212`, outside the worktree.
