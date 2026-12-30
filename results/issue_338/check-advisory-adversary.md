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
