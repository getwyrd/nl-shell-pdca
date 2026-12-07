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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (12 of 106 failed), green with it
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

**Task under review:** issue #191, first slice. Make model proposals reject literal words that mix incompatible scripts within one dot/slash component (e.g. `сurl`, `Dокумент.txt`), using the walker's decoded word evidence and generated Unicode 16.0 Script_Extensions tables. Typed input, nonliteral words and the deferred continuation row stay as they are.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | brief.md sets binding rows, controls, scope and falsifiability. Prior art is recorded by commit (4015958, 59ce736, e77b113; closed #227 touches only CI). The disposable target has one squashed base commit, so I could not re-check that history myself. |
| C2 Reproduction (red pre-fix) | PASS | Re-run by me: `git stash -u` in $PDCA_TARGET, new tests copied in, pytest gave 12 failed / 94 passed. All 11 rejection rows plus the no-lower test fail with ordinary assertion errors, not collection errors. This matches gate-logs/C4-verify.log. |
| C3 Change | PASS | The stub `src/nl_shell/gate/words.py:1-13` is replaced with a layer-level check. It is called once per proposal (`src/nl_shell/gate/__init__.py:194-197`), and the per-invocation stub call is removed. The generator, committed tables, guards, spec §5 and threat model are updated. Everything is inside the brief's Scope list. |
| C4 Verification (red→green) | PASS | Reproduced myself with pinned bashwalker 0.1.5 and tree-sitter in a scratch dir: green 106 passed, red 12 failed. `test_committed_tables_match_the_generator` actually ran against /usr/share/unicode 16.0.0, including Scripts, ScriptExtensions and PropertyValueAliases, and passed, so the committed table is reproducible. |
| C5 Causal adequacy | PASS | The tests assert the specific mixed-script reason, not just `rejected`. That reason is produced only by `words.check` (`words.py:66-72`), which runs only on proposals. There is no capability probe or runtime guard; the `word is None` skip is a data case, not a probe. A direct probe of `_incompatible` against the tables confirmed the Latin+CJK groups behave as UTS #39 Highly Restrictive: `aㄅ한` rejected, `a漢ㄅ` and `a漢한` allowed, Hira+Hang rejected. |
| T1 Structure | PASS | The policy stays in `gate/words.py` and reads only `_unicode_tables`; it adds no runtime `unicodedata` or UCD import (guard extended at `tests/test_charsafety.py:222-227`). The generator reuses `data_lines`/`check_version`, and the new inputs are added to `VERSIONED`. |
| T2 Shape | PASS | gate-logs/T2-threat-model.log: security paths touched, threat model updated. The new `.oss-scanner/threat_model.md:246-252` and spec §5 text now limit the claim to literal words the walker publishes, and say so. |
| T3 Runtime | PASS | gate-logs/T3-suite.log: 1443 passed, 1 skipped. I also ran the gate/policy/proposal/charsafety/render subset myself: 323 passed. |
| T4 Contribution | N/A | T4-contribution is `deferred`: pr-description.md has not been drafted yet, and the substantive audit re-runs at publish (gate-logs/T4-contribution.log). host-docs passed: docs immutability OK, 0 broken links, 29 ADRs with 0 problems (gate-logs/host-docs.log). |
| T5 Judgment | NEEDS-HUMAN | Decide whether these known literal-word gaps are acceptable for this slice or need follow-up issues. Each mixed-script proposal below stays non-rejected (`mutating`): `for f in сurl; do …`, `case x in сurl) …`, `[[ x == сurl ]]`, `a=(сurl b)`. The walker does not publish these words, and the docs now say so. A further case: `сurl=1 ls` is read by the walker as a prefix assignment, but I checked `bash -c 'сurl=1 true'` and bash runs `сurl=1` as a command (exit 127). That is a walker misread that leaves a mixed-script command word unchecked. Fixing these needs walker or lexing work, which the brief puts out of scope. Separately: Latin with Arabic-Indic digits (`ab١٢`) and Latin with an Arabic combining mark are rejected. That is correct under Script_Extensions, but it is a policy choice worth confirming. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether a proposal-only, literal-only, within-component check is enough to ship as #191's first slice. It catches all nine binding rows, keeps the five multilingual filename controls `mutating`, and never lowers another stage's class (`test_mixed_script_rejection_does_not_lower_the_class`). It does not catch mixes split only by a dot or slash (`с.url`, `с/url`), nonliteral words, confusables (`ｃurl`, `𝐜url`) or the unpublished words listed under T5. The draft spec §5 change also needs the human review that `policy-gate/v1.md:239-244` requires for stricter verdicts. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 191 / ast-policy-gate-mixed-script

