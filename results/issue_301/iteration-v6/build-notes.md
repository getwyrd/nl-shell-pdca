# Build notes: decision B′ partial evidence (#301), iteration 6

Line numbers are for the patched tree on base `dc9355e` (the wave's folded base). I started from the
iteration 5 patch, which the brief points at. Both rules and the second walk are kept. What changed
is how the second walk proves a command, who decides what `--` means, and the `-h` boundary.

## Look at these first at sign-off
1. **`bash -c "sudo -h true -S $x"` is now rejected, typed input included.** Iteration 2 asked for
   the opposite, because sudo-rs was thought to run `true`. You corrected that fact: both sudos take
   `true` as the value of `-h`. So the option boundary is proven, and the direct command and the
   rule 1 twin are rejected too. I flipped the shipped vector and the tests, also for `sudo -l -h
   localhost -S` and `sudoedit -h f -S`. I did not check the sudo-rs source myself; I rely on your
   reading of v0.2.13.
2. **Some places lose evidence that iteration 5 gave.** A command on the same line as a `case`
   pattern or a function's `{`, in backticks, or after `y+=2`, `a[1]=2` or `>&-` without a blank now
   keeps only the floor. In these places the gate cannot show where the command starts. This is much
   less than your fallback would lose: `x=1; …`, `if`, parentheses, `$(…)` and `<(…)` still count.
   It is stated in spec §4.1 and the threat model, and pinned by tests.
3. **Every eligible command outside a plain list now costs a second walk**, not only when the input
   holds an odd blank. An ordinary script (`cp` lines up to the 8 KiB cap) never ran out. A very
   dense one can, and then gets decision C.

## The three carry-forward items
1. **`--` as a value** (`src/nl_shell/gate/rules.py:736-752`, `:755`). The rows' option scanners now
   say which `--` they read as an option's value. The first `--` before a dash word that is not one
   is the marker. A `--` after an option the row leaves open is not the marker either; that is why
   `sudo -u -- -S $x` is rejected like the direct command. `find`, `keywords` and code-taking rows
   are covered as well. A command without a row has no scanner, so there every such `--` stays the
   marker (floor).
2. **Lone `-`** (`src/nl_shell/gate/parse.py:330-435`). As you asked, a command counts only if
   nothing but blanks lies between its own published pieces, and I added a check of what stands
   before and after it. The second walk now only confirms that this text is that command: a mark goes
   into the command's own text and nowhere else. So no list of skipped text is needed any more.
   Text in other commands can no longer break the second walk, so the `[ a ] \ ;` and `${y[1]\ }`
   limits of iteration 5 are gone.
3. **Documents.** The sudo-rs reason, the marker sentence, the `-h -S` case and the "one case" claim
   are corrected (`docs/design/specs/policy-gate/v1.md:218-290`, `.oss-scanner/threat_model.md:244`).

## Ruled out
- **Your fallback (no second walk).** It would remove about 110 of the 115 lines added to `parse.py`,
  but `x=1; bash -c 'sudo -S $x'` would keep only the floor. The check could be made sound, so I did
  not need it.
- **Adding `-` to the skipped text.** You ruled it out, and it leaves the same gap for the next token.
- **Taking positions from the syntax tree.** `parse_source` would give them, but reading the tree in
  nl-shell is a second walker, which ADR-0029 rejects.
- **Accepting `)` before a command**, to cover `case` branches. `$(…) bash -c …` also has a `)` there,
  so the proof would again depend on the walk not dropping a word.
- **A mark that is unique in the input.** I had it and removed it. No test could fail without it,
  because each command is compared with itself in the first walk.

## Refute-your-own-test
- **(a) Genuine red? Yes.** `run-verify.sh`: 441 of 755 tests fail with the production hunks reverted
  (no import errors), all pass with the fix. The other 314 are near misses and controls that are
  green either way by design. I also ran 28 single-point mutants of the new code and all turn tests
  red. One survived at first (the check for `<& -x`), so I added the missing test.
- **(b) Production path? Yes.** Verdicts come from the public `gate.classify` with the shipped Ubuntu
  policy, and the allowance tests observe the real walker. Two tests use an edited copy of the
  target: the invalid-policy test, and one for an option with two values, which no shipped row
  outside `find` has.
- **(c) Fixture includes the fault? Yes.** The tests use your exact inputs, with and without `x=1;`.

## Other evidence (one-off scripts, not shipped)
- **Argument proof against real bash**, with a `bash` function that logs its arguments: 960,000
  generated inputs, 184,722 accepted commands on the final code. In 22 of them bash did not make that
  call. None is a wrong argument list: 20 are redirects that fail at run time, so bash never runs the
  command (I confirmed 16 by rerunning them and read the other 4), and 2 are the misread below.
- **Other text cannot cost the evidence**: 780 trusted inputs put the same command into here-docs,
  delimiters, strings, comments and arrays. None lost it.
- **Against the direct command**: 120,000 results with random options. The text form never added a
  reason or a rejection that the direct command lacks.
- **Base against patched**: 160,000 results. None had a lower class, a lost rejection or a lost reason.
- **Worst-case time**: 0.19 s for the slowest input I could build.

An early fuzz run let generated text reach the real `/usr/bin/time`, which started a real
`bash -c "sudo -i …"`. The sandbox made sudo refuse, so nothing happened. I then emptied `PATH`.

## Existing problem, not fixed here
The pinned walker misses the comment in `: <<<$ # ; sudo -S y` and rejects the line, although bash
runs nothing after `#`. The unpatched base does the same, and B′ inherits it. It only rejects too
much. It belongs in bashwalker.

## Not verified here
- **T3 is red in this sandbox**: 5 failed, 6600 passed, 2 skipped. The five are in
  `test_teacher_client.py` and `test_teacher_endpoint.py`, where the sandbox refuses sockets
  (`PermissionError`). The same five fail on the unpatched base. The brief lists the listener
  requirement, so T3 needs a run where sockets work.
- The pre-commit hook itself was not run. Its gitleaks scan is clean on the patch, and
  `git diff --check`, the docs link, immutability and ADR index checks pass. The repo configures no
  formatter or linter.

## Left in the worktree
Untracked `.pdca-scratch/` (fuzz and check scripts, copies of the base). It is not in `patch.diff`.
