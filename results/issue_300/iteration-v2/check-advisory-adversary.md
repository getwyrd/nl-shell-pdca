# Adversarial review: runtime command forwarding (#300, iteration 2)

**Outcome: I could not refute the fix.** One scope question is for the human. Two observations need no action in this patch.

## Findings

- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:834` (`run_forwarded`), `targets/ubuntu-26.04/commands.toml:691`. With `L` as the clean Bash launcher, `L -c '"$@"' _ compgen -W '$(echo RAN)'` runs the substitution: bash 5.3 prints `RAN`. The patch lowers this input from `destructive` with `runs code the gate cannot read` to plain `mutating`, for both origins. The brief says forwarded stored code keeps the opaque reason. The cause is older than this patch: the `compgen` row does not treat a `-W` value as code, so direct `compgen -W '…'` and `L -c "compgen -W …"` were already `mutating` on the base. New stored-code rules are out of the brief's scope (#206). Decide whether a note on #206 is enough, or whether the row should be fixed first because forwarding now also reaches it.

## Observations (no action needed in this patch)

- `src/nl_shell/gate/rules.py:580`: the changed-`PATH` floor reaches only wrappers the target table models. `export PATH=/tmp; /usr/bin/sh -c '"$@"' _ /usr/bin/setsid uname` gives `session-altering` without the opaque reason, although `setsid` looks up `uname` in `/tmp`. `ionice -c3` behaves the same; `nice`, `timeout` and `watch` keep the floor. The direct form `export PATH=/tmp; /usr/bin/timeout 5 uname` is also `session-altering`, and `docs/design/specs/policy-gate/v1.md:252` promises the floor only for `env`, `find` and `xargs`. This matches the documented unknown-wrapper gap.
- `tests/test_gate_runtime_forwarding.py`: 849 of the 1417 tests also pass on the base. They are preservation guards, as the brief says, so the evidence for the new behaviour is the 568 that fail.

## Evidence re-run

- I used a scratch environment with the pinned `bashwalker` 0.2.1, `tree-sitter` 0.27.0 and `tree-sitter-bash` 0.25.1. The bundle test gives **568 failed, 849 passed** on the base and **1417 passed** with the patch, which matches `gate-logs/C4-verify.log`.
- The tests call the public `gate.classify` with the shipped target files. The budget tests lower only the starting allowance and keep the real work charging.
- I did not re-run the whole suite. `gate-logs/T3-suite.log` shows 3960 passed and 2 skipped.

## Attempted and not refuted

- **Previous round's findings** (`src/nl_shell/gate/parse.py:375`, `src/nl_shell/gate/rules.py:558`): `PATH` written through `mapfile`, `wait -p`, `compgen -V`, `coproc`, `select`, arithmetic, `${!x:=…}`, `$'\x50ATH'`, brace expansion or a split name (`${x}TH`) keeps the floor. So do writes to `BASH_CMDS` in six forms, and `--process-slot-var` naming `PATH`.
- **Script read as bash but run by dash** (`src/nl_shell/gate/rules.py:357`): dash 0.5.12 passes `$'-name'` as `$-name`, which makes `find` parse the next words differently. This would hide an action, but the walker does not treat `$'…'` as literal, so the script stays opaque.
- **Code hidden in a subscript**: forwarded `test -v`, `printf -v`, `read`, `unset`, `let` and `declare` with `a[$(…)]`, also written with `\x24`, keep the floor and the proposal rejection.
- **Discarded slot** (`src/nl_shell/gate/rules.py:335`): `$?` unquoted, `"${10}"`, `$"x"`, `~`, `~x`, `[a]` and `"$(ls)"` stay opaque. The accepted `"$*"`, `"$!$-"`, `"$1"` and `"$10"` are each one argument.
- **`find` and `xargs`** (`src/nl_shell/gate/rules.py:906`): I tried misplaced and quoted `+` and `{}`, several actions, repeated or conflicting `-I`/`-i`/`-L`/`-n`, and markers that match the shell, the script, `-c` or the command. No accepted case let a file name or input word become the command.
- **Lost rejections**: I compared about 65 commands in direct, `L -c` and forwarded form. The forwarded form was weaker only where the child shell does not give the words their direct meaning (`if`, `SUDO_PROMPT=x`, `coproc`), where the effect ends with the child (`hash -p`), where forwarded `enable -f` loses the proposal rejection but keeps the floor and the opaque reason, and for `let 'x=y'`, whose operand is unset under `env -i`.

<!-- pdca:leaf-complete -->
