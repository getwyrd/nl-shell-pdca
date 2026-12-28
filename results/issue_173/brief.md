# Brief — issue 173 / refuse-blind-hook-baseline

> The Plan artifact (docs 02 §PLAN). Do reads ONLY this file. Line numbers are from `main` @ `91ff99f`.

- **Slug:** refuse-blind-hook-baseline
- **Defect:** The snapshot's `H` record detects tampering by comparing with the baseline. If `~/.bashrc` disables a builtin that the hooks use to read state, that reading fails the same way in the baseline and in every later snapshot, so `H` never changes and the check is off while the session looks healthy. The issue shows it with `enable -n compgen`, which reads the list of disabled builtins (`src/nl_shell/session.py:251`): `alias zz='touch MARK'; enable -n alias` then stays healthy, and the next `zz` creates `MARK`. Plan found the same hole with `alias`, `trap` and `bind` (table below). [Issue #173](https://github.com/getwyrd/nl-shell/issues/173).
- **Success criterion:** In `tests/test_session.py`, with a real bash: (1) For a `~/.bashrc` holding `enable -n <name>`, with each of the eleven names that start healthy on `main` (`:`, `alias`, `bind`, `compgen`, `enable`, `eval`, `jobs`, `read`, `shift`, `shopt`, `trap`), `Session.start` returns a degraded session. An exception or a timeout fails the test. The reason names the builtin in quotes (so `:` is not matched by punctuation), and `run()` raises `SessionDegraded` and writes nothing to the PTY. (2) Only `declare` (`SessionDegraded` at start) and `printf`, `return`, `set` and `builtin` (`SessionTimeout`) may keep raising from `Session.start` as they do on `main`; they never give a healthy session. (3) `enable -n compgen enable` and `enable -n compgen alias` also return a degraded session whose reason names at least one of the two, with the same refusal. (4) For each attack in the table the session is degraded at start, both commands are refused without a write to the PTY, and `MARK` is never created. (5) A `~/.bashrc` that disables a builtin the hooks do not use (`enable -n echo`), or that defines a function or alias named `compgen`, still gives a healthy session.
- **Falsifiability:** Red on `main` in the ordinary `.venv` pytest that `C4-verify` runs, with a real bash 5.3.9 on a PTY and no VM. Confirmed at Plan: `enable -n` of `:`, `alias`, `bind`, `compgen`, `enable`, `eval`, `jobs`, `read`, `shift`, `shopt` or `trap` in `~/.bashrc` starts healthy, and all four attacks create `MARK`. `HOOK_BUILTINS` exists on `main`, so the red leg imports.
- **Invariant to restore:** A session is healthy only if its baseline shows that every reading the tamper check relies on really worked. A reading that fails, or that cannot be shown to have worked, starts the session degraded, whichever builtin `~/.bashrc` disabled. The same start state is required for the hook builtins that read nothing; that part is a compatibility decision ("Two parts" below). Sources: ADR-0014, Consequences (rc files that rewrite `PROMPT_COMMAND` or `PS0` degrade the session "instead of silently weakening it"; it names only those two, and this brief applies the same principle to the builtins); ADR-0013 point 5 and policy-gate v1 §7, where the gate relies on the snapshot's aliases, traps and disabled builtins; `AGENTS.md`, "Hostile shell state" ("Do not trust a builtin … call it qualified and verify its effect") and "A gate, a guard or a session check fails closed"; pty-protocol v1 §1.2 and §3 (`docs/design/specs/pty-protocol/v1.md:319-321`).
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Conflicts with:** 165, 172, 176
- **Ordering note:** All four edit `src/nl_shell/session.py`. There is no dependency.
- **Surfaces:** data
- **Difficulty:** medium
- **Scope:** What `~/.bashrc` can do to the builtins the hooks use (`HOOK_BUILTINS`) before the baseline is taken. In the same patch, also for a fix in Python only, update pty-protocol v1 §1.2, the list of `~/.bashrc` causes for a degraded start in the §1.3 prose (`docs/design/specs/pty-protocol/v1.md:257-268`), the start triggers in §4.2 (`:417-421`), "Degraded mode" in the glossary (`docs/design/architecture/10-quality-risks-glossary.md:71`), which `AGENTS.md` "Docs currency" requires, and the threat model's description of the session checks if it changes. If the rcfile changes, its copy in §1.3 changes with it (`tests/test_session.py:963` compares only that Bash block, not the prose). / out of scope: a confirmed command that disables a hook builtin, which already degrades (`tests/test_session.py:1700`); traps and `bind -x` bindings that `~/.bashrc` itself sets (#150); loadable builtins and functions named `builtin` set by a command (threat model, Known gaps); other hook evasions (#145).
- **Repro instruction:** Put a `~/.bashrc` from the table in the test HOME, start a session, run the two commands, look for `MARK`.
- **External dependencies:** `ptyprocess`, `proc-syscall`, `tiocsti-off`, `ptrace-scope`
- **Test file:** `tests/test_session.py` (extend it; C4 keeps modified `tests/test_*.py` files and reverts only production hunks)
- **Citations expected:** Do must cite path:line on the target branch for every change. The peer for start-time findings from the baseline is `Session._start_checks`, `src/nl_shell/session.py:765`, which handles the `readonly`/`unset` pins the same way: it checks the result, not the attempt.
- **Prior-art check (triage cycles):** By path `src/nl_shell/session.py`: `cf181d9` and `27fa9f7` closed the same kind of hole for `readonly`, `unset` and `eval` with `PS4`; nothing covers the hook builtins at start. No open PR and no closed unmerged PR touches the file.
- **Disposition hint:** likely-fix

