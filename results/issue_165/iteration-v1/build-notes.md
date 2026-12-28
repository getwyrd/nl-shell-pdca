# Build notes: issue 165

Line numbers: "base" is `main` @ `91ff99f`; "new" is the patched tree.

## Change

- `src/nl_shell/session.py:1354-1361` (base), `:1358-1359` (new): `_fds_match` passes the
  `readlink` target through `render.escape(target, backslash=True, one_line=True)` before
  it goes into the reason. `degraded_reason`, `SessionDegraded.reason` and `str(exc)` all
  come from that one string. Import at new `:41`.
- `src/nl_shell/render.py:171-186` (base), `:172-189` (new): new keyword `one_line`, off by
  default, also escapes LF and TAB. Existing callers are unchanged. Docstring at new `:40`.
- `docs/design/specs/pty-protocol/v1.md:428` (base): one sentence stating the rule. This is
  the docs-currency part. The threat model already states the general rule.
- `tests/test_session.py` (new `:1139-1165`): eight real-bash cases: the six in the brief,
  a typed `\x1b`, and `plain.log`.

## Choices

- `backslash=True`: a file named with the four typed characters `\x1b` would otherwise read
  the same as one holding a real ESC. The cost is that a backslash in a name shows doubled.
- The byte `0xff` shows as `\udcff`, the surrogate Python decodes it to, not `\xff`.
  `\xff` would read the same as the real character U+00FF, if that were escaped.

## Ruled out

- `!r`: leaves U+2800 raw (stated in the brief).
- `render.escape` as it was: leaves LF and TAB raw.
- `escape(...).replace("\n", ...).replace("\t", ...)` in `session.py`: two fewer changed
  code lines in `render.py`, but it puts part of the character policy outside the module
  that says it lives "here and nowhere else".
- Reusing the gate's private escaper (`src/nl_shell/gate/__init__.py:88-97`): it does not
  limit runs of combining marks, and the session would import the gate package for it.

## Results

- C4 (`engine/scripts/run-verify.sh`, whole test file): PASS. 7 of 185 failed without the
  fix, all green with it. After that run I only removed an unused `tmp_path` parameter from
  the new test, then reran C4 on the new cases with the final patch: PASS.
- T3 (`engine/scripts/run-suite.sh`): **5 failed**, 7792 passed, 2 skipped. The failures are
  in `tests/test_teacher_client.py` (3) and `tests/test_teacher_endpoint.py` (2), with
  `PermissionError: [Errno 1] Operation not permitted`. The same five fail with the patch
  reverted. The likely cause is that the builder's sandbox blocks Unix sockets. I could not
  run T3 outside the sandbox, so Check's T3 run has to confirm it is green.
- Commit hooks: the target configures no formatter. `gitleaks stdin` on the patch found no
  leaks and `git diff --check` is clean. I did not run the full pre-commit hook.

## Refuting the test

- (a) Genuine red? Yes. With the production hunks reverted, the seven non-plain cases fail,
  for example with raw `\x1b` and `\x07` in the reason. `plain` passes both ways, as intended:
  it guards against changing ordinary names.
- (b) Production path? Yes. A real `Session` runs `exec 2>…` in a real bash on a PTY, and the
  test reads the public `degraded_reason`, `reason` and `str(exception)`.
- (c) Fixture includes the fault? Yes. Bash creates the file with the hostile name, and
  nl-shell reads that name back from `/proc/<pid>/fd/2`.