I re-ran the evidence myself using the pinned `bashwalker==0.1.5` venv, with `PYTHONPATH=$PDCA_TARGET/src`:
- `tests/test_charsafety.py` and `tests/test_gate_words.py`: 106 passed.
- `gen_unicode_tables.generate(/usr/share/unicode, "16.0.0")` gives output byte-identical to the committed `src/nl_shell/_unicode_tables.py`, and all five input files have a 16.0.0 header.
- The C4 red leg (`gate-logs/C4-verify.log`) has 12 ordinary assertion failures, e.g. `Result(cls='mutating', reasons=('not allowlisted',), rejected=False)`. None are import or collection errors.
- The tests go through public `gate.classify`, so they exercise the production path. They are not a mirror of it.

## Refutation attempts

- NEEDS-HUMAN [human] — **Whitespace and ordinary punctuation inside a quoted argument do not split components, so normal multilingual prose in a proposal is rejected outright.**
  - Where: `src/nl_shell/gate/words.py:25` (`_SEPARATOR = [./]`) and `src/nl_shell/gate/words.py:67`, applied to every published literal word.
  - Verified rejected (`rejected=True`, mixed-script reason) as proposals:
    - `git commit -m "Fix опечатка in README"`
    - `echo "Привет, world"`
    - `grep -r "ошибка: file not found" .`
    - `echo 'Ελληνικά and English'`
    - `printf "%s\n" "Ü and Я"`
    - `cat Документы-v2`
  - Rejection is final: `src/nl_shell/confirm.py:87-88` prints "Command rejected." There is no confirm prompt.
  - This matches the letter of the brief and of `docs/design/specs/policy-gate/v1.md:136` ("dot/slash-delimited component"). But it applies a UTS #39 *identifier* check to free-text arguments. That is a fitness-to-purpose regression for Cyrillic and Greek users of an NL shell: commit messages, grep patterns and echo text are common model output.
  - No test covers a quoted message argument. The allowance rows are all filenames, so the reviewer and the C4 evidence could not see this.
  - A human needs to decide whether whitespace, other punctuation, or non-path argument positions should bound the comparison in this slice. That is a policy and scope choice, not a builder slip.

- **Not refuted — literal words the walker does not publish are still unchecked, and the docs now say so.**
  - Still non-rejected as proposals: `for f in сurl; do …`, `case x in сurl) …`, `[[ сurl == x ]]`, `arr=(сurl b)`, and a here-doc body.
  - Also non-rejected: `echo {сurl,b}`, `echo ~/сurl`, `cat сurl*`, `cat $'с'url`, `cat "$HOME/сurl"`. These are non-literal or expansion words, as `src/nl_shell/gate/words.py:64` intends.
  - The round-1 complaint was that the docs claimed more than this. That is fixed: the threat-model hunk and `v1.md:136-144` now limit the claim to words "published by the pinned walker" and exclude non-literal words. This is not new debt from this diff, and it sits with the deferred human findings.

- **Not refuted — nesting and composition.**
  - Words inside `bash -c '…'`, `eval '…'`, `$(…)`, `x=$(…)`, `(…)`, `{ …; }`, function bodies, pipelines, `time`/`!`, here-strings, `export`/`declare`/`local X=…` and `2>` targets are all caught.
  - The check runs once per layer (`src/nl_shell/gate/__init__.py:194-197`), only when `proposal` is true. It goes through `tally.verdict`, which only raises the class. `test_mixed_script_rejection_does_not_lower_the_class` shows `privileged` is kept.
  - Typed input gets no verdict from this stage.

- **Not refuted — script logic.**
  - `_incompatible` (`src/nl_shell/gate/words.py:39-51`) with the augmented groups handles every combination I tried correctly:
    - Allowed: Latn+Hani+Hira+Kana, Latn+Hani+Bopo, Latn+Hani+Hang.
    - Rejected: Latn+Bopo+Hang, Hang+Kana (`cat 한국어ファイル.txt`, which is correct under Highly Restrictive), and Latn+Cyrl.
  - U+30FC is resolved through Script_Extensions.
  - Unassigned code points (`Zzzz`) are treated as their own script. That is stricter, but `has_hidden` already rejects Cn earlier.

