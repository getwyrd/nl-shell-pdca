# Build notes: issue 298, Ubuntu `env` split strings

Line numbers are on the patched worktree (base `a3bec96`).

## What changed

- `src/nl_shell/gate/uutils_env.py` (new): `split` is the uutils 0.10.0 split grammar, `expand`
  is its single pass over the arguments of `env`. Both return None for anything not proven.
- `src/nl_shell/gate/rules.py`: `_Assessment.split_string` (about :875) decides whether the
  string may be read. If so it assesses the resulting argv with the same `env` row, so options,
  assignments, stdin and the launcher proof run through the existing code. If not, it adds the
  unreadable-code floor and the old path runs unchanged.
- `targets/ubuntu-26.04/commands.toml:244-247`: `split_grammar` and `split_unproven`. The target
  selects the grammar; shared code names no OS (ADR-0023).
- Seven vectors, spec §4.1 "Split strings", threat model, architecture §8.3.

## Decisions to look at

1. **The old whole-word check still runs on the unsplit words.** That preserves the
   `env -S sudo true` proposal refusal, and the typed rejection of `env -S sudo -S true` which
   `tests/test_gate_commands.py:251` requires. In uutils the second one really runs `sudo true`,
   so that rejection is conservative, not exact.
2. **`env A=1 -S 'rm -r x'` is now `destructive`; it was `mutating`.** uutils still splits after
   an assignment (checked with the installed binary). The old scan stopped at the assignment and
   took `-S` for the command word.
3. **Floor kept where the direct form is lower.** Direct `env 1A=x sh -c y`, `env - sh -c y`,
   `env -a rm coreutils x` and `env -f vars true` are existing gaps or weak spots. Their split
   forms were `destructive` before, so I kept that instead of copying the direct verdict. The
   direct forms are out of scope and may deserve an issue.
4. **`env` must be proven**: reviewed path or an unchanged `PATH`, no functions, no prefix
   assignment, the full argv shown by the walk. This reuses the forwarding-script checks and
   #295's `loader_written`. As a result `nice env -S 'true'`, `sudo env -S 'true'` and
   `(env -S 'true')` stay as strict as today.
5. **A forwarding script through a decoded launcher stays opaque.** The brief limits the
   launcher to its exact argv and puts new forwarding forms out of scope.
6. **An inner `env -S`** is read only if the outer `env` has no options and sets neither `PATH`
   nor a loader variable. `env -i env -S …` stays opaque because spec §4.1 says a cleared
   environment does not prove the default `PATH`.

## Ruled out

- Rewriting the command as Bash text and re-parsing it: the two grammars differ (`\_`, `\c`,
  comments, `$`), so quoting mistakes would become policy mistakes.
- Decoding inside `scan`: it stops at the first operand, so it cannot see splits after an
  assignment or the second of two splits.

## Evidence

- `run-verify.sh`: C4 PASS. 101 of 189 tests fail with the production hunks reverted; all pass
  with them.
- `run-suite.sh`: 5695 passed, 2 skipped, **5 failed**. The failures are in
  `test_teacher_client.py` and `test_teacher_endpoint.py`; the traceback I saw is a socket
  `PermissionError` from the build sandbox. The same five fail on the unmodified base there.
  The brief lists this listener requirement. T3 has therefore not been seen green here: check
  it in the Check run.
- Differential fuzz against `/usr/bin/env` (uutils 0.10.0), not shipped because it depends on the
  host: about 3,000 random split payloads and 997 completed random argv runs, no mismatch.
- Old against new verdict on 36,954 generated classifications: no rejection was lost, and no
  verdict fell below its direct form without carrying the unreadable-code reason.
- During the first fuzz run a dummy program was named `X`. One case cleared `PATH`, so `env`
  probably started the system's `/usr/bin/X` in the sandbox; it was killed by the 10 s timeout.
  The dummy was renamed and the fuzz repeated.
- Commit hooks: gitleaks found nothing in the patch. The repo configures no formatter.

## Refuting the test

- **(a) Genuine red? Yes.** 101 failures with the fix reverted, including the short, long and
  empty-string forms in both origins, as assertion failures rather than import errors.
- **(b) Production path? Yes.** All verdicts come from `nl_shell.gate.classify` with the shipped
  target files. No mocks; the policy-validation test uses an edited copy of the shipped file.
- **(c) Fixture includes the fault? Yes.** The inputs are the failing strings themselves, with
  unterminated quotes, runtime values, loader variables and real budget exhaustion.
  The remaining 88 tests also pass on base: they pin floors and refusals that must not drop.

## For sign-off

This lowers what the gate says for some commands, so it needs human review (INTEGRATION §4).
Residual: the grammar is that of uutils 0.10.0 and nothing checks the installed version; version
pins are out of scope in the brief.
