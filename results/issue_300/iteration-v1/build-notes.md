# Build notes: issue 300, runtime command forwarding

Lines marked "base" are on the wave's folded base `755a059` (main `931247c` + #295). Other
lines are in the patched tree.

## What changed

- `src/nl_shell/gate/rules.py`
  - `_forwarded_argv` (356): turns a proven script and its slots into the runtime argv, or None.
    It reads the walker's words and sources only.
  - `forwarded_string` / `read_forwarding` / `run_forwarded` (791-819): use that argv for `-c`,
    through the normal `command()` path. Previously `code()` was called for every `-c` value
    (base 517-520).
  - `clean_forwarding` (829) and `literal_command` (840): the clean Bash launcher, `-c` and
    `-s -- /usr/bin/true`.
  - `established` (541): which shell, `find` or `xargs` names are proven.
  - `find_actions` (879) and the xargs block (731): carry the proof through both programs.
  - If a proof fails, the old path runs unchanged, so today's floor and refusals stay.
- `src/nl_shell/gate/parse.py:363` `changes_path`: the input writes `PATH` or uses `unset`.
- `src/nl_shell/gate/__init__.py:242`: passes the #295 loader fact, the PATH fact and a walk
  callback on the shared budget.
- `targets/ubuntu-26.04/commands.toml:414,434`: `sh`/`dash` get their own row with
  `forwards = true`; the stdin form gets `positional`.
- Three vectors, spec §4.1, threat model, architecture §8.3.

## For the human to know

1. **The brief is wrong on one point.** It says `main` already leaves the batched `+` out of the
   argv. That holds only for a quoted `'{}'`. The walker marks a bare `{}` as not literal, so the
   base check `_literal(args[i - 1]) == "{}"` never matched `{} +`, and `+` and everything after
   it stayed in the argv. Fixed with `_verbatim` (286); `test_find_reads_on_after_a_batch`
   covers it. Any `find … {} +` now ends its action at the `+`, not only forwarding ones.
2. **`sh -c '"$@"' "$v" true` stays opaque.** The brief says a quoted scalar *may* prove a slot.
   In real bash, with `a=(_ printf x)` and `declare -n r='a[@]'`, `"$r"` gives three arguments,
   which moves the command. The gate cannot see an earlier nameref, so only special and
   positional parameters (`"$?"`, `"$1"`) count.
3. **Some verdicts drop from `privileged` to `mutating` by design**: `sh -c '$0' true sudo`
   never runs `sudo`. Before, any argument named `sudo` raised the class.
4. **Bare `sh` after a `PATH` write or `unset` stays opaque.** The brief does not list this. A
   changed `PATH` can make `sh` another program. `/usr/bin/sh` is unaffected.

## Checked against real programs (harmless printf/echo)

- dash ignores `IFS` from the environment, so an unquoted `$0` splits on default blanks only.
- `find … {} \;` fills one argument; `find … {} +` passes no `+`.
- `xargs -I{} -n1` drops the replacement and appends the input. So with a replacement string,
  other options that take a value keep the floor.

## Ruled out

- One rule on the existing shell row: it also covers `zsh`, `ksh`, `fish` and `static-sh`.
- Rebuilding the argv as text and walking it again: needs re-quoting and re-lexing.
- Comparing the script with `== '"$@"'` only: does not cover `$0` with arguments, and skips the
  walker charge the brief asks for.
- Forwarding through `env`, `nice` or `sudo`: outside the brief's scope; stays opaque.

## Test evidence

- C4 (`run-verify.sh`): 1102 passed with the fix; 502 of 1102 failed with it reverted.
- Differential run of 20,000 random forms, base against patched: samples of every kind of lowered
  verdict were read, and none was wrong.
- T3 (`run-suite.sh`): 3640 passed, 2 skipped, **5 failed** in `test_teacher_client.py` and
  `test_teacher_endpoint.py`. The log shows `PermissionError: Operation not permitted`: the
  builder's sandbox blocks the sockets these tests use. The brief lists this environment need.
  T3 is not proven green here; Check must run it where listeners are allowed.
- The target has no code formatter configured. gitleaks on the patch, the docs link check and the
  ADR index check are clean. The full pre-commit run was not done.

## Refuting the test

- (a) **Genuine red?** Yes. With the production hunks reverted, 502 tests fail on assertions, with
  no import error. The remaining 600 are mostly guards that the floor stays.
- (b) **Production path?** Yes. Every verdict comes from the public `gate.classify` with the
  shipped Ubuntu policy. The budget test lowers only the starting allowance; the walker and
  command charges are the real ones.
- (c) **Fixture includes the fault?** Yes. The two #285 counterexamples (`$v` as the discarded
  slot, and `{} +`) are tested directly, with glob and array shapes, `-exec` and `-execdir`, both
  origins and every reviewed shell spelling.
