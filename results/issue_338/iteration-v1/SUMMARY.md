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

Issue #338 asks both session test helpers to refuse writes to `.bashrc` outside the temporary home created by the active pytest fixture.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The acceptance cases distinguish refusal at call time from import failure, require preservation of existing and absent files, and retain a permitted write (`brief.md:7–9`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed, 8 cases failed and 2 controls passed. All four scratch runs wrote `PS1=X` into throwaway homes and neither import refused a changed `HOME` (`tests/test_isolation.py:111`, `tests/test_isolation.py:126`). |
| C3 Change | NEEDS-HUMAN | Confirm prior work did not rule out the new shared helper. The path review covers merged and rejected work for the five existing files, but omits `tests/suite_home.py`, and the disposable history contains only the base snapshot (`brief.md:19`, `patch.diff:35–36`). |
| C4 Verification (red→green) | NEEDS-HUMAN | Decide whether to accept the independent 8 failures → 22 isolation tests passing after stash pop. The test-only gate exited 77 because it had no production change to revert (`brief.md:8`, `gate-logs/C4-verify.log:7–10`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Refuse writes when the fixture directory has been replaced or a link redirects the write. I reproduced both creation and overwrite outside the original directory with unchanged `HOME` (`tests/conftest.py:60–62`, `tests/suite_home.py:18–25`, `AGENTS.md:88–90`). |
| T1 Structure | PASS | Both existing imports reach one helper, so neither caller retains a separate unchecked writer. I observed the active home reset to `None` after fixture teardown (`tests/test_session.py:21`, `tests/test_session_terminal.py:29`, `tests/conftest.py:62`). |
| T2 Shape | PASS | The six paths are confined to tests and agent guidance, so no shipped threat-model surface changed (`AGENTS.md:27–28`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen run recorded 8,473 passes, 2 skips and 5 warnings. My full rerun stopped at collection because this host lacks `bashwalker` (`gate-logs/T3-suite.log:139–140`, `src/nl_shell/gate/rules.py:16`). |
| T4 Contribution | N/A | The PR description is drafted later and the contribution audit reruns at publish. I independently confirmed all six checker tests, immutability, 94 links and 30 ADRs passed (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Add refusal tests that check an independent destination for unchanged bytes or absence. Both positive tests stayed green after redirection because their assertion followed the same path as the writer (`tests/test_isolation.py:124–134`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether protecting this helper and warning draft-test authors is sufficient for #338 given that scratch tests outside the suite still lack history, XDG and sudo isolation (`brief.md:14`, `AGENTS.md:27–28`). |

### Evidence for the redirected writes

I ran the two positive cases with the real fixture and a pytest hook immediately before each test body. All destinations were disposable. I renamed the fixture home and created a different directory at its old path. Through `test_session`, an existing `original\n` became `PS1=X\n`. Through `test_session_terminal`, a missing file appeared with those bytes. Both cases passed. In a separate run, linking the home directory or just its `.bashrc` to a second throwaway location also overwrote the other file. The helper compares pathname strings before opening the file, so it cannot tell which directory receives the write (`tests/suite_home.py:18–24`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 338 / guard-bashrc-test-helper

The guard itself was not refuted. One new test is fragile and needs a small fix.

- NEEDS-HUMAN [impl] — `tests/test_isolation.py:115`: `assert "2 failed in " in result.stdout` breaks when the caller's environment forces colour. The child's environment (`tests/test_isolation.py:102`) drops only `PYTEST_ADDOPTS` and `PYTEST_PLUGINS`, so `FORCE_COLOR` and `PY_COLORS` reach the child pytest. It then puts escape codes between `2 failed` and ` in`. **Concrete case:** `FORCE_COLOR=1 python3 -m pytest tests/test_isolation.py` gives 4 failures, all four `test_bashrc_helper_refuses_outside_the_suite` cases, although the guard works; `PY_COLORS=1` fails the same four. The other 18 tests in the file pass with `FORCE_COLOR=1`, so this patch introduces the dependence on the host environment (rubric: "Tests that depend on the host"). Fix: add `"--color=no"` to the child command at `tests/test_isolation.py:106`. With that change, all 22 tests pass under `FORCE_COLOR=1`.

## Attempted to refute; could not

- **Red→green evidence** (C4 is `unverifiable`, so I ran it by hand with a throwaway `HOME`). With `conftest.py`, `test_session.py` and `test_session_terminal.py` from the base commit and the patched `tests/test_isolation.py`: 8 failed, 14 passed. With the patch: 22 passed. The 8 red tests are the refusal cases. The two `test_bashrc_helper_writes_the_suite_home` cases (`tests/test_isolation.py:132`) pass on both sides, as expected for a test that existing behaviour is kept.
- **Tests bypass the real helper.** They do not: they import `_write_bashrc` through both real test modules, now one shared function (`tests/test_session.py:21`, `tests/test_session_terminal.py:29`).
- **Scratch test in the same run as the suite.** With `tests/test_isolation.py` followed by a scratch test outside `tests/`, the scratch call was refused and nothing was written to the throwaway home. `active_home` does not stay set after the fixture ends (`tests/conftest.py:62`, `tests/suite_home.py:19`).
- **The advice in `AGENTS.md:27-28`.** Loading the suite's `conftest.py` with `-p conftest` for a scratch test outside `tests/` works: the helper writes to the fixture's home, not the caller's.
- **Other environment settings.** `CI=true`, `COLUMNS=20` and `PYTHONSAFEPATH=1` leave the child-process tests green.
- **Another unguarded copy.** A search of `tests/*.py` for a direct open or write of `.bashrc` finds only the guarded one at `tests/suite_home.py:24`.

## Limits

- I did not re-run the whole suite. For that I rely on `gate-logs/T3-suite.log` (8473 passed, 2 skipped).
- By mistake I first made my scratch copy in `$PDCA_TARGET/work`, and ran the first tests there. I then moved it to `work/` in my cwd. `git status` on the target now lists only the patch's own files.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: none.

no attacker-reachable input touched — checked `HOME` and `.bashrc` in `tests/suite_home.py:18-25`; the changed helper runs only in tests, and no product entry point calls it. No finding.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Confirm prior work did not rule out the new shared helper. The path review covers merged and rejected work for the five existing files, but omits `tests/suite_home.py`, and the disposable history contains only the base snapshot (`brief.md:19`, `patch.diff:35–36`).
- [ ] C4 Verification (red→green) — Decide whether to accept the independent 8 failures → 22 isolation tests passing after stash pop. The test-only gate exited 77 because it had no production change to revert (`brief.md:8`, `gate-logs/C4-verify.log:7–10`).
- [ ] C5 Causal adequacy — Refuse writes when the fixture directory has been replaced or a link redirects the write. I reproduced both creation and overwrite outside the original directory with unchanged `HOME` (`tests/conftest.py:60–62`, `tests/suite_home.py:18–25`, `AGENTS.md:88–90`).
- [ ] T5 Judgment — Add refusal tests that check an independent destination for unchanged bytes or absence. Both positive tests stayed green after redirection because their assertion followed the same path as the writer (`tests/test_isolation.py:124–134`).
- [ ] Validation — fitness-to-purpose — Decide whether protecting this helper and warning draft-test authors is sufficient for #338 given that scratch tests outside the suite still lack history, XDG and sudo isolation (`brief.md:14`, `AGENTS.md:27–28`).
- [ ] `tests/test_isolation.py:115`: `assert "2 failed in " in result.stdout` breaks when the caller's environment forces colour. The child's environment (`tests/test_isolation.py:102`) drops only `PYTEST_ADDOPTS` and `PYTEST_PLUGINS`, so `FORCE_COLOR` and `PY_COLORS` reach the child pytest. It then puts escape codes between `2 failed` and ` in`. **Concrete case:** `FORCE_COLOR=1 python3 -m pytest tests/test_isolation.py` gives 4 failures, all four `test_bashrc_helper_refuses_outside_the_suite` cases, although the guard works; `PY_COLORS=1` fails the same four. The other 18 tests in the file pass with `FORCE_COLOR=1`, so this patch introduces the dependence on the host environment (rubric: "Tests that depend on the host"). Fix: add `"--color=no"` to the child command at `tests/test_isolation.py:106`. With that change, all 22 tests pass under `FORCE_COLOR=1`.
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix (pytest) unverifiable — no behavioral production change to revert (test-only or docs-only patch)
- [ ] The child pytest example at `brief.md:18` would mask the defect. `tests/test_isolation.py:46` copies the suite’s `conftest.py` into the scratch directory, activating the very fixture that case (1) must omit. Point Do to the subprocess command at `brief.md:15` instead. Run it both without a conftest and with an unrelated local one as required by `brief.md:28–29`. Require successful import followed by the helper’s refusal so a collection error cannot pass.
- [ ] Both refusal cases at `brief.md:7` start with an existing file. A guard that only prevents overwrites could pass while still creating a real startup file. Issue #338 says “The helper refuses to write” and `src/nl_shell/session.py:180` sources that file whenever present. Add a scratch run with no `.bashrc` and assert refusal and continued absence.
- [ ] The promise that “Nothing in the test suite writes to a home directory the suite did not create” (`brief.md:9`) exceeds the explicit exclusions at `brief.md:14`. For example, `tests/test_session_terminal.py:790–800` runs `touch ~/bg.done` without calling either helper. Narrow the invariant to writes by `_write_bashrc` through both imports while the fixture is active and `HOME` matches its directory.

## 7. Proven / not proven
- Proven by which oracle: gates overall = unverifiable (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C4 Verification (red→green) — Decide whether to accept the independent 8 failures → 22 isolation tests passing after stash pop. The test-only gate exited 77 because it had no production change to revert (`brief.md:8`, `gate-logs/C4-verify.log:7–10`).; C5 Causal adequacy — Refuse writes when the fixture directory has been replaced or a link redirects the write. I reproduced both creation and overwrite outside the original directory with unchanged `HOME` (`tests/conftest.py:60–62`, `tests/suite_home.py:18–25`, `AGENTS.md:88–90`).; T5 Judgment — Add refusal tests that check an independent destination for unchanged bytes or absence. Both positive tests stayed green after redirection because their assertion followed the same path as the writer (`tests/test_isolation.py:124–134`).; `tests/test_isolation.py:115`: `assert "2 failed in " in result.stdout` breaks when the caller's environment forces colour. The child's environment (`tests/test_isolation.py:102`) drops only `PYTEST_ADDOPTS` and `PYTEST_PLUGINS`, so `FORCE_COLOR` and `PY_COLORS` reach the child pytest. It then puts escape codes between `2 failed` and ` in`. **Concrete case:** `FORCE_COLOR=1 python3 -m pytest tests/test_isolation.py` gives 4 failures, all four `test_bashrc_helper_refuses_outside_the_suite` cases, although the guard works; `PY_COLORS=1` fails the same four. The other 18 tests in the file pass with `FORCE_COLOR=1`, so this patch introduces the dependence on the host environment (rubric: "Tests that depend on the host"). Fix: add `"--color=no"` to the child command at `tests/test_isolation.py:106`. With that change, all 22 tests pass under `FORCE_COLOR=1`.. Deferred, not addressed here: 4 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 3 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
