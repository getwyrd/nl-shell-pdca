# Build notes: issue 300, runtime command forwarding (iteration 2)

Lines marked "base" are on the wave's folded base `755a059` (main `931247c` + #295). All other
lines are in the patched tree. I started from the iteration 1 patch and fixed its findings.

## Findings from iteration 1

| Finding | Fix | Test |
|---|---|---|
| `xargs -I sh sh -c …` classed as an unreadable command | `rules.py:767`: xargs never fills the command name, so a proven shell or launcher keeps its name | `:495`, `:502` |
| `--process-slot-var` can set `PATH` or a loader variable in the child | `rules.py:558`, called at `:756`; new effect in `commands.toml:254` | `:511`, `:524` |
| `mapfile`, `readarray`, `wait -p` and `PATH[0]` escaped the `PATH` check | `parse.py:375`: any mention of `PATH` or `EXECIGNORE` counts | `:286` |
| Exact shell path, but the forwarded bare command uses the changed `PATH` | check in `command()`, `rules.py:581` | `:286`, `:299`, `:306`, `:313` |

Decisions behind these:

- **`PATH`: I did not extend the list of writers.** Adding the three missing builtins would
  have left `compgen -V PATH`, `{PATH}>f` and `EXECIGNORE` open; I checked all three in real
  bash 5.3. The new rule needs no list. The walker already distrusts a write whose target it
  cannot read, so a mention check is enough.
  - Cost: `export MANPATH=…; sh -c '$0' true` keeps today's floor.
  - Gain: `unset FOO; sh …` is now proven. Iteration 1 blocked every `unset`.
- **The inherited `PATH` check covers every bare name a forwarded command starts**, for example
  `/usr/bin/sh -c '"$@"' _ /usr/bin/env uname`, not only the first one. `env -i` clears `PATH`,
  so the clean launcher is not affected.
- **`wait -p` added to #295's loader rule** (`parse.py:280`). With `set -a`, `wait -n -p LD_X`
  exports a process id. The brief says to reuse #295's rule, so I fixed the gap there. This
  also raises the plain launcher form after such a `wait`. Arrays (`mapfile LD_X`,
  `read 'LD_X[0]'`) are never exported, so they need no change.
- **The xargs name fix covers only `sh`, `dash` and the launcher.** Applying it to every command
  would break an existing test (`tests/test_gate_commands.py:341`, `xargs -I '{}' '{}' f`) and
  would lower `xargs -I rm rm -r x`, which is outside the brief.

## What the change does

- `rules.py:357` `_forwarded_argv` turns a proven script and its arguments into the runtime
  argv, or None. It reads the walker's words and sources only.
- `:814-834` uses that argv for `-c`; `:854` and `:865` do the same for the clean launcher.
  `find_actions` (`:904`) and the xargs block carry the proof through both programs.
- If a proof fails, the old path runs unchanged, so today's floor and refusals stay.
- `gate/__init__.py:242` passes the launch facts and a walk callback on the shared budget.
- `commands.toml:434`: `sh`/`dash` get their own row with `forwards = true`; `:414` adds the
  reviewed `-s --` form.
- Three vectors, spec §4.1, threat model and architecture §8.3 are updated.

## For the human to know

1. **The brief is wrong on one point.** It says `main` already leaves the batched `+` out of the
   argv. That holds only for a quoted `'{}'`: the walker marks a bare `{}` as not literal, so the
   base check (`rules.py:670` on base) never matches. `_verbatim` (`:287`) fixes it. Any
   `find … {} +` now ends its action at the `+`, not only forwarding ones.
2. **`sh -c '"$@"' "$v" true` stays opaque.** The brief says a quoted scalar *may* prove a slot.
   In bash, a nameref to `a[@]` makes `"$v"` several arguments, and the gate cannot see an
   earlier nameref. Only special and positional parameters (`"$?"`, `"$1"`) count.
3. **Some verdicts drop from `privileged` to `mutating` by design.** `sh -c '$0' true sudo`
   never runs `sudo`. Before, any argument named `sudo` raised the class.
4. **Existing gap, not fixed here:** `xargs -I% --process-slot-var=SUDO_PROMPT sudo ls` replaces
   sudo's prompt and is not rejected, also as a proposal. It involves no forwarding shell, so it
   is out of this brief's scope. It touches ADR-0015 and deserves its own issue.

## Ruled out

- One rule on the existing shell row: it also covers `zsh`, `ksh`, `fish` and `static-sh`.
- Withholding the proof for every `--process-slot-var`: simpler by about 5 lines, but the
  security review asked for an unrelated variable as the positive control.
- Rebuilding the argv as text and walking it again: needs re-quoting and re-lexing.
- Forwarding through `env`, `nice` or `sudo`: outside the brief's scope; stays opaque.

## Test evidence

- **C4** (`run-verify.sh`): 1417 pass with the fix; 568 of 1417 fail with it reverted.
- **T3** (`run-suite.sh`): 3955 passed, 2 skipped, **5 failed**, in `test_teacher_client.py` and
  `test_teacher_endpoint.py`. The log shows `PermissionError: Operation not permitted`: the
  builder's sandbox blocks the sockets these tests use. The brief lists this environment need.
  T3 is not proven green here; Check must run it where listeners are allowed.
- **Real bash comparison for `PATH`:** 16,090 lines (every bash builtin except `suspend`, with
  every option letter, given `PATH`). In no case did bash change the lookup while the gate
  dropped the floor.
- **Each new guard is bound:** I broke the six new pieces one at a time and ran the C4 runner.
  Each break failed between 6 and 120 tests.
- **Commit hooks:** the target has no formatter. gitleaks on the patch, the docs checker tests,
  the link check and the ADR index are clean. I did not run the full `pre-commit`; its only
  other hook blocks machine-local file names, and the patch has none.

## Refuting the test

- (a) **Genuine red?** Yes. With the production hunks reverted, 568 tests fail while running, with
  no import error. The remaining 849 are guards that the floor stays.
- (b) **Production path?** Yes. Every verdict comes from the public `gate.classify` with the
  shipped Ubuntu policy. The budget test lowers only the starting allowance; the walker and
  command charges are the real ones.
- (c) **Fixture includes the fault?** Yes. The two #285 counterexamples (`$v` as the discarded
  slot, and `{} +`) and every input named in the iteration 1 findings are tested directly, in
  both origins, next to a control that must stay proven.
