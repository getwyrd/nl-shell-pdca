## Summary
**User impact:** On Ubuntu 26.04, any command that uses `env -S` to pass a command as one string is treated as unreadable and potentially destructive, even a harmless one like `env -S 'true'`. Some refusals that the same command gets when written out normally are also missing.

With this change the safety gate splits the string the way Ubuntu's `env` does and judges the command that would actually run. Where it cannot prove what will run, it stays cautious.

Reported in [#298](https://github.com/getwyrd/nl-shell/issues/298).

**Merge order:** this builds on #313 (issue 300), which must merge first.

## What to look at
The main question is where the gate now asks for *less* than before, and whether each such case is safe.

To try it, classify these without running them, for both typed input and model proposals:

| Command | Expected result |
|---|---|
| `env -S 'true'` | same as `true` |
| `env -S 'rm -r x'` | same as `env rm -r x` |
| `env -S 'sudo ls' <<< x` | refused, like `env sudo ls <<< x` |
| `env -S '${X} true'` | stays destructive: unreadable |

**Accepted limit that lowers a result.** A wrapper the Ubuntu command table does not declare (`ionice`, `stdbuf`, `setsid`, `flock`, `unshare`, among others) is still an unknown command. `env -S 'ionice -c' 3 -c $Y printf x` was destructive and is now `mutating`, the same as `env ionice -c 3 -c $Y printf x`. A hostile value of `$Y` can replace the command that runs.

## Root cause
The Ubuntu `env` rule listed `-S` and `--split-string` as split options but had no grammar for them. Their contents went to the generic fallback for unreadable code.

## Fix
- `src/nl_shell/gate/uutils_env.py` (new) implements the split grammar of uutils `env` 0.10.0 and its single pass over the arguments. It only processes text.
- `targets/ubuntu-26.04/commands.toml` selects that grammar (`split_grammar`) and lists the options that stay unproven beside a split string (`split_unproven`). Other targets are unchanged.
- `src/nl_shell/gate/rules.py` assesses the resulting arguments as it does the direct form, under the same shared work limits. Whole-word elevation refusals stay: `env -S sudo true` still rejects a proposal.
- The destructive floor stays for variables, unproven quoting or escapes, unreviewed options, runtime values up to the command word (for `env` and declared wrappers), `~` words there, an `env` that is not established, and a loader variable that can reach it.
- The policy-gate spec §4.1, architecture §8.3, the threat model and the Ubuntu gate vectors are updated to match.

Other known limits, recorded in the threat model:
- A string that decodes under an `env` that is not established is not assessed. `A=1 env -S 'sudo -S true'` is destructive but not rejected, while `A=1 env sudo -S true` is rejected.
- The direct form `env -u X -u $Y printf x` is `mutating`. This change does not alter it.
- The gate does not check the installed `env` version.

## Verification
- **Claim:** a reviewed split string is classed like the command it gives.
  **Checked:** `src/nl_shell/gate/rules.py:882` and `src/nl_shell/gate/uutils_env.py:28,87`.
  **Test:** `tests/test_gate_env_split.py`, benign and direct-form cases in both origins.
- **Claim:** unproven syntax and runtime values keep the destructive floor.
  **Checked:** `src/nl_shell/gate/rules.py:770-773`, and the conditions for reading a nested `env` at `:833`.
  **Test:** the same file, unproven-split and runtime-value cases.
- **Claim:** the split grammar is chosen per target and an invalid policy fails closed.
  **Checked:** `targets/ubuntu-26.04/commands.toml:247-248` and `src/nl_shell/gate/rules.py:201-208`.
  **Test:** the invalid-policy cases in the same file.
- **Claim:** the documented boundary matches the behaviour, including undeclared wrappers.
  **Checked:** `docs/design/specs/policy-gate/v1.md:301-378`.
  **Test:** `tests/test_gate_env_split.py:215` compares `ionice` with its direct form beside a declared wrapper.
- **Red to green:** without the production change, 179 of the 339 tests in the new file fail. With it, all pass.
- **Full suite:** 5,850 passed, 2 skipped.

Fixes #298
