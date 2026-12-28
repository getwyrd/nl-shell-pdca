# Build notes: issue 164 / altscreen-ignore-lone-9b

Line numbers are from `main` @ `91ff99f` unless marked "patched".

## Change

- `src/nl_shell/session_terminal.py:70-76`: the 8-bit CSI is now exactly `C2 9B` in both
  patterns. Before, the `C2` was optional (`\xc2?\x9b`), which let a lone `0x9b` count.
- `:62-69`: the comments now state the UTF-8 assumption and the reason.
- `:81-114`, `:134-164`: `_c1_csi_at`, the `before` argument of `_held_tail` and
  `_AltScreen._before` are removed. They only decided whether a bare `0x9b` was text. The
  patterns can no longer match a bare one, and `C2` is never a continuation byte, so
  `C2 9B` is U+009B whatever precedes it. A split `C2 | 9B` is covered by holding back `C2`.
- `docs/design/specs/pty-protocol/v1.md:470-472` (§6.2): new rule, the assumption, and both
  costs on a non-UTF-8 terminal.
- `docs/design/architecture/08-crosscutting-concepts.md:139-141` (§8.4): the assumption.
- `tests/test_session_terminal.py:187`, its `expected` text, and `:226`: the two
  expectations the brief names. No other existing expectation changed. The test comment
  above `:187` was reworded to match. Three new tests follow `:234`.

## Ruled out

Changing `_c1_csi_at` to return False for a stray byte. It gives the same result but keeps
about 25 lines of UTF-8 decoding and the cross-read context, whose only answer would be
"True if the previous byte is C2". The pattern says that directly.

## Test runs

- C4 (`engine/scripts/run-verify.sh`, with `PDCA_BUNDLE` set to the output directory): PASS.
  50 tests green with the fix; 17 of 50 failed with the production hunks reverted.
- T3 (`engine/scripts/run-suite.sh`): **red in the builder's sandbox**, 7805 passed, 2
  skipped, 5 failed. The 5 are 3 tests in `test_teacher_client.py` and 2 in
  `test_teacher_endpoint.py`. The same 5 fail with the patch reverted. The sandbox refuses
  `socket(AF_UNIX)` with EPERM; a bare `socket.socket(AF_UNIX)` fails there too. I could not
  show them green here, so Check's own T3 run has to.
- `gitleaks` over the patch: no leaks. The repo configures no formatter or linter hook. The
  pre-commit hook itself was not run, as nothing was committed.

## Refuting the test

- **(a) Genuine red? Yes.** With the fix reverted, 17 tests fail by assertion, with no import
  or collection errors: the leak returns `b"LEAK"`, and the unfinished inputs return only
  `b"A"`. The `C2 9B` split tests, and the `C3 9B` / `D1 9B` / `E2 80 9B` cases, pass on both
  sides by design; they guard against overreach.
- **(b) Production path? Yes.** The unit tests call the real `_AltScreen`. The extended
  `test_alternate_screen_is_mirrored_but_not_captured` runs a real bash session through
  `Session.run` and `Terminal`.
- **(c) Fixture includes the fault? Yes.** The inputs hold the raw lone `0x9b` after ASCII,
  `C3 A9`, `F5`, `C0`, nothing, and another `0x9b`, whole and byte by byte.

Not tested: that a real terminal ignores a lone `0x9b`. The stand-in is a PTY pair with no
terminal emulator, so this rests on the brief's statement. By hand, in a UTF-8 terminal:
`printf '\033[?1049h'; printf 'A\233?1049lSTILL-ALT'; sleep 2; printf '\033[?1049l'`.
The text should stay on the alternate screen for the 2 seconds.
