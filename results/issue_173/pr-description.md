## Summary

**User impact:** If your `~/.bashrc` turns off certain shell built-in commands
(with `enable -n`), nl-shell could look healthy while its tamper check was not
working. A command could then quietly change the shell, for example by defining
an alias, and a later command would run it.

With this change such a session refuses every command from the start, and the
reason it records says why.

Reported in [#173](https://github.com/getwyrd/nl-shell/issues/173).

## What to look at

**This changes behaviour for some setups.** A `~/.bashrc` that disables one of
the built-ins nl-shell relies on used to give a working session. Now you have to
remove that line and start again.

The rule covers all the built-ins nl-shell's hooks call, not only the ones they
use to read the shell's state. `eval`, `read`, `shift` and `:` are included.
Disabling the first three already affected the user's prompt hook, leftover
keyboard input or pipeline status. For `:` no harm was found; it is included so
that startup and later commands follow the same list.

To reproduce, put `enable -n compgen` in `~/.bashrc`, start a session, and run
`alias zz='touch MARK'; enable -n alias`, then `zz`. Before this change `MARK`
is created. After it, both commands are refused.

This change builds on #323 and #327, which touch the same file.

## Root cause

The `H` record detects tampering by differing from the baseline. A reading that
fails because its builtin is disabled fails identically in the baseline and in
every later snapshot, so `H` never changes. This holds even where the list of
disabled builtins is right: a command can enable `trap` or `bind`, use it and
disable it again, leaving the same list as before.

## Fix

- `Session._start_checks` gets a last branch that degrades the session and
  quotes each affected builtin. Being last, an earlier start check that also
  fails still supplies the reason (for example the `PS4` one with `eval`
  disabled).
- The new `_blind_builtins` checks results, not attempts. `B` (`enable -n`)
  names the disabled builtins; a line of any other shape means `enable` itself
  did not work. `F` must list `__nls_snap`, or `compgen` did not work. Only
  names in `HOOK_BUILTINS` count.
- The rcfile's code is unchanged.
- The PTY protocol spec, glossary, threat model, comments and the
  `Session.start` docstring now separate "starts degraded" from "starting fails
  and returns no session".

Not every case returns a degraded session. With `declare` disabled, starting
raises `SessionDegraded`; with `printf`, `set` or `builtin` disabled it raises
`SessionTimeout`, as before. `return` does the same only if a prompt hook of the
user's needs it, and otherwise the session starts degraded.

Not covered: traps and key bindings that `~/.bashrc` itself sets (#150),
including a trap that re-enables a disabled builtin while the first snapshot is
being taken, and a function named `builtin` (listed under Known gaps in the
threat model).

## Verification

Line numbers are for this change on top of #323 and #327. Run with bash 5.3.9.

- **Claim:** each of the eleven built-ins that used to start healthy (`:`,
  `alias`, `bind`, `compgen`, `enable`, `eval`, `jobs`, `read`, `shift`,
  `shopt`, `trap`) now gives a degraded session that names it and writes nothing
  to the terminal.
  **Checked:** `src/nl_shell/session.py:834-840` and `:1501-1515`.
  **Test:** `tests/test_session.py:1916`; fails pre-fix, passes post-fix.
- **Claim:** disabling the builtins that list disabled ones (`compgen` with
  `enable` or `alias`) is still caught.
  **Checked:** `src/nl_shell/session.py:1509-1515`.
  **Test:** `tests/test_session.py:1945`; fails pre-fix, passes post-fix.
- **Claim:** the `compgen`, `alias`, `trap` and `bind` attacks never create
  `MARK`.
  **Test:** `tests/test_session.py:1966`; fails pre-fix, passes post-fix.
- **Claim:** `declare`, `printf`, `return`, `set` and `builtin` never give a
  healthy session, and only the named exception is accepted for each.
  **Test:** `tests/test_session.py:1927`. Only the `return` case fails pre-fix;
  the other four already behaved this way.
- **Claim:** disabling `echo`, or defining a function or alias named `compgen`,
  still gives a healthy session.
  **Test:** `tests/test_session.py:1987`; passes before and after.
- **Whole suite and docs checks:** both pass with the change applied. With only
  the production code reverted, 18 of the 214 tests in `tests/test_session.py`
  fail.

Fixes #173
