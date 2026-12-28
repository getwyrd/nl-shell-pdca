# Build notes: issue 298, Ubuntu `env` split strings (iteration 4)

Line numbers are on the patched worktree (base `a3bec96`). The decoder `split` is unchanged from
iteration 3. This round changes the four points of the sign-off, plus shapes with the same cause
that turned up while I checked them against uutils 0.10.0 (`env.rs`) and the installed `env`.

## The four points

### 1. Runtime value up to the command word

- `rules.py:762-771`: in an argv that came from a split string, every word up to and including
  the command word must be literal. Otherwise the unreadable-code floor stays.
- The check covers more than the reported `-u $Y`, because these had the same cause and were also
  lowered from `destructive` to `mutating`. The real `env` ran the injected command or, for the
  tilde word, went on past it:
  - before an option that needs no command: `env -S '-u' X -u $Y --version`. The early return for
    query options skipped any later check, so I moved that return below the new one;
  - in an assignment (`A=$Y`), and a `~` where the command is expected;
  - in a wrapper that the string starts: `env -S 'env -u' X -u $Y printf x`, `nice -n`, `timeout`.
- Two more came from fuzzing, both also lowered by iteration 3:
  - `env A=$Y env -S 'true'`: the runtime value is in the *outer* `env`, so the inner one was
    wrongly taken as proven (`rules.py:835`);
  - `env -S 'timeout 5' -- $Y`: the gate took `--` for the command. The existing check for a
    command word that starts with `-` now covers wrappers too.

### 2. Signal options

`commands.toml:248`: the three options are in `split_unproven`. Tested before, inside and after
the string, with and without a value.

### 3. Tilde word before a split option

The floor now **always** stays there, not only when the input writes `HOME`. An earlier command
line can set `HOME` and the gate would not see it. It is also less code: `expand` loses its
`is_operand` parameter.

The cost is that `env ~/bin/tool -S x`, where `-S` belongs to the tool, is now `destructive`
instead of `mutating`. Only an `-S` that comes before any plain operand counts. Limiting the rule
to a visible `HOME` write would avoid this, at the price of the gap above.
`test_no_split_after_a_tilde_command` is replaced, because it pinned the old result.

### 4. Lost refusals

Documented only, in the threat model (`:296-298`). Behaviour is unchanged.

## For sign-off

- This lowers what the gate says for some commands, so it needs your review (INTEGRATION §4).
- #313 (issue 300) must merge first.
- **Direct-form gaps, not fixed here:** `env -u X -u $Y printf x` and `HOME=-Srm; env ~ -r x` are
  `mutating`, as on the base. In the second, the `~` word is itself the split option; the real
  `env` splits it. Both are in the threat model (`:299-301`). They may deserve one issue together.
- `env -S 'env --block-signal=INT true'` stays `mutating`, like its direct form. The signal rule
  is only for the `env` that splits, and the spec says so.
- Nothing checks the installed uutils version; version pins are out of scope in the brief.

## Ruled out

- Checking only option values: it misses assignments, the command word and the query return.
- Applying the rule only to the `env` that splits: the `env -S 'env -u' X -u $Y …` shape would
  stay `mutating`. Covering wrappers costs one state field and its save and restore (3 lines).
- Fixing the direct form too: it changes verdicts for commands without a split string.

## Evidence

- **C4** (`run-verify.sh`, with `PDCA_BUNDLE` pointed at my output directory): PASS. 331 passed
  with the fix; 173 of 331 failed without it, none on import or collection.
- **T3** (`run-suite.sh`, final tree): **red in my sandbox**. 5837 passed, 2 skipped, 5 failed.
  The five are in `test_teacher_client.py` and `test_teacher_endpoint.py`, where the sandbox
  refuses sockets (`PermissionError`). The same five fail on the unmodified base here. The brief
  lists this listener requirement, so T3 has to be confirmed by the Check run.
- **Fuzzing against the real `env`:** random mixes of options, assignments, split strings, nested
  wrappers, `$Y` and `~`, each run with 10 values of `Y` and 5 of `HOME`. I looked for commands
  where the gate drops the floor and an injected `printf` still runs. On the final code, three
  runs (28,898 commands, 9,661 without the floor) found none that this patch lowers. They did find
  192 cases of the direct-form gap, where the base has no floor either.
- Host docs checks (immutability, links, ADR index), the threat-model check and gitleaks pass. The
  repo configures no formatter; its hooks are gitleaks and a forbidden-file check.

The first fuzz run used the normal `PATH` and a placeholder command called `X`, which is the X
server on this machine. It hung inside the sandbox until the 10-second timeout stopped the run. I
then limited `PATH` to `env`, `nice`, `timeout`, `xargs` and `printf`.

## Refuting the test

- **(a) Genuine red? Yes.** See C4. Tests that pin a floor also pass without the fix, because the
  base never lowers these strings. I checked those by mutation instead.
- **(b) Production path? Yes.** Every verdict comes from `nl_shell.gate.classify` with the shipped
  target files. Nothing is mocked; the policy-validation test uses an edited copy of the shipped
  file.
- **(c) Fixture includes the fault? Yes.** The inputs are the failing commands themselves,
  including the review's `/usr/bin/env -i -S '-u' X -u $Y /usr/bin/printf --version`. I made 19
  single changes to the code, and each one made a test fail: each part of the new check, the moved
  return, the tilde rule, each signal option and each blank character. One of them (`skip`)
  survived at first, so I added a test for it.

Scratch scripts, logs and temporary git index files are in the sandbox's `$TMPDIR`
(`/tmp/claude-1000`), not in the worktree or the patch.
