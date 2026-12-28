# Build notes: issue 165 (iteration 2)

Line numbers: "base" is `main` @ `91ff99f`; "new" is the patched tree.

## What changed since iteration 1

Iteration 1's code and test passed review, so they are unchanged. Its two build findings were
about missing docs. Both are now addressed:

- **T5, architecture update.** `docs/design/architecture/05-building-block-view.md:57`: the
  PTY session row now says it escapes an untrusted file name before the name goes into a
  degrade reason, and lists untrusted file names as safety-critical.
- **T2, single-line rule in the threat model.** `.oss-scanner/threat_model.md:172` (base),
  `:173-176` (new), under "Output rendering is filtered everywhere". I chose to document it:
  the policy described there leaves LF and TAB visible, and this reason is stricter. The text
  covers only this reason, because the brief leaves the others out of scope. Whether the
  wording belongs in the threat model is still the human's call.

I also changed the spec sentence to mention extra combining marks, which the code already
escaped.

## The change

- `src/nl_shell/session.py:1354-1361` (base), `:1358-1359` (new): `_fds_match` passes the
  `readlink` target through `render.escape(target, backslash=True, one_line=True)` before it
  goes into the reason. `degraded_reason`, `SessionDegraded.reason` and `str(exc)` all come
  from that one string. Import at new `:41`.
- `src/nl_shell/render.py:171-186` (base), `:172-187` (new): new keyword `one_line`, off by
  default, also escapes LF and TAB. Existing callers are unchanged. Docstring at new `:40`.
- `docs/design/specs/pty-protocol/v1.md:428` (base), `:428-431` (new): states the rule.
- `tests/test_session.py:1139-1165` (new): eight real-bash cases: the six in the brief, a
  typed `\x1b`, and `plain.log`.

## Choices

- `backslash=True`: a file named with the four typed characters `\x1b` would otherwise read
  the same as one holding a real ESC. The cost is that a backslash in a name shows doubled.
- The byte `0xff` shows as `\udcff`, the surrogate Python decodes it to. `\xff` would look
  like an escaped U+00FF.

## Ruled out

- `!r`: leaves U+2800 raw (stated in the brief).
- `render.escape` as it was: leaves LF and TAB raw.
- `.replace("\n", …).replace("\t", …)` after `escape` in `session.py`: it would avoid the 4
  changed code lines in `render.py`, but puts part of the character policy outside the module
  that says it lives "here and nowhere else".
- The gate's private escaper (`src/nl_shell/gate/__init__.py:85-97`): it does not limit runs
  of combining marks, and the session would import the gate package for it.

## Results

- **C4** (`engine/scripts/run-verify.sh`): PASS, exit 0. 7 of 185 fail without the fix, all
  185 pass with it.
- **T2** (`check-threat-model-touch.sh`): now exits 0; it was "unverifiable" in iteration 1.
- **T3** (`engine/scripts/run-suite.sh`): **red here**: 5 failed, 7792 passed, 2 skipped. The
  failures are 3 in `tests/test_teacher_client.py` and 2 in `tests/test_teacher_endpoint.py`,
  all `PermissionError: [Errno 1] Operation not permitted` from a socket. The same five fail
  with the patch reverted (7784 passed; the difference is the 8 new tests). The likely cause
  is that my sandbox blocks Unix sockets. Check's T3 has to confirm the suite is green.
- **Host docs**: its checks pass (immutability, checker tests, links, ADR index). I ran them
  one by one with the git index in `$TMPDIR`, not through the gate command itself.
- **Commit hooks**: the target configures no formatter. `gitleaks stdin` on the patch found
  no leaks and `git diff --check` is clean. I did not run the full pre-commit hook.

### Shared temp directory

`$TMPDIR` is `/tmp/claude-1000`, which other sessions use too. Another run wrote to the same
`t3.log` as mine, and I read its result (7805 passed) as my own. That made me revert the
patch for the baseline while my first T3 run was still going. I discarded that run; the T3
numbers above come from a rerun read straight from the pipe, with the tree checked against
`patch.diff` before and after. If another lane's `t3.log` or `c4.log` looks wrong, my runs
between 11:47 and 11:56 on 2026-12-28 may have overwritten it.

## Refuting the test

- **(a) Genuine red?** Yes. With the production hunks reverted, the seven non-plain cases
  fail, for example with raw `\x1b` and `\x07` in the reason. `plain` passes both ways, as
  intended: it guards against changing ordinary names.
- **(b) Production path?** Yes. A real `Session` runs `exec 2>…` in a real bash on a PTY, and
  the test reads the public `degraded_reason`, `reason` and `str(exception)`.
- **(c) Fixture includes the fault?** Yes. Bash creates the file with the hostile name, and
  nl-shell reads that name back from `/proc/<pid>/fd/2`.
