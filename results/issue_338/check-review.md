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
