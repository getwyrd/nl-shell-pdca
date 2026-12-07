## Summary
**User impact:** When the model suggests a command, it can use letters that look the same but come from a different alphabet. For example, `сurl example.com` starts with a Cyrillic "с", and `cat Dокумент.txt` mixes Latin and Cyrillic in one file name. These suggestions reached the confirm prompt like any other command, so the only defence was the user noticing the difference by eye.

This PR rejects model-suggested commands when a word mixes alphabets that are not normally written together. Commands the user types are unchanged, and ordinary multilingual names such as `iPhone用.txt`, `2024年report.txt` and `Документы` are still allowed.

Reported in [#191](https://github.com/getwyrd/nl-shell/issues/191).

## What to look at
- **The new check.** It looks at each word of a model suggestion as Bash will actually receive it, so quoting tricks such as `"с"url` or `с''url` don't hide the mix. It looks at the command and its arguments, redirect targets (`>/tmp/сurl`) and assigned values (`X=сurl`). A word is rejected only when its alphabets have no shared script and no allowed pairing. Latin may be combined with Japanese, Chinese or Korean.
- **The Unicode data.** Script information comes from Unicode 16.0 and is generated into the existing committed tables. Nothing is looked up from Python's built-in Unicode database at runtime.
- **The spec and threat model.** Both now describe exactly what this check covers and what it does not. The spec change adds a stricter verdict, so it needs the human review that the spec's versioning section asks for.
- **To try it:** `classify("сurl example.com", origin="proposal")` is now rejected with `proposal holds a mixed-script literal word component`. The same string with `origin="typed"` is not.

**Known limits of this first slice** (accepted at review; follow-ups to be filed):
- **Mixed-language free text is rejected too.** Whitespace inside a quoted argument does not split it into separate parts, so `git commit -m "Fix опечатка in README"` or `echo "Привет, world"` is rejected as a model suggestion. This is the main user-visible tradeoff. The next slice should decide whether whitespace and punctuation should split a word for this check.
- **Words the parser does not report.** Literal words in `for … in` lists, `case` patterns, `[[ … ]]`, array assignments `a=(…)` and here-doc bodies are not reported by the pinned bashwalker, so they are not checked. Also, `сurl=1 ls` is read as a prefix assignment, but Bash runs `сurl=1` as the command. These need bashwalker changes upstream.
- **Out of scope.** Words with expansions (`$x`, `{a,b}`, `~`, globs), mixes only across `.` or `/` (`с.url`), and same-alphabet look-alikes (`ｃurl`, `𝐜url`). The line-continuation case `с\⏎url` is still rejected, as before, by the existing unparseable-proposal rule. Logical-word evidence for it is tracked in [bashwalker #55](https://github.com/getwyrd/bashwalker/issues/55), and evidence across expansions in [bashwalker #56](https://github.com/getwyrd/bashwalker/issues/56).
- **Script data choices.** Under Unicode Script_Extensions, Latin with Arabic-Indic digits (`ab١٢`) or with an Arabic combining mark is also rejected.

## Root cause
The gate already had a slot for word-level checks, but it was a stub that always returned "no change" (`src/nl_shell/gate/words.py:1-13`). The character policy only rejected hidden characters (`src/nl_shell/gate/__init__.py:166-172`) and had no script data, so a mixed-script word passed every stage.

## Fix
- `src/nl_shell/gate/words.py`: replaces the stub with `check(layer)`. It reads the decoded text of each literal word, redirect target and assignment value the shell layer publishes (`src/nl_shell/gate/parse.py:160-185,200-229`). It splits that text on `.` and `/` only to bound the comparison, never to split shell words. Each character's Script_Extensions set is widened with the allowed Latin/CJK groups (Jpan, Hanb, Kore), and the sets are intersected. An empty intersection rejects the suggestion. Common and Inherited characters are neutral.
- `src/nl_shell/gate/__init__.py`: calls `words.check` once per command line, for proposals only, through the existing tally. The tally only raises the class or sets `rejected` (`src/nl_shell/gate/__init__.py:116-132`). The per-invocation stub call (`:199-202`) is removed; `sensitive.check` stays per invocation.
- `scripts/gen_unicode_tables.py` and `src/nl_shell/_unicode_tables.py`: adds a `SCRIPT_EXTENSIONS` range table generated from `Scripts.txt`, `ScriptExtensions.txt` and `PropertyValueAliases.txt` (Unicode 16.0.0). These files join the generator's version-checked inputs.
- `tests/test_charsafety.py`: the no-`unicodedata` guard (`:220-225`) now covers `nl_shell.gate.words`. The table reproducibility test (`:251-275`) skips with a clear reason when any pinned input file is missing, instead of failing.
- `docs/design/specs/policy-gate/v1.md` §5 (after `:135`) and `.oss-scanner/threat_model.md` (the "look-alike letters" known gap): narrowed to the exact coverage above.

## Verification
- **Claim:** Model suggestions with a mixed-script literal word are rejected with the mixed-script reason, and not just through another rule or the could-not-classify fallback. Typed equivalents are not.
  - **Checked:** all nine tracker and position rows, plus `cat сー.txt` (U+30FC resolved via Script_Extensions) and `cat aㄅ한.txt` (Latin + Bopomofo + Hangul shares no single group). `tests/test_gate_words.py:10-35` (new).
- **Claim:** Ordinary multilingual names stay at the class the other stages give (`mutating`), for both proposals and typed input.
  - **Checked:** `tests/test_gate_words.py:38-57` (new), which covers the five tracker allowance rows plus four Latin/CJK group combinations.
- **Claim:** The check never lowers another stage's verdict.
  - **Checked:** the tally on `main` only raises (`src/nl_shell/gate/__init__.py:116-132`). `test_mixed_script_rejection_does_not_lower_the_class` (`tests/test_gate_words.py:74-78`, new) keeps a `privileged` label at `privileged` while rejecting.
- **Claim:** Opaque expansions and the line-continuation case keep their current handling.
  - **Checked:** `cat "$HOME"` is not rejected and stays at least `mutating`. `с\⏎url x` is still rejected by the unparseable-proposal rule (`src/nl_shell/gate/__init__.py:175-181`). See `tests/test_gate_words.py:60-71` (new).
- **Claim:** No runtime use of the interpreter's Unicode database, and the committed table is reproducible.
  - **Checked:** the guard at `tests/test_charsafety.py:220-225` now includes `nl_shell.gate.words`. Regenerating from the Unicode 16.0.0 files gives a byte-identical `src/nl_shell/_unicode_tables.py` (`test_committed_tables_match_the_generator`).
- **Test:** `tests/test_gate_words.py`. With the production changes reverted and both test files kept, 12 of 106 tests in `tests/test_gate_words.py` and `tests/test_charsafety.py` fail with ordinary assertion errors, with no collection errors. With the fix, all 106 pass. The full suite passes: 1443 passed, 1 skipped.
- **Security read:** Rejection reasons are fixed text and never echo the input. Any exception in the check falls back to the gate's existing could-not-classify refusal (`src/nl_shell/gate/__init__.py:147-156`). The work is linear in the input size, which is already capped.

Fixes #191
