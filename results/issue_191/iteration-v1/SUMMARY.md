# Result — issue 191 / ast-policy-gate-mixed-script

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: In the approved first slice, reject provably mixed-script literal words in model proposals using the word evidence already published by the pinned walker. Keep existing handling for typed input and for cases this slice cannot prove.
- Success criterion: In unmarked pytest, `tests/test_gate_words.py` calls public `gate.classify`. The seven supported tracker rows and the redirect-target and assignment-value controls below are rejected with a mixed-script reason, not just another reason or Decision C. Their typed equivalents gain no mixed-script verdict. All five ordinary allowance rows stay non-rejected at the class set by other stages. `cat "$HOME"` remains non-rejected and at least mutating with no mixed-script reason. The deferred line-continuation row remains rejected by the existing untrusted-parse rule. The updated guard in `tests/test_charsafety.py` checks that word policy uses no interpreter Unicode database.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Proposal-only policy on provable literal word evidence from the existing walker, gate composition, generated Script_Extensions data, `tests/test_gate_words.py` and the existing guards at `tests/test_charsafety.py`, plus matching scope in the draft `policy-gate/v1` and threat-model text. Out of scope: changes to typed policy, richer word lexing or a dependency bump, final policy for opaque expansions or mixed scripts across file separators, whole-script confusables, other gate stages, `gate-vectors.toml`, `tests/test_policy_gate.py`, and the differential parser tests owned by getwyrd/bashwalker#7. No shfmt requirement for this slice.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (12 of 110 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/policy-gate/v1.md scripts/gen_unicode_ta
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 29 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

# Check review — issue #191 / ast-policy-gate-mixed-script

**Task under review:** model proposals whose decoded literal words (command and argument words, redirect targets, assignment values) mix incompatible Unicode scripts within one dot- or slash-separated component (e.g. `сurl` with a Cyrillic с) should be rejected. The check uses committed Unicode 16.0 Script_Extensions tables. Typed input, compatible East-Asian and Latin mixes, opaque expansions and the deferred line-continuation row keep their existing behaviour.

