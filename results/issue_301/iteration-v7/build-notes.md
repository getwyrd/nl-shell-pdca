# Build notes: decision B′ partial evidence (#301), iteration 7

Line numbers are for the patched tree on base `dc9355e` (the wave's folded base). I started from the
iteration 6 patch. Both rules and the second walk are kept. All three carry-forward items are done.

## Decide at sign-off
1. **Keep the argument proof, or use your fallback?** I fixed the byte-offset bug, then found more
   faults of the same kind before Check did (item 2). So I rewrote the part that finds a command in
   the input instead of patching it again. The evidence below says it is sound now, but it is new
   code in the place that had a finding in every round. The fallback is still possible: drop
   `placed_in_source` and its helpers (`src/nl_shell/gate/parse.py:329-433`, about 105 lines).
   `x=1; bash -c 'sudo -S $x'`, `if` and parentheses would then keep only the floor.
2. **One line changes a function from #300** (`published_in_full`, `parse.py:258`, `:321`). It took
   the `&` of `&>f` for the end of a command, so in `bash -c T &>a\ b; bash -c \  T` the second
   command was proven by the text of the first. Forwarding scripts use this function too. I found no
   verdict on the base that it makes too low, but B′ relies on it, so I fixed it here.

## The carry-forward items
1. **`{}` and `-I{}`** (`src/nl_shell/gate/rules.py:324`, `:734`). A word with braces now counts if
   Bash passes it on unchanged: it holds no `,` and no `..`, which every brace expansion needs. That
   covers `{}` and the attached `-I{}`, so I did not have to document a limit for `-I{}`. The command
   word must still be literal, so `bash -c 'x{} $x'` keeps the floor. `{a,b}` and `{1..3}` do too.
2. **Redirects after non-ASCII text** (`parse.py:372-394`). Your fix (offsets from the original
   bytes) works for `café`. But the same loss also happened with `0<f`, `0<<<y`, `{a}>&-`, `2>&$y`
   and a redirect the walk gives to another command. All of these came from using the walk's
   positions or its assignment of redirects. The proof now uses neither: it reads the
   command's own words in the input and skips blanks and any redirect that is provably one
   operator and one word. Invalid UTF-8 no longer ends in "internal error" either.
3. **Documents.** Spec §4.1 and the threat model describe the brace rule and what a redirect must
   look like (`docs/design/specs/policy-gate/v1.md:228-261`, `.oss-scanner/threat_model.md:244-263`).

## Ruled out
- **`any(_verbatim(w) is None …)`**, your trial for `{}`: it leaves `-I{}` at the floor.
- **Only the byte-offset fix** (2 lines): it leaves the other losses in item 2.
- **The walk's own redirects per command**: `! \  # y`, a line end, then `bash -c '…' >f` lost the
  evidence, because the walk gives that redirect to no command.

## Refute-your-own-test
- **(a) Genuine red? Yes.** `run-verify.sh`: 599 of 947 tests fail with the production hunks reverted
  (no import errors), all pass with the fix. The other 348 are near misses and controls that are
  green either way. Of 46 single-point mutants of the code changed in this round, 44 turn a test
  red. The two that survive remove checks that compare the second walk with the first. I found no
  input where they differ and kept both, so that the gate fails closed.
- **(b) Production path? Yes.** Verdicts come from the public `gate.classify` with the shipped Ubuntu
  policy. Two new seeded tests compare what the gate accepts with the arguments real Bash passes.
  `bash` and `mv` are shell functions there and `PATH` is empty, so no program runs.
- **(c) Fixture includes the fault? Yes.** The tests use your exact inputs, in both origins. All 755
  tests of iteration 6 pass unchanged.

## Other evidence (one-off scripts, not shipped)
- **Built inputs with known answers**: 594,852 trusted inputs with non-ASCII text, redirects,
  here-docs, comments and nested commands. The proof accepted every command that should count and no
  other. I left out 1,749 inputs that are not valid Bash or where the walk does not publish the
  command.
- **Real Bash**: 16,387 inputs run. No accepted command got other arguments. 38 more inputs timed out
  and I did not look into them: auto mode blocked the script I wrote for that.
- **Against iteration 6**: 173,433 trusted random inputs. Nothing lost, 424 commands gained.
- **Base against patched, and text against direct command**: 240,000 results. No lower class, no lost
  rejection or reason, and no text form that says more than its direct command.
- **Worst-case time**: about 0.3 s for the slowest input I could build at the 8 KiB cap.

## Not verified here
- **T3 is red in this sandbox**: 5 failed, 6792 passed, 2 skipped. The five are in
  `test_teacher_client.py` and `test_teacher_endpoint.py`, where the sandbox refuses sockets. The
  same five fail on the unpatched base. The brief lists the listener requirement, so T3 needs a run
  where sockets work.
- **A real-Bash test timed out under load.** An earlier version started Bash about 300 times and hit
  its 20 s limit in some runs while the machine was overloaded (load about 60), once on a trivial
  command. The tests now start Bash once each, with a 60 s limit. They have not failed since, but I
  did not repeat the overload.
- **No security review yet.** That leaf failed last round and must complete in Check.
- The pre-commit hook itself was not run. Its gitleaks scan is clean on the patch, and
  `git diff --check`, the docs link, immutability and ADR index checks pass. The repo configures no
  formatter or linter.

## Left in the worktree
Untracked `.pdca-scratch/` (fuzz and check scripts, copies of the base). It is not in `patch.diff`.
