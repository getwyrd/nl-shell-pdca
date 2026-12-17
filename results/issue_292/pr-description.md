## Summary

**User impact:** On Ubuntu 26.04, nl-shell reports that it cannot read the code and rates it as destructive when a typed or suggested Bash command feeds even a simple literal script such as `true` through standard input.

The gate now assesses supported here-strings and fully quoted here-documents like directly entered commands when it can establish what Bash will read.

Reported in [#292](https://github.com/getwyrd/nl-shell/issues/292).

## What to look at

Start with `tests/test_gate_bash_stdin.py` for the expected verdicts and `targets/ubuntu-26.04/commands.toml` for the supported forms. Run `pytest -q tests/test_gate_bash_stdin.py -k test_literal_true` to compare plain `true` with the same script supplied as a here-string or as a here-document with a single- or double-quoted delimiter. The test passes these samples as text to the classifier for both typed commands and proposals.

## Root cause

The gate reduced Bash's standard input to a feed category and discarded the literal script when deciding how to assess the command. Even when the input bytes are known, redirect order and commands that consume stdin or change Bash's locale can affect what Bash reads.

## Fix

Building on #291, `_literal_stdin` checks that the final redirect supplies the effective literal script to the reviewed clean Bash launcher. `preserves_script_stdin` checks the whole script against Ubuntu's target rules. These cover a small set of builtins, selected literal exports, and a standalone invocation of `/usr/bin/true` with optional `/usr/bin/env -i` prefixes. The external executables must use reviewed absolute paths because clearing the environment leaves default PATH lookup in effect.

The script shares the existing parser and command budgets with `bash -c`. Uncertain input keeps the unreadable-code warning and its destructive floor. Independent rejections, including forbidden feeds to elevated commands, still apply.

## Verification

Source citations below refer to the target branch, `main`. Test results are from the patch applied to the verified base with #291 included, `6f221521844b21623e54e8418a13ebb019aa83e1`.

- **Literal feeds match directly entered commands.** On `main`, the classifier calls the command rules at `src/nl_shell/gate/__init__.py:193-200`, and the rules reduce literal input to a feed at `src/nl_shell/gate/rules.py:263-282`. In `test_literal_true`, all six cases (three feed forms for both origins) returned `destructive` with the production fix reverted. With the fix, all six match direct `true`: `mutating`, no rejection, and `not allowlisted`.
- **Redirect order and stream uncertainty preserve policy protections.** The existing elevation check is at `src/nl_shell/gate/rules.py:386-397`, and reviewed system-path matching is at `src/nl_shell/gate/rules.py:82-88`. The new stdin tests check that the final redirect supplies the assessed script, uncertain streams and bare executable names keep the unreadable-code reason, and descriptor, protected-assignment, and elevation rejections still apply.
- **Stdin and command strings share both work limits.** The assessment boundaries are `src/nl_shell/gate/__init__.py:138-149` and `src/nl_shell/gate/__init__.py:193-200` on `main`. On the #291 base, both allowances are created and reused at `src/nl_shell/gate/__init__.py:157-178`. `test_mixed_scripts_share_allowance` checks that each script fits individually and that mixed `-c` and stdin sequences reject with the correct budget reason in either order.

Across both Bash test files, 27 of 165 cases failed with the production fix reverted and all 165 passed with it restored. The policy vector run brought the focused total to 355 passing tests. The full suite recorded 2,288 passed and 2 skipped. The new tests exercise the shipped Ubuntu policy through the classifier. Direct loader tests for malformed policy rows and unapproved executable paths remain follow-up coverage.

Fixes #292
