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
