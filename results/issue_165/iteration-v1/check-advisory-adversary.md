# Adversarial review: issue 165

**Not refuted.** I attempted to refute the evidence, the fix and the verdict, and could not. There are no NEEDS-HUMAN findings.

## The evidence

- **Red→green reproduced.** I re-ran the fd tests in a scratch copy of the target. With `src/nl_shell/session.py` and `src/nl_shell/render.py` reverted, 7 tests fail; with the patch, all pass. This matches the 7 failures in `gate-logs/C4-verify.log`. The eighth case, `plain`, passes both ways, as it should: it is a no-regression check, not proof of the fix.
- **Production path.** `tests/test_session.py:1158` runs `exec 2>…` in a real bash session. It checks `degraded_reason`, `reason` and `str(exception)`, with nothing mocked.
- **Not a tautology.** The test uses `render.is_hidden`, but also has its own C0/DEL/C1/surrogate check and compares against hard-coded escaped names (`tests/test_session.py:1140-1165`). Silently dropping a character would fail it.

## The fix

- **Other hostile names, in a real session.** `src/nl_shell/session.py:1359` held for all of these:
  - C1 CSI (U+009B), DEL, CR and U+2028
  - four combining marks in a row
  - a name of 250 newlines
  - a name imitating the end of the message (`x)⏎(now y`); it stays on one line
  - a file deleted after the redirect, which the kernel reports with ` (deleted)` appended
- **Every code point.** I ran each one from U+0000 to U+10FFFF through `render.escape(..., backslash=True, one_line=True)` (`src/nl_shell/render.py:172`). No output held a hidden character, LF or TAB.
- **Other callers of `escape`.** `one_line` defaults to `False` (`src/nl_shell/render.py:172`, `:179`), so their output is unchanged. The T3 suite log is green; I did not re-run the full suite.

## The verdict

- **T2 is "unverifiable", not a defect.** The patch adds no input and moves no trust boundary. File names are already listed as untrusted, and "Output rendering is filtered everywhere" is already a must-hold property (`.oss-scanner/threat_model.md:69`, `:170`). I see no need for a threat-model edit; the gate leaves that decision to sign-off.
- **Other unescaped reasons are outside this diff.** The brief excludes the caller-supplied paths, such as `src/nl_shell/session.py:1395-1411`, so I do not raise them.

<!-- pdca:leaf-complete -->
