# Build notes: issue 212 / refuse-feed-behind-stdin-redirect (iteration 5)

Base is `main` @ `91ff99f`. "base" lines are on that commit, "new" lines are in the patched tree.
As the sign-off asked, this is the iteration 4 patch with one false refusal fixed. I read its `patch.diff` and
`build-notes.md` for that. Production code differs from it only in `src/nl_shell/gate/parse.py:386-405`.

## The bug from sign-off

`_is_one_argument` took any `!` or `@` in a double-quoted expansion for something that can vanish. So
`exec -a "job-$!" </dev/null` did not count as a lone `exec`, and a `sudo` elsewhere on the line was refused as fed.

It now looks for the expansions themselves (`_MANY_ARGUMENTS`, `parse.py:388`, new): `$@`, `${@…}` and `${!x…}`, also
inside another expansion (`"${x+$@}"`). Array expansions such as `"${a[@]}"` stay refused because the walker shows any
subscript as unquoted.

| NAME in `echo hi \| { exec -a NAME </dev/null; sudo ls; }`, both origins | Base | Iteration 4 | Now |
|---|---|---|---|
| `"job-$!"`, `"${USER:-name@example}"`, `"$!"`, `"${n@Q}"`, `"$(echo a@b)"` | not rejected | rejected | not rejected |
| `"$@"`, `"${@:1}"`, `"${a[@]}"`, `"${!x@}"`, `"${x+$@}"` | not rejected | rejected | rejected |
| `"${!r}"`, `"${!}"` | rejected, unparseable | same | same |

**`"${!r}"` and `"${!}"` never get `FEED`.** The walker trusts no line that holds them, so the gate rejects the line as
unparseable, on the base too. `"${!r}"` therefore has a test of its own (`tests/test_policy_gate.py:663`) that expects
that reason. It is green on the base. `"${!}"` always gives one argument, as you found, but its line stays rejected
for this other reason.

**One addition you did not ask for:** a NAME in `$'…'` (`exec -a $'job 1'`) was refused by the same check, and it is
always one argument. It is now accepted (one condition, one test).

**A gap I found and did not close:** after `declare -n n='a[@]'` with an empty array, `"$n"` gives no argument. Bash
then rejects the options of `exec -a "$n" </f`, and `sudo` reads the pipe. The gate cannot see that and does not
refuse. Iteration 4 and the base do not either. Closing it would refuse every `-a "$n"`, which is a pinned no-change
control. The spec (§5) and the threat model now name it.

## The rest of the change (as in iteration 4)

Cause: §5 refuses a feed at `src/nl_shell/gate/rules.py:1095-1096` (base) only when `_stdin` (`:563`, base) says
`feed`. The walker gives `unknown` for `sudo tee /etc/y </dev/stdin` with and without a pipe before it.

- `parse.py:464` (new) `piped_without_unproven`: bashwalker walks the line a second time, with the redirects that
  prove nothing on descriptor 1, and says what then arrives on descriptor 0 (ADR-0029).
- `parse.py:425` (new) `_off_stdin`: which redirects move, for commands and for groups.
- `parse.py:408` (new) `_exec_of_command`: reads the options of `exec` as bash does.
- `parse.py:207` (new) `redirects_may_keep_stdin`: the body of the peer `may_keep_stdin` (base `:182`), so the proof
  of §4.1 rule 1 also judges the redirects of a group.
- `rules.py:589` (new) `_keeps_here_feed`: a here-feed of the command itself behind an unproven redirect.
- `rules.py:1120-1125` (new; base `:1095`): the only place that asks for the second walk.
- `gate/__init__.py:265-267`, `:283` (new; base `:263-264`): the walk, cached for the line.
- Docs: policy-gate v1 §5 (base `:690-696`) and *Work limits* (base `:651-654`), threat model (base `:283`),
  architecture §8.2 (base `:72`). New in this round: the rule for the NAME of `-a` and the nameref gap.

**Same invocation.** Redirects are moved, not removed, so the Nth command is the same one in both walks. Kinds and
literal words are compared. On a mismatch every unproven stdin counts as the feed.

## For the human at sign-off

1. **Policy decision.** This extends the presumption of §4.1 rule 1 to commands and groups on the line itself. v1
   did not say that before.
2. **Versioning.** v1 §Versioning (base `:810-815`) names allowlist entries and class raises as compatible, not new
   rejections. This only makes verdicts stricter, so it stays in v1 here. That is your decision
   (`docs/design/adr/0013-policy-gate-v2.md:115-116`).
3. **Lone `exec` forms that are still refused** although bash accepts their NAME: a subscript (`-a "${a[1]}"`), quotes
   inside `${…}`, `$"…"`, a NAME with an expansion attached to the option (`-a"job-$$"`), and text that only looks like
   `$@` inside an expansion (`"${x:-$$@h}"`, `"${x:-\$@}"`). I followed "when in doubt, keep refusing".
4. **The known lone-`exec` gap covers `exec` with options.** In `echo hi | { exec -c 2>/dev/null; sudo ls; }` bash gives
   `sudo` the pipe, and the gate does not refuse, as for the plain `exec 2>/dev/null`. Spec and threat model name it.
