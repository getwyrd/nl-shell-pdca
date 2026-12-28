# Build notes: issue 298, Ubuntu `env` split strings (iteration 5)

Line numbers are on the patched worktree (base `a3bec96`).

**The code did not change in this round.** The hunks for `rules.py`, `uutils_env.py`,
`commands.toml` and `gate-vectors.toml` are byte-identical to `iteration-v4/patch.diff` (compared
with `cmp`). Only the three documents and the test file differ.

## What changed

### 1. The docs no longer promise the floor for every wrapper

The check at `rules.py:770` covers only target rows with mode `argv` or `replace-argv`. I probed
`ionice` next to declared wrappers. The `~` and leading `-` rules had the same overclaim as the
runtime-value rule, and so did one more bullet.

| Place | Change |
|---|---|
| Spec §4.1, "argument that is not literal" (`v1.md:326-332`) | Limited to a "declared wrapper", defined there by its row's mode |
| Spec, `~` word (`:333`) | No edit needed: "in the same places" now points at the limited rule |
| Spec, leading `-` (`:340-341`) | Limited to a declared wrapper |
| Spec, `env` that is not established (`:348-349`) | "another argv wrapper" is now "another declared wrapper". `ionice env -S 'sh -c y'` is `mutating`, so the old wording could mislead |
| Spec, new paragraph (`:357-362`) | A wrapper without a row is an unclassified command, as in the direct form |
| Threat model (`:286-289`) | Same limit |
| Threat model, residual gaps (`:298-303`) | Names the gap, with `ionice`, `stdbuf`, `setsid`, `flock` and `unshare` |
| Architecture §8.3 (`:89-97`) | Same limit; an undeclared wrapper is an unknown command |

One detail in the new text: `env` itself still reads its arguments in its own split pass. So
`env -S 'setsid' $Y printf x` keeps the floor, while `env -S 'ionice -c' 3 -c $Y printf x` does
not, because the pass stops at `3`.

### 2. Tests, in both origins

- `test_wrapper_without_a_row_equals_the_direct_form` (`tests/test_gate_env_split.py:215`):
  `ionice` equals its direct form for a runtime value, a `~` word and a leading `-`. Each case
  also asserts that a declared wrapper (`nice` or `timeout`) keeps the floor.
- `test_runtime_value_in_the_split_pass_keeps_the_floor_for_any_command` (`:225`): the `setsid`
  case above.

## For sign-off

- **The accepted gap is real.** With an inert `printf`, the installed uutils `env` 0.10.0 ran the
  injected command through `ionice`: `Y='2 printf INJECTED:%s\n'` replaced `printf x`. The base
  classed this command `destructive`; it is now `mutating`, like its direct form.
- This patch lowers what the gate says for some commands, so it needs your review
  (INTEGRATION §4).
- #313 (issue 300) must merge first.
- Possible follow-ups, not fixed here: the direct form `env -u X -u $Y printf x`, and the lost
  refusal when `env` is not established. Both are in the threat model.

## Ruled out

- Raising the class for unknown commands with a variable argument: the sign-off excluded it,
  because it would also raise harmless commands.
- Adding rows for `ionice` and similar wrappers: this changes `commands.toml` and the verdicts of
  their direct forms, which is outside this round.

## Evidence

- **C4** (`run-verify.sh`, with `PDCA_BUNDLE` set to my output directory): PASS. 339 passed with
  the fix; 179 of 339 failed without it, none on import or collection.
- **T3** (`run-suite.sh`): **red in my sandbox**. 5845 passed, 2 skipped, 5 failed. The five are
  in `test_teacher_client.py` and `test_teacher_endpoint.py`, where the sandbox refuses sockets
  (`PermissionError`). I ran both files on the unpatched base and the same five fail. The brief
  names this listener requirement, so the Check run has to confirm T3.
- Host docs checks (immutability, links, ADR index), the threat-model check and gitleaks on every
  touched file pass. The repo configures no formatter; I did not run its pre-commit hook itself.
- The fuzzing against the real `env` and the wider mutation run are from iteration 4. I did not
  repeat them, because the code is identical.

## Refuting the test

- **(a) Genuine red? Yes.** `run-verify.sh` reverts the production change and 179 tests fail,
  including all six cases of the new wrapper test. The `setsid` test also passes without the fix,
  because the base never lowers a split string. It pins a floor.
- **(b) Production path? Yes.** Every verdict comes from `nl_shell.gate.classify` with the shipped
  target files. Nothing is mocked; the policy-validation test uses an edited copy of the shipped
  file.
- **(c) Fixture includes the fault? Yes.** The inputs are the commands from the finding. I also
  switched off the declared-wrapper check at `rules.py:770`: 22 tests failed, including all six
  cases of the new test. I then restored the file and checked that the worktree matches
  `patch.diff`.

Scratch scripts, logs and temporary git index files are in the sandbox's `$TMPDIR`, not in the
worktree or the patch.
