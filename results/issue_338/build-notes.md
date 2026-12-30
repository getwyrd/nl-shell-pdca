# Build notes — issue 338 / guard-bashrc-test-helper (iteration 3)

Target: getwyrd/nl-shell @ `main` (`2ea4d5e`). Built from `brief.md` and its carry-forward
blocks only; I did not open `iteration-v1/` or `iteration-v2/`.

## The change

| Where (base line → patched line) | What |
|---|---|
| `tests/suite_home.py` (new, 61 lines) | The one `.bashrc` writer. `activate(home)` holds the fixture's directory open; `write_bashrc` refuses unless `HOME` is that directory. |
| `tests/conftest.py:28` → `:30`, `:59` → `:62` | The isolation fixture activates the writer right after it sets `HOME` and registers the deactivation. |
| `tests/test_session.py:134-137` → `:21` | Own copy deleted; `_write_bashrc` is now imported. |
| `tests/test_session_terminal.py:163-165` → `:29` | Same. |
| `tests/test_isolation.py:46` → `:53-54` | The pytester project also gets `suite_home.py`. |
| `tests/test_isolation.py` end of file → `:71` on | The new tests. |
| `AGENTS.md:26` → `:27-29` | One bullet: draft tests go under `tests/` or load the suite's `conftest.py`. |

All 24 calls are unchanged, because the name `_write_bashrc` stays in both modules.

## Why this shape

- **Positive check.** The writer asks "is `HOME` the directory the running fixture made?",
  not "is it the account's home?". With no active fixture the answer is no.
- **Own module, not `conftest.py`.** A scratch directory's own `conftest.py` wins
  `import conftest`, so a helper that imports from there would fail at import, not in the call.
- **The directory is held open.** On ext4, `rmtree` + `mkdir` gives the new directory the old
  inode number, so remembered numbers would accept a replacement. The mutant below shows it.
- **The write is relative to that descriptor**, so it cannot land outside the directory.
  `O_NOFOLLOW` refuses a symbolic link. A hard link is refused before truncating, so there is
  no `O_TRUNC`.

## Carry-forward items

- *Directory replaced / link redirects the write* (round 1): refused; tested for a link in
  place of the home, a recreated home, and a symbolic and a hard link at `.bashrc`.
- *Refusals must check an independent destination* (round 1): they check the outside
  directory by its own path, for the same bytes or absence. The recreated home has no second
  path; the test reads the new directory itself.
- *Colour breaks the child assertion* (round 1): the child is judged by its JUnit report
  (2 tests, 2 failures, 0 errors, 0 skipped), not by its text, and gets no `PYTEST_*`
  variables. Passes with `FORCE_COLOR=1 PY_COLORS=1`.
- *Pytester project not self-contained* (round 2): it now gets `suite_home.py`.
  `--runpytest=subprocess` passes, all 38 tests.

## Evidence

Runs used a throwaway `HOME`. Command, from the worktree root, with `$PY` the gates'
`.venv-bashwalker-0.3.0/bin/python3`:

    timeout 200 $PY -m pytest -p no:cacheprovider -q tests/test_isolation.py

**Red — original helper bodies** (`test_session.py` and `test_session_terminal.py` identical to
`2ea4d5e`, the rest of the patch in place):

    24 failed, 14 passed
      4  test_scratch_test_outside_the_suite_cannot_write_bashrc     (the scratch tests passed)
     12  test_bashrc_is_not_written_outside_the_fixture_home         DID NOT RAISE
      4  test_bashrc_is_not_written_into_a_recreated_home            DID NOT RAISE
      2  test_bashrc_hard_linked_to_an_outside_file_is_not_written   DID NOT RAISE
      2  test_bashrc_permission_ends_with_the_fixture                DID NOT RAISE

The 14 that pass are the 12 older tests and the 2 positive ones; the old helper also wrote
correctly inside the suite.

If you revert everything except `test_isolation.py`, you get 29 failures. The extra 5 are the
environment-marker tests, which fail only because `suite_home.py` is missing. They are not
evidence of the defect.

**Green — with the patch:** `38 passed`. Also 38 passed with `--runpytest=subprocess`, with
forced colour, and with the system Python (pytest 9.0.2).

**The brief's repro** on the patched tree: the scratch test fails with the refusal and the
throwaway `.bashrc` still reads `original`.

**Mutants** — each guard condition removed in turn, failures in `test_isolation.py`:

| Mutant | Failed |
|---|---|
| no active-fixture check | 4 |
| no directory comparison | 10 |
| no `O_NOFOLLOW` | 4 |
| no hard-link check | 2 |
| `O_TRUNC` on open | 2 |
| no truncate | 2 |
| deactivation restores nothing | 2 |
| inode numbers remembered, directory not held | 4 |
| fixture never activates | 4 |

**Whole suite** (`engine/scripts/run-suite.sh`): **not green in my sandbox** — 5 failed, 8484
passed, 2 skipped. The 5 are in `test_teacher_client.py` (3) and `test_teacher_endpoint.py`
(2). The sandbox forbids `AF_UNIX` sockets (`PermissionError: [Errno 1]`), and the same 5 fail
on an unpatched export of `2ea4d5e`. The T3 gate has to show the green suite.

## Refuting my own test

- **(a) Genuine red?** Yes: 24 failures with the original bodies restored, above.
- **(b) Production path?** Yes. The code under change is the test helper itself, and every new
  test calls it as `test_session._write_bashrc` or `test_session_terminal._write_bashrc`.
- **(c) Fixture includes the fault?** Yes. The child runs without the suite's `conftest.py`
  and with an unprotected `HOME`; if the suite's fixture were loaded, the scratch tests would
  pass and the counts would not match. The other tests really replace the directory or the file.

## For the human at sign-off

- C4 will report `PDCA-UNVERIFIABLE` (exit 77), as the brief says: only test files and
  `AGENTS.md` change. The red above is the evidence to judge.
- The brief's "about 5 seconds per child run" was not start-up. With `-c /dev/null`, pytest
  takes `/dev` as `confcutdir` and collects from every directory above the scratch one,
  including all of `/tmp`. The tests pass `--confcutdir`, which cuts a run to 0.12 s and keeps
  a stray `/tmp/conftest.py` out.
- The command in `AGENTS.md` was run on a scratch test outside the repository and on ones
  inside the worktree, with and without a `conftest.py` beside them: home, history, XDG and
  `sudo` were all isolated.

## Ruled out

- **Comparing with the account's home from `pwd`:** fails success criterion (2).
- **Guarding each copy in place:** leaves the duplication the brief wants gone.
- **A `yield` fixture with a context manager:** needs the early `return` for `sudo` tests
  turned into a branch, which re-indents 6 lines of `conftest.py`; `addfinalizer` adds one.

## Commit readiness

The target has no formatter or linter. Its hooks look for secrets and machine-local files:
`gitleaks stdin` found nothing in the six staged files, and none is machine-local. I used the
installed gitleaks 8.21.2; the hook pins v8.30.1. `git diff --check` and the repository's link
checker are clean.

Left behind: `.do-scratch/` in the worktree (untracked, not in the patch) and one small
directory, `tmp.WxaYrd1mos`, in the sandbox's temp directory.
