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

Issue #338 asks both session test helpers to refuse any `.bashrc` write outside the active fixture’s temporary home while preserving existing suite callers.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Both import paths must preserve existing bytes and leave missing files absent outside the fixture, while a valid fixture write must succeed (`brief.md:7–9`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed and the new tests retained, 22 failed and 14 passed. All four scratch cases found `PS1=X` in place of the original bytes or an absent file (`tests/test_isolation.py:87–113`). |
| C3 Change | NEEDS-HUMAN | Confirm prior art for the new `tests/suite_home.py` path before sign-off. The brief records merged and closed work for the other five paths, but the disposable target has only one base commit and no PR history (`brief.md:19`, `patch.diff:48–53`). |
| C4 Verification (red→green) | NEEDS-HUMAN | Decide whether to accept the independent 22 failures → 36 passes after stash pop as test-only evidence. The production-revert gate exited 77 because it had no production change to revert (`brief.md:8`, `gate-logs/C4-verify.log:7–10`). |
| C5 Causal adequacy | PASS | Both imports refused writes without fixture ownership. Replacing the home directory or redirecting the file through a symlink or hard link left the independent destination unchanged or absent (`tests/suite_home.py:31–51`, `tests/test_isolation.py:124–161`). |
| T1 Structure | PASS | Both session modules share one writer, so their refusal rules cannot drift. All 52 cases exercising existing callers passed locally (`tests/test_session.py:21`, `tests/test_session_terminal.py:29`). |
| T2 Shape | PASS | The six changed paths cover tests and agent guidance only. The threat-model gate found no security-relevant product path (`AGENTS.md:27–28`, `gate-logs/T2-threat-model.log:7–10`). |
| T3 Runtime | PASS | The frozen default suite recorded 8,487 passes, 2 skips and 5 warnings. Local full-suite collection stopped at the missing `bashwalker` dependency (`gate-logs/T3-suite.log:129–140`, `src/nl_shell/gate/rules.py:16`). |
| T4 Contribution | N/A | The PR description is drafted after Check and the required contribution audit runs at publish. The separate host docs checks passed on rerun (`gate-logs/T4-contribution.log:8–10`, `gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Make the pytester project self-contained. It copies only `conftest.py`, so all five environment-marker tests now fail before checking skip behavior in subprocess mode (`tests/test_isolation.py:48–63`, `tests/conftest.py:30`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether refusing even a second write to a regular fixture-owned `.bashrc` is acceptable. Current callers pass, but tests that need to replace their own setup file would get `FileExistsError` (`tests/suite_home.py:47–51`, `brief.md:14`). |

**T5 reproduction.** With a throwaway `HOME`, run `python3 -m pytest -q --runpytest=subprocess tests/test_isolation.py -k test_environment_markers_skip_unless_enabled` from the target root. All five cases passed on the unmodified base. On the patch, all five failed with `ModuleNotFoundError: No module named 'suite_home'` while loading the copied conftest. Adding `PYTHONPATH="$PWD/tests"` restored all five passes. Copy `suite_home.py` alongside the conftest in the pytester project so a fresh interpreter can load it without inheriting the parent’s imports.

**Other reruns.** All 36 isolation cases passed separately with default settings, `FORCE_COLOR=1` and `PY_COLORS=1`. The docs rerun passed six checker tests and immutability, with zero broken links across 94 links and zero problems across 30 ADRs.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 338, iteration 2

**Result: could not refute the fix.** No NEEDS-HUMAN findings. All runs were on scratch copies with a throwaway `HOME`.

## Evidence

- **Red→green reproduced independently.** I reversed the patch and kept only the new `tests/test_isolation.py`: 22 failed, 14 passed. The 22 are every refusal case (`tests/test_isolation.py:87`, `:127`, `:154`). On the patched tree all 36 pass. The two positive cases (`tests/test_isolation.py:165`) pass on both sides, as they should: they check that the old behaviour is kept, and they are not red evidence.
- **C4 is `unverifiable` for a structural reason, not a failure.** `gate-logs/C4-verify.log` says there is no production change to revert, as the brief predicted. The run above supplies the evidence that gate cannot. `gate-logs/T3-suite.log` shows the whole suite green (8487 passed, 2 skipped); I did not re-run the whole suite.
- **The tests reach the real helper.** Both test modules import the single `write_bashrc` (`tests/test_session.py:21`, `tests/test_session_terminal.py:29`), and the child run goes through those imports without the suite's `conftest.py`. The refusal tests check the bytes, or the absence, of an independent destination.

## Refutation attempts that failed

- **Dependence on the caller's environment (the iteration 1 finding).** With each of `FORCE_COLOR=1`, `PY_COLORS=1`, `PYTHONWARNINGS=error`, `PYTHONSAFEPATH=1` and `PYTHONOPTIMIZE=1`, all 36 tests pass. The verdict is now read from the JUnit report (`tests/test_isolation.py:108`), not from coloured text.
- **Redirected home (the iteration 1 finding).** A changed `HOME`, a replaced directory and a linked directory are refused by the identity check in `tests/suite_home.py:35`. A symlink, dangling symlink or hard link at `.bashrc` is refused by the exclusive create at `tests/suite_home.py:49`. All of these are red on the old code.
- **The advice in `AGENTS.md:27`.** A scratch test outside `tests/` that loads the suite's fixtures with `-p conftest` and `PYTHONPATH=src:tests` can use the helper, and it writes only into the fixture's home.
- **Import breakage from the new module.** `--import-mode=append` passes. `--import-mode=importlib` fails at `tests/conftest.py:30`, but `tests/test_isolation.py` already failed to import in that mode before the patch, and the project does not configure it. Not a finding.

## Note, no action needed

- `tests/suite_home.py:49`: the helper is now create-only. A test that calls `_write_bashrc` twice gets a bare `FileExistsError`, where the old helper overwrote the file. I confirmed this with a scratch test. No current caller is affected, since T3 is green, and the docstring says "Create". It is the cost of refusing links and it fails closed.

<!-- pdca:leaf-complete -->

### Advisory — security-review

none — no attacker-reachable input touched; the diff changes only test fixtures, test helpers, tests and agent guidance.

Checked the test helper's `HOME` and `.bashrc` handling: its open directory descriptor keeps the write in the suite's temporary home, and exclusive creation refuses an existing file or link. The patch's tests cover changed and replaced home paths, links, and calls outside the suite. No finding.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Confirm prior art for the new `tests/suite_home.py` path before sign-off. The brief records merged and closed work for the other five paths, but the disposable target has only one base commit and no PR history (`brief.md:19`, `patch.diff:48–53`).
- [ ] C4 Verification (red→green) — Decide whether to accept the independent 22 failures → 36 passes after stash pop as test-only evidence. The production-revert gate exited 77 because it had no production change to revert (`brief.md:8`, `gate-logs/C4-verify.log:7–10`).
- [ ] T5 Judgment — Make the pytester project self-contained. It copies only `conftest.py`, so all five environment-marker tests now fail before checking skip behavior in subprocess mode (`tests/test_isolation.py:48–63`, `tests/conftest.py:30`).
- [ ] Validation — fitness-to-purpose — Decide whether refusing even a second write to a regular fixture-owned `.bashrc` is acceptable. Current callers pass, but tests that need to replace their own setup file would get `FileExistsError` (`tests/suite_home.py:47–51`, `brief.md:14`).
- [ ] C4 fix verified: bundle test red pre-fix, green post-fix (pytest) unverifiable — no behavioral production change to revert (test-only or docs-only patch)
- [ ] The child pytest example at `brief.md:18` would mask the defect. `tests/test_isolation.py:46` copies the suite’s `conftest.py` into the scratch directory, activating the very fixture that case (1) must omit. Point Do to the subprocess command at `brief.md:15` instead. Run it both without a conftest and with an unrelated local one as required by `brief.md:28–29`. Require successful import followed by the helper’s refusal so a collection error cannot pass.
- [ ] Both refusal cases at `brief.md:7` start with an existing file. A guard that only prevents overwrites could pass while still creating a real startup file. Issue #338 says “The helper refuses to write” and `src/nl_shell/session.py:180` sources that file whenever present. Add a scratch run with no `.bashrc` and assert refusal and continued absence.
- [ ] The promise that “Nothing in the test suite writes to a home directory the suite did not create” (`brief.md:9`) exceeds the explicit exclusions at `brief.md:14`. For example, `tests/test_session_terminal.py:790–800` runs `touch ~/bg.done` without calling either helper. Narrow the invariant to writes by `_write_bashrc` through both imports while the fixture is active and `HOME` matches its directory.
- [ ] C3 Change — Confirm prior work did not rule out the new shared helper. The path review covers merged and rejected work for the five existing files, but omits `tests/suite_home.py`, and the disposable history contains only the base snapshot (`brief.md:19`, `patch.diff:35–36`).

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C4 Verification (red→green) — Decide whether to accept the independent 22 failures → 36 passes after stash pop as test-only evidence. The production-revert gate exited 77 because it had no production change to revert (`brief.md:8`, `gate-logs/C4-verify.log:7–10`).; T5 Judgment — Make the pytester project self-contained. It copies only `conftest.py`, so all five environment-marker tests now fail before checking skip behavior in subprocess mode (`tests/test_isolation.py:48–63`, `tests/conftest.py:30`).. Deferred, not addressed here: 4 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 3 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
