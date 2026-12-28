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

Issue #173 asks nl-shell to refuse commands when `~/.bashrc` disables a Bash builtin the session hooks need, since a broken first snapshot can hide later changes.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether the session should also start degraded when `~/.bashrc` disables `read`, `shift`, `eval` or `:`. The first three affect input, pipeline status or prompt hooks, while the brief identifies no harm for `:` beyond inconsistency with later checks (`brief.md:40–47`, `tests/test_session.py:1843–1857`). |
| C2 Reproduction (red pre-fix) | PASS | With only the production fix stashed, 18 of 31 focused cases failed on Bash 5.3.9. All four scenarios created `MARK`, confirming an observable effect beyond an incorrect health flag (`tests/test_session.py:1959–1976`, `gate-logs/C4-verify.log:417–436`). |
| C3 Change | NEEDS-HUMAN | Confirm that no merged or rejected work on `src/nl_shell/session.py` already settled this startup policy. The brief records both searches by path, but the supplied history contains only one synthetic base commit and no PR refs (`brief.md:20`, `src/nl_shell/session.py:834–840`). |
| C4 Verification (red→green) | PASS | After stash pop, all 31 focused cases and the other 183 session tests passed. Both commands in each scenario raised `SessionDegraded` with zero PTY writes and no marker, while the three compatibility controls ran successfully (`tests/test_session.py:1971–1992`, `gate-logs/C4-verify.log:24–26`). |
| C5 Causal adequacy | PASS | A disabled reader can fail identically in every snapshot. Rejecting that baseline before the first paste removes the reliance on a later difference, including when both listing builtins are disabled (`src/nl_shell/session.py:785`, `src/nl_shell/session.py:1509–1515`, `tests/test_session.py:1940–1953`). |
| T1 Structure | PASS | Startup and later checks share the same 16 required names. Tests compare them with actual hook calls and enforce the permitted exception for each startup case (`tests/test_session.py:1827–1834`, `tests/test_session.py:1897–1937`). |
| T2 Shape | PASS | The threat model, protocol and glossary now distinguish a degraded session from startup failure with no session. I confirmed the changed paths and both outcomes (`.oss-scanner/threat_model.md:39–41`, `docs/design/specs/pty-protocol/v1.md:289–299`, `docs/design/architecture/10-quality-risks-glossary.md:71`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | Real PTY tests exercised the startup dependencies locally. The frozen suite recorded 7,826 passes, two skips and five warnings. Local Python lacked the parser packages and `prompt_toolkit` for a full-suite rerun (`gate-logs/T3-suite.log:120–131`, `tests/test_session.py:59–71`). |
| T4 Contribution | N/A | The PR description is drafted after Check, so the contribution audit runs at publish. The separate host docs rerun passed all six tests and immutability checks, with zero broken links or ADR index problems (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Clarify which diagnostic §1.2 guarantees when multiple startup checks fail. With readonly `PS4='+ ${BASH_SOURCE}:${LINENO}: '` and disabled `eval`, I saw only “PS4 holds …”. Keep that required diagnostic and limit the naming guarantee to cases where the builtin check determines the reason (`docs/design/specs/pty-protocol/v1.md:80–81`, `src/nl_shell/session.py:824–834`, `tests/test_session.py:1668–1676`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether requiring users to correct their shell configuration and restart before sending commands is acceptable for the REPL. A missing or invalid baseline can leave callers with no session to restart (`docs/design/specs/pty-protocol/v1.md:293–295`, `docs/design/specs/pty-protocol/v1.md:472–475`). |

Independent startup checks on Bash 5.3.9 returned a degraded session for disabled `return` and a healthy one for disabled `echo`. Disabled `declare` raised `SessionDegraded`. Disabled `printf`, `set` and `builtin` each raised `SessionTimeout` (`src/nl_shell/session.py:773–785`). The host used `ptyprocess` 0.7.0 with readable process syscall state, `legacy_tiocsti=0` and `ptrace_scope=1`.
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 173

**Result: attempted to refute the evidence, the fix and the verdict; could not.** One compatibility decision is left for the human. There are no `[impl]` findings.

## Needs a decision

- NEEDS-HUMAN [human] — Decide whether disabling `eval`, `read`, `shift` or `:` in `~/.bashrc` should make the session unusable. `src/nl_shell/session.py:1501` checks all of `HOOK_BUILTINS`, not only the builtins that take readings, so `enable -n :` alone gives a session that refuses every command. The brief found no harm for `:` and leaves this to sign-off ("Two parts", part 2). It is a scope choice, not a bug.

## Attempts that failed to refute

- **Red to green, re-run independently.** I ran the patched `tests/test_session.py` (selected tests only, 35 of 214) against the base commit's `src` and against the patched `src`, with real bash 5.3.9. Base: 18 failed, 17 passed, the same failure count as the C4 row. Patched: 35 passed. In the run on base, the shown attack failure is `assert not marker.exists()` (`tests/test_session.py:1976`), so it fails on the actual harm. The tests start a real `Session`, not a copy of the logic.
- **The two builtins that list the others.** The `compgen-enable` test requires both names in the reason, so it exercises the `F` check as well as the non-matching `B` line (`src/nl_shell/session.py:1501`). With `enable -n unset compgen` the session is still degraded, with the earlier MAILCHECK reason.
- **False positives.** These `~/.bashrc` contents still start healthy and run `echo hi`: `set -x`, `BASH_XTRACEFD=2` with `set -x`, `set -v`, `set -e`, `set -u`, `set -o posix`, `IFS=e`, `shopt -s nocasematch extglob failglob nullglob`, `shopt -s compat44`, a function named `enable`, `enable -n echo test`, and 3000 functions.
- **Readings blinded without `enable -n`.** Making any of `__nls_c`, `__nls_v`, `__nls_n`, `__nls_pre`, `__nls_st` or `__nls_ps` readonly in `~/.bashrc` ends in `SessionTimeout`, never a healthy session.
- **The exception contract.** `declare` raised `SessionDegraded`; `printf` raised `SessionTimeout`. `return` timed out with this host's default prompt hook, and gave a degraded session naming `'return'` once `~/.bashrc` replaced `PROMPT_COMMAND`. That matches the spec text (`docs/design/specs/pty-protocol/v1.md:80`).

## Minor, no action needed

- `src/nl_shell/session.py:834`: with `set -x; BASH_XTRACEFD=1` in `~/.bashrc`, trace text lands in `B`, so the reason names `'enable'` although it is not disabled. The outcome is safe, and the base version is no more usable there: it starts healthy but degrades at the first command. The reason already hedges with "(disabled with enable -n?)".

## Not checked

- I did not read the frozen logs in `gate-logs/`: the command that included them was blocked by the session's permission rules. The C4 result above rests on my own re-run. I did not re-run the full suite, so T3 rests on its row in `check-gates.json`.
- I did not confirm the "Known gaps" entry that the spec cites for a function named `builtin`; the same blocked command covered it. I also did not test that case.
- Only bash 5.3.9 was tested, not 5.1 or 5.2.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: `~/.bashrc` and prior shell state that disable hook builtins before the baseline snapshot.

- No finding — `src/nl_shell/session.py:834` degrades a session whose baseline shows a disabled hook builtin; `src/nl_shell/session.py:1501` also treats failed `enable` and `compgen` readings as blind. Checked the `compgen`, `alias`, `trap`, and `bind` attack sequences and the per-builtin startup tests in `tests/test_session.py:1915` and `tests/test_session.py:1956`; the frozen C4 log shows the tests fail before the fix and pass with it.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Decide whether the session should also start degraded when `~/.bashrc` disables `read`, `shift`, `eval` or `:`. The first three affect input, pipeline status or prompt hooks, while the brief identifies no harm for `:` beyond inconsistency with later checks (`brief.md:40–47`, `tests/test_session.py:1843–1857`).
- [x] C3 Change — Confirm that no merged or rejected work on `src/nl_shell/session.py` already settled this startup policy. The brief records both searches by path, but the supplied history contains only one synthetic base commit and no PR refs (`brief.md:20`, `src/nl_shell/session.py:834–840`).
- [x] T5 Judgment — Clarify which diagnostic §1.2 guarantees when multiple startup checks fail. With readonly `PS4='+ ${BASH_SOURCE}:${LINENO}: '` and disabled `eval`, I saw only “PS4 holds …”. Keep that required diagnostic and limit the naming guarantee to cases where the builtin check determines the reason (`docs/design/specs/pty-protocol/v1.md:80–81`, `src/nl_shell/session.py:824–834`, `tests/test_session.py:1668–1676`).
- [x] Validation — fitness-to-purpose — Decide whether requiring users to correct their shell configuration and restart before sending commands is acceptable for the REPL. A missing or invalid baseline can leave callers with no session to restart (`docs/design/specs/pty-protocol/v1.md:293–295`, `docs/design/specs/pty-protocol/v1.md:472–475`).
- [x] Decide whether disabling `eval`, `read`, `shift` or `:` in `~/.bashrc` should make the session unusable. `src/nl_shell/session.py:1501` checks all of `HOOK_BUILTINS`, not only the builtins that take readings, so `enable -n :` alone gives a session that refuses every command. The brief found no harm for `:` and leaves this to sign-off ("Two parts", part 2). It is a scope choice, not a bug.
- [x] Brief lines 6 and 9 conflate an unreadable baseline with any disabled hook builtin. The tracker asks about a baseline that “cannot list the disabled builtins.” The broader rule would also reject `:`, a fallback in `src/nl_shell/session.py:239-251`, even when the list is readable. ADR-0014:86-87 specifically covers rewrites of `PROMPT_COMMAND` or `PS0`. Separate the demonstrated reader failures from the proposed blanket startup restriction and justify the latter as a compatibility decision or split it out.
- [x] Brief line 7 lets every case pass by timing out, including `compgen`. A timeout means no first snapshot arrived, before the baseline checks run (`src/nl_shell/session.py:746-758`). That skips the reason and PTY assertions and leaves `MARK` absent automatically. Limit exception allowances to the documented cases on line 41. For the currently healthy cases on line 8, require a returned degraded session, the named reason and verified refusal without a write.
- [x] The issue explicitly requests “pty-protocol v1 §1.3 and §4.2.” Brief line 15 makes §1.3 conditional on changing the rcfile, but its prose also lists startup failures (`docs/design/specs/pty-protocol/v1.md:257-268`). The equality test covers only the Bash block (`tests/test_session.py:963-971`). Include the §1.3 prose even for a Python-only fix and the matching architecture update required by `AGENTS.md:69-71`.
- [x] Brief line 23 asserts M0. The only tracker comment says “Milestone left for the maintainer,” and `notes.json` supplies no milestone field. ADR-0026:86,119-121 distinguishes P1 priority from assignment. Mark M0 as unconfirmed unless the maintainer’s assignment can be cited.
- [x] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Decide whether to extend refusal beyond snapshot readers to `eval`, `read`, `shift` and `:` — the first three affect prompts, input or status, while the brief identifies no harm for `:` (`brief.md:40–47`).
- [x] C3 Change — Confirm the recorded prior-art conclusion for `src/nl_shell/session.py` — `brief.md:20` covers merged and closed unmerged work by path, but the single-commit target has no PR history to independently rule out a previously rejected approach.
- [x] `src/nl_shell/session.py:1510` intersects with all of `HOOK_BUILTINS`, so a `~/.bashrc` that disables `:`, `eval`, `read` or `shift` now also gets a degraded session, where it started healthy before. The baseline is readable in those cases; the brief ("Two parts", part 2) leaves this compatibility choice to sign-off. `return` belongs in the same decision: the brief says it ends in `SessionTimeout` on `main`, but with `VTE_VERSION` unset `enable -n return` started **healthy** on the pre-fix source and ran `echo hello` (my probe; `gate-logs/C4-verify.log:425` shows the same red). The patch degrades it, which satisfies criterion (2), and `docs/design/specs/pty-protocol/v1.md:87-90` describes it correctly.
- [x] C1 Spec — Decide whether to refuse sessions with `eval`, `read`, `shift` or `:` disabled even when the baseline is readable — the first three affect prompts, input or status, while the brief identifies no harm for `:` (`brief.md:40–47`, `tests/test_session.py:1904–1922`).
- [x] C3 Change — Confirm the prior-art search covers all affected paths — `brief.md:20` records merged and closed unmerged work for `src/nl_shell/session.py` alone. The target has one synthetic commit and no remote, so earlier decisions on the tests and documentation cannot be checked independently (`patch.diff:1–5`, `patch.diff:14–18`, `patch.diff:27–31`, `patch.diff:147–151`).
- [x] **A reader can be disabled when `H` reads it and enabled again before `B` is taken, so the session starts healthy on a failed reading.** `src/nl_shell/session.py:1496` (`_blind_builtins`) judges every reader except `compgen` only by `B`, the list of disabled builtins, which the hook takes after `H`. It never checks the readings in `H`.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up for #150: a `~/.bashrc` CHLD trap can re-enable a disabled `trap` between `H` and `B`, so the session starts healthy with a blind reading (iteration-v2/check-advisory-adversary.md; reproduced at sign-off).
- Follow-up, pty-protocol v1 §1.2: limit "a reason naming the builtin" to cases where the builtin check sets the reason; an unsafe readonly `PS4` with `eval` disabled names only `PS4`.
