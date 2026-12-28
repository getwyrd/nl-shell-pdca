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

Issue #173 — Prevent nl-shell from accepting commands when `~/.bashrc` disables a Bash builtin needed by the session hooks.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether to refuse sessions with `eval`, `read`, `shift` or `:` disabled even when the baseline is readable — the first three affect prompts, input or status, while the brief identifies no harm for `:` (`brief.md:40–47`, `tests/test_session.py:1904–1922`). |
| C2 Reproduction (red pre-fix) | PASS | With only the production fix stashed, 18 of 31 focused cases failed and all four command pairs created `MARK` on real Bash, confirming the user-visible consequence (`tests/test_session.py:1956–1976`, `gate-logs/C4-verify.log:417–435`). |
| C3 Change | NEEDS-HUMAN | Confirm the prior-art search covers all affected paths — `brief.md:20` records merged and closed unmerged work for `src/nl_shell/session.py` alone. The target has one synthetic commit and no remote, so earlier decisions on the tests and documentation cannot be checked independently (`patch.diff:1–5`, `patch.diff:14–18`, `patch.diff:27–31`, `patch.diff:147–151`). |
| C4 Verification (red→green) | PASS | After stash pop the diff matched the bundle and all 31 focused cases passed. Both commands were refused without PTY writes in each of the four cases, and no marker appeared (`tests/test_session.py:1971–1979`). The frozen file run went from 18 failures to 214 passes (`gate-logs/C4-verify.log:24–26`, `gate-logs/C4-verify.log:435–437`). |
| C5 Causal adequacy | PASS | The cause is trusting a compromised first reading. Rejecting that baseline before the first paste also protects restarts and paired failures of the readers, with no fallback to unchecked execution (`src/nl_shell/session.py:693–700`, `src/nl_shell/session.py:780–784`, `src/nl_shell/session.py:1496–1510`, `tests/test_session.py:1940–1953`). |
| T1 Structure | PASS | The tests cover all 16 hook names and now reject a timeout for `declare`. The two pin checks and all three existing PS4 cases retained their specific diagnostics (`tests/test_session.py:1668–1676`, `tests/test_session.py:1718–1727`, `tests/test_session.py:1897–1937`). |
| T2 Shape | PASS | The threat model covers both degraded startup and failure to start. The glossary and protocol describe the new refusal, and the reference rcfile still matches (`.oss-scanner/threat_model.md:39–40`, `docs/design/architecture/10-quality-risks-glossary.md:71`, `docs/design/specs/pty-protocol/v1.md:444–446`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen whole suite recorded 7,826 passes, 2 skips and 5 warnings (`gate-logs/T3-suite.log:120–131`). Local collection stopped at the missing `bashwalker` dependency (`src/nl_shell/gate/rules.py:16`), so the independent runtime result covers the session tests only. |
| T4 Contribution | N/A | The PR description is drafted after Check and the mandatory contribution audit runs at publish (`gate-logs/T4-contribution.log:8–10`). The separate host documentation checks passed on rerun (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Qualify §1.3 and the glossary so callers know when no session is returned. With `printf`, `set` or `builtin` disabled, startup timed out before the prompt rule could run. §1.2 captures this distinction, but §1.3 says the prompt rule degrades the session (`docs/design/specs/pty-protocol/v1.md:87–93`, `docs/design/specs/pty-protocol/v1.md:278–286`, `docs/design/architecture/10-quality-risks-glossary.md:71`, `src/nl_shell/session.py:768–782`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether refusing all commands until the user fixes the startup configuration and restarts is acceptable for M0 — the four reported cases were stopped, while disabling `echo` or shadowing `compgen` still allowed a working session (`brief.md:23`, `tests/test_session.py:1974–1992`). |

### Independent checks

- The focused run used Bash 5.3.9 and ptyprocess 0.7.0 on a real PTY. The kernel reported `legacy_tiocsti=0` and `ptrace_scope=1`. I read the running Bash process’s `/proc/<pid>/syscall` directly. Restarting a healthy session after disabling `compgen` returned a degraded session naming that builtin (`brief.md:17`, `src/nl_shell/session.py:1178–1188`).
- With the same five-second startup limit as the tests, `declare` raised `SessionDegraded`, and `printf`, `set` and `builtin` each raised `SessionTimeout`. With VTE prompt integration absent, `return` started healthy before the fix and returned a degraded session afterward. The frozen red run shows the same pre-fix result (`tests/test_session.py:59–70`, `gate-logs/C4-verify.log:207–226`). The prompt rule in §4.2 applies after a paste (`docs/design/specs/pty-protocol/v1.md:418–422`).
- All three rcfile consistency checks and six documentation checker tests passed. Immutability passed, 94 relative links resolved, and the index covered 30 ADRs without errors (`tests/test_session.py:640`, `tests/test_session.py:963`, `tests/test_session.py:1827`, `gate-logs/host-docs.log:18–23`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 173, refuse-blind-hook-baseline

**Result:** the red→green evidence holds, and I could not break any of the brief's five success criteria. I did find one `~/.bashrc` that still starts healthy with a blind `trap` reading. It relies on a trap set by `~/.bashrc`, which the brief puts out of scope (#150), so a human has to decide.

## Findings

- NEEDS-HUMAN [human] — **A reader can be disabled when `H` reads it and enabled again before `B` is taken, so the session starts healthy on a failed reading.** `src/nl_shell/session.py:1496` (`_blind_builtins`) judges every reader except `compgen` only by `B`, the list of disabled builtins, which the hook takes after `H`. It never checks the readings in `H`.
  - **Failing case (run on the patched tree):** `~/.bashrc` holds `PROMPT_COMMAND='enable -n trap'` and `trap 'enable trap' CHLD`. The session starts healthy with an empty `B`, while the baseline `H` begins `traps but EXIT:` / `bash: builtin: trap: not a shell builtin`.
  - **Harm:** the confirmed command `trap ': >> MARK' DEBUG` leaves the session healthy. After `rm -f MARK` and `true`, `MARK` exists again and the session is still healthy. `trap ': >> MARK' USR1` is hidden too; the same command in a session with an empty `~/.bashrc` degrades at once.
  - **Why a human:** this contradicts the brief's invariant ("a reading that fails … starts the session degraded, whichever builtin `~/.bashrc` disabled") and the reasoning at `docs/design/specs/pty-protocol/v1.md:80`. But the brief also excludes traps that `~/.bashrc` sets (#150), and the setup is contrived.
  - **Options:** accept it and record this variant under #150, or have the builder also check the reading itself (the text after `traps but EXIT:` must be empty or start with `trap -- `).

## Notes, no action needed

- `src/nl_shell/session.py:1507`: the reason can name the wrong cause. `BASH_XTRACEFD=1; set -x` in `~/.bashrc` puts bash's trace into `B`, so the session degrades blaming `'enable'`, which is not disabled. This is not a lost working setup: without the patch that session starts healthy, then degrades at its first command. The message hedges with "disabled with enable -n?".
- `tests/test_session.py:1927`: the `return` case can pass without testing the fix. It accepts `SessionTimeout`, and with `VTE_VERSION` set `Session.start` times out with or without the patch. The fixture removes that variable (`tests/test_session.py:63`), so here the case is red before the fix and green after. `declare`, `printf`, `set` and `builtin` pass on both sides, as the brief allows.

## What I tried and could not refute

- **Red→green, re-run.** I ran the 31 related tests, including the unchanged `PS4`/`eval` test: 31 passed with the patch; 18 failed and 13 passed with the patched test file on the pre-fix source. The 18 failures are the same ones as in `gate-logs/C4-verify.log`. The tests start a real bash through `Session.start`, and all four attacks create `MARK` before the fix.
- **Faking the `compgen` and `enable` checks.** Functions named `compgen` or `enable`, a `command_not_found_handle` that prints `__nls_snap`, and a `__nls_snap` defined by `~/.bashrc` all still degrade.
- **Several builtins disabled at once.** `shopt compgen enable` and `alias trap` degrade. `enable -n shopt; set -T`, which hides functrace from its own check, also degrades; it started healthy before.
- **New false alarms.** Plain `set -x`, `set -xv`, `set -v`, `set -o posix`, an `ERR` trap with `set -E`, a `DEBUG` trap, xtrace to another fd and `enable -n [` all still start healthy.

## Limits of this check

- I did not re-run the full suite. For that I rely on `gate-logs/T3-suite.log` and `gate-logs/C4-verify.log`.
- The TIOCSTI setting was replaced by a fixture file holding `0` in the test re-run and in the patched-tree probes reported above. **My first probe runs, including the only pre-fix probe runs, did not apply that fixture:** nl-shell itself read the live `/proc/sys/dev/tty/legacy_tiocsti`, a file my session's rules deny reading directly. The "before the patch" statements for `BASH_XTRACEFD=1`, `enable -n shopt; set -T` and the `return` timeout come from those runs. The patch does not touch the TIOCSTI check.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: `~/.bashrc` session state, specifically disabled builtins and the baseline `B`/`F` snapshot records.

Checked the startup check at `src/nl_shell/session.py:829` and `src/nl_shell/session.py:1496` against disabled hook builtins, including `enable` and `compgen`, and the hostile-state tests; the check degrades before commands are accepted. No finding.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Decide whether to refuse sessions with `eval`, `read`, `shift` or `:` disabled even when the baseline is readable — the first three affect prompts, input or status, while the brief identifies no harm for `:` (`brief.md:40–47`, `tests/test_session.py:1904–1922`).
- [ ] C3 Change — Confirm the prior-art search covers all affected paths — `brief.md:20` records merged and closed unmerged work for `src/nl_shell/session.py` alone. The target has one synthetic commit and no remote, so earlier decisions on the tests and documentation cannot be checked independently (`patch.diff:1–5`, `patch.diff:14–18`, `patch.diff:27–31`, `patch.diff:147–151`).
- [ ] T5 Judgment — Qualify §1.3 and the glossary so callers know when no session is returned. With `printf`, `set` or `builtin` disabled, startup timed out before the prompt rule could run. §1.2 captures this distinction, but §1.3 says the prompt rule degrades the session (`docs/design/specs/pty-protocol/v1.md:87–93`, `docs/design/specs/pty-protocol/v1.md:278–286`, `docs/design/architecture/10-quality-risks-glossary.md:71`, `src/nl_shell/session.py:768–782`).
- [ ] Validation — fitness-to-purpose — Decide whether refusing all commands until the user fixes the startup configuration and restarts is acceptable for M0 — the four reported cases were stopped, while disabling `echo` or shadowing `compgen` still allowed a working session (`brief.md:23`, `tests/test_session.py:1974–1992`).
- [ ] **A reader can be disabled when `H` reads it and enabled again before `B` is taken, so the session starts healthy on a failed reading.** `src/nl_shell/session.py:1496` (`_blind_builtins`) judges every reader except `compgen` only by `B`, the list of disabled builtins, which the hook takes after `H`. It never checks the readings in `H`.
- [ ] Brief lines 6 and 9 conflate an unreadable baseline with any disabled hook builtin. The tracker asks about a baseline that “cannot list the disabled builtins.” The broader rule would also reject `:`, a fallback in `src/nl_shell/session.py:239-251`, even when the list is readable. ADR-0014:86-87 specifically covers rewrites of `PROMPT_COMMAND` or `PS0`. Separate the demonstrated reader failures from the proposed blanket startup restriction and justify the latter as a compatibility decision or split it out.
- [ ] Brief line 7 lets every case pass by timing out, including `compgen`. A timeout means no first snapshot arrived, before the baseline checks run (`src/nl_shell/session.py:746-758`). That skips the reason and PTY assertions and leaves `MARK` absent automatically. Limit exception allowances to the documented cases on line 41. For the currently healthy cases on line 8, require a returned degraded session, the named reason and verified refusal without a write.
- [ ] The issue explicitly requests “pty-protocol v1 §1.3 and §4.2.” Brief line 15 makes §1.3 conditional on changing the rcfile, but its prose also lists startup failures (`docs/design/specs/pty-protocol/v1.md:257-268`). The equality test covers only the Bash block (`tests/test_session.py:963-971`). Include the §1.3 prose even for a Python-only fix and the matching architecture update required by `AGENTS.md:69-71`.
- [ ] Brief line 23 asserts M0. The only tracker comment says “Milestone left for the maintainer,” and `notes.json` supplies no milestone field. ADR-0026:86,119-121 distinguishes P1 priority from assignment. Mark M0 as unconfirmed unless the maintainer’s assignment can be cited.
- [ ] C1 Spec — Decide whether to extend refusal beyond snapshot readers to `eval`, `read`, `shift` and `:` — the first three affect prompts, input or status, while the brief identifies no harm for `:` (`brief.md:40–47`).
- [ ] C3 Change — Confirm the recorded prior-art conclusion for `src/nl_shell/session.py` — `brief.md:20` covers merged and closed unmerged work by path, but the single-commit target has no PR history to independently rule out a previously rejected approach.
- [ ] `src/nl_shell/session.py:1510` intersects with all of `HOOK_BUILTINS`, so a `~/.bashrc` that disables `:`, `eval`, `read` or `shift` now also gets a degraded session, where it started healthy before. The baseline is readable in those cases; the brief ("Two parts", part 2) leaves this compatibility choice to sign-off. `return` belongs in the same decision: the brief says it ends in `SessionTimeout` on `main`, but with `VTE_VERSION` unset `enable -n return` started **healthy** on the pre-fix source and ran `echo hello` (my probe; `gate-logs/C4-verify.log:425` shows the same red). The patch degrades it, which satisfies criterion (2), and `docs/design/specs/pty-protocol/v1.md:87-90` describes it correctly.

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — T5 Judgment — Qualify §1.3 and the glossary so callers know when no session is returned. With `printf`, `set` or `builtin` disabled, startup timed out before the prompt rule could run. §1.2 captures this distinction, but §1.3 says the prompt rule degrades the session (`docs/design/specs/pty-protocol/v1.md:87–93`, `docs/design/specs/pty-protocol/v1.md:278–286`, `docs/design/architecture/10-quality-risks-glossary.md:71`, `src/nl_shell/session.py:768–782`).. Deferred, not addressed here: 7 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
