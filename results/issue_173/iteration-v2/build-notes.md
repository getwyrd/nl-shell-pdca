# Build notes: issue 173 / refuse-blind-hook-baseline (iteration 2)

Line numbers are for the worktree at `c64fbdd` (main plus the integrated #165 and #172)
with the patch applied. `patch.diff` is against that commit, not bare `main`.

## What changed since iteration 1

The carry-forward named two findings. The production code is the same as in iteration 1; no
finding was raised against it.

1. **Exception per builtin (P2).** `tests/test_session.py:1897` now maps each of the five
   names to the one exception it may raise: `declare` to `SessionDegraded`; `printf`,
   `return`, `set` and `builtin` to `SessionTimeout`. The test at `:1927` catches only that
   one, so a timeout for `declare` fails. If a session is returned instead, it must be
   degraded, name the builtin and refuse a command without a PTY write.
2. **Protocol wording (P3).** `docs/design/specs/pty-protocol/v1.md:80-93` no longer says
   that disabling any other builtin is harmless. It limits the statement to this check and
   says that `enable -n readonly` and `enable -n unset` still degrade the session through
   the pin checks (tested at `tests/test_session.py:1719`).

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
- Docs: pty-protocol v1 §1.2 (`:80`), §1.3 prose (`:278-287`) and §4.2 (`:444`); glossary
  "Degraded mode" (`10-quality-risks-glossary.md:71`); the threat model's PTY session
  paragraph (`.oss-scanner/threat_model.md:39`). The rcfile is unchanged, so its §1.3 copy
  is too.

## Decision for sign-off

`eval`, `read`, `shift` and `:` read nothing for the check, so refusing them is a
compatibility choice (brief, "Two parts"). They are **included**: start then uses the same
list as a command that disables a hook builtin. To decline, subtract those four names from
the result of `_blind_builtins`, drop them from `_BLIND_START_BUILTINS` in the test, and
adjust §1.2. The readers do not change.

## Difference from the brief: `return`

The brief says `enable -n return` gives `SessionTimeout` on `main`. That depends on the
environment. With the patch I probed both cases:

- `VTE_VERSION` set: the system bashrc adds `__vte_prompt_command` to `PROMPT_COMMAND`, and
  the start ends in `SessionTimeout`, as the brief says.
- `VTE_VERSION` unset, as in the test fixture: the start returns a session degraded naming
  `return`. Without the patch that session is **healthy** (red leg, `[return]`).

Both outcomes meet criterion (2), and the test allows exactly these two.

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

All runs are on the final patch, bash 5.3.9 only (CI covers 5.1 and 5.2).

- C4 (`engine/scripts/run-verify.sh`, with `PDCA_BUNDLE` set to my output directory):
  PASS. Green 214 passed; red 18 of 214 failed.
- T3 (`engine/scripts/run-suite.sh`): **red here**, 7821 passed, 2 skipped, 5 failed. All
  five are in `test_teacher_client.py` and `test_teacher_endpoint.py`, with
  `PermissionError: Operation not permitted`. The same five fail with the patch reverted.
  I put this down to the builder's sandbox blocking unix sockets; Check's T3 run should
  confirm it.
- Docs checks (`.github/docs-check`): 6 checker tests pass, 0 broken links, 0 ADR problems.
  I did not run the immutability check.
- Commit hooks: I ran gitleaks over the patch by hand (no leaks), not the pre-commit hook
  itself. The repo configures no formatter.
- My run logs and one failed probe script are still in the sandbox's `$TMPDIR`
  (`c4.log`, `t3.log`, `probe.py`); nothing depends on them.

## Refuting the test

- (a) Genuine red? **Yes.** With the production hunks reverted, all 11 single-builtin cases,
  both pairs, all four attacks (each because `MARK` exists) and `return` fail. The controls
  (`echo`, function, alias) and `declare`, `printf`, `set` and `builtin` pass on both legs,
  because `main` already behaves that way. To show the exception check itself can fail, I
  swapped the expected exceptions of `declare` and `printf`: exactly those two cases failed.
- (b) Production path? **Yes.** `Session.start` and `Session.run` on a real bash and PTY. The
  only patch is a spy around `_write_all` that still writes.
- (c) Fixture includes the fault? **Yes.** The real `~/.bashrc` in the test HOME holds the
  `enable -n` line, and the attack tests run both commands before asserting on `MARK`.
