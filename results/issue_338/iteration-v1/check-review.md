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
