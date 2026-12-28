# Adversarial review: issue 212, iteration 5

**Result: I tried to refute the evidence, the fix and the verdict, and could not.** There are no NEEDS-HUMAN findings from this pass. Paths are on the patched target.

## Evidence

- **The red→green proof reproduces.** I ran `tests/test_policy_gate.py` in a fresh venv with the pinned `bashwalker==0.2.1`. With the patch, 436 passed. With the new tests on the base source, 139 failed and 297 passed. Both match `gate-logs/C4-verify.log`. The tests call the public `classify`, not a copy of it. I did not re-run the full suite; `gate-logs/T3-suite.log` shows 8035 passed.
- **One new test is not red→green evidence, and says so.** `tests/test_policy_gate.py:663` (`exec -a "${!r}"`) also passes on the base, because the walker already rejects that line as unparseable. Its comment states this. The `"${!x@}"` case is the one that exercises the `${!` branch of `_MANY_ARGUMENTS` (`src/nl_shell/gate/parse.py:388`).

## The fix

- **The iteration-4 defect is fixed.** `-a "job-$!"` and `-a "${USER:-name@example}"` are no longer refused, and both are pinned (`tests/test_policy_gate.py:724-725`). `"$@"`, `"${a[@]}"` and `"${!x@}"` stay refused with `FEED`.
- **I found no undisclosed NAME that vanishes in bash but passes `_is_one_argument` (`src/nl_shell/gate/parse.py:391`).** I tried brace expansion (`{,}`), globs that `nullglob` removes, expansions nested in `${x-…}`, slices, and `$`, newline, `@` split by a backslash-newline. All are rejected. Bash gives one argument for every accepted `$*` and `${x@…}` form I tested. The nameref case does give none, and the documents name it.
- **I found no missed feed in a generated matrix** of pipe or here-feed contexts × elevating commands × redirects, except where the rejection has another cause or the redirect is a proof:
  - `<>/dev/stdin` is rejected as unparseable, without `FEED`.
  - `<@` is a literal file name, so it proves another stdin.
  - Where the same command without the redirect is not refused as fed (a backslash-newline after the pipe, or `time x=1 sudo`), I did not test the redirects. The patch does not change those.
- **I found no false refusal in a second matrix**: a pipeline that feeds another command, before or after an unfed `sudo` with an unproven redirect. The two walks (`src/nl_shell/gate/parse.py:464`) matched on each line.

## Noted, no action asked

- **Some lone `exec` forms are still refused although bash always passes one argument.** Examples are `echo hi | { exec -a "$(echo $@)" </dev/null; sudo ls; }` and the same with `"${a[0]}"`. Both are accepted on the base. This follows the sign-off instruction "when in doubt, keep refusing", and `docs/design/specs/policy-gate/v1.md:710` describes the rule by its spelling. Only the unusual `exec -a` form is affected.
- **A lone `exec` elsewhere on the line still turns the refusal off.** `echo hi | sudo ls </dev/stdin; exec 2>/dev/null` is not rejected, in either origin. The base does the same with and without the redirect, the brief puts it out of scope, and `.oss-scanner/threat_model.md:305` names it as a residual gap.

<!-- pdca:leaf-complete -->
