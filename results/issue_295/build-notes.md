# Build notes: issue 295, iteration 3

Line numbers are on base `931247c` unless marked "patched". To address the carry-forward I read
iteration 2's patch, notes and check results as well as the brief. I did not open
`deferred-findings.json`.

## What changed since iteration 2

The launch check stays. Only the part that decides which operand is written changed
(`src/nl_shell/gate/parse.py:277-348` patched).

- **The finding:** `printf -v LD_PRELOAD -v a x` got the floor although bash writes only `a`.
  Now only the last `-v` name counts.
- **The same review's `%n` observation:** `printf '%s%n' LD_PRELOAD count` got the floor although
  bash writes only `count`. The gate now works out which argument each `%n` takes: `*` widths and
  precisions use one too, and the format is reused until the arguments run out.
- **Same kind of fault in `read`:** `read -a words LD_PRELOAD` ignores every name after the array,
  so those no longer count.
- **When the gate cannot tell**, every literal argument still counts. That applies to a `%n` beside
  a time format it cannot read, such as `%(x)X%n`, where bash's own argument count shifts.
- **Iteration 2's unconfirmed security question** (`printf "$f" LD_PRELOAD`): the pinned walker
  already marks it untrusted, so the floor holds. It is now pinned by a test, and `_counted` also
  fails closed by itself.

All of this was checked in bash 5.3.9 with a harmless variable name.

## All changes

| Change | Base location |
|---|---|
| `loader_variables = ["GLIBC_TUNABLES", "LD_*"]`, as target data (ADR-0023) | `targets/ubuntu-26.04/commands.toml:5` (added after) |
| New required `Policy` field, decoded and validated | `src/nl_shell/gate/rules.py:80`, `:218`, `:226`, `:238` |
| `_Assessment` gets its policy fields by name; `*policy` would pass the new one too | `src/nl_shell/gate/rules.py:766` |
| `_CONVERSION`, `_counted`, `_written_names`, `writes_variable`; one import | `src/nl_shell/gate/parse.py:274` (added after), `:17` |
| `assess_text` adds the `OPAQUE` floor, then assesses the text as before | `src/nl_shell/gate/__init__.py:193` |
| Spec §4.1, threat model, architecture §8.3, each with the residual gap | `v1.md:163`, `threat_model.md:243`, `08-crosscutting-concepts.md:72` |
| Acceptance cases; three bad-`loader_variables` cases in `test_decision_c` | `tests/test_gate_bash_command_string.py:153`, `tests/test_gate_commands.py:432`, `:458` |

The floor is raised in `assess_text` because that runs only once `literal_command`
(`rules.py:619-642`) has accepted a launcher. It covers both launch forms and every nesting level,
and the nested assessment still runs, so nested rejections survive. The fact is not handed inward
as `moves_cwd` is: `env -i` does clear the variable for the nested Bash, and the outer floor is
already in the shared tally.

## Ruled out

- **Decline the launcher** (about 1 line at `rules.py:767-773`): loses the nested `SUDO_PROMPT`
  rejection and parse reason, which the brief forbids.
- **Check `layer.assignments` only** (about 75 fewer lines in `parse.py`): misses `export NAME`,
  `read`, `printf -v` and `getopts`, which publish no assignment record.
- **Fix only `-v` and keep "any argument of a `%n` format"** (about 20 fewer lines): leaves the
  over-block the same review showed for `%s%n`.
- **Drop `%n`** (28 fewer lines: `_CONVERSION` and `_counted`): smaller and closer to the brief's
  list, but reopens a real write. See the first decision below.
- **Call bashwalker's own `_destinations`** (`core.py:4027`): private to the pinned walker, counts
  every `-v` name and every `%n`-format argument, and does not cover `export` or `declare`.

## For sign-off

1. **`printf '%n' NAME` is not in the brief's writer forms. Keep it?** I kept it because bash does
   write the variable. `printf '%n' LD_LIBRARY_PATH` sets it to `0`, a relative directory. To drop
   it, remove `_CONVERSION` and `_counted`, make `_written_names` ignore `printf` operands, and
   remove its test rows and the spec text on it.
2. **Plain `declare NAME` and `declare +x NAME` still get the floor**, although bash neither writes
   nor exports the variable there. The brief lists `declare`/`typeset` operands without a condition
   on `-x`, so I followed it. The spec says so.
3. **Partial fix.** Loader variables exported by an earlier line or inherited by the session stay
   invisible (#192). The PR text must say so. Publish writes `Fixes #295`, so decide first where
   that remainder is tracked.

**Not covered:** `wait -p`, `mapfile` and bare `readonly NAME` (the brief allows either verdict),
and `compgen -W '${LD_PRELOAD:=/x}'`, which the walker does not see. The spec and threat model say
only the listed forms are looked for.

**Still over-blocks, by the brief's rule:** a one-command prefix, as in
`LD_PRELOAD=/x true; L -c 'true'`.

## Evidence

- `engine/scripts/run-verify.sh` on this patch: C4 PASS. 889 tests ran; 129 fail with the
  production hunks reverted, none with them applied.
- **Differential check** (a throwaway script, not shipped): three runs of 6,000 generated `printf`,
  `read`, `declare`, `typeset`, `export` and `getopts` commands, run in real bash and compared with
  the gate (typed, `-c` form). In 3,186 the child saw a new value or a new export, and all of them
  keep the floor. In the two runs that also recorded whether the command succeeded, one successful
  `printf` was over-blocked: the unreadable time format described above. The other over-blocks were
  `read -a NAME` and `declare` without `-x`.
- **Mutations:** 12 separate breaks of the new logic, including both iteration 2 behaviours, each
  turn 4 to 12 cases red.
- `engine/scripts/run-suite.sh`: 2538 passed, 2 skipped, **5 failed**, so T3 was red here. All five
  are in `test_teacher_client.py` and `test_teacher_endpoint.py`, from `PermissionError` on sockets
  in this builder's sandbox. The same five fail with the patch reverted. Check's own T3 run has to
  confirm the suite.
- `gitleaks` on the patch, `git diff --check`, the docs-checker unit tests, links and ADR index:
  clean. The docs immutability check needs a commit and was not run. The repo configures no
  formatter. Its pre-commit hooks are only the secret guard; the hooks themselves were not run.

## Refuting the test

- **(a) Genuine red? Yes.** With production reverted, 120 loader-variable cases, 2 nested-launch
  cases, 4 nested-result cases and 3 policy-field cases fail, none on an import error. The three
  policy-field cases fail because the policy line is missing, so they say nothing about the defect.
  `test_other_input_keeps_established_launch` and `test_unread_printf_destination_keeps_floor` are
  green on base by design: they pin preservation. The `<<< 'true &&'` check is preservation only;
  its test is red through the `SUDO_PROMPT` assertion.
- **(b) Production path? Yes.** Every case calls the public `gate.classify` with the shipped
  `ubuntu-26.04` policy (the policy-field cases use an altered copy) and the real walker. Nothing
  is mocked.
- **(c) Fixture includes the fault? Yes.** Each red input holds the loader write and the launcher
  in one command. The gate only classifies text, so no library is actually loaded.
