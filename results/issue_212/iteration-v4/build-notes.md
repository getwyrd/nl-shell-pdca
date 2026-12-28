# Build notes: issue 212 / refuse-feed-behind-stdin-redirect (iteration 4)

Base is `main` @ `91ff99f`. "base" lines are on that commit, "new" lines are in the patched tree.
As the sign-off asked, this is the iteration 3 patch with one bug fixed. I read `iteration-v3/` for that.
Production code differs from it only in `src/nl_shell/gate/parse.py`.

## The bug from sign-off

`_exec_of_command` only checked that `exec` was not the last word. So `exec -- </etc/hostname` counted as
`exec COMMAND`, and a `sudo` elsewhere on the line was refused as fed.

It now reads the options of `exec` as bash does (`parse.py:399`, new, with `_EXEC_OPTION` at `:383` and
`_is_one_argument` at `:386`): `-c`, `-l`, `-a NAME`, `-aNAME`, `--` and combined forms. An `exec` counts as a lone one
only when every word after it is proven to be an option or the NAME of `-a`.

| Input (both origins) | Base | Iteration 3 | Now |
|---|---|---|---|
| `echo hi \| { exec -- </etc/hostname; sudo ls; }`, also `-c` and `-a x` | not rejected | rejected | not rejected |
| the same with `-l -cax`, `-cla x --`, `-a --`, `-a "$n"` | not rejected | rejected | not rejected |
| `echo hi \| exec -a x sudo ls </dev/stdin`, also `-c` and `--` | not rejected | rejected | rejected |

**Why it does not just skip words that start with `-`.** Bash drops the redirects of an `exec` whose options it
rejects. In `echo hi | { exec -a </etc/hostname; cat; }` real bash prints `hi`; the same goes for `exec -z`,
and for `-a $n`, `-a"$n"` and `-a "$@"` when the expansion is empty. Skipping the words would have taken
away a correct refusal. These forms stay refused and have tests.

## The rest of the change (as in iteration 3)

Cause: §5 refuses a feed at `src/nl_shell/gate/rules.py:1095-1096` (base) only when `_stdin` (`:563`, base) says
`feed`. The walker gives `unknown` for `sudo tee /etc/y </dev/stdin` with and without a pipe before it.

- `parse.py:455` (new) `piped_without_unproven`: bashwalker walks the line a second time, with the redirects that
  prove nothing on descriptor 1, and says what then arrives on descriptor 0 (ADR-0029).
- `parse.py:416` (new) `_off_stdin`: which redirects move, for commands and for groups.
- `parse.py:207` (new) `redirects_may_keep_stdin`: the body of the peer `may_keep_stdin` (base `:182`), so the proof
  of §4.1 rule 1 also judges the redirects of a group.
- `rules.py:589` (new) `_keeps_here_feed`: a here-feed of the command itself behind an unproven redirect.
- `rules.py:1120-1125` (new; base `:1095`): the only place that asks for the second walk.
- `gate/__init__.py:265-267`, `:283` (new; base `:263-264`): the walk, cached for the line.
- Docs: policy-gate v1 §5 (base `:690-696`) and *Work limits* (base `:651-654`), threat model (base `:283`),
  architecture §8.2 (base `:72`). New in this round: §5 and the threat model say how `exec` with options is read.

**Same invocation.** Redirects are moved, not removed, so the Nth command is the same one in both walks. Kinds and
literal words are compared. On a mismatch every unproven stdin counts as the feed.

## For the human at sign-off

1. **Policy decision.** This extends the presumption of §4.1 rule 1 to commands and groups on the line itself. v1
   did not say that before.
2. **Versioning.** v1 §Versioning (base `:810-815`) names allowlist entries and class raises as compatible, not new
   rejections. This only makes verdicts stricter, so it stays in v1 here. That is your decision
   (`docs/design/adr/0013-policy-gate-v2.md:115-116`).
3. **The known lone-`exec` gap now also covers `exec` with options, as you asked.** In
   `echo hi | { exec -c 2>/dev/null; sudo ls; }` bash does give `sudo` the pipe. Iteration 3 refused that by accident.
   It now gets the verdict of the plain `exec 2>/dev/null` form: not rejected, as on the base. The spec and the threat
   model name the gap.
4. **Left as it was: the extra parse outside the budget.** The last review's T5 item noted that looking for a pipe
   parses the line once more without charging the walker allowance. You asked to keep the rest of the patch, so I
   did not touch it. It runs at most once per assessed text of at most 8 KiB.
