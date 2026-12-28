# Build notes: decision B′ partial evidence (#301), iteration 4

Line numbers are for the patched tree on base `dc9355e` (the wave's folded base). I started from
the iteration 3 patch. Its design and both rules are kept; only the parts below changed. To
understand the findings I also read iteration 3's review, adversary and gate reports.

## The three carry-forward fixes
1. **Options completed before `--` count in rule 1.** `complete_text`
   (`src/nl_shell/gate/rules.py:706`) no longer returns at the marker. At `:734` it assesses only
   the words up to the marker, and only what an option or assignment settles by itself is added
   (`settle`, `:563`). `bash -c 'sudo -S -- -x $x'` and `bash -c 'sudo -S /usr/bin/rm -- -f $x'`
   are `privileged` and rejected; `bash -c 'sudo -- -S $x'` keeps the floor. The normal
   assessment is used, so `nice sudo -S -- -x $x` works too. Spec sentence corrected
   (`docs/design/specs/policy-gate/v1.md:249`).
2. **The proof belongs to the invocation.** `argument_check` compared a command with the set of all
   commands of the second walk. It is gone. `whole_invocations` (`src/nl_shell/gate/parse.py:363`)
   now returns the commands *of* that second walk, with their original spelling restored, and B′
   reads those (`src/nl_shell/gate/__init__.py:269`). In the reviewer's input only the eligible
   text is walked, and an allowance of exactly input + second walk + that text is enough. The test
   measures this (`tests/test_gate_partial_evidence.py:482`).
3. **Unicode spaces.** `_DROPS` (`parse.py:332`) covers every space character except space, tab and
   newline. A scan of all code points found the walk dropping 15 characters beyond ASCII, not four
   (U+1680, U+2000–2006, U+2008–200A, U+2028, U+2029, U+205F, U+3000), also when glued to the front
   of a word (`bash <U+2003>-c`). The set depends on the locale (`LC_ALL=C` drops none), so I used
   the whole class, not a list.

## Decisions to look at in sign-off
- **`bash -c 'sudo rm -- -f $x'` keeps the floor**, although the direct command is `privileged`. At
  a marker only options and refused assignments count, not the elevation itself. That follows from
  the brief and from `sudo -- -S $x` having to stay at the floor. It is in the spec and the threat
  model.
- **A refused assignment before the marker also counts** (`env SUDO_PROMPT=y true -- -x $x`). The
  sign-off named only options, but the loss was the same one.
- **The second walk's text can be longer than the 8 KiB input cap** (at most 3 times), because each
  mark takes 3 bytes. The input itself still has to meet the cap, and the work allowance is shared.
- **The second walk can exhaust the allowance**, as in iteration 3: a near-limit line can become
  decision C where it was `destructive`.
- **Known under-raise:** after a here-doc whose quoted delimiter holds `\v`, `\f`, `\r` or a
  Unicode space, the second walk does not parse. Only commands the first walk places still count.
  Proposals with such a character are rejected anyway.
- Unchanged from iteration 3: `bash -c "sudo -p $x"` and `bash -c "sudo $x"` keep the floor, and so
  does wholly literal `bash -c 'sudo -S true'` with a bare `bash`.

## Ruled out
- **Matching the two walks by position in their lists.** The second walk can hold more commands
  than the first: `x=1; \  [[ a == b ]]; bash -c 'sudo -S $x'` gives 1 and 2. Unrelated text
  could then suppress the evidence again (rounds 1 and 2).
- **`,` as the only replacement** (iteration 3). It cannot be reversed, so `a\ b` and `a,b` look the
  same. The marks are private-use characters that the input does not hold.
- **Refusing every second walk that is not fully trusted.** The `[[` input above would lose its
  evidence. Only a syntax error or a missing token refuses it.
- **Positions from the tree-sitter tree.** ADR-0029 leaves the parse and walk to bashwalker, and
  its `Invocation` publishes no position.

## Refute-your-own-test
- **(a) Genuine red? Yes.** `run-verify.sh`: 153 of 406 tests fail with the production hunks
  reverted, with no import errors, and all 406 pass with the fix. The other 253 are near misses and
  controls that are green either way by design. On iteration 3's code 30 tests failed, covering all
  three findings (measured before the last two test edits). I ran 14 mutants of the final code and each one turns tests red. One
  (spelling not restored) survived at first, so I strengthened its test.
- **(b) Production path? Yes.** Every verdict comes from the public `gate.classify` with the shipped
  Ubuntu policy. The allowance tests observe the real walker. The invalid-policy test uses an edited
  copy of the target.
- **(c) Fixture includes the fault? Yes.** The tests use the sign-off's and the brief's exact
  inputs. In the exhaustion case the second text really starts with 0 units.

## Other evidence (one-off scripts, not shipped)
- **Argument proof against real bash**, with a stub named `bash` that only logs its arguments:
  36,000 generated inputs, 22,227 of them usable. Of 1,487 accepted commands none was wrong. 86
  inputs had a command that was refused although bash passed the exact arguments. The script printed
  56 of them, and each has an unquoted `$(…)` in a redirect, which the spec leaves out.
- **Base against patched** on 20,000 random commands in both origins: 1,194 of 40,000 results
  changed. None had a lower class, a lost rejection or a lost reason.
- **Near-limit inputs** (up to 8 KiB): at most 0.23 s.
- After these runs only a comment changed in production code.

## Not verified here
- **T3 is red in this sandbox**: 5 failed, 6251 passed, 2 skipped. The five are in
  `test_teacher_client.py` and `test_teacher_endpoint.py`, where the sandbox refuses sockets. The
  same five fail on the unpatched base. The brief lists the listener requirement, so T3 needs a
  run where sockets work.
- **No security review yet.** It failed last round and must complete at Check.
- The pre-commit hook was not run. `gitleaks stdin` on the patch and `git diff --check` are clean,
  and the docs link and ADR index checks pass. The repo configures no formatter or linter.
- I read about the first 200 lines of bashwalker's installed `core.py` before a permission rule
  denied access to that file. I then stopped and used only its public API and its observed output.

## Left in the worktree
Untracked scratch files named `.pdca-*`, including copies of the base and of iteration 3. None are
in `patch.diff`.
