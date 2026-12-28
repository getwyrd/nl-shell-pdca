# Adversarial review: issue 295

**Outcome:** the red→green evidence and the fix hold for every row and writer form in the brief. I found one in-input bypass outside the brief's writer list. It needs a scope decision.

## Finding for the human

- NEEDS-HUMAN [human] — `src/nl_shell/gate/parse.py:307` (`writes_variable`): `compgen -W` can still change a loader variable with the floor lost. With `L` as the brief's full launcher, `compgen -W '${LD_PRELOAD:=/x}'; L -c 'true'` returns `mutating`, `rejected=False`, without `runs code the gate cannot read`, for both origins. `<<< 'true'` gives the same result.
  - **Real bash 5.3.9:** with the harmless name `ZZLD` already exported and empty, `compgen -W '${ZZLD:=/x}'; printenv ZZLD` prints `/x`. `compgen` expands the single-quoted word list in the current shell. As with `:=` in the brief's own rows, the variable must already be exported for the child to see it.
  - **Cause, already on `main`:** the walker publishes no assignment for this text and does not mark the tree untrusted. Its code-option table covers only `-C` and `-F` for `compgen`, and so does the policy row at `targets/ubuntu-26.04/commands.toml:675-680`. The effect is wider than loader variables: `compgen -W '$(touch m)'` ran `touch` in bash, yet the unpatched gate also classes it `mutating` without the floor.
  - **Decision:** the brief bounds the writer forms and forbids changing the pinned walker, so this is not a missed row. I suggest a separate issue for `compgen -W` as unread code. Also decide whether this PR's residual-gap text should name it: `docs/design/specs/policy-gate/v1.md:180` says the check establishes "what the input itself shows", and `.oss-scanner/threat_model.md:246` lists only earlier or inherited session state as the gap.

## Attempts that did not refute the fix

- **Evidence.** I re-ran both legs with the pinned walker and parser versions. Patched tree, both changed test files: 781 passed, 1 skipped, matching C4's count. New Bash test file on the base source: 82 failed, 90 passed. C4's other 3 red cases are the policy-schema cases in `tests/test_gate_commands.py`. The tests call the public `classify` with nothing mocked (`tests/test_gate_bash_command_string.py:189`), and the red cases fail on assertions, not imports.
- **Writer spellings.** About 120 prefixes, both launch forms, both origins. These all kept the floor: quoted, escaped and brace-expanded names, `+=`, `$'…'`, repeated and attached `-v`, chained `command`/`builtin -p --`, loops, `select`, arithmetic, namerefs, `trap`, `alias`, here-doc and here-string expansions, `@P`, and `declare -a 'a=(…)'`. The forms left without it, other than `compgen -W`, are data uses, forms the brief says not to pin (`unset`, `wait -p`, `mapfile`), or `{LD_PRELOAD}>file`, which is rejected anyway.
- **Launch positions.** The floor holds for an outer `env LD_PRELOAD=/x`, `nohup`, `timeout`, `exec`, `command`, command substitution, and a loader write one `-c` level down.
- **Lost results.** Comparing base with patched over that corpus plus a nested `SUDO_PROMPT` payload, no verdict lost a class, a rejection or a reason (`src/nl_shell/gate/__init__.py:195-200`).
- **Cost.** 1000 repeated `printf -v a` options classify in about 0.04 s, the same as base. Larger input hits the 8 KiB limit.

## Note, no action needed

- `src/nl_shell/gate/parse.py:307` also counts one-command prefix assignments, so `LD_PRELOAD=/x true; L -c 'true'` rises to `destructive` although bash drops the variable after `true`. This follows the brief's "an assignment record whose name is a loader variable" and spec §4.1's "in any role". It fails closed, and no test pins it.

<!-- pdca:leaf-complete -->
