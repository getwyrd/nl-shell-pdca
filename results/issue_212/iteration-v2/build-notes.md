# Build notes: issue 212 / refuse-feed-behind-stdin-redirect (iteration 2)

Base is `main` @ `91ff99f`. "base" lines are on that commit, "new" lines are in the patched tree.

## Cause

§5 refuses a feed at `src/nl_shell/gate/rules.py:1095-1096` (base) only when `_stdin` (`:563`, base)
says `feed`. The walker gives `unknown` for `echo hi | sudo tee /etc/y </dev/stdin` and also for the
plain `sudo tee /etc/y </dev/stdin`, so the rule could not tell them apart.

## What iteration 1 got wrong, and what changed

| Finding | Cause | Now |
|---|---|---|
| `sudo true 2<<E </dev/stdin` was refused although bash keeps the original stdin | The replay took any `/dev` path for any descriptor that holds a feed | `named_descriptor` (`parse.py:187`, new) says which one a path names. `</dev/stdin` is 0, `</dev/stderr` is 2. The pair is tested both ways |
| A `\|` in a comment cost a second walk and a "could not class" | The trigger searched the raw text | `_holds_pipe` (`parse.py:320`, new) asks bashwalker's own parse for a `pipeline` or `>(` node. And the walk runs only when a §5 rule asks |
| `echo hi \| exec sudo ls </dev/stdin` was not refused | bashwalker gives no command on a line a stdin when an `exec` has any redirect. Moving the redirect did not help | The second walk reads such an `exec` under another name (`parse.py:317`, `:327`, new) |
| The documents did not name the `exec` gap | | The gap is closed. Spec and threat model now list what is really left |

I also found and fixed two defects of the first version. The walker gives the start of `0<&0` one
byte late, and a group inside a redirect target was merged with the group around it.

## Change

- `parse.py:372` (new) `piped_without_unproven`: the second walk. Unproven redirects of a command or
  a group are written as ` 1<TARGET`, and bashwalker reports what then arrives on descriptor 0. No
  stdin of a pipe is worked out here from shell text (ADR-0029).
- `parse.py:203` (new) `redirects_may_keep_stdin`: the body of the peer `may_keep_stdin` (base `:182`),
  so the same proof (§4.1 rule 1) also judges the redirects of a group.
- `rules.py:566` (new; base `:563`) `_stdin`: a new answer, `undecided`. A here-feed on descriptor 0
  stays until a redirect proves another stdin.
- `rules.py:809` (new) `is_feed`, used at `:1022` and `:1112` (base `:1005`, `:1095`): the only two places
  that ask. So no other finding of the gate can change.
- `gate/__init__.py:266` (new; at base `:263`): the walk, cached for the line.
- Docs: policy-gate v1 §5 (base `:690-696`) and *Work limits* (base `:651-654`), threat model
  (base `:283`), architecture §8.2 (base `:72`).

**Tie to the same invocation.** Redirects are moved, never removed, so the Nth command is the same one
in both walks. Kinds and literal words are compared. On a mismatch, or if an `exec` could not be
renamed (`e\xec`), every unproven stdin counts as the feed.

**Budget.** The second walk spends the walker allowance; running out stays "could not class". The extra
parse in `_holds_pipe` is not counted. It happens at most once per assessed text, on at most 8 KiB.

## For the human at sign-off

1. **Policy decision.** This extends the presumption of §4.1 rule 1 to commands and groups on the line
   itself. v1 did not say that before.
2. **Versioning.** v1 §Versioning (base `:810-815`) names allowlist entries and class raises as compatible,
   not new rejections. This only makes verdicts stricter, so it stays in v1 here. That is your decision
   (`docs/design/adr/0013-policy-gate-v2.md:115-116`).
3. **`tree_sitter` is now imported in `src/`** (it was already a pinned direct dependency). It is used for
   one query on bashwalker's tree, only to decide whether the second walk is worth its cost.
