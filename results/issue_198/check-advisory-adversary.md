# Adversarial review: issue 198

**Result:** the red→green proof holds, and I found no way to get a false match with the shipped allowlist. One finding concerns entries the spec plans to add. One is a minor missing reason.

## Findings

- NEEDS-HUMAN [human] — `src/nl_shell/gate/allowlist.py:162-165`: a keyboard reader becomes a full candidate when its first operand is not a file.
  - **Cause:** `_stdin_fault` counts every operand as a file operand. The entry format (§6.2, `docs/design/specs/policy-gate/v1.md:814-820`) has no way to say that the first operand is a pattern, a filter or a character set.
  - **Failing case:** with the PR's own fixture entry `[grep] stdin = true`, `grep x` alone at the terminal reaches §7 as `read-only`, without `reads the terminal`. `grep -e x` does get that reason. With minimal `stdin = true` entries, `tr a-z A-Z` and `jq .` are candidates too. All three wait for the keyboard, which §2 forbids (`v1.md:98-100`).
  - **Reach:** nothing shipped is affected, because no shipped `stdin` entry takes a leading non-file operand, and §7 is still a stub. But §6.4 lists `grep`, `tr` and `jq` as initial `stdin` entries (`v1.md:883-886`), so adding them as specified would open the hole. The added spec text does not state this limit, and the tests only cover `grep -e pattern f`.
  - **Decision:** extend the entry format now, or record on #12 that such commands must not get a `stdin` entry until it can express this.

- P3, no rebuild suggested — `src/nl_shell/gate/allowlist.py:164-165`: the terminal reason is lost when the only operand is the value of an unlisted option.
  - **Failing case:** `sort -o out` (fixture) and `cut --output-delimiter : -f1` (shipped) both read the keyboard but report only the unlisted option. `sort -o -` does report `reads the terminal`.
  - **Related:** `cat $x`, which reads the terminal when `x` is empty, reports only the non-literal argument.
  - **Why it matters:** the new spec text says the stdin reasons stand beside any other denial. The class stays `mutating` and no candidate results, so a follow-up issue or one sentence in the spec is enough.

## Refutation attempts that failed

- **Evidence.** I re-ran `tests/test_gate_allowlist.py` with the pinned bashwalker 0.3.0: 348 pass with the fix; on the base 312 fail and 36 pass.
  - The brief's three anchors (`ls -la`, bare `cat`, `foo <<<x`) fail on the base by assertion, on real verdicts.
  - 21 failures are `TypeError` for the missing `target` keyword and one is an `AttributeError`. The brief does not count a missing keyword as behavior evidence, so the "408 failed" in `check-gates.json` slightly overstates the proof. The anchors do not depend on them.
- **Tests that cannot fail.** I broke the fix in 17 places, one at a time, including the `fed` argument, target identity, folder containment, size cap, hidden arguments, name changes, and per-command and whole-line redirects. The new test file caught all 17. This covers the round 2 finding about `fed`.
- **Earlier findings.** `cat f - -A`, `foo 2>&1 <<<x`, `env -0 <<<x`, `git apply <<<x`, here-input on loops, and `ls -a; ls -a >out` now behave as asked.
- **False candidates.** About 260 commands against the shipped and fixture policies gave none beyond the first finding and the file-type limit below. They covered terminal redirects inside pipes and groups, `exec` redirects, changes to `PATH` and the loader variables, aliases, functions, wrappers, command paths, and quoted or clustered options.
- **Known limit, not a finding.** `cat /dev/tty` and `cat /dev/fd/1` are candidates. The spec leaves operand file types to #190.
- **Changed tests.** The edits to the three existing gate test files add the new here-input reason or regroup cases. I saw no weakened class or rejection.
- **Not re-run.** The full suite; I relied on `gate-logs/T3-suite.log` (8811 passed, 2 skipped).

<!-- pdca:leaf-complete -->
