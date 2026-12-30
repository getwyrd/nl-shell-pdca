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
