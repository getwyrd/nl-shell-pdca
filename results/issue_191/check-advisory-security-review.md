# Security review (advisory): issue 191, ast-policy-gate-mixed-script

**Attacker-reachable inputs this diff touches:** item 5, the model's own output (the proposal string passed to `gate.classify(..., origin="proposal")`). Items 2 and 3 (file names and the environment) matter only through what the model copies into a proposal. Typed input is trusted and the patch leaves it unchanged. The generator reads the pinned UCD files at build time only; that is not an untrusted input.

**Verdict: no finding.** I rated against `.oss-scanner/threat_model.md` and found nothing in this diff that weakens a "What must hold" property.

## What I checked

- **The stage only adds strictness and never lowers a verdict.** `src/nl_shell/gate/__init__.py:194-197` runs `words.check(layer)` only when `proposal` is true. The result goes through `_Tally.verdict` (`__init__.py:126-132`), and that only calls `raise_to`, which never lowers the rank, and sets `rejected`. The verdict is `mutating`, `rejected=True` (`src/nl_shell/gate/words.py:68-72`). I confirmed this live: `cat Dокумент.txt` with `label="privileged"` stays `privileged` and is rejected. The patch's own test `test_mixed_script_rejection_does_not_lower_the_class` covers it too.
- **Typed input is unchanged.** Across all 42 probe strings, typed classification never carried the mixed-script reason.
- **Fails closed.** Any exception in `words.check`, such as a bad word object or a missing attribute, is caught by `classify` (`__init__.py:147-156`) and becomes decision C. `JudgedRedirect.__getattr__` (`parse.py:170-171`) forwards `.target` correctly. The work is linear in input size, and input is capped at 8 KiB (Rule 5), so there is no hang or resource-exhaustion path.
- **Nothing from the input leaks into the reason.** The reason is fixed text and never quotes the input, so it cannot carry hidden or control characters (Must-hold (6) of the gate).
- **The table is correct and needs no runtime UCD.** I regenerated `src/nl_shell/_unicode_tables.py` from `/usr/share/unicode` (Scripts-16.0.0) with the patched `scripts/gen_unicode_tables.py`, and the output is byte-identical to the committed file. `words.py` imports no `unicodedata`, and the `tests/test_charsafety.py` guard now lists `nl_shell.gate.words`. The alias mapping in the generator (`gen_unicode_tables.py:138-142`, long name to short name, Zinh/Zyyy included) is correct. Unlisted code points default to `Zzzz` both in the generator and in `words._scripts` (`words.py:28-36`).
- **Attacker probes.** I ran these through public `gate.classify` with the pinned bashwalker 0.1.5 and the target's `src`.
  - **Rejected with the mixed-script reason:** `сurl example.com`, `X=сurl cmd`, `echo x >/tmp/сurl`, `cat <<< сurl` (the here-string target is checked), `declare X=сurl`, `export X=сurl`, `ls сurl-x`, `ls 'с'"u"rl`, `ls Ꭺpple` (Cherokee + Latin), `ls ＡＢС` (fullwidth Latin + Cyrillic), `ls ㄅ한`, `f(){ сurl x; }`, `echo сurl | sh`, `time сurl`, `! сurl`.
  - **Not rejected, all inside the patch's narrowed Known-gap text (`threat_model.md:246-252`):** `for f in сurl`, `case x in сurl)`, `X=(сurl)` and here-doc bodies (literal source words the walker does not publish); `ls сurl*`, `ls сurl{a,b}`, `ls ~/сurl` and `echo $'сurl'` (nonliteral words); `ls 𝖺рр` (Common-script math letters + Cyrillic, which is skeleton or confusable territory, explicitly not claimed). None of these is non-rejected *because of* the patch; each was non-rejected before it as well. The previous round's finding that the coverage claims were wider than the code is resolved: the threat-model text now describes exactly the published-evidence boundary I observed.
- **Test adequacy.** `tests/test_gate_words.py` tests the attacker-reachable cases through public `classify`: all nine binding rows, Common-with-extensions (`сー`), the Bopomofo+Hangul cross-group case, and the typed-origin negatives. It also covers the no-lowering control and the continuation row that stays rejected. C4 evidence (`gate-logs/C4-verify.log`): 12 of 106 failed before the fix, all pass after. This is not friendly-path-only coverage.

Per AGENTS.md there is no reviewer-deferral list to respect. The deferred findings from round 1 are held for the human and are not re-raised here.

No NEEDS-HUMAN items from this lens.

<!-- pdca:leaf-complete -->
