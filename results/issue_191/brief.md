# Design proposal — issue 191 / ast-policy-gate-mixed-script

- **Slug:** ast-policy-gate-mixed-script
- **Kind:** enhancement (design proposal)
- **Goal:** In the approved first slice, reject provably mixed-script literal words in model proposals using the word evidence already published by the pinned walker. Keep existing handling for typed input and for cases this slice cannot prove.
- **Success criterion:** In unmarked pytest, `tests/test_gate_words.py` calls public `gate.classify`. The seven supported tracker rows and the redirect-target and assignment-value controls below are rejected with a mixed-script reason, not just another reason or Decision C. Their typed equivalents gain no mixed-script verdict. All five ordinary allowance rows stay non-rejected at the class set by other stages. `cat "$HOME"` remains non-rejected and at least mutating with no mixed-script reason. The deferred line-continuation row remains rejected by the existing untrusted-parse rule. The updated guard in `tests/test_charsafety.py` checks that word policy uses no interpreter Unicode database.
- **Falsifiability:** C4 selects the two changed test files, keeps them on RED, and reverts the production gate, Unicode table and generator. At `262c116` using bashwalker 0.1.5 all nine supported proposal rejection rows are non-rejected and lack the criterion's reason, producing ordinary assertion failures. Run the public classifier with inert command strings and no new-module imports at collection. Tests of runtime policy use the committed tables, not installed UCD files. Run the existing table reproducibility test with the complete 16.0.0 files when generating the tables.
- **Invariant to restore:** Within the supported literal slice the gate uses the word Bash will receive, not the spelling on either side of quotes. Provably incompatible script combinations in that evidence reject only model proposals and never lower another stage's verdict. The absence of proof from this stage is not a classification of safety. Sources: #191 and its 2026-11-13 update, [UTS #39 §§5.1–5.2](https://www.unicode.org/reports/tr39/tr39-30.html#Detection_Mechanisms) (Unicode 16.0), and `.oss-scanner/threat_model.md:231-237`.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Milestone / ADRs:** M0 — REPL prototype. ADR-0013; parser ownership per ADR-0029.
- **Depends on:**
- **Conflicts with:** 18, 119, 13
- **Ordering note:** #196 and #245 have landed. No in-batch functional prerequisite. #13, #18 and #119 update the same threat-model file, so keep conflicts with them. The upstream walker issues below concern only the deferred scope, not this first slice.
- **Repro instruction:** Classify the seven supported tracker rows and the two literal position controls below as proposals at `262c116`. All nine are non-rejected. Compare `rejected` and `reasons` separately. No proposal is executed.
- **Scope:** Proposal-only policy on provable literal word evidence from the existing walker, gate composition, generated Script_Extensions data, `tests/test_gate_words.py` and the existing guards at `tests/test_charsafety.py`, plus matching scope in the draft `policy-gate/v1` and threat-model text. Out of scope: changes to typed policy, richer word lexing or a dependency bump, final policy for opaque expansions or mixed scripts across file separators, whole-script confusables, other gate stages, `gate-vectors.toml`, `tests/test_policy_gate.py`, and the differential parser tests owned by getwyrd/bashwalker#7. No shfmt requirement for this slice.
- **Difficulty:** medium
- **External dependencies:** `unicode-data` (16.0.0, build-time generation only). The already-pinned bashwalker and tree-sitter dependencies are in the base test environment.
- **Test file:** tests/test_gate_words.py
- **Citations expected:** At `262c116`, cite the stub `src/nl_shell/gate/words.py:1-13`, the proposal origin and tally/escaping peers in `src/nl_shell/gate/__init__.py:127-140,147-202`, and the whole-layer facts in `src/nl_shell/gate/parse.py:199-229`. Redirect destination evidence is separate from `layer.words`; assignments expose a value word. Mirror pinning and runtime import in `scripts/gen_unicode_tables.py:33-34,59-79,127-164`, `src/nl_shell/_unicode_tables.py:3-9` and `src/nl_shell/render.py:48`. Extend the guards in `tests/test_charsafety.py:222-227,253-277`. See ADR-0029:31–49 for the parser boundary and `docs/design/specs/policy-gate/v1.md:239-244` for review of stricter verdicts.
- **Prior-art check (triage cycles):** Merged path history through `262c116`: `4015958` shipped character safety without script properties, `59ce736` adds the shell layer and word-policy stub, and `e77b113` pins and uses bashwalker 0.1.5. #144's hand-written splitter was abandoned. Rechecked the GitHub all-state PR file list: the only unmerged PR, closed #227, changes only `.github/workflows/require-linked-issue.yml`.
- **Disposition hint:** new-feature

