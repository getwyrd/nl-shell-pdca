# Build notes: issue 300, runtime command forwarding (iteration 4)

Line numbers are in the patched tree unless marked "base" (the wave's folded base `755a059`,
which is main `931247c` + #295). I started from the iteration 3 patch, as the sign-off asked, and
read its patch, test, notes and reviews in `iteration-v3/`. This round's code change is in
`src/nl_shell/gate/parse.py` only.

## What was wrong, and the fix

`sh -c '"$@"' <<<$ _ sudo -S true` lost its `privileged` class and its rejection. The grammar
takes the next argument into the redirect, and the coverage check accepted that text as covered.

The rule is now: published text counts only if it is provably one bash word. `text_end`
(`parse.py:272`) checks this first, for redirects and for words.

- **Redirects** (`:256`): an allowlist, as the sign-off preferred. One operator, then plain
  characters, `'…'`, or `"…"` without `$`, `\` or a backquote.
- **Words** (`:262`): literal, or no blank or operator outside quotes in the walker's published
  parts. The input is not lexed again.
- **Otherwise** the verdict is the base verdict: same class, reasons and refusal.

Two holes the sign-off did not list, both fixed and tested:

1. **Words swallow arguments too.** `sh -c '"$@"' _ nice -n $\  sudo ls` was `mutating` in
   iteration 3 and `destructive` with the unreadable-code reason on the base. Bash runs
   `sudo ls`; the walk shows `$\  sudo` as one word. Test `:668`.
2. **`<& -_` is a close plus an argument.** After `<&` or `>&`, bash takes a leading `-` alone.
   `sh -c '"$@"' <& -_ sudo -S true` runs `sudo`. My first version of the allowlist missed this
   and so would a pattern of only "operator, then plain word". Tests `:640` and `:659`.

## What now keeps the floor that iteration 3 proved

- A redirect target with an expansion, an escape or a tilde: `<<<$x`, `<<<x\ y`, `>$f`, `2>~/x`.
- A command with an unquoted `$(…)`, such as `sh -c '"$@"' _ rm $(ls)`.
- Any command after one of these in the same list.

These are over-cautious: they keep today's verdict. No acceptance case uses them. Pinned at `:716`.

## Ruled out

- **A list of bad spellings** (`<<<$ `, `<<<\ `, …). The sign-off advised against it, and the
  `<& -_` case shows how easily one is missed.
- **Fixing redirects only.** It leaves hole 1 open.
- **Using the walker's literal flag for the redirect target** instead of the pattern. It would
  prove `<<<x\ y` as well, but it does not catch `<& -_`, so a special case is needed anyway.
- **A bare `{}` as the discarded slot** outside `find` and `xargs`. The sign-off made it
  optional. It stays opaque.

## For the human to know

1. **Same gap in direct commands, not fixed (out of scope):** `<<<$  sudo true`,
   `env -u \  sudo true`, and also `nice -n $\  sudo ls`. The threat model names this gap.
2. **`_ <<<$  sudo -S true` is `destructive` and not rejected,** as on the base. The walk never
   shows the word `sudo`, so the gate cannot name it. This is the same direct-command gap.
3. **Still true from earlier iterations:** only a plain list of simple commands is proven, not a
   shell inside a loop, `if`, group or substitution. `"$v"` as the discarded slot stays opaque
   because a nameref can make it several arguments.
4. **One test now runs real shells** (`:755`). It uses a fixed random seed, a clean environment
   and a temporary directory. The random words are only arguments of `printf`, never run. The
   brief says the acceptance strings are not executed, and they are not.
5. **Leftover files:** my scratch files are in `.pdca-base/` in the worktree. They are not in the
   patch.

## Test evidence

- **C4** (`run-verify.sh`): PASS. 2968 pass with the fix; 942 of 2968 fail with it reverted.
- **T3** (`run-suite.sh`): 5506 passed, 2 skipped, **5 failed**, all in `test_teacher_client.py`
  and `test_teacher_endpoint.py`. Each fails with "Operation not permitted": this sandbox blocks
  the sockets they need, a dependency the brief lists. T3 is not proven green here; Check must
  run it.
- **Published words against real bash:** 360,000 random lines with blanks, escapes and quotes in
  redirect text. The gate never called a line fully shown when bash passed other arguments. The
  same check on iteration 3 finds 930 in 60,000.
- **Predicted command against real shells** (`printf`, through sh, dash, the clean launcher, xargs
  and find): 13,134 proven inputs run, the right command every time. Three had an unset variable
  as a later argument, which the gate already treats as unknown. Iteration 3 fails about 400 of
  4,895.
- **Against the base gate:** 106,755 unproven random inputs, all with the base class, reasons and
  refusal in both origins.
- **Each new guard is bound.** With it removed, tests fail: redirect check 553, word check 80,
  leading `-` rule 110. Those counts are from before the 80 cases at `:716` were added.
- **Commit hooks and docs checks:** gitleaks on the patch, link check, ADR index, frozen-record
  check and the checkers' own tests are clean. The target configures no formatter. I did not run
  the full `pre-commit`; its only other hook blocks machine-local file names, and the patch has
  none.

## Refuting the test

- (a) **Genuine red?** Yes. With the production hunks reverted, 942 tests fail while running, with
  no import error. With only this round's two checks disabled (iteration 3's behaviour), 713 fail.
- (b) **Production path?** Yes. Every verdict comes from the public `gate.classify` with the
  shipped Ubuntu policy. The real-shell test compares that verdict with the direct verdict of the
  arguments the shell really got.
- (c) **Fixture includes the fault?** Yes. Every input the sign-off named is tested in both
  origins, through sh, dash, the clean launcher, find (`;` and `+`) and xargs, next to controls
  that stay proven (`<<< x`, `<<< 'a b'`).
