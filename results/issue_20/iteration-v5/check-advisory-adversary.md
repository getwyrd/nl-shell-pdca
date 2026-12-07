# Adversarial review: issue 20 / filter-secrets-before-context (iteration 5)

I probed the patched tree at `$PDCA_TARGET` with `python3 -I probe.py target/src`, which calls `nl_shell.secret_filter.disclose` directly on synthetic canaries. Each case below returns the input unchanged. In `src/nl_shell/repl.py:337-342`, any text `disclose` returns unchanged goes straight into the backend request and the `:context` replay.

## Refutations

- NEEDS-HUMAN [impl] — **A non-CSI escape sequence placed directly before a key still leaks the whole credential.** `src/nl_shell/secret_filter.py:25` (`_CSI`) and `:163-165` only strip CSI sequences and lone control characters for the "projected" view. A 7-bit escape such as `ESC ( B`, `ESC 7`, `ESC M` or `ESC c` leaves its final byte (`B`, `7`, `M`, `c`) attached to the key. `_WORD` (`:26`) then reads `BTOKEN`, `7PASSWORD` or `cAPI_KEY`, which are not keys, so neither view produces a marker and `:173` returns the text verbatim. Concrete cases that pass through unchanged:
  - `disclose("\x1b(BTOKEN=canaryA")`
  - `disclose("\x1b(B\x1b[mPASSWORD=canaryB")`
  - `disclose("\x1b7PASSWORD=canaryC")`
  - `disclose("\x1bMTOKEN=canaryX")`
  - `disclose("\x1bcAPI_KEY=canaryE")`
  - `disclose("PASS\x1b(BWORD=canaryR")`

  `\x1b(B\x1b[m` is exactly what `tput sgr0` prints under xterm/xterm-256color terminfo, so `printf '%sPASSWORD=%s\n' "$(tput sgr0)" "$pw"` is ordinary CI or script output, not deliberate obfuscation. Round 3's C5 finding asked to "fail closed when an item has non-SGR controls next to a loosely matched key". This build narrowed that to CSI (ADR `0030:60` "CSI sequence borders or interrupts"), and the matrix (`tests/test_secret_filter.py:231-238`) only uses CSI. Fix: in the projected view, also remove complete escape sequences (`\x1b[ -/]*[0-~]`, plus OSC/DCS bodies), or fail closed whenever an ESC is immediately followed by text that ends in a covered key. Add `\x1b(B` and `\x1b7` cases to `test_omits_recognized_ambiguous_item`.

- NEEDS-HUMAN [impl] — **A key followed by a bracket or parenthesis is not recognized.** `src/nl_shell/secret_filter.py:27` (`_SEPARATOR = [^\w:=]*+[:=]`) stops at the first word character inside the bracket, so no marker is produced and the item is returned verbatim (`:211`, `changed` is False). Leaking cases: `disclose("TOKEN[0]=canaryG")` and `disclose("PASSWORD(prod)=canaryH")`. The brief says "A recognized indicator next to quotes, brackets, an assignment … still counts" and "Recognition cannot depend on whether the surrounding field parsed successfully". `TOKEN` is a whole-word covered name sitting next to a bracket, yet recognition here depends entirely on the separator parse. Fix: when a covered name is directly followed by `[` or `(`, treat it as a marker (or treat any covered word as a loose marker whenever a `:`/`=` appears later on the same line), which makes the item omitted.

- NEEDS-HUMAN [impl] — **An undocumented slash carve-out leaks option and `Bearer` credentials inside URLs and paths.** `src/nl_shell/secret_filter.py:68` and `:79` drop the marker whenever the preceding character is `/`. Leaking cases:
  - `disclose("see https://h/--api-key=canaryJ")`
  - `disclose("x /--token=canaryI")`
  - `disclose("url: https://h/Bearer canaryK")`

  ADR-0030 (`docs/design/adr/0030-secret-filtering.md:65-69`) only keeps *ordinary paths*, and says a path inside a covered credential value stays under the whole-value rule. It grants no exemption for a covered option or `Bearer` that comes after a `/` and carries a value. Fix: apply the `/` exemption only when no value follows, meaning no `=`/`:` after the option and no `_FOLLOWING_VALUE` after `Bearer` on the same path segment. Otherwise omit the item, and add these cases to the matrix.

- NEEDS-HUMAN [human] — **Hyphenated non-option key spellings are out of coverage by design.** At `src/nl_shell/secret_filter.py:49-56`, `_key` rejects every hyphenated word except option forms and the three headers. So `api-key: canaryT`, `client-secret=canaryU` and `my-password=canaryS` all pass through verbatim. The brief limits hyphenated equivalents to options, so this matches the brief rather than being a bug. But `api-key:` and `client-secret:` are common YAML and config spellings. A human should decide whether the indicator list in ADR-0030 should cover them, or whether the ADR should name them as residual risk.

## Attempted, could not refute

- **Evidence.** `gate-logs/C4-verify.log` shows the bundle test red pre-fix (86 of 88 failed) and green post-fix. The test drives the public `Repl` (`tests/test_secret_filter.py:25-62`): it monkeypatches `_state_items` and uses `RecordingStub`. It imports no new production symbol, so it exercises the real boundary at `repl.py:337-342` rather than a copy of it.
- **Clean-room retry.** The retry (`repl.py:362`) re-selects from the already-disclosed `items`, so it cannot restore a trusted credential. `_last_input` is set to the sent messages before each call (`:346`), so `:context` replay matches the latest request.
- **Regex performance.** The round-3 quadratic case is gone. 64 Ki hyphens, `--a`×21k, `-BEGIN A A …`, `TOKEN!!!…`, `Bearer `×9k and 5k partial fence lines each finish in ≤20 ms.
- **Other forms tried.** The following were all omitted or fully redacted, with no fragment surviving: SGR-split keys, CSI before or inside a key, NBSP separators, form feed, a multiword `Authorization` payload, `ESC =`, a quoted value followed by benign lines, and `ESC ( B` between key and separator.

<!-- pdca:leaf-complete -->
