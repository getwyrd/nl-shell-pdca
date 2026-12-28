# Build notes: issue 173 / refuse-blind-hook-baseline

Line numbers are for the worktree at `c64fbdd` (main plus the integrated #165 and #172)
with the patch applied. `patch.diff` is against that commit, not bare `main`.

## Change

- `src/nl_shell/session.py:829`: last branch of `_start_checks`. It degrades with a reason
  that quotes each builtin. It is last so that existing reasons still win ("PS4 holds" with
  `eval` disabled, tested by an unchanged test).
- `src/nl_shell/session.py:1496` `_blind_builtins`, using `_DISABLED_LINE` (`:390`). It
  checks results, not attempts, like the PS4/MAILCHECK pins:
  - `B` (`enable -n`) names the disabled builtins. A line of any other shape is bash's error
    text, so `enable` itself did not work.
  - `F` (`compgen -A function`) must list `__nls_snap`, else `compgen` did not work.
  - Only names in `HOOK_BUILTINS` count, so `enable -n echo` stays healthy.
- `HOOK_BUILTINS` comment (`:98`).
- Docs: pty-protocol v1 §1.2, §1.3 prose and §4.2; glossary "Degraded mode"; the threat
  model's PTY session paragraph. The rcfile is unchanged, so its §1.3 copy is too.

## Decision for sign-off

`eval`, `read`, `shift` and `:` read nothing for the check, so refusing them is a
compatibility choice (brief, "Two parts"). They are **included**: start then uses the same
list as a command that disables a hook builtin. To decline, subtract those four names from
the result of `_blind_builtins`, drop them from `_BLIND_START_BUILTINS` in the test, and
adjust §1.2. The readers do not change.

## Difference from the brief: `return`

The brief says `enable -n return` gives `SessionTimeout` on `main`. In my probe that
happened only with `VTE_VERSION` set and no `PROMPT_COMMAND` in `~/.bashrc`; VTE's prompt
hook is the likely cause. The test fixture drops `VTE_VERSION`, and there the unfixed code
starts **healthy** (red leg:
`test_bashrc_disabling_a_record_builtin_never_starts_healthy[return]`). With the patch it
starts degraded, naming `return`, or times out as before. Both meet criterion (2).

## Ruled out

- Only checking for a disabled `compgen`: leaves the `alias`, `trap` and `bind` attacks.
- Reading the disabled names from `H`: they are bare lines there (`:`, `read`), which text
  from the user's own multi-line trap or prompt hook could also contain. `B` is unambiguous.
- An rcfile probe per builtin: needs a new record or `H` lines plus the §1.3 copy, and the
  records already carry the evidence.

## Limit

A `~/.bashrc` *function* named `builtin` that swallows selected calls can still falsify `B`.
The brief is about disabled builtins, and functions named `builtin` are in the threat
model's Known gaps, so this is not addressed.

## Evidence

- C4 (`engine/scripts/run-verify.sh`, with `PDCA_BUNDLE` set to my output directory):
  PASS. Green 214 passed; red 18 of 214 failed. After that run I changed only spec wording
  and a test comment.
- T3 (`engine/scripts/run-suite.sh`): 7821 passed, 2 skipped, **5 failed**, so red here. All
  five are in `test_teacher_client.py` and `test_teacher_endpoint.py`
  (`PermissionError: Operation not permitted`). The same five fail with the patch reverted.
  I put this down to the builder's sandbox blocking unix sockets; Check's T3 run should
  confirm it.
- Tested on bash 5.3.9 only; CI covers 5.1 and 5.2.
- Commit hooks: gitleaks was run over the patch by hand (no leaks). The pre-commit hook
  itself was not run. The repo configures no formatter.

## Refuting the test

- (a) Genuine red? **Yes.** With the production hunks reverted, all 11 single-builtin cases,
  both pairs, all four attacks and `return` fail. The controls (`echo`, function, alias) and
  the four names that raise pass on both legs, as they should. Separately, removing only the
  `F` check turns the `compgen enable` case red.
- (b) Production path? **Yes.** `Session.start` and `Session.run` on a real bash and PTY. The
  only patch is a spy around `_write_all` that still writes.
- (c) Fixture includes the fault? **Yes.** The real `~/.bashrc` in the test HOME holds the
  `enable -n` line, and the attack tests run both commands before asserting on `MARK`.
