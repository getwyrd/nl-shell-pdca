# Adversarial review: gate-env-split-string

The red→green evidence stands. One policy question needs a human. I found no input where the decoder or the option pass misreads what `env` does.

## Findings

- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:888` (and `:825`): a loader variable set *inside* the split string now lowers the verdict. `env -S 'LD_PRELOAD=/x true'`, `env -S 'LD_PRELOAD=/x rm x'` and `/usr/bin/env -S 'LD_AUDIT=/x true'` are `destructive` with `runs code the gate cannot read` on the base. With the patch they are `mutating`, unrejected, with only `not allowlisted`.
  - For the patch: the result equals the direct `env LD_PRELOAD=/x true`, which was already `mutating`. That is what the success criterion ("effective inner policy") asks for.
  - Against it: the brief also says a split string "is a new route to a lower floor and obeys the same rule" (#295). The new spec bullet (`docs/design/specs/policy-gate/v1.md:339`) keeps the floor for "an input that writes or exports a loader variable", and a reader can take that to cover this case. The code only checks variables the calling shell writes, plus those handed to a *nested* `env`.
  - The result is also uneven. `env -S 'LD_LIBRARY_PATH=/x true'` keeps the floor, but only because the lookup check matches the text `PATH` (`src/nl_shell/gate/parse.py:458`).
  - No test pins the plain form. Decide between parity with the direct form (then say so in the spec and add a test) and keeping the floor for loader names among the decoded assignments.
- Minor, no rebuild needed: some branches have no test that fails when they are changed. The new test file stays green when I
  - remove `\r`, `\f`, `\v`, `\#` or `\$` from `_ESCAPES`, or CR, VT and FF from `_BLANKS` (`src/nl_shell/gate/uutils_env.py:16`, `:19`). A missing escape only falls back to the floor, and the shipped values match the real `env`;
  - pass `forwarding=True` at `src/nl_shell/gate/rules.py:789`, the stdin form of a forwarding script reached through a split. The brief leaves the stdin form unpinned.

## Attempted to refute, could not

- **Evidence.** I re-ran `tests/test_gate_env_split.py` on the patched target: 233 passed. I did not re-run the red leg. `gate-logs/C4-verify.log` shows 129 of 233 failing without the fix, with no setup or import errors. The 104 that pass in both legs are not evidence of red. The tests call the public `gate.classify`, with no mocks of the logic under test. T3 was not re-run; its log shows 5744 passed.
- **Previous round's finding (single-quote escapes).** Addressed: three separate faults in the quote-dependent escape handling (line break, other backslashes, `\'` in double quotes) each make the new tests fail.
- **Split grammar** (`src/nl_shell/gate/uutils_env.py:29`). 6,000 random strings of quotes, escapes, comments, blanks and non-ASCII text, compared with the installed uutils `env` 0.10.0 running a harmless argument printer: no mismatch, and nothing refused that `env` accepts.
- **Option pass** (`src/nl_shell/gate/uutils_env.py:88`). 45,000 random argument lists compared with the same `env`. In about 11,000 the gate gave a verdict without the unreadable-code floor and the command ran. No case lowered a base verdict while the gate assessed a different argv from the one that ran. The mismatches that remain (`env - CMD`, `env 1=2 CMD`, `env =x CMD`) have the same verdict on the base, so they are outside this diff.
- **Bypasses.** Aliases, `hash -p`, `enable -f`, `source`, `eval`, `PATH` writes, `command`/`exec`, elevation wrappers, ANSI-C and glob payloads, and runtime operands all keep the floor or the rejection. `env -S 'ARGV'` matched `env ARGV` in both origins for 21 of 22 sensitive commands. The exception, `passwd`, gets the documented whole-word refusal.

Method note: the target's pinned dependencies were installed into a virtual environment in this scratch directory. The target was not changed.

<!-- pdca:leaf-complete -->