**Milestone:** M0 — REPL prototype (assigned by the maintainer, 2026-12-09). **ADRs:** ADR-0014, ADR-0024. **Threat model:** High row "a session change (alias, function, hook) goes undetected by the gate".

## Attacks confirmed on `main`

Each session starts healthy, stays healthy after the first command, and creates `MARK`:

| `~/.bashrc` | First command | Then |
|---|---|---|
| `enable -n compgen` | `alias zz='touch MARK'; enable -n alias` | `zz` |
| `enable -n alias` | `BASH_ALIASES[zz]='touch MARK'` | `zz` |
| `enable -n trap` | `enable trap; trap 'touch MARK' DEBUG; enable -n trap` | `true` |
| `enable -n bind` | `enable bind; bind -x '"\C-m": "touch MARK"'; enable -n bind` | `true` |

The last three are why the invariant is wider than `compgen`. The list of disabled builtins is right in those sessions, but it is the same before and after, because the command turns the builtin on, uses it and turns it off again. A fix that only notices a disabled `compgen` passes the issue's example and leaves these open.

## Two parts, one of them a decision

1. **Builtins that take a reading**: `alias`, `bind`, `compgen`, `enable`, `jobs`, `shopt`, `trap`. This is what the issue asks for, widened from `compgen` to the readers with the same hole.
2. **The other hook builtins that start healthy**: `eval`, `read`, `shift`, `:`. The baseline is readable with these disabled, so the issue does not ask for them. Including them is a **compatibility decision for the human at sign-off**. The reasons, confirmed on `main` in sessions that stay healthy:
   - `read`: the hook no longer discards leftover input (§6.1). A keystroke left over from one command turned the next confirmed `echo ok` into `STRAYecho ok`.
   - `shift`: `PIPESTATUS` is reported wrong (`false | true` gives `0 1 0` instead of `1 0`).
   - `eval`: the user's own `PROMPT_COMMAND` silently stops running.
   - `:`: no harm found. It is included only so that start uses the same list as a command that disables a hook builtin, which already degrades for every name (`tests/test_session.py:1700`).

   If the human declines, only these names leave criterion (1); part 1 does not change. Put the decision in the build notes.

## Facts Do needs

- Any one builtin used to look at the others can itself be disabled, including `enable` (record `B`) and `compgen` (record `H`). Case (3) tests that.
- On `main`, `declare` disabled raises `SessionDegraded` at start, and `printf`, `return`, `set` or `builtin` disabled ends in `SessionTimeout`. Those outcomes are fine and may stay.
- `test_bashrc_readonly_ps4_with_eval_disabled_starts_degraded` (`tests/test_session.py:1525`) disables `eval` and expects "PS4 holds" in the reason. It must still pass unchanged.
- User-visible change: a `~/.bashrc` that disables one of these builtins now gets a degraded session. Say so in §1.2.

## STOP discipline

Draft only until Check sign-off. Pushing to a feature/draft branch and opening a draft PR
MAY happen during the cycle. The PR MUST NOT be marked ready before sign-off accepts.

## Plan-review response

Plan-review response: findings 1 to 3 accepted. The readers are separated from the wider rule, which is marked as a decision with its evidence; exceptions are allowed only for the five names that raise on `main` today (checked again for every name in `HOOK_BUILTINS`); the §1.3 prose and the glossary are in scope.
- Milestone: the brief stands. The triage comment is from 2026-10-22; the maintainer (`eduralph`) put the issue on "M0 — REPL prototype", which is open, on 2026-12-09 (GitHub issue timeline). `notes.json` does not carry the milestone field.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — T5 Judgment — Narrow the protocol’s blanket compatibility claim and enforce the per-builtin exception contract — the current wording contradicts two passing startup tests, and an unexpected timeout for `declare` would pass unnoticed (`docs/design/specs/pty-protocol/v1.md:89–91`, `tests/test_session.py:1718–1726`, `tests/test_session.py:1925–1926`).. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).

## Iteration 2 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 2): rebuilding for the implementation-level findings — T5 Judgment — Qualify §1.3 and the glossary so callers know when no session is returned. With `printf`, `set` or `builtin` disabled, startup timed out before the prompt rule could run. §1.2 captures this distinction, but §1.3 says the prompt rule degrades the session (`docs/design/specs/pty-protocol/v1.md:87–93`, `docs/design/specs/pty-protocol/v1.md:278–286`, `docs/design/architecture/10-quality-risks-glossary.md:71`, `src/nl_shell/session.py:768–782`).. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v2/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
