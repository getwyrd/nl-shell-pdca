# Build notes: issue 212 / refuse-feed-behind-stdin-redirect (iteration 3)

Base is `main` @ `91ff99f`. "base" lines are on that commit, "new" lines are in the patched tree.
I read `iteration-v2/` because the brief's carry-forward points there. The approach (a second walk by
bashwalker) stays. What the last round rejected is replaced.

## Cause

§5 refuses a feed at `src/nl_shell/gate/rules.py:1095-1096` (base) only when `_stdin` (`:563`, base)
says `feed`. The walker gives `unknown` for `echo hi | sudo tee /etc/y </dev/stdin` and also for the
plain `sudo tee /etc/y </dev/stdin`, so the rule could not tell them apart.

## Findings of the last round

| Finding | Cause | Now |
|---|---|---|
| `echo hi \| cat; e\xec sudo ls </dev/stdin` was refused although no pipe reaches `sudo` | The second walk renamed only the literal text `exec`. Any other spelling fell back to "all are fed" | A mark goes before the word as it is spelled, at the word positions of bashwalker's own parse (`parse.py:433`, new). It is removed again for the comparison, so `exec` as data does no harm. Pinned fed and unfed, in several spellings |
| `cat << E \| cat … sudo ls </dev/stdin` was refused | The walker shows `<< E` as `<<E`, so the redirect was not found | `_place` (`parse.py:330`, new) allows blanks after the operator. Pinned fed and unfed |
| The `coproc` test did not check `requests elevation` | Only one reason was asserted | Both are asserted, for both origins (`test_facts_of_issue_212`) |

The new cases for the first two findings fail on the last patch and pass now.

## Change

- `parse.py:433` (new) `piped_without_unproven`: the second walk. It puts unproven redirects on
  descriptor 1 and takes from bashwalker what then arrives on descriptor 0 (ADR-0029).
- `parse.py:394` (new) `_off_stdin`: which redirects move. New in this round: a command whose stdin the
  first walk already knows is left as written, and a here-document or here-string on a group moves too.
- `parse.py:207` (new) `redirects_may_keep_stdin`: the body of the peer `may_keep_stdin` (base `:182`), so
  the proof of §4.1 rule 1 also judges the redirects of a group.
- `rules.py:589` (new) `_keeps_here_feed`: a here-feed of the command itself, behind an unproven redirect.
- `rules.py:1120-1125` (new; base `:1095`): the only place that asks. No other finding can change, and
  only an elevating command costs the walk.
- `gate/__init__.py:265-267`, `:283` (new; base `:263-264`): the walk, cached for the line.
- Docs: policy-gate v1 §5 (base `:690-696`) and *Work limits* (base `:651-654`), threat model (base
  `:283`), architecture §8.2 (base `:72`).

**Same invocation.** Redirects are moved, never removed, so the Nth command is the same one in both walks.
Kinds and literal words are compared. On a mismatch every unproven stdin counts as the feed.
That happened for 2 of 7,385 second walks in the fuzz below. One reduced to `0<&0 <<E <&0 cat`,
which is now the test for it. It can refuse a `sudo` that no pipe reaches; the documents say so.

**Budget.** The second walk spends the walker allowance, and running out stays "could not class". The extra
parse that looks for a pipe is not counted. It happens at most once per assessed text of at most 8 KiB.

## For the human at sign-off

1. **Policy decision.** This extends the presumption of §4.1 rule 1 to commands and groups on the line
   itself. v1 did not say that before.
2. **Versioning.** v1 §Versioning (base `:810-815`) names allowlist entries and class raises as compatible,
   not new rejections. This only makes verdicts stricter, so it stays in v1 here. That is your decision
   (`docs/design/adr/0013-policy-gate-v2.md:115-116`).
3. **`bash -c` is out again.** The last patch also refused `echo x | bash -c 'sudo ls $y' </dev/stdin`. The
   brief puts text read inside `-c` out of scope, and Check asked whether it belongs here, so I removed it.
   The gap is real: without the redirect that line is refused. It is named in the spec and the threat
   model. To include it, pass `piped` to `rules.partial_evidence` and let `complete_text`
   (base `rules.py:1005`) ask as `evaluate` does. In the last patch that took about 12 lines.
