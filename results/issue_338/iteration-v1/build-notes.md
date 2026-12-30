# Build notes — issue 338 / guard-bashrc-test-helper

## Change (base: `main` @ `2ea4d5e`)

| Base location | Change |
|---|---|
| `tests/test_session.py:134-137` | local `_write_bashrc` removed; imported from `suite_home` under the same name |
| `tests/test_session_terminal.py:163-165` | same |
| `tests/suite_home.py` (new) | the single helper, plus `active_home`, the home made for the running test |
| `tests/conftest.py:59` | after setting `HOME`, the fixture also sets `suite_home.active_home` |
| `tests/conftest.py:28` | `import suite_home` |
| `AGENTS.md:26` | new bullet after it: draft tests go under `tests/`, or load the suite's `conftest.py` |
| `tests/test_isolation.py:60` | 10 new test cases after it |

The helper writes only if `active_home` is set **and** `HOME` equals it. Otherwise it raises
`RuntimeError` before opening anything. `active_home` is set through the fixture's own
`monkeypatch`, so it is restored to `None` at teardown, and a nested in-process pytester run
puts the outer test's value back. The comparison is by exact string: another spelling of
the same directory is refused, which is the closed direction.

## Ruled out

- **State and helper in `conftest.py`.** A scratch directory with its own `conftest.py` makes
  `from conftest import ...` find that file. The import would fail, giving a collection
  error where the brief requires a failed call. Hence a separate module.
- **Comparing `HOME` with the `pwd` home.** It accepts any other directory, so criterion (2)
  fails (the brief says so too).
- **A guard in each copy.** Keeps the duplication the brief puts in scope.

## Red and green evidence (C4 cannot show it: test-only patch, exit 77)

`$PY` is the instance's `.venv-bashwalker-0.3.0/bin/python3`, the one the gates use. All
runs were from the worktree root, under `timeout`.

Red: whole patch reverted except the test file
(`git apply -R --exclude=tests/test_isolation.py patch.diff`), then
`$PY -m pytest -p no:cacheprovider -q --tb=line tests/test_isolation.py`:

```
tests/test_isolation.py:111: AssertionError: assert b'PS1=X\n' == b'original\n'
tests/test_isolation.py:111: AssertionError: assert b'PS1=X\n' == None
tests/test_isolation.py:126: Failed: DID NOT RAISE RuntimeError
FAILED ...::test_bashrc_helper_refuses_outside_the_suite[no-conftest-bashrc]
FAILED ...::test_bashrc_helper_refuses_outside_the_suite[no-conftest-no-bashrc]
FAILED ...::test_bashrc_helper_refuses_outside_the_suite[unrelated-conftest-bashrc]
FAILED ...::test_bashrc_helper_refuses_outside_the_suite[unrelated-conftest-no-bashrc]
FAILED ...::test_bashrc_helper_refuses_a_home_the_fixture_did_not_make[test_session-bashrc]
FAILED ...::test_bashrc_helper_refuses_a_home_the_fixture_did_not_make[test_session-no-bashrc]
FAILED ...::test_bashrc_helper_refuses_a_home_the_fixture_did_not_make[test_session_terminal-bashrc]
FAILED ...::test_bashrc_helper_refuses_a_home_the_fixture_did_not_make[test_session_terminal-no-bashrc]
8 failed, 14 passed in 20.25s
```

(Paths shortened and repeated lines dropped.) The two `writes_the_suite_home` cases are
green on both sides by design: criterion (3) is behaviour to keep.

Green: `$PY -m pytest -p no:cacheprovider -v tests/test_isolation.py` with the patch:
`22 passed in 20.52s`.

Also run by hand, each with a throwaway `HOME`:

- the brief's repro: `1 failed`, `RuntimeError: refusing to write .bashrc: HOME (...) is not
  the suite's temporary home`, and `.bashrc` still says `original`;
- the same scratch test with the suite's conftest loaded (`-p conftest`): `1 passed`, and
  the throwaway `.bashrc` still says `original`. So the second route in `AGENTS.md` works.

## Whole suite: not fully green in the builder's sandbox

`engine/scripts/run-suite.sh`: `5 failed, 8468 passed, 2 skipped`, so T3 reported FAIL here.
The five are in `test_teacher_client.py` (3) and `test_teacher_endpoint.py` (2). They fail
with `PermissionError: [Errno 1] Operation not permitted` when creating a socket, which this
sandbox blocks. With the patch reverted the same five fail in the same way
(`5 failed, 180 passed` over those two files), so the patch does not cause them. I could not
show them green; the T3 gate at Check, outside this sandbox, has to.

## Refuting the test

- **(a) Genuine red?** Yes. With the fix reverted, 8 cases fail, as above.
- **(b) Production path?** Yes. The code changed is the helper itself, reached through
  `test_session._write_bashrc` and `test_session_terminal._write_bashrc`; nothing is mocked.
- **(c) Fixture includes the fault?** Yes. The child pytest really runs without the suite's
  conftest, on a `HOME` the suite did not make. The red run shows that file overwritten.
  The child must report `2 failed` and exit code 1, so a collection error (exit 2) cannot pass.

## Other

- The four child runs add about 20 s to the suite, as the brief estimated.
- Threat model: no change, because only test code and `AGENTS.md` change.
- Commit hooks: the repo configures no formatter, only the secret guard. `gitleaks stdin`
  with the hook's flags was run on the patch and found nothing. The hook itself was not
  run, because nothing is committed here. No machine-local file is in the patch.
