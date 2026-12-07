# Adversarial review — issue 191 / ast-policy-gate-mixed-script

**Evidence re-run.** I ran `tests/test_gate_words.py` and `tests/test_charsafety.py` against `$PDCA_TARGET/src`, using the pinned bashwalker venv. Result: 110 passed, 0 skipped. That includes `test_committed_tables_match_the_generator`, which ran against the local 16.0.0 UCD (`Scripts`, `ScriptExtensions` and `PropertyValueAliases` are present), so the committed `SCRIPT_SETS` match the generator. The C4 red leg (`gate-logs/C4-verify.log`) fails exactly the 12 new behavioural cases with ordinary assertion failures (`rejected=False`, no mixed-script reason). Every test goes through the public `gate.classify` (`tests/test_gate_words.py:28`), so the proof runs through the production path, not a copy of it. The allowance rows and the `$HOME` / line-continuation controls pass both before and after the fix, as the brief intends. I found no tautology and nothing mocked away. I could not refute the red→green evidence.

**Algorithm.** I tried to break `src/nl_shell/gate/words.py:32-46` with Hira+Hang, Han+Cyrillic, `а1b` (Cyrillic + digit + Latin), Arabic-Indic digits, `ﬁlé`, combining marks and `ー` (Hira/Kana scx). In every case the running intersection plus the East-Asian group filter gave the UTS #39 Highly Restrictive answer. The generator (`scripts/gen_unicode_tables.py:135-165`) handles Zyyy/Zinh/Zzzz as neutral and overrides Script with Script_Extensions correctly. I also checked nesting: `$(сurl x)`, subshells, `{ }`, function bodies, pipelines, `time`/`!`, `bash -c 'сurl x'`, `export`/`declare X=сurl`, `X+=`, `2>`/`&>`/`>>`/`<`/`<<<` targets. All of them reject. Typed input never gains the reason. `tally.reject` only raises (`src/nl_shell/gate/__init__.py:206-209`), so no verdict is lowered. Reasons go through `escape()`.

## Findings

- NEEDS-HUMAN [human] — **Rejects ordinary multilingual text arguments, not just look-alike identifiers.** `src/nl_shell/gate/words.py:58-60` treats the whole decoded word as one component unless it contains `.` or `/`. So spaces, `-`, `_`, `,`, `:` and `(` inside a quoted argument do not separate parts. Proposals that this slice now rejects (I verified each through `gate.classify(..., origin="proposal")`):
  - `git commit -m "Исправить README"`
  - `echo "Привет, world"`
  - `grep -r "TODO: перевести" .`
  - `mv отчёт-final.pdf x`
  - `cat Ελληνικά_notes.md`
  - `cat 'Документы (copy)'`

  Meanwhile `cat Ελληνικά.notes.md` and `ls "C:/Мои документы"` pass. UTS #39 mixed-script detection is an identifier check. Applying it to free-text arguments such as commit messages, grep patterns and echo strings goes against the brief's stated motivation ("Rejecting only non-ASCII input would also rule out accepted multilingual filenames"). It also makes the dot/slash exemption look arbitrary next to `-`, `_` and space. The brief only names dot/slash, so the patch follows the letter of it, and the tests do not include any spaced or `-`/`_`-joined control. The human needs to decide whether proposal-only rejection of mixed Cyrillic/Greek+Latin free text is acceptable for this slice. If it is, the decision should be written into `docs/design/specs/policy-gate/v1.md` §5, which currently only says "word component" and does not mention that this covers whole quoted strings.

- NEEDS-HUMAN [impl] — **The threat-model and spec coverage claims are wider than what the patch checks.** `.oss-scanner/threat_model.md` (patch hunk @243) says the policy "rejects incompatible scripts within decoded literal word components", with nonliteral words as the only exception. But some literal words in the source never reach `words.check` because the walker does not publish them in `layer.words` or `assignment.value` (`src/nl_shell/gate/words.py:51-55`). Verified non-rejected proposals:
  - `X=(сurl); ${X[0]} x` (array assignment element)
  - `select c in сurl; do :; done`
  - `case сurl in x) :;; esac`
  - `[[ сurl == x ]]`

  `X=(сurl); ${X[0]} x` is a concrete route that runs the look-alike command while the gate shows only `mutating`. These may be reasonably out of scope, since the walker does not expose them. Either cover array values if the walker exposes them, or list these positions (array elements, `for`/`select`/`case` words, `[[ ]]` operands) next to "nonliteral words" in both the threat model and the spec text.

- Not a defect, noted for the reviewer. Tilde and glob words such as `cat ~/Dокумент.txt` and `cat Dокумент*.txt` are not literal, so they pass. ANSI-C and locale quoting (`$'сurl'`, `$"сurl"`) also pass. This matches the brief's deferral of opaque expansions. But `~/…` is very common in model proposals, so in practice the protection is narrower than the nine binding rows suggest. Coverage can be stated as "the binding rows", not "literal path arguments in general".

- I tried to refute the reviewer/gate claims and could not. C4 PASS is real: I re-ran it, the red failures are causal, and the reproducibility test ran rather than skipped. T2 is justified because both the threat model and the spec were updated. The charsafety guard extension (`tests/test_charsafety.py:222-231`) does cover `nl_shell.gate.words` and `_unicode_tables`. It passes trivially before the fix (the stub imported nothing), but that is expected for a guard test.
<!-- pdca:leaf-complete -->