5. **An extra parse outside the budget.** Looking for a pipe parses the line once more without charging the walker
   allowance, at most once per assessed text of at most 8 KiB. Unchanged, as you asked to keep the rest.
6. **Inputs whose verdict changes against the base.** All gain `FEED` and are rejected. Class and other reasons stay:
   - every input under "Must be refused" in the brief;
   - after a pipe, here-string or here-document, any redirect that rule 1 does not take as proof: `<$f`, `<~/f`,
     `<../f`, `< <(cmd)`, `<&1`, `<&2`, `</dev/stderr`, `0<&0-`, `</etc/hostname </dev/stdin`. Some of these do give
     `sudo` another stdin. Rule 1 accepts that cost;
   - `echo x | { sudo ls; } <<E`: `sudo` reads the here-document, which is a feed too;
   - `echo x | exec sudo ls` with a redirect on any descriptor, and a `sudo` beside such an `exec`;
   - a `sudo` beside an `exec` that is not proven to be a lone one: `exec -a </f`, `exec -z </f`, `exec $x </f`, and
     the forms in point 3;
   - an own here-document that a path names: `sudo true 2<<E </dev/stderr`;
   - the same forms on a line inside a script of the clean launcher, which the same code assesses.

   Separately, a line with a pipe **and** such an elevating command is "could not class" from 2,745 bytes of short
   commands (`; ls` 679 times, measured in iteration 4). The base allowed about twice that. Other lines keep
   their limit.

## Not covered (named in the threat model)

- `{ sudo ls; } <<E` without a pipe, a lone `exec` with redirects, `eval`, `trap`, `$x`, the stdin a function body
  starts with, and typed lines the walker cannot parse. The base does not refuse these either.
- `echo x | { sudo ls </dev/stderr; } 2<&0 </dev/null` and `{ echo x; sudo ls </dev/stdout; } | cat`.
- `echo x | bash -c 'sudo ls $y' </dev/stdin`: the brief puts text read inside `-c` out of scope.

## Ruled out

- Refusing these redirects on `sudo` outright: changes `sudo ls <&0` and two more controls.
- Looking for a feed anywhere on the line: refuses `echo hi | cat; sudo ls </dev/stdin`.
- Removing the redirects in the second walk: a target like `<"$(cmd)"` takes its commands with it, so the walks no
  longer line up.
- For this round, a list of allowed expansions instead of the forbidden ones: it has to name every operator of `${…}`
  or it brings new false refusals (`"a$ b"`, `"${x%%.*}"`). The usual risk of a list of forbidden ones is another
  spelling. The one I know, a line continuation (`$\⏎@`), is shown as unquoted by the walker, and the line is
  untrusted.

## Refute your own test

- **(a) Genuine red?** Yes. `run-verify.sh` with the production hunks reverted: 139 of 436 tests fail. These are
  136 refusal cases (68 inputs, two origins), the 2 for `/dev/fd/0` and the budget test. The no-change controls pass on
  the base by design, so I ran the four new ones on the iteration 4 code as well: it rejects all four with `FEED`, in
  both origins.
- **(b) Production path?** Yes. The cases call the public `nl_shell.gate.classify` with the pinned bashwalker and
  the real target policy. Nothing is patched or mocked.
- **(c) Fixture includes the fault?** Yes. Each refused input holds the feed, the elevating command and the
  redirect. The controls have the redirect without the feed, or the feed at another command.

Checks of this round, not shipped:

- Real bash 5.3.9 with `cat` for `sudo ls`: `cat` reads the file for all four new controls. It reads the pipe for
  `"$@"`, `"${@:1}"`, `"${a[@]}"` (empty), `"${!x@}"` and `"${!r}"` (`r=@`).
- 58,968 generated quoted words in nine shell states. The gate takes 23,722 of them for one argument. Bash could
  expand them in 49,782 combinations and always gave exactly one. The other 163,716 combinations are bash errors such
  as "bad substitution" and prove nothing. With `${!x}` left out of the pattern the same check reports faults, so it
  can fail. The states had no nameref.
- 20,064 verdicts on `exec` lines for base, iteration 4 and now. 1,508 changed against iteration 4, and each went back
  to the base verdict. Against the base, only `FEED` and the rejection were added.

## Gates run here

- C4 (`engine/scripts/run-verify.sh`, bundle set to this output directory): PASS.
- T3 (`engine/scripts/run-suite.sh`): **FAIL here**, 8,030 passed, 2 skipped, 5 failed. The five are in
  `tests/test_teacher_client.py` (3) and `tests/test_teacher_endpoint.py` (2). The same five fail on an unpatched copy
  of the base, and the log shows `PermissionError`: this sandbox forbids their sockets. Check's own T3 run has to show
  them green.
- Host docs checks (unit tests, links, ADR index), `gitleaks` 8.21.2 on the patch (the hook pins 8.30.1) and
  `git diff --check`: clean. The immutability check needs a commit and was not run; the patch touches no ADR. The repo
  has no code formatter hook.

Scratch files are in `.scratch212/` in the worktree, untracked and not in the patch.
