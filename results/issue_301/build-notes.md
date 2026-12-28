# Build notes: decision B′ partial evidence (#301), iteration 8

All three carry-forward items are done. I started from the iteration 7 patch and kept both rules and
the argument proof, so I did not use the fallback. Line numbers are for the patched tree on base
`dc9355e` (the wave's folded base).

## Decide at sign-off
**One contrived input is now refused.** `x=1; bash &>f&>f… >f -c 'sudo -S $x'` with 146 or more
`&>f` in a row now ends in decision C ("command work budget exhausted"). Iteration 7 rejected it for
`-S`, so it was already refused. I accepted this because remembering where each run of redirects
ends would need more code for an input nobody writes.

## The carry-forward items
1. **Matching work** (`src/nl_shell/gate/parse.py:373-438`). I did both things you offered.
   - *Close to linear:* the wanted commands and the redirects are now in two lookup trees. One lookup
     replaces the comparison with every command, and no pattern is built from the input any more.
   - *Charged:* each lookup spends one unit of the shared command allowance (32,768), so running out
     is decision C.
   - *Effect:* your slowest input (350 distinct commands with `>fN`) takes 0.08 s instead of 0.34 s.
     The matching costs it about 3,900 units.
   - Placing the marks for the second walk (`parse.py:465-488`) is linear now too.
2. **Limit for an assignment's value** (`docs/design/specs/policy-gate/v1.md:232-238`). The spec now
   says that the same limit holds for an assignment's value and a redirect's target. I found one more
   form while checking: an unquoted backtick substitution with a blank in it (``A=`echo a b` ``) also
   keeps only the floor, so the spec names it. The threat model lists the `A=$(id)` case (`:264`).
3. **A `--` that `xargs` replaces** (`src/nl_shell/gate/rules.py:959-961`, `:764`). Such a `--` is now
   recorded before `_replaced` builds the new words, so it no longer counts as the marker. All your
   examples now give the direct verdict. The `-I%` and plain `sudo -- -S $x` cases keep the floor.

## Ruled out
- **Only charging the old matching:** 100 distinct commands cost 30,100 comparisons, almost the whole
  allowance. Ordinary scripts would have reached decision C.
- **Carrying the `--` identity through `_replaced`:** it needs a new field on a bashwalker type. The
  fix used here is 3 lines.

## Refute-your-own-test
- **(a) Genuine red? Yes.** `run-verify.sh`: 708 of 1,075 tests fail with the production hunks
  reverted (no import errors), and all pass with the fix. Against the iteration 7 code, 91 of the new
  tests fail: all for items 1 and 3. Item 2 keeps the behaviour, so its tests pass there too.
  Of 17 single-point mutants of the changed code, 16 turn a test red. The last one makes no
  difference to any result.
- **(b) Production path? Yes.** Verdicts come from the public `gate.classify` with the shipped Ubuntu
  policy. The work test counts the Python lines that run in `parse.py`, so uncharged loops count too
  (`tests/test_gate_partial_evidence.py:1015`). It also fails if a pattern is built from the input.
- **(c) Fixture includes the fault? Yes.** The tests use your exact inputs, in both origins. All 947
  tests of iteration 7 pass unchanged on the new code.

## Other evidence (one-off scripts, not shipped)
- **Old against new matching:** the same places in every random input. A first version was compared
  on 261,000 inputs. The final, slightly simpler one was compared on 26,000 that the walk trusts.
- **Base, iteration 7 and new code:** 288,000 results. No lower class and no lost rejection or reason
  against the base, and no text form that says more than its direct command. The only changes from
  iteration 7 are raises for `xargs` with a `--`.
- **`xargs -I-` rule:** 30,000 results match the same command with each replaced word written out.
- **Decision C on ordinary input:** 4,500 random scripts of 0.5 to 8 KB gave the same verdict as
  iteration 7, none of them decision C. An 8 KB string of `;` beside a redirect, the densest such
  input I found, spends about half of the allowance.

## Not verified here
- **T3 is red in this sandbox:** 5 failed, 6,920 passed, 2 skipped. The five are in
  `test_teacher_client.py` and `test_teacher_endpoint.py`, where the sandbox refuses sockets. The
  same five fail on the unpatched base. T3 needs a run where sockets work, as the brief says.
- **No security review yet.** It must complete in Check.
- **The pre-commit hook itself was not run.** Its gitleaks scan is clean on the patch, and
  `git diff --check`, the docs link, immutability and ADR index checks pass. The repo configures no
  formatter or linter.

## Left in the worktree
Untracked `.pdca-scratch/` (check scripts, copies of the base and of iteration 7). It is not in
`patch.diff`.