4. **Inputs whose verdict changes.** All gain `FEED` and are rejected, for both origins:
   - every input under "Must be refused" in the brief;
   - after a pipe, here-string or here-document, any redirect that rule 1 does not take as proof: `<$f`,
     `<~/f`, `<../f`, `< <(cmd)`, `<&1`, `<&2`, `</dev/stderr`, `0<&0-`, `</etc/hostname </dev/stdin`.
     Some of these do give `sudo` another stdin (`echo x | sudo tee f <~/f`). Rule 1 accepts that cost;
   - `echo x | exec sudo ls` with a redirect on any descriptor, and a `sudo` beside such an `exec`:
     `echo x | sudo ls; exec ls 2>/dev/null`;
   - an own here-document that a path names: `sudo true 2<<E </dev/stderr`;
   - the same forms in text the gate already reads (`-c` text of the clean launcher, B′ text). The
     brief puts such scripts out of scope. The shared code covers them;
   - a line with a pipe **and** such an elevating command is "could not class" from about 2,740 bytes of
     short commands (`; ls` 678 times), where the base allowed about 5,470. Other lines keep their limit.

## Not covered (named in the spec and the threat model)

- `echo x | { sudo ls </dev/stderr; } 2<&0 </dev/null`: rule 1 takes `</dev/null` as proof, but
  descriptor 2 still holds the pipe. Bash confirms it. This is the one gap where a redirect still lifts
  a refusal on a line that the walker can read.
- `{ sudo ls; } <<E`, a lone `exec` with redirects, `eval`, `trap`, `$x`, the stdin a function body starts
  with, and typed lines the walker cannot parse. The base does not refuse these without a redirect either.
  One example of the last: the grammar reads `0<&2 <$f` in `sudo true 2<<E 0<&2 <$f` as an argument.

## Ruled out

- Refusing these redirects on `sudo` outright: changes `sudo ls <&0` and two more controls.
- Looking for a feed anywhere on the line: refuses `echo hi | cat; sudo ls </dev/stdin`.
- Removing the redirects in the second walk: a target like `<"$(cmd)"` takes its commands with it, so
  the two walks no longer line up.
- Judging the invocation as if it had a plain pipe (iteration 1): that needs the walk before the rules
  run, so lines without an elevating command paid for it too.

## Refute your own test

- **(a) Genuine red?** Yes. `run-verify.sh` with the production hunks reverted: 99 of 352 tests fail. All 94
  refusal cases (47 inputs, two origins) are among them, each on the verdict or its reasons. The controls and the
  "Already right" cases pass on the base, as the brief says.
- **(b) Production path?** Yes. The cases call the public `nl_shell.gate.classify` with the pinned
  bashwalker and the real target policy. Nothing is patched or mocked, also not for the fail-closed case.
- **(c) Fixture includes the fault?** Yes. Each refused input holds the feed, the elevating command and the
  redirect. The controls have the redirect without the feed, or the feed at another command.

Further checks, not shipped:

- 9,460 random lines, base against patch, with real bash as the judge (`cat` for `sudo ls`): 2,632
  verdicts changed, each only by adding `FEED` and the rejection. Where bash delivered the feed and the
  gate did not reject, it was always the descriptor 2 gap above. No line was refused whose pipe ends
  at another command.
- 2,405 pairs of 37 elevating commands and wrappers, 13 line shapes and 5 unproven redirects: the
  patched line has `FEED` exactly when the base has it without the redirect.
- 1,326 lines with commands §5 does not name: no verdict changed.

## Gates run here

- C4 (`engine/scripts/run-verify.sh`, bundle set to the Do output): PASS.
- T3 (`engine/scripts/run-suite.sh`): **FAIL here**, 7,946 passed, 2 skipped, 5 failed. The five are in
  `tests/test_teacher_client.py` (3) and `tests/test_teacher_endpoint.py` (2). They fail the same way on an
  unpatched copy of the base, because the Do sandbox forbids their sockets. Check's own T3 run has to
  show them green.
- An earlier T3 run also had two timeouts in `tests/test_session.py`, at a load average of about 16. Both
  tests passed three times out of three alone, on the patch and on the base, and in the final run.
- `gitleaks` on the diff and `git diff --check`: clean. The repo has no code formatter hook.

Scratch files are in `.scratch212/` in the worktree, untracked and not in the patch.
