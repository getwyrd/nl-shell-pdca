# Build notes: issue 164 / altscreen-ignore-lone-9b (iteration 2)

Line numbers are from `main` @ `91ff99f`.

## What is new in this iteration

The carry-forward asked whether the threat model's alternate-screen claim needs the UTF-8
assumption. **Decision: yes.** The file says it "should describe what the code does today"
(`.oss-scanner/threat_model.md:7`), and this patch changes what can end up in a capture.

- `.oss-scanner/threat_model.md:503` (new bullet after it, in "Known gaps"): the assumption
  and both costs on a terminal that acts on a raw `0x9b`.
- `:531-532`: "alternate-screen output is not captured" now says for which terminal.
- `:65-68` (command output is untrusted) is unchanged. It stays true, and the new bullet
  points to it.

**For sign-off:** that section is titled "Known gaps: do not report these on their own". So
the bullet records the non-UTF-8 terminal case as an accepted gap, and later reviews will
not raise it. The brief already accepts both costs for the spec; accepting them here is
the human's call.

The code, spec, architecture and test changes are the previous attempt's, reapplied
unchanged. The carry-forward raised nothing against them. I did not open
`deferred-findings.json`, which is held for the human.

## Change

- `src/nl_shell/session_terminal.py:70-75`: the 8-bit CSI is now exactly `C2 9B` in both
  patterns. Before, the `C2` was optional (`\xc2?\x9b`), so a lone `0x9b` counted.
- `:62-69`: the comments state the UTF-8 assumption and the reason.
- `:79-111`, `:132-164`: `_c1_csi_at`, the `before` argument of `_held_tail` and
  `_AltScreen._before` are removed. They only decided whether a bare `0x9b` was text, and
  the patterns can no longer match one. `C2` is never a continuation byte, so `C2 9B` is
  U+009B whatever precedes it. Holding back a final `C2` covers a split `C2 | 9B`.
- `docs/design/specs/pty-protocol/v1.md:470-472` (§6.2): the new rule, the assumption and
  both costs.
- `docs/design/architecture/08-crosscutting-concepts.md:139-141` (§8.4): the assumption.
- `tests/test_session_terminal.py:187` with its `expected` text (`:204`), and `:226`: the
  two expectations the brief names. No other existing expectation changed. The comment at
  `:183-184` was reworded to match. Three new tests follow `:234`.

## Ruled out

- Making `_c1_csi_at` return False for a stray byte. The result is the same, but it keeps
  the 20-line function (`:79-98`) and the cross-read context, only to answer "is the
  previous byte C2?". The pattern says that directly.
- Leaving the threat model alone and arguing it here. These notes are withheld from the
  reviewer, and `:531` would still state the claim without its condition.

## Test runs

- C4 (`engine/scripts/run-verify.sh`, `PDCA_BUNDLE` set to the output directory): PASS. 50
  tests green with the fix; 17 of 50 fail with the production hunks reverted.
- T2 (`check-threat-model-touch.sh`): now reports the threat model as updated. It only checks
  that the file was touched, not that the text is right.
- T3 (`engine/scripts/run-suite.sh`): **red in the builder's sandbox**: 7805 passed, 2
  skipped, 5 failed. Three are in `test_teacher_client.py`, two in `test_teacher_endpoint.py`.
  The log shows `PermissionError` from creating a Unix socket, and a bare
  `socket.socket(AF_UNIX)` fails the same way here. Neither file mentions
  `session_terminal`. I could not show them green, so Check's own T3 run has to. I did not
  repeat the suite with the patch reverted in this iteration.
- Docs immutability, links and ADR index: OK. `gitleaks` over the patch: no leaks. The repo
  configures no formatter or linter hook. The pre-commit hook itself was not run, as nothing
  was committed.

## Refuting the test

- **(a) Genuine red? Yes.** The C4 red leg reverts the fix: 17 tests fail, with no import or
  collection errors. The `C2 9B` split tests pass on both sides by design; they guard
  against overreach. So do the `C3 9B`, `D1 9B` and `E2 80 9B` inputs, although the test
  that holds them goes red through its changed `:226` case.
- **(b) Production path? Yes.** The unit tests call the real `_AltScreen`. The extended
  `test_alternate_screen_is_mirrored_but_not_captured` runs a real bash session through
  `Session.run` and `Terminal`.
- **(c) Fixture includes the fault? Yes.** The inputs hold the raw lone `0x9b` after ASCII,
  `C3 A9`, `F5`, `C0`, nothing, and another `0x9b`, whole and byte by byte.

## Not tested

That a real terminal ignores a lone `0x9b`. The stand-in is a PTY pair with no terminal
emulator, so this rests on the brief's statement. To check by hand in a UTF-8 terminal:
`printf '\033[?1049h'; printf 'A\233?1049lSTILL-ALT'; sleep 2; printf '\033[?1049l'`.
The text should stay on the alternate screen for the 2 seconds.

## Side effect outside the output roots

The suite log went to `$TMPDIR/t3.log`. `$TMPDIR` is `/tmp/claude-1000`, shared with other
sessions, and a `t3.log` from 2026-12-25 was already there; it was overwritten and its
content is lost. `$TMPDIR/docs-index`, a scratch git index, was also left there.
