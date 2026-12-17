## Summary

**User impact:** On Ubuntu 26.04, even `true` can get a destructive warning when run through Bash with a clean environment. A malformed command proposed through the same launcher can also miss the syntax rejection it would get if proposed directly.

The gate now checks the literal Bash command using the same rules as a direct command when it can establish how Bash was started.

Reported in [#291](https://github.com/getwyrd/nl-shell/issues/291).

## What to look at

Start with the Ubuntu 26.04 command policy and its Bash classifier tests. Pass `true` and `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'true'` as text to `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`. Try both typed input and a model proposal. Both forms should return `mutating` with `not allowlisted` and no rejection.

## Root cause

The Bash policy sent every `-c` operand through the generic unreadable-code path, even when the launcher established the command text and its execution context. The parser and command rules also started with fresh work allowances for each shell walk and command invocation, respectively.

## Fix

Match the exact clean environment and Bash arguments in the Ubuntu 26.04 policy. Assess the single literal `-c` operand in the same classifier, sharing the class, reasons, and rejections with the outer command. Keep the existing conservative handling when the launch context is uncertain or the nested text contains unsupported shell features or stored code.

Each classification shares 4,096 units of shell-walk work and 32,768 units of command work. Each walk starts with the remaining allowance. Long lines with several direct commands can now exhaust the command allowance and be rejected even when each command fits on its own.

## Verification

Line references below point to `main` at `a9af7af6ebe3864df99130b8941d499286062163`. The new regression file is `tests/test_gate_bash_command_string.py`.

- **Wrapped commands get the regular policy.** `src/nl_shell/gate/__init__.py:161-208` is the direct classification path. Before the fix, the wrapped `true` was destructive for both origins, and wrapped `true &&` lost the direct parse reason and proposal rejection. With the fix, the regression tests show both match the direct verdict, nested policy rejections survive, and a higher outer class is preserved.
- **Uncertain launch contexts still get the destructive warning.** The regression tests exercise the launcher boundary at `targets/ubuntu-26.04/commands.toml:229-239` and `targets/ubuntu-26.04/commands.toml:395-403`, and the argument handling at `src/nl_shell/gate/rules.py:464-488`. Bare Bash, restricted Bash, changed startup options, or additional environment assignments retain the unreadable-code reason.
- **Both limits apply across the whole input.** The previous allowance boundaries are at `src/nl_shell/gate/parse.py:212-229` and `src/nl_shell/gate/rules.py:295-307`, with a new command assessment created at `src/nl_shell/gate/rules.py:641-644`. The regression tests check the remaining allowance on the second nested walk, rejection when nested or direct siblings exhaust the command budget, and fresh limits on the next classification. The direct sibling case returned `mutating` before the fix.
- **Test runs.** With the tests held fixed, 17 of 232 cases failed before the production change and all 232 passed with it. The gate suite passed 838 tests with one skip, including the existing budget and policy vector checks at `tests/test_policy_gate.py:811-830` and `tests/test_policy_gate.py:870-883`. The recorded full suite passed 2,165 tests with two skips. A separate sandboxed run could not complete because it denied the loopback socket at `tests/test_reader.py:287-294` on both revisions.

Fixes #291
