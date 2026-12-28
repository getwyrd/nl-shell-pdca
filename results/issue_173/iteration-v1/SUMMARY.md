# Result — issue 173 / refuse-blind-hook-baseline

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The snapshot's `H` record detects tampering by comparing with the baseline. If `~/.bashrc` disables a builtin that the hooks use to read state, that reading fails the same way in the baseline and in every later snapshot, so `H` never changes and the check is off while the session looks healthy. The issue shows it with `enable -n compgen`, which reads the list of disabled builtins (`src/nl_shell/session.py:251`): `alias zz='touch MARK'; enable -n alias` then stays healthy, and the next `zz` creates `MARK`. Plan found the same hole with `alias`, `trap` and `bind` (table below). [Issue #173](https://github.com/getwyrd/nl-shell/issues/173).
- Success criterion: In `tests/test_session.py`, with a real bash: (1) For a `~/.bashrc` holding `enable -n <name>`, with each of the eleven names that start healthy on `main` (`:`, `alias`, `bind`, `compgen`, `enable`, `eval`, `jobs`, `read`, `shift`, `shopt`, `trap`), `Session.start` returns a degraded session. An exception or a timeout fails the test. The reason names the builtin in quotes (so `:` is not matched by punctuation), and `run()` raises `SessionDegraded` and writes nothing to the PTY. (2) Only `declare` (`SessionDegraded` at start) and `printf`, `return`, `set` and `builtin` (`SessionTimeout`) may keep raising from `Session.start` as they do on `main`; they never give a healthy session. (3) `enable -n compgen enable` and `enable -n compgen alias` also return a degraded session whose reason names at least one of the two, with the same refusal. (4) For each attack in the table the session is degraded at start, both commands are refused without a write to the PTY, and `MARK` is never created. (5) A `~/.bashrc` that disables a builtin the hooks do not use (`enable -n echo`), or that defines a function or alias named `compgen`, still gives a healthy session.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: What `~/.bashrc` can do to the builtins the hooks use (`HOOK_BUILTINS`) before the baseline is taken. In the same patch, also for a fix in Python only, update pty-protocol v1 §1.2, the list of `~/.bashrc` causes for a degraded start in the §1.3 prose (`docs/design/specs/pty-protocol/v1.md:257-268`), the start triggers in §4.2 (`:417-421`), "Degraded mode" in the glossary (`docs/design/architecture/10-quality-risks-glossary.md:71`), which `AGENTS.md` "Docs currency" requires, and the threat model's description of the session checks if it changes. If the rcfile changes, its copy in §1.3 changes with it (`tests/test_session.py:963` compares only that Bash block, not the prose). / out of scope: a confirmed command that disables a hook builtin, which already degrades (`tests/test_session.py:1700`); traps and `bind -x` bindings that `~/.bashrc` itself sets (#150); loadable builtins and functions named `builtin` set by a command (threat model, Known gaps); other hook evasions (#145).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (18 of 214 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/pty-protocol/v1.md src/nl_shell/session.
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Issue #173 asks nl-shell to refuse commands when a builtin disabled by `~/.bashrc` makes the initial Bash snapshot unreliable.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether to extend refusal beyond snapshot readers to `eval`, `read`, `shift` and `:` — the first three affect prompts, input or status, while the brief identifies no harm for `:` (`brief.md:40–47`). |
| C2 Reproduction (red pre-fix) | PASS | With only the production fix stashed, 18 of 31 focused cases failed on Bash 5.3.9. All four scenarios created `MARK`, confirming an observable effect (`tests/test_session.py:1964–1966`, `gate-logs/C4-verify.log:298,331,365,400`). |
| C3 Change | NEEDS-HUMAN | Confirm the recorded prior-art conclusion for `src/nl_shell/session.py` — `brief.md:20` covers merged and closed unmerged work by path, but the single-commit target has no PR history to independently rule out a previously rejected approach. |
| C4 Verification (red→green) | PASS | After stash pop, all 31 focused cases passed, including both refusals without PTY writes in each scenario. The full session gate went from 18 failures to 214 passes (`tests/test_session.py:1966–1969`, `gate-logs/C4-verify.log:24,432–434`). |
| C5 Causal adequacy | PASS | A reader that fails identically on every snapshot can no longer establish a healthy baseline in the supplied cases, even when both ways of listing disabled builtins are impaired (`src/nl_shell/session.py:829–835`, `src/nl_shell/session.py:1505–1510`, `tests/test_session.py:1932–1943`). |
| T1 Structure | PASS | The startup matrix covers all 16 hook builtins and will fail if the list diverges from the Bash hooks (`tests/test_session.py:1827–1834`, `tests/test_session.py:1904–1906`). |
| T2 Shape | PASS | The threat model and glossary both identify the new startup condition, and the protocol lists it among refusal triggers (`.oss-scanner/threat_model.md:39–40`, `docs/design/architecture/10-quality-risks-glossary.md:71`, `docs/design/specs/pty-protocol/v1.md:442–443`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen suite reports 7,826 passed, 2 skipped and 5 warnings (`gate-logs/T3-suite.log:120–131`). Local full-suite collection stopped on missing `bashwalker`, while the real PTY cases ran here (`pyproject.toml:20`, `src/nl_shell/session.py:752–754`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution audit reruns at publish (`gate-logs/T4-contribution.log:10`). The separate host documentation checks passed on rerun (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Narrow the protocol’s blanket compatibility claim and enforce the per-builtin exception contract — the current wording contradicts two passing startup tests, and an unexpected timeout for `declare` would pass unnoticed (`docs/design/specs/pty-protocol/v1.md:89–91`, `tests/test_session.py:1718–1726`, `tests/test_session.py:1925–1926`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether refusing every command until the user fixes the startup configuration and restarts is acceptable for affected users — all four demonstrated cases were prevented, and the three benign controls remained usable (`brief.md:7`, `tests/test_session.py:1966–1982`). |

### Findings for the builder

- **P2 — Startup exception coverage.** `brief.md:7` allows `SessionDegraded` for `declare` and `SessionTimeout` for the other four names if startup raises. The shared catch at `tests/test_session.py:1925–1926` accepts either for every name. Check the expected exception by name and continue to allow a returned degraded session. On rerun, `declare` raised `SessionDegraded`, `printf`, `set` and `builtin` timed out, and `return` yielded a degraded session.
- **P3 — Protocol wording.** Limit the assurance at `docs/design/specs/pty-protocol/v1.md:89–91` to the new hook check. Disabling `readonly` or `unset` still prevents the required pins and degrades startup. Both existing cases passed on rerun (`tests/test_session.py:1718–1726`, `src/nl_shell/session.py:812–818`).

### Evidence limits

The focused runs used real Bash and `ptyprocess` with readable Linux syscall data, `legacy_tiocsti=0` and `ptrace_scope=1` (`brief.md:17`). The restored worktree diff matched `patch.diff` byte for byte. The documentation rerun passed six checker tests and immutability, with no broken links among 94 and no index issues among 30 ADRs (`gate-logs/host-docs.log:18–23`).
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 173 / refuse-blind-hook-baseline

**Verdict: attempted to refute the evidence, the fix and the verdict; could not.** No implementation defect found. One decision, which the brief reserves for sign-off, is below.

- NEEDS-HUMAN [human] — `src/nl_shell/session.py:1510` intersects with all of `HOOK_BUILTINS`, so a `~/.bashrc` that disables `:`, `eval`, `read` or `shift` now also gets a degraded session, where it started healthy before. The baseline is readable in those cases; the brief ("Two parts", part 2) leaves this compatibility choice to sign-off. `return` belongs in the same decision: the brief says it ends in `SessionTimeout` on `main`, but with `VTE_VERSION` unset `enable -n return` started **healthy** on the pre-fix source and ran `echo hello` (my probe; `gate-logs/C4-verify.log:425` shows the same red). The patch degrades it, which satisfies criterion (2), and `docs/design/specs/pty-protocol/v1.md:87-90` describes it correctly.

## Attempts that did not refute the patch

- **Evidence.** `gate-logs/C4-verify.log:414-432` has 18 red tests, exactly the new ones expected to fail (11 names, `return`, 2 combinations, 4 attacks), and 214 passes with the fix. I re-ran the `disabl or blind or not_touching` selection of `tests/test_session.py` on the patched target: 34 passed. I did not re-run the red leg with pytest, but separate probes on the pre-fix source started healthy for `enable -n` of `return`, `enable`, `compgen` and `trap`. The tests use a real bash through `Session.start`, with no mocked check (the PTY-write spy still writes).
- **Forging the two self-checks** (`src/nl_shell/session.py:1504-1509`). With `compgen` disabled, a `command_not_found_handle` or a `compgen` function that prints `__nls_snap` still degrades naming `'compgen'`. With `enable` disabled, a handler that prints `enable -n echo`, or an `enable` function, still degrades naming `'enable'`.
- **False degrades from noise in `B` or `F`**, since any unrecognised `B` line counts as `enable` disabled. These all stay healthy: `set -x` (also with `BASH_XTRACEFD=2` or `9`), `set -v`, `-e`, `-u`, `-f`, `set -o posix`, `set -o vi`, `IFS=e`, `compat44`, ERR/DEBUG/CHLD/EXIT traps that write to stderr, 3000 functions, disabled non-hook builtins (`[`, `cd`, `echo`, `pwd`, `test`), and functions or aliases named like hook builtins.
- **Masking by the `elif` order** (`src/nl_shell/session.py:829`). An earlier branch only changes the reason, never the outcome: `enable -n compgen` with `set -T` degrades for functrace.
- **Timing.** A `PROMPT_COMMAND` that disables `trap` before the baseline snapshot degrades. One that re-enables it first starts healthy, correctly, because the readings then work.
- **Limits.** Probes ran on bash 5.3.9 only; other bash versions are untested here.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: `~/.bashrc` session state, specifically disabled builtins and the resulting baseline `B` and `F` snapshot records.

- No finding. At `src/nl_shell/session.py:829` and `src/nl_shell/session.py:1496`, checked hostile `enable -n` startup state, malformed `B` records, and missing `__nls_snap` in `F`; each degrades the session before a command runs. The patch's real-bash tests cover the four hostile state changes, refusal without a PTY write, and healthy controls; C4 reports red before the fix and green after it.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Decide whether to extend refusal beyond snapshot readers to `eval`, `read`, `shift` and `:` — the first three affect prompts, input or status, while the brief identifies no harm for `:` (`brief.md:40–47`).
- [ ] C3 Change — Confirm the recorded prior-art conclusion for `src/nl_shell/session.py` — `brief.md:20` covers merged and closed unmerged work by path, but the single-commit target has no PR history to independently rule out a previously rejected approach.
- [ ] T5 Judgment — Narrow the protocol’s blanket compatibility claim and enforce the per-builtin exception contract — the current wording contradicts two passing startup tests, and an unexpected timeout for `declare` would pass unnoticed (`docs/design/specs/pty-protocol/v1.md:89–91`, `tests/test_session.py:1718–1726`, `tests/test_session.py:1925–1926`).
- [ ] Validation — fitness-to-purpose — Decide whether refusing every command until the user fixes the startup configuration and restarts is acceptable for affected users — all four demonstrated cases were prevented, and the three benign controls remained usable (`brief.md:7`, `tests/test_session.py:1966–1982`).
- [ ] `src/nl_shell/session.py:1510` intersects with all of `HOOK_BUILTINS`, so a `~/.bashrc` that disables `:`, `eval`, `read` or `shift` now also gets a degraded session, where it started healthy before. The baseline is readable in those cases; the brief ("Two parts", part 2) leaves this compatibility choice to sign-off. `return` belongs in the same decision: the brief says it ends in `SessionTimeout` on `main`, but with `VTE_VERSION` unset `enable -n return` started **healthy** on the pre-fix source and ran `echo hello` (my probe; `gate-logs/C4-verify.log:425` shows the same red). The patch degrades it, which satisfies criterion (2), and `docs/design/specs/pty-protocol/v1.md:87-90` describes it correctly.
- [ ] Brief lines 6 and 9 conflate an unreadable baseline with any disabled hook builtin. The tracker asks about a baseline that “cannot list the disabled builtins.” The broader rule would also reject `:`, a fallback in `src/nl_shell/session.py:239-251`, even when the list is readable. ADR-0014:86-87 specifically covers rewrites of `PROMPT_COMMAND` or `PS0`. Separate the demonstrated reader failures from the proposed blanket startup restriction and justify the latter as a compatibility decision or split it out.
- [ ] Brief line 7 lets every case pass by timing out, including `compgen`. A timeout means no first snapshot arrived, before the baseline checks run (`src/nl_shell/session.py:746-758`). That skips the reason and PTY assertions and leaves `MARK` absent automatically. Limit exception allowances to the documented cases on line 41. For the currently healthy cases on line 8, require a returned degraded session, the named reason and verified refusal without a write.
- [ ] The issue explicitly requests “pty-protocol v1 §1.3 and §4.2.” Brief line 15 makes §1.3 conditional on changing the rcfile, but its prose also lists startup failures (`docs/design/specs/pty-protocol/v1.md:257-268`). The equality test covers only the Bash block (`tests/test_session.py:963-971`). Include the §1.3 prose even for a Python-only fix and the matching architecture update required by `AGENTS.md:69-71`.
- [ ] Brief line 23 asserts M0. The only tracker comment says “Milestone left for the maintainer,” and `notes.json` supplies no milestone field. ADR-0026:86,119-121 distinguishes P1 priority from assignment. Mark M0 as unconfirmed unless the maintainer’s assignment can be cited.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — T5 Judgment — Narrow the protocol’s blanket compatibility claim and enforce the per-builtin exception contract — the current wording contradicts two passing startup tests, and an unexpected timeout for `declare` would pass unnoticed (`docs/design/specs/pty-protocol/v1.md:89–91`, `tests/test_session.py:1718–1726`, `tests/test_session.py:1925–1926`).. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