## Motivation

The hidden-character policy is not script policy. The shell layer already has a word-policy slot, but the shipped stub leaves look-alike command and path words to unrelated gate stages.

## Design

Use only already-decoded literal word evidence. Include literal command and argument words, redirect targets and assignment values. Use the same proposal origin the gate uses for hidden-character and untrusted-parse decisions. Judge compatibility using Unicode 16.0 Script_Extensions with Script fallback, treating uninformative Common/Inherited as neutral. Preserve single-script text and the Latin plus Japanese, Han/Bopomofo or Korean combinations in the script component of UTS #39 Highly Restrictive. This is not the general UTS #39 identifier profile.

For the first slice, require incompatibility within an already-decoded component of a literal word: do not infer incompatibility solely across literal dot/slash separators. This leaves cross-component filename policy deferred without exempting `Dокумент` or `сurl` within a component. Dot/slash are not new shell-word boundaries. Do not re-lex raw source, interpret opaque expansions, promote an unresolved word to read-only, or remove any existing refusal. Keep parse budgets and reason escaping.

Generate and commit the script tables alongside the current character-safety data. Add `Scripts.txt` and `ScriptExtensions.txt` to the required inputs and to the generator's header-version check. The table reproducibility test must skip clearly if the complete pinned input set is unavailable. Extend the existing no-`unicodedata` source guard to the word-policy modules. Do not add a runtime UCD dependency.

Binding rejection rows (tracker rows 1–6 and 14, followed by two position controls):

~~~text
сurl example.com
ls /tmp/сurl
cat Dокумент.txt
"с"url x
с''url x
с\url x
ls /tmp/с""url
echo x >/tmp/сurl
X=сurl cmd
~~~

Keep `cat iPhone用.txt`, `cat 2024年report.txt`, `ls Документы`, `cat αρχείο.txt` and `cat 日本語ファイル.txt` ordinary for proposals and typed input. The Greek stem plus Latin suffix is a compatibility control for the bounded first slice, not evidence that the whole word is single-script. Compare with current `mutating` results and verify this stage does not overwrite other stages' verdicts. For the existing-rule control use tracker row 7, `с\⏎url x`, where ⏎ denotes the actual newline after the backslash.

## Alternatives considered

Raw-text punctuation splitting can lose Bash word boundaries. Rejecting only non-ASCII input would also rule out accepted multilingual filenames. Evaluating expansions would execute or depend on shell state, which is outside classification.

## Impact & compatibility

Only model proposals gain new rejection reasons. Describe the literal-only policy in draft `policy-gate/v1` §5 for human review and narrow the threat-model gap to the cases still uncovered. Do not claim coverage of nonliteral words, cross-component script combinations or whole-script confusables. Hidden-character handling and safe reason rendering remain separate.

## Open questions

The maintainer approved a smaller first slice. Tracker row 7 needs logical-word evidence across a physical continuation, tracked in [bashwalker #55](https://github.com/getwyrd/bashwalker/issues/55). Rows 8–13 need literal fragments across expansions, tracked in [bashwalker #56](https://github.com/getwyrd/bashwalker/issues/56). Neither issue is a dependency of this slice. A later exact pin bump needs the old/new verdict comparison required by ADR-0029. Choosing when opaque words should get a stronger verdict and when mixed scripts across filename components should count is downstream policy, not bashwalker work.

## STOP discipline

Draft only until human Check sign-off.

Plan-review response: Narrowed the binding cases to the approved literal slice, preserved the existing verdicts for deferred cases, and linked both upstream parser issues.

## Iteration 1 — carry-forward (from the previous attempt)
- Sign-off rationale: Auto-iterate (round 1): rebuilding for the implementation-level findings — **The threat-model and spec coverage claims are wider than what the patch checks.** `.oss-scanner/threat_model.md` (patch hunk @243) says the policy "rejects incompatible scripts within decoded literal word components", with nonliteral words as the only exception. But some literal words in the source never reach `words.check` because the walker does not publish them in `layer.words` or `assignment.value` (`src/nl_shell/gate/words.py:51-55`). Verified non-rejected proposals:. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- Full previous attempt preserved in `iteration-v1/` (patch.diff, build-notes.md, SUMMARY.md, check-*).
- Address the above; do NOT re-attempt the rejected approach unchanged. Satisfy the brief's Success criterion (the end result).