5. **Inputs whose verdict changes.** All gain `FEED` and are rejected. Class and other reasons stay:
   - every input under "Must be refused" in the brief;
   - after a pipe, here-string or here-document, any redirect that rule 1 does not take as proof: `<$f`, `<~/f`,
     `<../f`, `< <(cmd)`, `<&1`, `<&2`, `</dev/stderr`, `0<&0-`, `</etc/hostname </dev/stdin`. Some of these do give
     `sudo` another stdin. Rule 1 accepts that cost;
   - `echo x | { sudo ls; } <<E`: `sudo` reads the here-document, which is a feed too;
   - `echo x | exec sudo ls` with a redirect on any descriptor, and a `sudo` beside such an `exec`;
   - a `sudo` beside an `exec` that is not proven to be a lone one: `exec -a </f`, `exec -z </f`, `exec $x </f`;
   - an own here-document that a path names: `sudo true 2<<E </dev/stderr`;
   - the same forms on a line inside a script of the clean launcher, which the same code assesses.

   Separately, a line with a pipe **and** such an elevating command is "could not class" from 2,745 bytes of short
   commands (`; ls` 679 times). The base allowed about twice that. Other lines keep their limit.

## Not covered (named in the threat model)

- `{ sudo ls; } <<E` without a pipe, a lone `exec` with redirects, `eval`, `trap`, `$x`, the stdin a function body
  starts with, and typed lines the walker cannot parse. The base does not refuse these either.
- `echo x | { sudo ls </dev/stderr; } 2<&0 </dev/null` and `{ echo x; sudo ls </dev/stdout; } | cat`.
- `echo x | bash -c 'sudo ls $y' </dev/stdin`: the brief puts text read inside `-c` out of scope.

Not in the documents: `echo hi | { exec ls </etc/hostname; sudo ls; }` is refused although that `sudo` never runs,
because `exec` replaces the shell. The refusal costs nothing there.

## Ruled out

- Refusing these redirects on `sudo` outright: changes `sudo ls <&0` and two more controls.
- Looking for a feed anywhere on the line: refuses `echo hi | cat; sudo ls </dev/stdin`.
- Removing the redirects in the second walk: a target like `<"$(cmd)"` takes its commands with it, so the walks no
  longer line up.
- Reading the options of `exec` from its row in `targets/ubuntu-26.04/commands.toml:696`: `rules.py` imports
  `parse.py`, so the policy would have to be passed through `_assess` and `piped_without_unproven`. They are bash's
  own options, not target policy, and the regular expression is one line.

## Refute your own test

- **(a) Genuine red?** Yes. `run-verify.sh` with the production hunks reverted: 129 of 416 tests fail. These are
  126 refusal cases (63 inputs, two origins), the 2 for `/dev/fd/0` and the budget test. The no-change controls pass on
  the base by design, so I ran the new `exec` controls on the iteration 3 code as well: it rejects all eight that
  have options, and the plain form is not rejected.
- **(b) Production path?** Yes. The cases call the public `nl_shell.gate.classify` with the pinned bashwalker and
  the real target policy. Nothing is patched or mocked.
- **(c) Fixture includes the fault?** Yes. Each refused input holds the feed, the elevating command and the
  redirect. The controls have the redirect without the feed, or the feed at another command.

Checks of this round, not shipped:

- 31 spellings of what follows `exec`, in two line shapes, with real bash as the judge (`cat` for `sudo ls`). The
  gate refuses every line where `cat` got the pipe. It also refuses some where nothing runs in place of `sudo`.
- 7,840 comparisons of a lone `exec` with options against the plain one: no difference in class, rejection or reasons.
- 6,000 generated `exec` lines on base, iteration 3 and now. Against the base, only `FEED` and the rejection were
  added. Against iteration 3, 1,486 lines changed, and each went back to the base verdict.

The broader fuzz in the iteration 3 notes was not repeated. The code it covered is unchanged apart from the
`exec` check.

## Gates run here

- C4 (`engine/scripts/run-verify.sh`, bundle set to a copy of this patch): PASS.
- T3 (`engine/scripts/run-suite.sh`): **FAIL here**, 8,010 passed, 2 skipped, 5 failed. The five are in
  `tests/test_teacher_client.py` (3) and `tests/test_teacher_endpoint.py` (2). The same five fail on an unpatched copy
  of the base, and the log shows `PermissionError` from `socket.py`: this sandbox forbids their sockets. Check's own
  T3 run has to show them green. After that run I only renamed one private constant; C4 ran again after it.
- Host docs checks (unit tests, links, ADR index), `gitleaks` on the patch and `git diff --check`: clean. The
  immutability check needs a commit and was not run; the patch touches no ADR. The repo has no code formatter hook.

Scratch files are in `.scratch212/` in the worktree, untracked and not in the patch.
