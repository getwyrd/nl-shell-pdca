# Adversarial review (advisory): issue 165

**No findings. I tried to refute the evidence, the fix and the gate verdict, and could not.**

- **Red→green evidence: holds.** I re-ran the redirected-fd tests in a scratch copy. With the patch, 11 passed. With `src/nl_shell/session.py` and `src/nl_shell/render.py` reverted, 7 failed and 4 passed. The same seven cases fail in `gate-logs/C4-verify.log`: osc52, newline, tab, bidi, braille-blank, raw-byte and typed-escape. Each failure I could read is the test's own assertion on the raw reason, not an import or setup error. `plain` passes both ways, as a regression guard should.
- **Production path: exercised.** `tests/test_session.py:1154` drives a real bash through `Session` and reads the public `degraded_reason`, `reason` and `str(exception)`. Nothing is mocked. Its check for raw characters covers C0, DEL, C1 and surrogates separately from `render.is_hidden`, so it does not rely only on the code under test. It also requires the exact escaped name, so dropping a character would fail.
- **Character coverage: no gap found.** I ran every code point (U+0000 to U+10FFFF) through `render.escape(..., backslash=True, one_line=True)`, the call at `src/nl_shell/session.py:1359`. No output held a hidden character, LF or TAB, and no two inputs gave the same output.
- **Inputs the tests do not cover: all safe.** In real sessions I tried a hostile name on fd 1, a hostile directory name, a deleted target (`(deleted)` suffix), four combining marks in a row, CR with U+2028, raw `0x9b` next to encoded U+009B, and a pipe target. Each degraded with `outside-check`, with no hidden character, LF or TAB in the message.
- **Other callers: unchanged.** `one_line` defaults to `False` (`src/nl_shell/render.py:172`), so existing `escape` callers and `command_rows` keep LF and TAB as before. `gate-logs/T3-suite.log` shows the whole suite green (7797 passed, 2 skipped); I did not re-run it.
- **Docs: match the code.** The rule at `docs/design/specs/pty-protocol/v1.md:428-431` and the text at `.oss-scanner/threat_model.md:173-176` describe what the code does. The round 1 request for an architecture update is met at `docs/design/architecture/05-building-block-view.md:57`.

<!-- pdca:leaf-complete -->
