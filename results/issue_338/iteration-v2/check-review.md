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
