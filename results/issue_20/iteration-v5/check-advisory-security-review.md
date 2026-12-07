# Advisory security review — issue 20 / filter-secrets-before-context

**Attacker-reachable inputs this diff touches:** command output and other `StateItem` text (threat model "Where untrusted input enters" items 1–3) on its way to the command model and `:context` replay. The new screen is `secret_filter.disclose()`, wired in at `src/nl_shell/repl.py:337-342`. Today the only producer is the trusted exit-status item (`repl.py:324-328`). The filter is a guard waiting for #11, so I treated arbitrary `StateItem` text as attacker-shaped or legitimate-tool-shaped output. Rated on the threat model's scale, where ADR-0030 covered-credential leaks are **Medium** (`.oss-scanner/threat_model.md:392-395`).

## Findings

- NEEDS-HUMAN [impl] — **Medium** — `src/nl_shell/secret_filter.py:25` (`_CSI`) and `:162-173` (the control-character branch). **Input and who controls it:** captured foreground output written by any program, including legitimate scripts that reset colors with `tput sgr0`. **What goes wrong:** the projection strips only CSI (`ESC [` / `0x9B`) sequences. Two- and three-byte ESC sequences are left in place: nF character-set selects like `ESC ( B`, Fp like `ESC 7`/DECSC, and Fs like `ESC M`/`ESC c`. When the escape is removed, its final byte stays behind. That byte is a word character, so it sticks to the key: `BTOKEN`, `7PASSWORD`, `MPASSWORD`. Then `_WORD` (`:26`) never matches a covered key in either `scan` or `projected`, there is no fence hint, and `:173` returns the item **verbatim**. The credential value then reaches the backend request and `:context` through `repl.py:341`. This is not deliberate obfuscation: `\x1b(B\x1b[m` is ncurses' `sgr0` for xterm/xterm-256color, so a line that starts right after a color reset is enough. It is the same failure class as the round-4 CSI finding, which was fixed for CSI only. ADR-0030 (new file, "Other controls can make a recognized item ambiguous. Omit those items…") and the brief's "color cannot hide a covered indicator" both say this case should fail closed. **Reproducer** (measured on the patched tree, `python3 -I`):
  - `disclose("\x1b(B\x1b[mTOKEN=canary_sgr0")` returns the input unchanged.
  - So do `disclose("\x1b[1m\x1b(B\x1b[mAWS_SECRET_ACCESS_KEY=canary")`, `"\x1b7PASSWORD=canary"`, `"\x1bMPASSWORD=canary"`, `"\x1b(0PASSWORD=canary"`, `"\x1b)0API_KEY=canary"`, `"\x1bcPASSWORD=canary"` and `"\x1b(BBearer canary"`.
  - For comparison, `"\x1b8GITHUB_TOKEN=canary"` and `"x\x1b(B PASSWORD=canary"` are omitted, because the leftover byte does not form a non-key word.

  **Test gap:** `tests/test_secret_filter.py:231-238` covers only CSI sequences. **Fix direction:** in the projection, also strip `ESC [ -/]* [0-~]` (nF/Fp/Fe/Fs) before re-scanning. Alternatively, fail closed whenever an item has an ESC next to a loosely matched `_NAMES`-style substring, not only a whole-word match. Add `\x1b(B\x1b[m`, `\x1b7` and `\x1bM` before a key to `test_omits_recognized_ambiguous_item`.

  I could not drive this end to end through `Repl.run()`: importing `nl_shell.repl` needs the `bashwalker` dependency, which is not installed in this sandbox. The function-level result carries over directly, because `repl.py:341` keeps any non-`None` return from `disclose()` as the item text.

## Checked, no finding

- **Round-4 carry-forward cases are fixed.** All of these now return `None` (omitted):
  - `"\x1b[0KTOKEN=…"`, `"\x1b[KPASSWORD=…"`, `"\x1b[1GPASSWORD=…"`, `"\x1b[?25lPASSWORD=…"`
  - `"PASSWORD\x1b[K=…"`, `"PASSWORD\x1b[2C=…"`, `"Bearer\x1b[K…"`
  - `"TOKEN\n=abc"`, `"Bearer\n…"`, `"token type: Bearer\n…"`
  - one-dash and no-dash PEM fences, and BEGIN/END fences wrapped between `PRIVATE` and `KEY`
- **The hyphen-run ReDoS is fixed.** `disclose("-"*65536)` now takes 5 ms (it took 33.7 s before). I also timed 64 Ki-code-point items in about 20 other shapes: `_`, `a-`, `--x`, repeated `Bearer `, `TOKEN=`, `PRIVATE KEY `, `BEGIN`/`-BEGIN `, CSI floods, all-newline input, and control-prefixed variants that force the `projected` branch. All took 40 ms or less.
- **Redaction matches the brief's matrix.** The cases below either redact the whole value with `<redacted>` and keep the label and neighbouring lines, or drop the whole item:
  - SGR inside a key or value
  - quoted keys and values
  - `Authorization` with Basic and Bearer; `Digest` is dropped
  - `X-API-Key`
  - multiword values, trailing `;`/`,`, `==`/`:=`, block scalars and continuations
  - NBSP, U+3000, U+2028/2029, NEL, VT/FF, ZWSP and soft hyphen
  - mismatched, orphaned and truncated fences
  - CRLF endings
  - two markers in one item
  - option forms; `/usr/bin/--password` is kept as an ordinary path
- **The REPL wiring preserves labels.** `repl.py:337-342` filters and replaces only `text`, before serialization and before `_last_input` is stored. Clean-room selection at `repl.py:363` subsets the already-disclosed `items`, so a retry cannot restore raw text or promote a label. `:context` replays `_last_input`. Neither redaction nor omission changes a label.
- **Spellings that pass unchanged are outside ADR-0030's coverage, so they are not findings:** `DB-PASSWORD=` (hyphen prefix), `GITHUB_TOKEN ghp_…` (space separator on a non-option key), full-width `ＰＡＳＳＷＯＲＤ`, `SECRET_KEY=`, `pass=`, and the `\x1b]\x07` (OSC) split inside a key. The last one is covered by "non-SGR obfuscation is not format coverage".
- **The threat-model edit is narrow.** `.oss-scanner/threat_model.md:392-395` keeps ADR-0025 source-exclusion failures at High and scopes the Medium row to content-filter misses. It moves no trust boundary.
- **Gates:** `gate-logs/C4-verify.log` shows the new suite red pre-fix (86/88) and green post-fix. T3 and host-docs passed.

<!-- pdca:leaf-complete -->
