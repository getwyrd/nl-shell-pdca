## Summary
**User impact:** A developer or coding agent who wrote a quick throwaway test outside the test folder, reusing one of the project's test helpers, could have their real shell startup file (`~/.bashrc`) replaced, with no warning and no backup. This has happened.

This PR makes the helper write only into the temporary home that the test suite creates, and refuse everywhere else. Only test code and contributor guidance for agents change; nothing in the shipped program does.

Reported in [#338](https://github.com/getwyrd/nl-shell/issues/338).

## What to look at
- The new file `tests/suite_home.py` holds the check. It replaces the two copies of the helper, and existing calls to it are unchanged.
- To try it, run `python3 -m pytest tests/test_isolation.py`. The new tests include throwaway tests run outside the test folder against a stand-in home, and check that its startup file is left alone.
- **Limit:** only this one write is protected. A test outside the test folder still uses your real bash history, settings and data directories and `sudo`, unless it loads the suite's setup. `AGENTS.md` now gives the command for that.

## Root cause
`_write_bashrc`, copied in `tests/test_session.py` and `tests/test_session_terminal.py`, opened `$HOME/.bashrc` with mode `"w"` and never checked what `HOME` was. The `isolated_environment` fixture that redirects `HOME` lives in `tests/conftest.py`, so it does not load for a test outside `tests/` that imports the helper.

## Fix
- `tests/suite_home.py` is now the only `.bashrc` writer, and both session test modules import it as `_write_bashrc`.
- `isolated_environment` activates it for each test and deactivates it at teardown. With no active fixture, the writer raises `RuntimeError`.
- The writer holds the fixture's home directory open, requires `HOME` to be that same directory, and opens `.bashrc` relative to it. A changed `HOME`, or a home that was replaced by a link or recreated, is refused.
- A `.bashrc` that is a symbolic link, a hard link or not a regular file is refused. It is truncated only after those checks.
- The environment-marker tests copy `conftest.py` into a temporary project, so they now copy `suite_home.py` with it.
- `AGENTS.md` says to put draft tests under `tests/`, or to load `conftest.py` with `-p conftest`.

## Verification
- **Claim:** outside the suite, the helper fails in the call (not at import) and neither changes nor creates `.bashrc`, through either module.
  - **Checked:** `tests/test_isolation.py:82`: a child pytest run with a throwaway `HOME`, with and without an existing `.bashrc`, and with and without an unrelated local `conftest.py`.
- **Claim:** inside the suite, nothing is written outside the home the fixture made, and permission ends with the fixture.
  - **Checked:** `tests/suite_home.py:20-61`; `tests/test_isolation.py:142`, `:155`, `:166` and `:183`: another `HOME`, a replaced or recreated home, a linked `.bashrc`, and a write after deactivation.
- **Claim:** legitimate writes still work.
  - **Checked:** `tests/test_isolation.py:174`; `tests/test_session.py:21` and `tests/test_session_terminal.py:29` keep the old name.
- **Test:** `tests/test_isolation.py`. With the two original helpers restored and the rest of the patch in place, 24 tests fail and 14 pass; with the patch, all 38 pass, including with forced colour output and with `--runpytest=subprocess`.
- **Whole suite:** 8489 passed, 2 skipped.

Fixes #338
