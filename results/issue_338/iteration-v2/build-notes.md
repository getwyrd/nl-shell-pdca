# Build notes — issue 338 / guard-bashrc-test-helper (iteration 2)

## Change (base: `main` @ `2ea4d5e`)

| Base location | Change |
|---|---|
| `tests/test_session.py:134-137` | local `_write_bashrc` removed; the shared helper is imported under the same name (after `:19`) |
| `tests/test_session_terminal.py:163-165` | same (import after `:27`) |
| `tests/suite_home.py` (new) | the single helper, and the descriptor of the home it may write into |
| `tests/conftest.py:55-58` | the home is now made by a new fixture, `temporary_home`, which also allows the helper to write there; `isolated_environment` takes `HOME` from it and is otherwise unchanged |
| `tests/conftest.py:28` | `import suite_home` |
| `AGENTS.md:26` | new bullet after it: draft tests go under `tests/`, or load the suite's `conftest.py` |
| `tests/test_isolation.py:60` | 24 new test cases after it (22 refusals, 2 writes) |

## What was wrong with iteration 1, and what replaces it

Iteration 1 compared `HOME` with a remembered path **string**, then opened by path. A string
does not say which directory the bytes reach.

| Carry-forward finding | Answer |
|---|---|
| C5: the fixture directory is replaced, or linked elsewhere | The fixture holds an open descriptor of the directory. The helper compares device and inode of `HOME` with it, and opens `.bashrc` relative to it. While the descriptor is open, the inode number cannot be reused, so "deleted and remade" is refused too. |
| C5: `.bashrc` itself is a link | The file is opened in mode `"x"` (create only). A symlink, a dangling symlink or a hard link gives `FileExistsError`. |
| T5: refusal tests must check an independent destination | New cases `directory-replaced`, `directory-linked`, `symlink`, `dangling-symlink`, `hard-link`. Each reads the other file under its own name, not through `HOME`. |
| `FORCE_COLOR` / `PY_COLORS` break `"2 failed in "` | The test no longer reads the terminal text; it reads the child's JUnit report. I chose this over `--color=no` because the same line also changes when pytest prints a warning count (`2 failed, 1 warning in`). |

**Behaviour change:** the helper used mode `"w"`, so a second call in one test overwrote the
file. Now it raises `FileExistsError`. No test does that: the 24 functions that call the
helper (21 and 3) each have one call, and every test starts with an empty home.

## Ruled out

- **Keep mode `"w"` semantics and check for links instead.** It needs `O_NOFOLLOW` without
  `O_TRUNC`, then `fstat` for a regular file with `st_nlink == 1`, then `ftruncate`: about 6
  lines and three conditions instead of one mode letter, for overwriting that no test uses.
- **Remember `(st_dev, st_ino)` without an open descriptor.** Saves the context manager, but
  an inode number can be reused after the directory is deleted.
- **State and helper in `conftest.py`.** A scratch directory with its own `conftest.py` would
  be imported instead: a collection error, where the brief requires a failed call.
- **Comparing with the `pwd` home.** Accepts any other directory, so criterion (2) fails.

## Red and green evidence (C4 cannot show it: test-only patch, exit 77)

`$PY` is the instance's `.venv-bashwalker-0.3.0/bin/python3`, the one the gates use. Every
run was from the worktree root, under `timeout`, with a throwaway `HOME`. Command:
`$PY -m pytest -p no:cacheprovider -q tests/test_isolation.py`

| Code under the new tests | Result |
|---|---|
| base, old helper bodies (**red**) | `22 failed, 14 passed` — all 22 refusal cases fail |
| iteration 1's guard | `14 failed, 22 passed` — every replaced, linked and link case fails |
| this patch (**green**) | `36 passed` |
| this patch, `FORCE_COLOR=1 PY_COLORS=1` | `36 passed` |
| this patch with `"x"` changed to `"w"` (`-k "link or writes"`) | `6 failed, 6 passed` — the 6 link cases fail |

Red messages on the base:

```
test_isolation.py:113: AssertionError: assert b'PS1=X\n' == b'original\n'   (child run, 2 cases)
test_isolation.py:113: AssertionError: assert b'PS1=X\n' == None            (child run, 2 cases)
test_isolation.py:142: Failed: DID NOT RAISE RuntimeError                   (12 cases)
test_isolation.py:159: Failed: DID NOT RAISE FileExistsError                (6 cases)
```

The two `writes_the_suite_home` cases are green on both sides by design: criterion (3) is
behaviour to keep.

Also run by hand, each with a throwaway `HOME`:

- the brief's repro: `1 failed`, `RuntimeError: refusing to write .bashrc: HOME (...) is not
  the suite's temporary home`; `.bashrc` still says `original`;
- the same scratch test with `-p conftest` (the second route in `AGENTS.md`): `1 passed`, and
  the caller's `.bashrc` still says `original`;
- a suite test followed by the scratch test in one run: the scratch call is refused;
- `HOME` unset, empty, or naming a directory that was deleted and remade: refused.

## Whole suite: not fully green in the builder's sandbox

`engine/scripts/run-suite.sh`: `5 failed, 8482 passed, 2 skipped`, so T3 reported FAIL here.
The five are in `test_teacher_client.py` (3) and `test_teacher_endpoint.py` (2). My sandbox
refuses to create a Unix socket (`PermissionError: [Errno 1] Operation not permitted`). On
the base without the patch the same five fail (`5 failed, 180 passed` in those two files), so
the patch does not cause them. I could not show them green; the T3 gate at Check has to.

After that run I reworded one comment in `tests/suite_home.py`. I then re-ran only
`test_isolation.py`, `test_session.py` and `test_session_terminal.py`: `411 passed`.

## Refuting the test

- **(a) Genuine red?** Yes. On the base, all 22 refusal cases fail, as above.
- **(b) Production path?** Yes. The code changed is the helper itself, reached through
  `test_session._write_bashrc` and `test_session_terminal._write_bashrc`; nothing is mocked.
- **(c) Fixture includes the fault?** Yes. The child pytest really runs without the suite's
  conftest, on a `HOME` the suite did not make. The in-suite cases really move the fixture's
  directory, or put a real link there. A collection error cannot pass: the test requires
  exit code 1 and a `<failure>` with the refusal message for both modules.

## Other

- The four child runs add about 20 s to the suite, as the brief estimated.
- Threat model: no change, because only test code and `AGENTS.md` change.
- Commit hooks: the repo configures no formatter, only the secret guard. `gitleaks stdin`
  with the hook's flags found nothing in the six files. The hook itself was not run, because
  nothing is committed here. No machine-local file is in the patch.
