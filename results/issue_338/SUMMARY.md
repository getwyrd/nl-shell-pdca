# Result — issue 338 / guard-bashrc-test-helper

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The test helper `_write_bashrc` opens `$HOME/.bashrc` with mode `"w"` and never checks that `HOME` is the suite's temporary one. There are two copies: `tests/test_session.py:134-137` and `tests/test_session_terminal.py:163-165`. The fixture that redirects `HOME` (`isolated_environment`, `tests/conftest.py:58-68`) loads only for tests under `tests/`. A scratch test elsewhere that imports the helper therefore replaces the developer's real `~/.bashrc`, with no warning and no backup. This has happened ([issue #338](https://github.com/getwyrd/nl-shell/issues/338)).
- Success criterion: New tests in `tests/test_isolation.py` pass: (1) a pytest run in a child process, on a scratch test outside `tests/` with no suite `conftest.py` loaded and a throwaway `HOME`, imports the helper successfully and then fails in the call, with an error that says `HOME` is not the suite's temporary home. The outcome is failed tests and no collection error. A `.bashrc` that was there is byte-identical afterwards, and where there was none, there is still none. This holds for the helper as reached through `test_session` and through `test_session_terminal`, and both without any `conftest.py` in the scratch directory and with an unrelated one there; (2) inside the suite, with `HOME` changed to a directory the fixture did not make, the helper raises, an existing `.bashrc` there is unchanged, and a missing one is not created; (3) inside the suite with the fixture's own `HOME`, the helper writes the file. The whole suite stays green.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: The unguarded write to `$HOME/.bashrc` from test code, and the duplication that lets one copy drift from the other. All existing callers keep working. In the same patch, `AGENTS.md` gets one line telling agents to put draft tests under `tests/`, or to load the suite's `conftest.py`, because a scratch test outside it also loses the history, XDG and `sudo` isolation. / out of scope: making the history, XDG and `sudo` isolation work for scratch tests outside `tests/`; the tests that write into `HOME` through the bash they start (`~/hook.log`, `bg.done`); any file under `src/`; the session's deliberate sourcing of `~/.bashrc`. Threat model: no change, because only test code changes.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): unverifiable — no behavioral production change to revert (test-only or docs-only patch)
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — no security-relevant path touched
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Issue #338 asks both session test helpers to refuse any `.bashrc` write outside the active fixture’s temporary home while preserving legitimate suite writes.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm whether earlier work on `tests/suite_home.py` affects this proposal — the brief records merged history and closed PR #227 for the five existing paths, but the one-commit target has no earlier history or PR refs to check for the sixth (`brief.md:19`, `patch.diff:36`). |
| C2 Reproduction (red pre-fix) | PASS | With both original writers restored, the scratch test passed and replaced `original` with `PS1=X` in a throwaway home. All four scratch configurations allowed both calls (`brief.md:15`, `tests/test_isolation.py:80–123`). |
| C3 Change | PASS | Both existing imports still work, and the documented scratch command gave an outside test isolated HOME, history, XDG paths and a guarded sudo even with its own conftest (`tests/test_session.py:21`, `tests/test_session_terminal.py:29`, `AGENTS.md:27–29`). |
| C4 Verification (red→green) | NEEDS-HUMAN | Decide whether to accept the test-only rerun — stashing both session modules left 24 failures and 14 passes, then stash pop yielded 38 passes. The verification gate exited 77 because no production file changed (`brief.md:8`, `gate-logs/C4-verify.log:7–10`). |
| C5 Causal adequacy | PASS | An ambient HOME no longer authorizes a write. Both imports refused after real fixture teardown even with HOME reset to the old directory, and replacement and link tests preserved outside files (`tests/conftest.py:60–62`, `tests/suite_home.py:34–61`, `tests/test_isolation.py:139–171`). |
| T1 Structure | PASS | Both callers share one writer, and a nested run restores the outer fixture’s permission without retaining the inner one (`tests/suite_home.py:20–31`, `tests/test_isolation.py:183–196`). |
| T2 Shape | PASS | The six paths are confined to tests and agent guidance, consistent with the threat-model check finding no affected production surface (`brief.md:14`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen run recorded 8,489 passes, 2 skips and 5 warnings. Full collection here stopped on missing `bashwalker`, but all 375 session tests passed locally (`gate-logs/T3-suite.log:139–140`, `pyproject.toml:20`). |
| T4 Contribution | N/A | The PR description is drafted after Check and the contribution audit runs at publish (`gate-logs/T4-contribution.log:10`). The separate docs rerun passed all six tests, immutability, 94 links and 30 ADRs (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | PASS | All 38 isolation tests also passed with forced colour and subprocess pytester. The scratch assertions distinguish call failures from collection errors and check existing bytes or absence (`tests/test_isolation.py:52–68`, `tests/test_isolation.py:116–123`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether protecting these two helpers and documenting how to opt into isolation meets #338 — outside tests still need the fixture to protect history, XDG directories and sudo (`brief.md:9–14`, `AGENTS.md:27–29`). |
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 338, guard-bashrc-test-helper

**Result: I attempted to refute the evidence, the guard and the documented command, and could not. No NEEDS-HUMAN findings.** All runs used a scratch copy or a throwaway `HOME`; the throwaway `.bashrc` was unchanged after each run that I checked.

## Evidence

- **The red→green proof holds** (`tests/test_isolation.py:82`). C4 exited 77 because it had no production change to revert, so I reproduced the proof by hand. With the old `tests/test_session.py` and `tests/test_session_terminal.py` restored from the base commit and everything else patched, `tests/test_isolation.py` gives 24 failed, 14 passed. With the patch it gives 38 passed. The red includes all four child-process cases. The tests reach the real helper through both modules, not a copy.
- **The tests can fail** (`tests/suite_home.py:44`). I broke the guard one piece at a time. Each of these turned tests red: skipping the home check (14 failures), dropping `dir_fd` (10), dropping `O_NOFOLLOW` (4), dropping the link-count check (2), not restoring the outer home (2), and not truncating (2).
- **Findings from earlier rounds are closed** (`tests/test_isolation.py:54`, `tests/test_isolation.py:112`). All 38 tests pass with `FORCE_COLOR=1 PY_COLORS=1`, and all 38 pass with `--runpytest=subprocess`.
- **Existing callers still work** (`tests/test_session.py:21`, `tests/test_session_terminal.py:29`). The two session test files give 375 passed. For the whole suite I rely on the frozen T3 log (8489 passed, 2 skipped); I did not re-run it.

## Fix

- **The documented scratch command works** (`AGENTS.md:27-29`). For a scratch test outside the repo, with and without its own unrelated `conftest.py`, the command ran the test in a pytest temporary home. The same files without `-p conftest` were refused.
- **I found no input that writes outside the fixture's home** (`tests/suite_home.py:34`). The tests cover a changed `HOME`, a home replaced by a link, a recreated home, a symlinked or hard-linked `.bashrc`, and a write after the fixture ended. Reading the code, a swap between the check and the open is also contained, because the open is relative to the held descriptor.

## Minor observation, no action requested

- **The FIFO protection has no test** (`tests/suite_home.py:51`). Removing `O_NONBLOCK` leaves all 38 tests green. Without it, a FIFO at `.bashrc` with no reader would hang the open. The code as written handles this, and the brief does not ask for the case.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: none.

No attacker-reachable input touched: the diff changes only pytest isolation code, its tests, and `AGENTS.md`. Checked the `HOME` and `.bashrc` handling against the threat model; the changed helper is invoked by tests, not by the shipped REPL or gate. No finding.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm whether earlier work on `tests/suite_home.py` affects this proposal — the brief records merged history and closed PR #227 for the five existing paths, but the one-commit target has no earlier history or PR refs to check for the sixth (`brief.md:19`, `patch.diff:36`).
- [x] C4 Verification (red→green) — Decide whether to accept the test-only rerun — stashing both session modules left 24 failures and 14 passes, then stash pop yielded 38 passes. The verification gate exited 77 because no production file changed (`brief.md:8`, `gate-logs/C4-verify.log:7–10`).
- [x] Validation — fitness-to-purpose — Decide whether protecting these two helpers and documenting how to opt into isolation meets #338 — outside tests still need the fixture to protect history, XDG directories and sudo (`brief.md:9–14`, `AGENTS.md:27–29`).
- [x] C4 fix verified: bundle test red pre-fix, green post-fix (pytest) unverifiable — no behavioral production change to revert (test-only or docs-only patch)
- [x] The child pytest example at `brief.md:18` would mask the defect. `tests/test_isolation.py:46` copies the suite’s `conftest.py` into the scratch directory, activating the very fixture that case (1) must omit. Point Do to the subprocess command at `brief.md:15` instead. Run it both without a conftest and with an unrelated local one as required by `brief.md:28–29`. Require successful import followed by the helper’s refusal so a collection error cannot pass.
- [x] Both refusal cases at `brief.md:7` start with an existing file. A guard that only prevents overwrites could pass while still creating a real startup file. Issue #338 says “The helper refuses to write” and `src/nl_shell/session.py:180` sources that file whenever present. Add a scratch run with no `.bashrc` and assert refusal and continued absence.
- [x] The promise that “Nothing in the test suite writes to a home directory the suite did not create” (`brief.md:9`) exceeds the explicit exclusions at `brief.md:14`. For example, `tests/test_session_terminal.py:790–800` runs `touch ~/bg.done` without calling either helper. Narrow the invariant to writes by `_write_bashrc` through both imports while the fixture is active and `HOME` matches its directory.
- [x] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C3 Change — Confirm prior work did not rule out the new shared helper. The path review covers merged and rejected work for the five existing files, but omits `tests/suite_home.py`, and the disposable history contains only the base snapshot (`brief.md:19`, `patch.diff:35–36`).
- [x] C3 Change — Confirm prior art for the new `tests/suite_home.py` path before sign-off. The brief records merged and closed work for the other five paths, but the disposable target has only one base commit and no PR history (`brief.md:19`, `patch.diff:48–53`).

## 7. Proven / not proven
- Proven by which oracle: gates overall = unverifiable (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 3 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
