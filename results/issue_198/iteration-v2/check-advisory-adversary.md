# Adversarial review: issue 198, iteration 2

I ran the code in scratch copies of `$PDCA_TARGET` with the pinned bashwalker 0.3.0. The fix stands on class, rejection and candidacy. I found one missing-reason defect and two test gaps. None of them lowers a class.

## Findings

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/allowlist.py:172-178`: the here-input reason is lost for a plain command when another redirect comes before `<<<`.
  - `foo 2>&1 <<<x`, `foo 2>/dev/null <<<x`, `foo >o <<<x`, `foo <f <<<x` and `[ x ] <<<y` return no `here-input to non-allowlisted command`. They return only parse and redirect reasons plus `not allowlisted`. With the redirects swapped, `foo <<<x 2>&1` does get the reason. `<<E foo` with a body also lacks it.
  - Real bash accepts this order: `cat 2>&1 <<<x` prints `x`.
  - Cause: the grammar leaves the `<<<` loose, so it reaches `fed_groups` and not `invocation.redirects`. The fallback then requires stdin `unknown`, but these commands have `terminal` stdin or a file redirect.
  - This contradicts "Only a full match is exempt" at `docs/design/specs/policy-gate/v1.md:857`, and no limit is documented. The only unreadable form pinned is the group `{ foo; } <<<x` (`tests/test_gate_allowlist.py:376`).
  - Impact is the explanation only. The `<<<` forms are still `mutating` and rejected, and `<<E foo` is still `mutating`.
  - Suggested fix: when a here-input redirect stands in text the grammar could not read, count it for every command that is not a full match. Otherwise, state the limit and pin it with a test.
- NEEDS-HUMAN [impl] — `tests/test_gate_allowlist.py:531-533`: the mismatched-target test passes for the wrong reason.
  - `replace(FIXTURE, id="other")` is not a loadable target, so `allowlist.load` returns `EMPTY` whatever the guard at `src/nl_shell/gate/__init__.py:193-194` does.
  - I replaced `if same` with `if target`. `tests/test_gate_allowlist.py` and `tests/test_policy_gate.py` still passed (946 tests, with the `fed` mutation below also applied).
  - With that mutant, a valid second target `debian-13` passed with `target_id="ubuntu-26.04"` makes `ls -la` a candidate (`live-session resolution not implemented`). The unmodified code correctly returns `not allowlisted`.
  - The brief names other-target policy as a success criterion. Suggested fix: build a real second target folder with its own `id` and a good allowlist.
- NEEDS-HUMAN [impl] — `src/nl_shell/gate/__init__.py:362`: nothing tests that `fed` is passed to the allowlist step.
  - Passing `fed=False` also survives those 946 tests, but it changes the output. For the clean launcher with `<<<'cat'`, the reason becomes `reads the terminal`, although that `cat` inherits the script feed. The current code correctly says `stdin is not proven to be other than the terminal`.
  - Suggested fix: assert that reason, and the absence of `reads the terminal`, for this input.

## Attempted and not refuted

- **Red→green evidence:** `tests/test_gate_allowlist.py` gives 221 failed and 32 passed without the fix, and 253 passed with it. The brief's anchors fail on the missing reasons, with real `mutating` verdicts. Some other red failures are `TypeError` for the new `target` keyword, so they are not behavior evidence. The tests call the production `gate.classify`. I did not re-run the full suite and rely on `gate-logs/T3-suite.log` for it.
- **Round 1 findings:** `env -0 <<<x`, `git apply <<<x`, the loop form `while read l; do foo; done <<<x`, and `ls -a; ls -a >out` now behave as asked.
- **Raising candidacy:** I tried `PATH` and `LD_PRELOAD` changes through `read`, `printf -v`, `mapfile`, `getopts`, `for`, `select`, `declare` and `${x:=}`, as well as aliases, functions, `hash -p`, `enable -n`, `trap` and `eval`. All of them deny the match.
- **Terminal reads:** `cat <f <&1`, `cat <<<x <&2`, `exec <f; cat`, `cat &` and `/dev/../dev/stdin` are all denied. `cat /dev/tty` and `cat ../../dev/stdin` are candidates. The threat model already leaves terminal reads through other paths to #190, so I do not raise it.
- **Reason text:** control characters, newlines and bidi characters in an offending option are escaped.
- **Policy loading:** removing the size cap, the folder-name check or the containment check makes a test fail.

<!-- pdca:leaf-complete -->