4. **Inputs whose verdict changes.** All gain `FEED` and are rejected, for both origins:
   - every input under "Must be refused" in the brief;
   - after a pipe, here-string or here-document, any redirect that rule 1 does not take as proof: `<$f`,
     `<~/f`, `<../f`, `< <(cmd)`, `<&1`, `<&2`, `</dev/stderr`, `0<&0-`, `</etc/hostname </dev/stdin`.
     Some of these do give `sudo` another stdin (`echo x | sudo tee f <~/f`). Rule 1 accepts that cost;
   - `echo x | { sudo ls; } <<E`: `sudo` reads the here-document, which is a feed too;
   - `echo x | exec sudo ls` with a redirect on any descriptor, and a `sudo` beside such an `exec`:
     `echo x | sudo ls; exec ls 2>/dev/null`;
   - an own here-document that a path names: `sudo true 2<<E </dev/stderr`;
   - the same forms on a line inside a script of the clean launcher, which the same code assesses;
   - a line with a pipe **and** such an elevating command is "could not class" from 2,745 bytes of
     short commands (`; ls` 679 times). The base allowed 5,477. Other lines keep their limit.

## Not covered (named in the threat model)

- `{ sudo ls; } <<E` without a pipe, a lone `exec` with redirects, `eval`, `trap`, `$x`, the stdin a function
  body starts with, and typed lines the walker cannot parse. The base does not refuse these either, with
  or without a redirect. The first one may deserve an issue of its own.
- `echo x | { sudo ls </dev/stderr; } 2<&0 </dev/null`: rule 1 takes `</dev/null` as proof, but descriptor 2
  still holds the pipe.
- `{ echo x; sudo ls </dev/stdout; } | cat`: `sudo` reads the pipe that its group writes to. Found by the
  fuzz and checked in bash. The base has it too.

Not in the documents: `echo x | (exec -a n </etc/hostname; sudo ls </dev/stdin)` is refused although `sudo`
reads the file, because that `exec` looks as if it started a command. The last review called it minor.

## Ruled out

- Refusing these redirects on `sudo` outright: changes `sudo ls <&0` and two more controls.
- Looking for a feed anywhere on the line: refuses `echo hi | cat; sudo ls </dev/stdin`.
- Removing the redirects in the second walk: a target like `<"$(cmd)"` takes its commands with it, so
  the two walks no longer line up.
- One walk per elevating command, to touch less of the line: five of them would cost six walks, not two.

## Refute your own test

- **(a) Genuine red?** Yes. `run-verify.sh` with the production hunks reverted: 107 of 376 tests fail. These are
  all 104 refusal cases (52 inputs, two origins), the 2 for `/dev/fd/0` and the budget test. The controls
  and the "Already right" cases pass on the base, as the brief says. With the fail-closed branch changed to
  "not fed", the mismatch input is no longer refused.
- **(b) Production path?** Yes. The cases call the public `nl_shell.gate.classify` with the pinned
  bashwalker and the real target policy. Nothing is patched or mocked.
- **(c) Fixture includes the fault?** Yes. Each refused input holds the feed, the elevating command and the
  redirect. The controls have the redirect without the feed, or the feed at another command.

Further checks, not shipped:

- 10,000 random lines, base against patch, with real bash as the judge (a harmless probe for `sudo ls`). The
  walker trusts 5,534 of them. Every changed verdict changed only by `FEED` and the rejection. No line was
  refused for a feed when no pipe leads to an elevating command and the line has no here-feed. In 14 trusted lines
  bash delivered a feed and the gate did not reject: 13 are a here-document on a group, 1 is the
  `</dev/stdout` gap above.
- 4,816 lines: 43 commands and wrappers, 16 line shapes, 7 unproven redirects. The refusal is the same with and
  without the redirect, except for `bash -c` (item 3) and `env -S 'sudo ls' <$f`. The gate does not read
  the split string there, and `<$f` is rejected by itself.

## Gates run here

- C4 (`engine/scripts/run-verify.sh`, bundle set to the patch of the Do output): PASS.
- T3 (`engine/scripts/run-suite.sh`): **FAIL here**, 7,970 passed, 2 skipped, 5 failed. The five are in
  `tests/test_teacher_client.py` (3) and `tests/test_teacher_endpoint.py` (2). The same five fail in the same
  run on an unpatched copy of the base. The log shows `PermissionError` from `socket.py`: this sandbox forbids
  their sockets. Check's own T3 run has to show them green.
- Host docs checks (links, ADR index), `gitleaks` on the patch and `git diff --check`: clean. The
  immutability check needs a commit and was not run. The patch touches no ADR. The repo has no code
  formatter hook.

Scratch files are in `.scratch212/` in the worktree, untracked and not in the patch.
