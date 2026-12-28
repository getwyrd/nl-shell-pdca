# Adversarial review: Ubuntu env split-string policy

**I tried to refute the fix and could not.** There are no NEEDS-HUMAN findings. The notes at the end are not defects and do not justify another round.

## Refutation attempts

- **Red→green evidence: holds.** I re-ran it in a scratch venv with the project's pinned dependencies. `tests/test_gate_env_split.py` gives 179 failed and 160 passed on the pre-fix source, and all pass on the patched target, matching the C4 log. The tests call the public `gate.classify` (`tests/test_gate_env_split.py:22-23`), with no mock or copy of the logic. The 160 tests that pass before the fix are mostly preservation cases, as the brief asks.
- **Split decoder (`src/nl_shell/gate/uutils_env.py:28`): could not break it.** I ran about 6,000 accepted random strings through `split` and through the real uutils `env` 0.10.0. They mixed quotes, escapes, `#`, `\c`, `\_`, blanks and line continuations. There were 0 mismatches.
- **Single-pass expansion (`src/nl_shell/gate/uutils_env.py:87`): no unsafe difference.** Of about 4,900 random argument lists compared with the real `env`, 53 differed. Every difference I inspected contained `-u=`, which the real `env` refuses with exit 125, so nothing runs.
- **End to end: no dangerous command was missed.** Of 25,000 random `/usr/bin/env` lines, 4,631 really ran the marker command with `-r` among its arguments. The gate classed 6 of these below `destructive`, all of the form `rm -- … rm -r k`, where `-r` is a file name.
- **Quoting between bash and the gate: no mismatch.** I compared 728 randomly quoted `env -S` lines that the gate accepts with the arguments real bash passes, and all were equal.
- **Lost refusals against the base: none unjustified in the cases I read.** In 25,283 generated lines, 85 lost a rejection or the `privileged` class. I read the 28 shortest. They follow from the decoded argv, for example `env -S 'rm -r x' SUDO_PROMPT=x`, where `SUDO_PROMPT=x` is now an operand of `rm`.
- **Iteration 4 request: met.** `env -S 'ionice -c' 3 -c $Y printf x` equals its direct form, and the declared-wrapper pair keeps the floor (`tests/test_gate_env_split.py:215`). The spec, threat model and architecture §8.3 now limit the claim to wrappers with an `argv` or `replace-argv` row. The other documented examples I ran behave as written, including `A=1 env -S 'sudo -S true'` and `HOME=-Srm; env ~ -r x`.

## Notes (no action needed for this PR)

- **One documented rule has no test.** I made 27 one-line changes to the fix, and 23 were caught by the split and command tests. If `expanded and` is removed at `src/nl_shell/gate/rules.py:772`, all gate and target tests still pass (4,415). Plain `env --argv0=x true` would then rise from `mutating` to `destructive`, although spec §4.1 (`docs/design/specs/policy-gate/v1.md:344-345`) says such options are classed as in the direct form. This can only raise a class, so it is at most a P3 follow-up.
- **The other three surviving changes look harmless.** From reading the code, they are redundant with another check or can only keep the floor more often. They are the `not elevated` check in `split_string`, the `takes_value` reset at `src/nl_shell/gate/uutils_env.py:106`, and the `a`/`f` entries in `_VALUE_LETTERS`.

## Limits

- I did not re-run the full T3 suite. I relied on its log (5,850 passed, 2 skipped).
- The comparison covers only the `env` installed here, which reports uutils 0.10.0. The threat model already records that the gate does not check the installed version.

<!-- pdca:leaf-complete -->