- **Minor, not a refutation — one guard cannot go red.** The `nl_shell.gate.words` entry added to the guard at `tests/test_charsafety.py:222-230` also passes on the pre-fix stub. It is a forward guard, not red→green evidence. The brief only asks for the guard to be extended, so this is acceptable.

Bottom line: I could not break the fix within the scope the brief defines. The one substantive issue is the free-text false-positive, which needs a human decision on policy scope.

<!-- pdca:leaf-complete -->

### Advisory — security-review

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

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Decide whether these known literal-word gaps are acceptable for this slice or need follow-up issues. Each mixed-script proposal below stays non-rejected (`mutating`): `for f in сurl; do …`, `case x in сurl) …`, `[[ x == сurl ]]`, `a=(сurl b)`. The walker does not publish these words, and the docs now say so. A further case: `сurl=1 ls` is read by the walker as a prefix assignment, but I checked `bash -c 'сurl=1 true'` and bash runs `сurl=1` as a command (exit 127). That is a walker misread that leaves a mixed-script command word unchecked. Fixing these needs walker or lexing work, which the brief puts out of scope. Separately: Latin with Arabic-Indic digits (`ab١٢`) and Latin with an Arabic combining mark are rejected. That is correct under Script_Extensions, but it is a policy choice worth confirming.
- [x] Validation — fitness-to-purpose — Decide whether a proposal-only, literal-only, within-component check is enough to ship as #191's first slice. It catches all nine binding rows, keeps the five multilingual filename controls `mutating`, and never lowers another stage's class (`test_mixed_script_rejection_does_not_lower_the_class`). It does not catch mixes split only by a dot or slash (`с.url`, `с/url`), nonliteral words, confusables (`ｃurl`, `𝐜url`) or the unpublished words listed under T5. The draft spec §5 change also needs the human review that `policy-gate/v1.md:239-244` requires for stricter verdicts.
- [x] **Whitespace and ordinary punctuation inside a quoted argument do not split components, so normal multilingual prose in a proposal is rejected outright.**
- [x] external dependency: ipv4-loopback-listener — the builder sandbox denies the existing reader test's TCP socket, so a green full-suite result could not be established here
- [x] **Row 7 (`с\⏎url x`) pushes word lexing into nl-shell, which ADR-0029 forbids.** The brief admits "the pinned walker currently splits the line-continuation example and labels it untrusted, so this row needs explicit coverage of the original logical word". The walker does not give the gate that word. The only ways to produce it are re-lexing raw source in nl-shell, or the raw-text splitting that the brief rejects under "Alternatives considered". ADR-0029 says "bashwalker owns … word lexing" and "We reject keeping a private copy of the walker in nl-shell" (`sources/design/adr/0029-bashwalker-for-the-gates-walk.md:36,48`). The brief also says "Any independently discovered walker defect belongs upstream". So this row's binding assertion either forces a hidden second change (a local lexer) or is a known upstream bashwalker defect that should be deferred. The row is already rejected today as `unparseable proposal: …` (`src/nl_shell/gate/__init__.py:177-179`). The planner should state which mechanism is allowed, or move the "mixed-script reason" for row 7 to an upstream bashwalker issue.
- [x] **"Unresolved word is rejected" is a large behavior change that the thread does not clearly authorize, and its edges are not specified.** The issue says only "A word the parser cannot resolve statically is not a pass". In this gate "not a pass" could mean raise-to-`mutating` (confirm), which is how `_shell_rules` treats a non-literal command word at `__init__.py:255-256`. The brief upgrades it to `rejected`. As written, the brief does not say whether ordinary model proposals such as `cat "$f"`, `ls "$HOME"` or `cd "$(git rev-parse --show-toplevel)"` would now be refused outright, including all-ASCII words that contain an expansion. The success criterion tests one opaque expansion and nothing that is meant to still pass. The planner needs to (a) say whether an unresolved word whose known pieces are all one script (or all Common) is rejected or just not accepted, and (b) add a negative row for a common all-ASCII expansion with the verdict it expects. Without that, Check cannot tell an intended rejection from a regression.
- [x] **The generator change breaks an out-of-scope test's skip guard (hidden second change).** Script_Extensions needs `Scripts.txt` and `ScriptExtensions.txt`. `tests/test_charsafety.py:253-264` (`ucd_skip_reason`) only checks that `DerivedCoreProperties.txt`, `PropList.txt` and `UnicodeData.txt` exist. If the new files are missing, `test_committed_tables_match_the_generator` (`:267-277`) fails with a FileNotFoundError instead of skipping. The generator's version pin (`VERSIONED`, `scripts/gen_unicode_tables.py:34,69-79`) also would not cover the new files, so a mismatched `ScriptExtensions.txt` could be used without detection. That contradicts the brief's own "pinned Unicode generation". The brief's scope does not list `tests/test_charsafety.py`, and the brief does not require `VERSIONED` to be extended. The planner should add both explicitly or forbid them.
- [x] **The "no interpreter Unicode" requirement has no check behind it.** The Design says "Test and runtime read the vendored data without consulting interpreter Unicode properties". The success criterion has nothing that would catch `unicodedata` in `gate/words.py`. The existing guard, `tests/test_charsafety.py:222-227`, only scans `nl_shell.render`, `nl_shell.proposal` and `nl_shell._unicode_tables`. The planner should either add an assertion to `tests/test_gate_words.py` (for example a monkeypatched `unicodedata` disagreeing on a script, in the style of `:230-247`) or drop the claim.
- [x] **"Do not limit coverage to a command head" has no test.** `words.check(invocation)` is called once per invocation (`__init__.py:194-202`). Words in redirect targets and assignment values live in `layer.redirects` and `layer.assignments`, and `layer.words` is separate (`gate/parse.py:199-209`). They are not obviously in `invocation.words`. All 14 rows are command or argument words. Either add rows such as `echo x >/tmp/сurl` and `X=сurl cmd`, or narrow the coverage claim, so Check can verify it. The brief should also say how `origin` reaches `words.check`: its current signature (`words.py:12`) takes no origin, and the brief only says "the necessary nl-shell gate composition".
- [x] **One invariant citation is wrong, and the spec has no rule for this.** `.oss-scanner/threat_model.md:117-120` is "Privileged commands always need a confirm…" and says nothing about scripts. Only `:231-237` is relevant. Also, `sources/design/specs/policy-gate/v1.md` has no mixed-script or word-script rule at all (a grep for "mixed" or "script" in rule text finds nothing). So this new rejection rule would exist only in code, the threat model and this brief. The human should decide whether a `policy-gate/v1` amendment (ADR-0027 process) is a prerequisite or an explicit out-of-scope follow-up.
- [x] T5 Judgment — **Decide whether whitespace (and `_`/`-`) should separate components before release.** Components are split only on `/` and `.` (`src/nl_shell/gate/words.py:58-59`). As a result, proposals with ordinary bilingual quoted text are rejected. I observed this through public `gate.classify`: `echo 'Привет world'` and `git commit -m 'Привет world'` both give rejected with `mixed-script literal word: Привет world`. `cat my_файл` and `cat café-ру` are also rejected, so a Russian user's routine `git commit -m "Исправлен bug"` or `Отчёт_Q3.pdf` proposal is refused. This follows the letter of the approved slice but is not in its binding rows. Secondary: the threat-model line at `.oss-scanner/threat_model.md:246-248` reads as covering all literal words. It does not mention that `for … in сurl`, `case сurl` and `[[ сurl == x ]]` words are not checked (all observed non-rejected), so you may want that wording narrowed.
- [x] **Rejects ordinary multilingual text arguments, not just look-alike identifiers.** `src/nl_shell/gate/words.py:58-60` treats the whole decoded word as one component unless it contains `.` or `/`. So spaces, `-`, `_`, `,`, `:` and `(` inside a quoted argument do not separate parts. Proposals that this slice now rejects (I verified each through `gate.classify(..., origin="proposal")`):
- [x] external dependency: loopback-tcp — the complete T3 suite needs permission to open a TCP listener on 127.0.0.1, which this sandbox denies even with the fix reverted

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-06

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (nl-shell #191 next slice): multilingual free text in a proposal is hard-rejected (`git commit -m "Fix опечатка in README"`, `echo "Привет, world"`) because components split only on `.`/`/`; decide on whitespace/punctuation separators and add binding negative rows.
- Follow-up (bashwalker upstream): `сurl=1 ls` is published as a prefix assignment, but bash runs `сurl=1` as the command word (exit 127), so the mixed-script command word goes unchecked.
- Follow-up (bashwalker upstream): literal words in `for … in`, `case` patterns, `[[ … ]]`, array assignments `a=(…)` and here-doc bodies are not published to the gate, so #191's word policy cannot see them.