**What I re-ran myself.** I built a scratch venv in my cwd with the pinned bashwalker 0.1.5. The local `/usr/share/unicode` holds UCD 16.0.0.
- **Patched tree** (`git apply --check -R patch.diff` confirms it equals base + patch): `tests/test_gate_words.py` and `tests/test_charsafety.py` give **110 passed, 0 skipped**. This includes `test_committed_tables_match_the_generator`, which ran against the real 16.0.0 files rather than being skipped. `tests/test_policy_gate.py` and `tests/test_gate*.py` give **217 passed**.
- **Production files reverted, tests kept:** **12 failed, 98 passed**. All nine supported rejection rows fail as ordinary `AssertionError`s showing `rejected=False` with no mixed-script reason.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief is falsifiable and its rows are binding: nine rejection rows, five allowance rows, the `"$HOME"` control and the row-7 continuation control. Prior art checked by path: `gh pr list --state all` shows only merged #158 and #203 touching the affected files, and no closed or rejected competing PR. Nothing is owed. |
| C2 Reproduction (red pre-fix) | PASS | Re-ran myself with the production change reverted: 12 of 110 fail. All nine supported rows (`tests/test_gate_words.py:13-33`) fail with `rejected=False` and no mixed-script reason, as the brief predicts. This matches `gate-logs/C4-verify.log`. |
| C3 Change | PASS | The diff touches exactly the in-scope files: `gate/words.py`, `gate/__init__.py:206-209`, the generator, the generated tables, both tests, spec §5 and the threat model. It leaves `gate-vectors.toml`, `tests/test_policy_gate.py`, the bashwalker pin and typed policy untouched. No scope creep to decide. |
| C4 Verification (red→green) | PASS | My independent re-run (green 110/110, red 12 failed) matches `gate-logs/C4-verify.log` ("12 of 110 failed" → 110 passed). The table reproducibility test also ran here against real UCD 16.0.0 and passed, so the committed `SCRIPT_SETS` match the generator's output. |
| C5 Causal adequacy | PASS | No capability probe or symptom guard. The previously no-op stub `src/nl_shell/gate/words.py` now does the work. It is called once per layer, for proposals only, after all other stages (`src/nl_shell/gate/__init__.py:206-209`). It goes through `tally.reject` → `raise_to("mutating")`, so it can only raise the class, never lower it. `test_mixed_script_rejection_does_not_lower_a_stricter_class` confirms `session-altering` is kept. |
| T1 Structure | PASS | No structure gate is configured. On my reading, the stub is replaced in place. `check` now takes the whole `ShellLayer` instead of one invocation, which fits the brief: redirect targets and assignment values live on the layer, not on invocations. The module docstrings are updated, and the generator and table follow the existing `format_ranges` and header conventions. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log`: security-relevant paths are touched and the threat model is updated. `.oss-scanner/threat_model.md:246-251` narrows the gap and spec `policy-gate/v1.md` §5 describes the literal-only rule. Wording precision is flagged under T5. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: 1447 passed, 1 skipped, exit 0. I re-ran the gate-related subset myself (217 passed). Rejection reasons still go through `escape()` (`src/nl_shell/gate/__init__.py:136-140`), and errors in `words.check` fall into Decision C (fail closed). |
| T4 Contribution | PASS | `gate-logs/host-docs.log`: docs immutability OK, 0 broken links, ADR index 0 problems. The `T4-contribution` row is `deferred` (N/A): `pr-description.md` has not been drafted yet, and the substantive audit re-runs at publish. Neither is a finding. |
| T5 Judgment | NEEDS-HUMAN | **Decide whether whitespace (and `_`/`-`) should separate components before release.** Components are split only on `/` and `.` (`src/nl_shell/gate/words.py:58-59`). As a result, proposals with ordinary bilingual quoted text are rejected. I observed this through public `gate.classify`: `echo 'Привет world'` and `git commit -m 'Привет world'` both give rejected with `mixed-script literal word: Привет world`. `cat my_файл` and `cat café-ру` are also rejected, so a Russian user's routine `git commit -m "Исправлен bug"` or `Отчёт_Q3.pdf` proposal is refused. This follows the letter of the approved slice but is not in its binding rows. Secondary: the threat-model line at `.oss-scanner/threat_model.md:246-248` reads as covering all literal words. It does not mention that `for … in сurl`, `case сurl` and `[[ сurl == x ]]` words are not checked (all observed non-rejected), so you may want that wording narrowed. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | **Decide whether the false-positive cost on multilingual proposals is acceptable for M0.** The check works on the approved cases: all nine binding rows are rejected only as proposals, and `iPhone用`, `2024年report`, `Документы`, `αρχείο.txt`, `日本語ファイル`, `Résumé.pdf` and `фото.JPG` pass. Look-alikes it still misses: `ｃurl`, `𝐜url`, `~/сurl`, `{сurl,b}` and `сurl*`, as documented. Rejection only blocks a model proposal; the user can still type the command. To check it yourself, run `python -c "from nl_shell import gate; print(gate.classify('echo \'Привет world\'', origin='proposal'))"` and similar commands from your own users' workflows. |
<!-- pdca:leaf-complete -->

### Advisory — adversary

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

### Advisory — security-review

# Advisory security review — issue 191 / ast-policy-gate-mixed-script

**Attacker-reachable inputs this diff touches:** the model's proposal text (threat model, untrusted input item 5, also carrying file names and other text-only-attacker content via items 1–2). This reaches the gate's new word policy as decoded literal words, readable redirect targets and assignment values (`src/nl_shell/gate/words.py:49-61`, called at `src/nl_shell/gate/__init__.py:206-209`). Build-time only: the UCD files that feed `scripts/gen_unicode_tables.py`.

**Verdict: no finding.** The patch makes the gate stricter, and only for proposals. It narrows the threat model's known gap "Look-alike letters can still pass the proposal gate" (`.oss-scanner/threat_model.md:246-251`) without opening a new path.

## What I checked

- **It can't lower a verdict or let a command run without a confirm.** `words.check` feeds only `_Tally.reject`, which sets `rejected=True` and *raises* the class to at least `mutating` (`src/nl_shell/gate/__init__.py:123-125`, `115-121`). `raise_to` never lowers the rank. The call is gated on `proposal` (`__init__.py:206`), so typed input gets no new verdict. The per-invocation `words.check` it replaces (`__init__.py:199-201`) was a no-op stub before, so nothing was removed. The check runs inside `classify`'s `try`, so any exception still becomes decision C (privileged, rejected) (`__init__.py:147-156`). No "What must hold" property is weakened.
- **Reason string, property (6).** The new reason embeds the attacker-controlled `word.text` (`words.py:60`). Every reason goes through `escape()` in `_Tally.result()` (`__init__.py:135-140`), which escapes controls, hidden characters and backslashes. Proposals with hidden characters are rejected earlier anyway (`__init__.py:168-172`). No raw control or hidden character reaches a reason. Length is bounded by the 8 KiB input cap (Rule 5).
- **Skipped redirect targets.** Targets with `readable` false are skipped (`words.py:53`), but `parse.judge` already rejects them as "target the parser could not read" (`src/nl_shell/gate/parse.py:180-182`). Skipping them loses no rejection.
- **Is the script logic correct?** I loaded `words.py` against the committed tables and ran `_mixed` directly (no bashwalker). It rejects Cyrillic/Latin (`сurl`, `ѕudo`, `sudо`, `Dокумент`), Cherokee/Latin (`Ꭺpple`, `ꮯurl`), Lisu/Latin (`ꓚurl`), Coptic/Latin (`ⲥurl`) and Cyrillic `ꙅudo`. It keeps `iPhone用`, `2024年report`, `Документы`, `αρχείο`, `日本語ファイル` and `ć` (combining mark, multi-script scx). As the updated threat model says, it passes same-script and Common look-alikes (`ｃurl`, `ⅽurl`, `ᴄurl`, `ꜱudo`, `𝐜url`). That is the documented known gap, so not a finding. The East-Asian group filter (`words.py:43`) requires every informative character to touch the same allowed group, so `ABCかな한` and `αー` correctly reject (also covered by `tests/test_gate_words.py:60-63`).
- **Do the tables match their source (supply chain)?** I regenerated `_unicode_tables.py` in memory from the local `/usr/share/unicode` (all five versioned headers say 16.0.0). The output is byte-identical to the committed file (62 821 bytes). There is no runtime UCD or `unicodedata` dependency, and the guard is extended at `tests/test_charsafety.py:222-227`. Neutral scripts (Zyyy/Zinh/Zzzz) are dropped at generation (`scripts/gen_unicode_tables.py:143-151`). So a Common/Inherited character can't force a false "mixed" verdict, and can't mask a real one either: neutral characters are `continue`d, not intersected.
- **Cost.** One linear pass with an `O(log n)` bisect per non-ASCII character, under the existing 8 KiB cap. Nothing grows out of proportion to the input.
- **Do the tests cover the attacker case?** Yes. `tests/test_gate_words.py` runs the hostile rows through public `gate.classify` as proposals: quote-split, backslash-split, redirect target and assignment value. It asserts proposal-only rejection, unchanged typed input, the no-lowering control (`:81-85`) and the non-exemption controls. C4 shows 12 of them red before the fix and green after.

## Non-blocking observation (not a finding)

- I couldn't confirm whether `layer.words` includes literal words in every nested position: second pipeline stage, `$( … )`, subshell, `for … in` list, `case` pattern, `[[ … ]]` operand. The pinned bashwalker 0.1.5 isn't installed in this sandbox, so I couldn't run the full classifier. The new tests only use top-level simple commands (`tests/test_gate_words.py:16-24`). A missed nested position falls under the documented known gap, which has no severity row. Under the current stubs, every such command is still at least `mutating` and needs a confirm. A one-line test such as `gate.classify("ls | сurl x", origin="proposal")` would settle it. This is optional; the brief's binding rows are met.

No NEEDS-HUMAN items.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — **Decide whether whitespace (and `_`/`-`) should separate components before release.** Components are split only on `/` and `.` (`src/nl_shell/gate/words.py:58-59`). As a result, proposals with ordinary bilingual quoted text are rejected. I observed this through public `gate.classify`: `echo 'Привет world'` and `git commit -m 'Привет world'` both give rejected with `mixed-script literal word: Привет world`. `cat my_файл` and `cat café-ру` are also rejected, so a Russian user's routine `git commit -m "Исправлен bug"` or `Отчёт_Q3.pdf` proposal is refused. This follows the letter of the approved slice but is not in its binding rows. Secondary: the threat-model line at `.oss-scanner/threat_model.md:246-248` reads as covering all literal words. It does not mention that `for … in сurl`, `case сurl` and `[[ сurl == x ]]` words are not checked (all observed non-rejected), so you may want that wording narrowed.
- [ ] Validation — fitness-to-purpose — **Decide whether the false-positive cost on multilingual proposals is acceptable for M0.** The check works on the approved cases: all nine binding rows are rejected only as proposals, and `iPhone用`, `2024年report`, `Документы`, `αρχείο.txt`, `日本語ファイル`, `Résumé.pdf` and `фото.JPG` pass. Look-alikes it still misses: `ｃurl`, `𝐜url`, `~/сurl`, `{сurl,b}` and `сurl*`, as documented. Rejection only blocks a model proposal; the user can still type the command. To check it yourself, run `python -c "from nl_shell import gate; print(gate.classify('echo \'Привет world\'', origin='proposal'))"` and similar commands from your own users' workflows.
- [ ] **Rejects ordinary multilingual text arguments, not just look-alike identifiers.** `src/nl_shell/gate/words.py:58-60` treats the whole decoded word as one component unless it contains `.` or `/`. So spaces, `-`, `_`, `,`, `:` and `(` inside a quoted argument do not separate parts. Proposals that this slice now rejects (I verified each through `gate.classify(..., origin="proposal")`):
- [ ] **The threat-model and spec coverage claims are wider than what the patch checks.** `.oss-scanner/threat_model.md` (patch hunk @243) says the policy "rejects incompatible scripts within decoded literal word components", with nonliteral words as the only exception. But some literal words in the source never reach `words.check` because the walker does not publish them in `layer.words` or `assignment.value` (`src/nl_shell/gate/words.py:51-55`). Verified non-rejected proposals:
- [ ] external dependency: loopback-tcp — the complete T3 suite needs permission to open a TCP listener on 127.0.0.1, which this sandbox denies even with the fix reverted
- [ ] **Row 7 (`с\⏎url x`) pushes word lexing into nl-shell, which ADR-0029 forbids.** The brief admits "the pinned walker currently splits the line-continuation example and labels it untrusted, so this row needs explicit coverage of the original logical word". The walker does not give the gate that word. The only ways to produce it are re-lexing raw source in nl-shell, or the raw-text splitting that the brief rejects under "Alternatives considered". ADR-0029 says "bashwalker owns … word lexing" and "We reject keeping a private copy of the walker in nl-shell" (`sources/design/adr/0029-bashwalker-for-the-gates-walk.md:36,48`). The brief also says "Any independently discovered walker defect belongs upstream". So this row's binding assertion either forces a hidden second change (a local lexer) or is a known upstream bashwalker defect that should be deferred. The row is already rejected today as `unparseable proposal: …` (`src/nl_shell/gate/__init__.py:177-179`). The planner should state which mechanism is allowed, or move the "mixed-script reason" for row 7 to an upstream bashwalker issue.
- [ ] **"Unresolved word is rejected" is a large behavior change that the thread does not clearly authorize, and its edges are not specified.** The issue says only "A word the parser cannot resolve statically is not a pass". In this gate "not a pass" could mean raise-to-`mutating` (confirm), which is how `_shell_rules` treats a non-literal command word at `__init__.py:255-256`. The brief upgrades it to `rejected`. As written, the brief does not say whether ordinary model proposals such as `cat "$f"`, `ls "$HOME"` or `cd "$(git rev-parse --show-toplevel)"` would now be refused outright, including all-ASCII words that contain an expansion. The success criterion tests one opaque expansion and nothing that is meant to still pass. The planner needs to (a) say whether an unresolved word whose known pieces are all one script (or all Common) is rejected or just not accepted, and (b) add a negative row for a common all-ASCII expansion with the verdict it expects. Without that, Check cannot tell an intended rejection from a regression.
- [ ] **The generator change breaks an out-of-scope test's skip guard (hidden second change).** Script_Extensions needs `Scripts.txt` and `ScriptExtensions.txt`. `tests/test_charsafety.py:253-264` (`ucd_skip_reason`) only checks that `DerivedCoreProperties.txt`, `PropList.txt` and `UnicodeData.txt` exist. If the new files are missing, `test_committed_tables_match_the_generator` (`:267-277`) fails with a FileNotFoundError instead of skipping. The generator's version pin (`VERSIONED`, `scripts/gen_unicode_tables.py:34,69-79`) also would not cover the new files, so a mismatched `ScriptExtensions.txt` could be used without detection. That contradicts the brief's own "pinned Unicode generation". The brief's scope does not list `tests/test_charsafety.py`, and the brief does not require `VERSIONED` to be extended. The planner should add both explicitly or forbid them.
- [ ] **The "no interpreter Unicode" requirement has no check behind it.** The Design says "Test and runtime read the vendored data without consulting interpreter Unicode properties". The success criterion has nothing that would catch `unicodedata` in `gate/words.py`. The existing guard, `tests/test_charsafety.py:222-227`, only scans `nl_shell.render`, `nl_shell.proposal` and `nl_shell._unicode_tables`. The planner should either add an assertion to `tests/test_gate_words.py` (for example a monkeypatched `unicodedata` disagreeing on a script, in the style of `:230-247`) or drop the claim.
- [ ] **"Do not limit coverage to a command head" has no test.** `words.check(invocation)` is called once per invocation (`__init__.py:194-202`). Words in redirect targets and assignment values live in `layer.redirects` and `layer.assignments`, and `layer.words` is separate (`gate/parse.py:199-209`). They are not obviously in `invocation.words`. All 14 rows are command or argument words. Either add rows such as `echo x >/tmp/сurl` and `X=сurl cmd`, or narrow the coverage claim, so Check can verify it. The brief should also say how `origin` reaches `words.check`: its current signature (`words.py:12`) takes no origin, and the brief only says "the necessary nl-shell gate composition".
- [ ] **One invariant citation is wrong, and the spec has no rule for this.** `.oss-scanner/threat_model.md:117-120` is "Privileged commands always need a confirm…" and says nothing about scripts. Only `:231-237` is relevant. Also, `sources/design/specs/policy-gate/v1.md` has no mixed-script or word-script rule at all (a grep for "mixed" or "script" in rule text finds nothing). So this new rejection rule would exist only in code, the threat model and this brief. The human should decide whether a `policy-gate/v1` amendment (ADR-0027 process) is a prerequisite or an explicit out-of-scope follow-up.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — **The threat-model and spec coverage claims are wider than what the patch checks.** `.oss-scanner/threat_model.md` (patch hunk @243) says the policy "rejects incompatible scripts within decoded literal word components", with nonliteral words as the only exception. But some literal words in the source never reach `words.check` because the walker does not publish them in `layer.words` or `assignment.value` (`src/nl_shell/gate/words.py:51-55`). Verified non-rejected proposals:. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-06

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
