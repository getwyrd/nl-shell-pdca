# Build notes: issue 173 / refuse-blind-hook-baseline (iteration 3)

Line numbers are for the worktree at `c64fbdd` (main plus the integrated #165 and #172)
with the patch applied. `patch.diff` is against that commit, not bare `main`.

## What changed since iteration 2

The finding was that §1.3 and the glossary said the prompt rule degrades the session, though
with `printf`, `set` or `builtin` disabled in `~/.bashrc` starting times out and no session
is returned. I started from the iteration 2 patch, which the brief points to. Only wording
changed: the check, its reason text and the tests are the same as in iteration 2.

I first measured `Session.start` for all sixteen hook builtins (bash 5.3.9):

| Disabled in `~/.bashrc` | Result |
|---|---|
| the eleven names of criterion (1) | a session, degraded, reason names the builtin |
| `declare` | raises `SessionDegraded` (`H` has no sequence counter), no session |
| `printf`, `set`, `builtin` | raises `SessionTimeout`, no session |
| `return` | degraded session; `SessionTimeout` if a prompt hook uses a plain `return` |

Then I corrected every place that mixed up "degraded" and "no session":

- `docs/design/specs/pty-protocol/v1.md:289`, §1.3: three cases. `~/.bashrc` with a usable
  baseline (starts degraded), `~/.bashrc` without one (error, no session, the prompt rule
  does not apply), and a command in a running session (degrades at that command).
- `v1.md:80` and `:104`, §1.2: the check itself, and the "return at once" bullet, which had
  the same mistake.
- `v1.md:461`, §4.2: the start triggers need a usable baseline.
- `docs/design/architecture/10-quality-risks-glossary.md:71`, "Degraded mode".
- `.oss-scanner/threat_model.md:39`, the PTY session paragraph.
- `src/nl_shell/session.py:97` and `:167` (comments) and `:683` (`Session.start` docstring,
  which now says when it raises and returns no session).

## The fix

- `src/nl_shell/session.py:834`: last branch of `_start_checks`. It degrades with a reason
  that quotes each builtin. It is last so that existing reasons still win ("PS4 holds" with
  `eval` disabled, tested by an unchanged test).
- `src/nl_shell/session.py:1501` `_blind_builtins`, using `_DISABLED_LINE` (`:392`). It
  checks results, not attempts, like the PS4/MAILCHECK pins:
  - `B` (`enable -n`) names the disabled builtins. A line of any other shape is bash's error
    text, so `enable` itself did not work.
  - `F` (`compgen -A function`) must list `__nls_snap`, else `compgen` did not work.
  - Only names in `HOOK_BUILTINS` count, so `enable -n echo` stays healthy.
- The rcfile's code is unchanged, so its copy in §1.3 is too.

## Decision for sign-off

`eval`, `read`, `shift` and `:` read nothing for the check, so refusing them is a
compatibility choice (brief, "Two parts"). They are **included**: start then uses the same
list as a command that disables a hook builtin. To decline, subtract those four names from
the result of `_blind_builtins`, drop them from `_BLIND_START_BUILTINS` in the test, and
adjust §1.2 and §1.3. The readers do not change.

## Difference from the brief: `return`

The brief says `enable -n return` gives `SessionTimeout` on `main`. That depends on the
environment: it needs a prompt hook that uses a plain `return`, such as the one the system
bashrc adds when `VTE_VERSION` is set. The test fixture drops `VTE_VERSION`, and there
`main` starts **healthy** (red leg, `[return]`) and the patch starts degraded naming
`return`. Both outcomes meet criterion (2), and the test allows exactly these two.

## Ruled out

- Only checking for a disabled `compgen`: leaves the `alias`, `trap` and `bind` attacks.
- Reading the disabled names from `H`: they are bare lines there (`:`, `read`), which text
  from the user's own multi-line trap or prompt hook could also contain. `B` is unambiguous.
- An rcfile probe per builtin: needs a new record or `H` lines plus the §1.3 copy, and the
  records already carry the evidence.
- Returning a degraded session instead of raising when no baseline arrives: the brief lets
  those names keep raising, and the finding was about the wording.

## Limit

A `~/.bashrc` *function* named `builtin` that swallows selected calls can still falsify `B`.
The brief is about disabled builtins, and functions named `builtin` are in the threat
model's Known gaps, so this is not addressed.

## Evidence

All runs are on the final patch, bash 5.3.9 only (CI covers 5.1 and 5.2).

- C4 (`engine/scripts/run-verify.sh`, with `PDCA_BUNDLE` set to my output directory):
  PASS. Green 214 passed; red 18 of 214 failed.
- T3 (`engine/scripts/run-suite.sh`): **red here**, 7821 passed, 2 skipped, 5 failed. All
  five are in `test_teacher_client.py` and `test_teacher_endpoint.py`. The builder's sandbox
  refuses unix sockets (a bare `socket.socket(AF_UNIX)` gives the same `PermissionError`),
  and the same five fail with the patch reverted. Check's T3 run should confirm it outside
  this sandbox. For the reverted run I called pytest directly on those two files, with a
  timeout, because the suite script runs everything.
- Docs checks (`.github/docs-check`): 6 checker tests pass, 0 broken links, 0 ADR problems.
  I did not run the immutability check, which compares two commits; the edited spec has
  `status: draft`.
- Commit hooks: I ran gitleaks over the patch by hand (no leaks), not the pre-commit hook
  itself. The repo configures no formatter.
- My logs and small scripts (`*173*`) are still in the sandbox's `$TMPDIR`; nothing depends
  on them.

## Refuting the test

- (a) Genuine red? **Yes.** With the production hunks reverted, all 11 single-builtin cases,
  both pairs, all four attacks (each because `MARK` exists) and `return` fail. The controls
  (`echo`, function, alias) and `declare`, `printf`, `set` and `builtin` pass on both legs,
  because `main` already behaves that way.
- (b) Production path? **Yes.** `Session.start` and `Session.run` on a real bash and PTY. The
  only patch is a spy around `_write_all` that still writes.
- (c) Fixture includes the fault? **Yes.** The real `~/.bashrc` in the test HOME holds the
  `enable -n` line, and the attack tests run both commands before asserting on `MARK`.

No test covers this round's wording. The outcomes it describes are covered: at start by the
tests from `tests/test_session.py:1893`, in a running session by
`test_disabling_any_hook_builtin_degrades` (`:1843`).
