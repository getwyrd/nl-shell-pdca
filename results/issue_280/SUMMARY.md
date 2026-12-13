# Result — issue 280 / bashwalker-0.2.0

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: `pyproject.toml:20-22` on `main` (`ebac952`) pins `bashwalker==0.1.5`,
  `tree-sitter==0.26.1`, `tree-sitter-bash==0.25.1`. bashwalker 0.2.0 (released
  2026-12-10) requires `tree-sitter==0.27.0` and `tree-sitter-bash==0.25.1`. 0.2.0 makes
  `coproc` untrusted (bashwalker#51), reports a `[ … ]` test as an invocation of `[`
  (#50), fixes assignment roles (#66, #67), untrusts more misread `[[ ]]` and redirect
  forms (#80, #83, #86), and adds `Word.parts` (`WordPart`: a word's proven literal
  fragments and unresolved parts, #69) and `Walk.construct_words` (#68). #204's command
  engine is planned on that API. At Plan, `main`'s suite run against 0.2.0 (a scratch
  venv, 2026-12-10) gave 1504 passed, 1 skipped, **1 failed**:
  `tests/test_policy_gate.py:371` `test_rule2_one_invocation_per_simple_command`. Its
  helper `_tree_counts` (`:333-344`) counts tree nodes of type `command`,
  `declaration_command`, `unset_command`; 0.2.0 also gives one invocation per single-bracket
  `[ … ]` test (a `test_command` node whose opening token is `[`, not `[[`). Failing input:
  `[[ $x =~ ^a ]] && [[ -n x ]] && [ -f x ]` (expected 0, got 1).
- Success criterion: A new test file `tests/test_bashwalker_pin.py` passes. It reads
  `pyproject.toml` with `tomllib` inside the test function and asserts:
  (1) the `bashwalker`, `tree-sitter` and `tree-sitter-bash` pins are exact (`==`) and equal
  `importlib.metadata.version()` of the installed packages;
  (2) the tree-sitter pins equal the ones the installed bashwalker requires
  (`importlib.metadata.requires("bashwalker")`), as `pyproject.toml:17-19` and ADR-0029
  demand;
  (3) the bashwalker pin is `0.2.0`.
  Also: `test_rule2_one_invocation_per_simple_command` passes, with `_tree_counts` counting
  a single-bracket `[ … ]` test as one simple command (not `[[ … ]]`), and every other test
  in the suite passes unchanged. If any other expectation must change, change it only where
  0.2.0 is stricter or reads bash correctly where 0.1.5 did not, and list each one in
  build notes with the reason.
  **Verdict diff (ADR-0029, `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`).**
  Classify the gate corpus with 0.1.5 and with 0.2.0 and record the result in build notes:
  the corpus is every string literal in `tests/` plus every Rule 4 operator × descriptor ×
  target combination after the five prefixes used for the 0.1.5 bump (`echo x `, `cat `,
  `sudo tee `, `cd /tmp && echo x `, `eval x; echo `), run through
  `nl_shell.gate.classify` with `origin="proposal"` and `origin="typed"`. Report counts
  (unchanged / stricter / looser), and list every looser verdict with its reason. A
  looser verdict that is not a line 0.1.5 misread is a finding for sign-off; do not hide it.
  The diff script is a build-notes tool, not shipped (put it under the bundle, not in the
  repo).
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: In scope: the three pins in `pyproject.toml:20-22` (keep the comment above
  them); `tests/test_policy_gate.py` `_tree_counts` (`:333-344`) and any expectation 0.2.0
  makes stricter (raise only, each listed in build notes); `tests/test_bashwalker_pin.py`
  (new); ADR-0029's Consequences paragraph on bumps (`:57-60`): add one sentence that
  0.2.0 changed the verdicts the PR lists (no new ADR).
  / out of scope: any use of the new 0.2.0 API in `src/` (`Word.parts`,
  `construct_words`): #204 builds on it; any change to `src/nl_shell/gate/*.py` unless a
  test shows 0.2.0 broke an import or a call (say so in build notes); bashwalker itself
  (open issues go to getwyrd/bashwalker, milestone 0.2.1: #90, #91).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (1 of 181 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: pyproject.toml
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

**Task under review:** issue #280 — move nl-shell's policy gate from bashwalker 0.1.5 / tree-sitter 0.26.1 to bashwalker 0.2.0 / tree-sitter 0.27.0 (tree-sitter-bash stays at 0.25.1). Count a single-bracket `[ … ]` as a simple command in Rule 2's `_tree_counts`. Add `tests/test_bashwalker_pin.py`. Record the 0.1.5→0.2.0 verdict diff that ADR-0029 requires. (Iteration 3: the version-free threat-model wording from round 2 is applied.)

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief gives the defect (`pyproject.toml:20-22`), the failing input, three concrete test assertions and the ADR-0029 verdict-diff duty (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`). The prior-art claim (`e77b113`, `f1343d6`) can't be re-checked here, because `$PDCA_TARGET` holds one squashed base commit (`c033551`); this is a caveat only. |
| C2 Reproduction (red pre-fix) | PASS | No gate is configured. I re-ran it myself in a scratch venv with bashwalker 0.2.0, tree-sitter 0.27.0 and tree-sitter-bash 0.25.1 on the stashed (pre-fix) tree: `tests/test_policy_gate.py::test_rule2_one_invocation_per_simple_command` failed with `assert 1 == 0`, matching the brief. |
| C3 Change | PASS | All changes are in scope. The pins are at `pyproject.toml:20-21` and the comment is kept. The `[`-only branch is at `tests/test_policy_gate.py:345-347`. The pin test is new. The ADR sentence is at `adr/0029…:60-61`. The threat-model edit (`.oss-scanner/threat_model.md:211-212`) is outside the brief's list, but the round-1/2 findings asked for it. Nothing changes in `src/`. |
| C4 Verification (red→green) | PASS | Re-run independently, and it agrees with `gate-logs/C4-verify.log`. With the patch: 181 passed. With only `pyproject.toml` reverted: `test_bashwalker_pin.py` fails (`'==0.1.5' == '==0.2.0'`, `tests/test_bashwalker_pin.py:31`). |
| C5 Causal adequacy | PASS | The cause is removed, not guarded. The pins move to the walker the gate actually runs. `_tree_counts` follows bashwalker#50 (`[` is a command, `[[` is not, `tests/test_policy_gate.py:345`). I confirmed the counts match the walker: `[ "$(rm x)" = y ]` gives 2/2, `if [ -f x ]…` gives 2/2, the mixed line gives 1/1. The patch adds no capability probe or runtime guard. |
| T1 Structure | N/A | No structure gate is configured. The change is one new test module and small edits to existing files, with no new production modules. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log` passes. Round 2's finding is fixed: `.oss-scanner/threat_model.md:211-212` now says "the pinned bashwalker" with no version, so the next bump (0.2.1) leaves no stale text. The "otherwise" → "For an untrusted tree" rewording keeps the meaning. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: 1506 passed, 1 skipped. That matches the Plan baseline (1504 passed + 1 fixed failure + 1 new test). The two new `KIND_COVERAGE` inputs run inside the existing Rule 2 loop, so they add no test ids. |
| T4 Contribution | N/A | The `T4-contribution` row is deferred: `pr-description.md` isn't drafted yet, and the substantive audit re-runs at publish (`gate-logs/T4-contribution.log`). The `host-docs` T4 row passes: immutability OK, 0 broken links, ADR index 0 problems (`gate-logs/host-docs.log`). |
| T5 Judgment | PASS | The test follows the brief: it reads `tomllib` inside the function and makes exact `==` comparisons against `importlib.metadata`, against `requires("bashwalker")` (which really does pin `tree-sitter==0.27.0` and `tree-sitter-bash==0.25.1`), and against `==0.2.0`. It also checks that each package has exactly one requirement with no markers, extras or URLs. One minor point: `packaging` (`tests/test_bashwalker_pin.py:6-7`) is not a declared dev dependency and only arrives through `pytest`'s `packaging>=24`. That is acceptable but implicit. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the 0.1.5→0.2.0 gate-corpus verdict diff is acceptable. ADR-0029:44-46 requires that every looser verdict has a reason. That diff lives only in build notes and the PR body, which I don't receive, and the ADR sentence (`adr/0029…:60-61`) doesn't say whether any verdict loosened. Why it matters: a looser verdict that isn't a line 0.1.5 misread weakens the safety gate. Check the PR's "Verdict comparison" section: the counts (unchanged/stricter/looser), a reason for every looser line, and both `origin="proposal"` and `origin="typed"` covered. |

Re-run note: the external dependency `bashwalker-0.2.0` is met. I installed bashwalker 0.2.0, tree-sitter 0.27.0 and tree-sitter-bash 0.25.1 from PyPI into a scratch venv under my cwd, and the red→green above reproduced on that real toolchain, not on a shim.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 280 / bashwalker-0.2.0 (iteration 3)

**Result: I tried to refute the fix and could not.** I found no NEEDS-HUMAN item in this diff. The notes below are what I attacked and what happened.

## Evidence (red→green)

- **Re-ran the bundle tests in the instance venv:** `tests/test_bashwalker_pin.py`, `tests/test_policy_gate.py`. They ran against `target/src` (confirmed through `nl_shell.__file__`), not an installed copy. Result: 181 passed, the same as the green leg of `gate-logs/C4-verify.log`. The installed metadata matches what the test asserts: bashwalker 0.2.0, tree-sitter 0.27.0, tree-sitter-bash 0.25.1. `requires("bashwalker")` returns `['tree-sitter==0.27.0', 'tree-sitter-bash==0.25.1', 'pytest>=8; extra == "dev"']`.
- **Red leg (C4 log):** the failure is the real one, `'==0.1.5' == '==0.2.0'` at `tests/test_bashwalker_pin.py:31`. The test reads the real `pyproject.toml` (`pyproject.toml:20-22`) and real package metadata, so there is no copy of production code in the test and nothing is mocked away. Assertions (2) and (3) (`tests/test_bashwalker_pin.py:32-34`) never fail on their own in the red leg, because (1) fails first. That is fine: neither of them can pass for the wrong reason.
- **`_tree_counts` change (`tests/test_policy_gate.py:345-347`):** I checked whether this independent oracle hides a mismatch with production. I compared it with `shell_layer(...).invocations` on 28 extra inputs that are not in the corpus. They include:
  - `[ ]`, an unterminated `[ -f x`, and `[ -f x ] ]` (ERROR tree)
  - `[` inside `while`, `case`, a function body, `$( … )` and backticks, with `!`, pipes and `&`
  - `x=$([ a = b ]) [ c ]`, `[[ … ]] || [ … ]`, `\[ -f x ]`, `"[" -f x ]`, `coproc [ x ]`, `time [ x ]`
  - `[ $(( 1 + $(rm x) )) -eq 1 ]`

  All 28 agree. I could not find an input where counting a `test_command` whose first child is `[` disagrees with the walker. The two inputs added to `KIND_COVERAGE` (`tests/test_policy_gate.py:248-249`) also agree, and they now cover the gap iteration 1 raised.
- **T3 count:** `gate-logs/T3-suite.log` shows 1506 passed, 1 skipped. This is consistent with the brief's figures: 1504 passed, 1 skipped and 1 failed at Plan. Add the 1 fixed Rule 2 test and the 1 new pin test, and you get 1506 passed. No other expectation was changed: the diff touches only `_tree_counts` and `KIND_COVERAGE` in `tests/test_policy_gate.py`.

## Fix / conformance

- `tests/test_bashwalker_pin.py:6-7` imports `packaging`, which neither `pyproject.toml` `dependencies` nor the `dev` extra (`pyproject.toml:25-28`) declares. It is present only because pytest itself depends on it, so any environment that can run the suite has it. Small hygiene point, not a refutation, and not escalated.
- `tests/test_bashwalker_pin.py:21`: `pin()` requires exactly one match. If a future bashwalker also lists tree-sitter under an extra (`tree-sitter>=…; extra == "x"`), the test fails with a false red. That would be a loud failure, not a silent pass, so it is acceptable for a pin guard. Not escalated.
- The threat model edit (`.oss-scanner/threat_model.md:211-212`) now names no version ("The pinned bashwalker also treats …"), so the round-2 finding is fixed. The ADR sentence (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:60-61`) is the one sentence the brief allows.

## Verdict claims

- I can't see `build-notes.md`, and the 0.1.5 wheel isn't available here, so I could not check the brief's verdict-diff requirement myself: the counts and the list of looser verdicts. No gate in `check-gates.json` covers it either. That review falls to the human at sign-off as part of Validation, as the brief already plans. It is not a defect in this diff, so I have not raised it as a NEEDS-HUMAN item.

**Attempted:** the red→green evidence, the production path versus a parallel oracle, edge cases for single-bracket counting, the pin test's parsing, and the round-2 threat-model regression. **I could not refute any of them.**
<!-- pdca:leaf-complete -->

### Advisory — security-review

# Security review (advisory): issue 280 / bashwalker-0.2.0

**Attacker-reachable input touched:** model proposals (threat model item 5) and typed input, both classified by `nl_shell.gate.classify`. Their parse layer changes because `pyproject.toml:20-21` moves the pinned walker to bashwalker 0.2.0 and tree-sitter 0.27.0. No other hunk is on a runtime path. The other changes are tests (`tests/test_bashwalker_pin.py`, `tests/test_policy_gate.py:248-249,345-347`) and docs (`.oss-scanner/threat_model.md:211-217`, ADR-0029:60-61).

Rubric: `.oss-scanner/threat_model.md`. Relevant properties are "The gate assumes nothing is safe until it has proof" (1)–(6), `:206-232`. The severity scale is at `:375-408`. AGENTS.md has no reviewer protocol or tracked deferrals.

## What I checked

- **Size of a possible loosening.** The command layer is still a stub that fails closed: every simple command is at least `mutating` (`threat_model.md:231-232`; `src/nl_shell/gate/rules.py:26-28`). So the bump cannot lower a class below `mutating`, and nothing can run without a confirm. A walker regression could only loosen four things: the proposal `rejected` flag, redirect acceptance (fd 3), trusted vs. untrusted tree, and stdin facts.
- **Spot-checks against 0.2.0.** I ran the gate from the target source with the instance venv (bashwalker 0.2.0, tree-sitter 0.27.0, tree-sitter-bash 0.25.1), using both `origin="proposal"` and `origin="typed"`:
  - `coproc sudo x` and `coproc x { sudo y; }` are untrusted ("coproc … subshell the walker does not model") and the proposal is rejected. This matches the new wording at `threat_model.md:212`.
  - fd-3 escapes stay rejected under the new single-bracket invocation: `[ -f x ] >&3`, `[ -f x ] 3>&1`, `[ -f x ] > /proc/self/fd/3` and `[[ -f x ]] >&3`. Property (4) holds.
  - These are untrusted: `[ -f x` (missing token), `[[ a` (syntax error), `[ -f x ] <<< "$(sudo y)"` and `[ $(sudo x) ]`.
  - `[ "$(sudo rm x)" = y ]`, `if [ -f x ]; then sudo y; fi`, `[ -f x ] && sudo y` and `x=$(sudo y) [ -f x ]` are all `mutating` (confirm), with no internal error or decision-C surprise. The last one gets an extra stricter reason ("command word is not a literal: [").
- **Rule 2 invariant, property (2).** `_tree_counts` at `tests/test_policy_gate.py:345-347` counts `test_command` nodes whose first child is `[`, and not `[[`. This matches 0.2.0's one invocation per `[ … ]`. The two corpus entries added at `:248-249` cover the gaps raised in iteration 1: a command substitution inside `[` and `[` inside an `if` condition. T3 shows the full suite green (`gate-logs/T3-suite.log:42`, 1506 passed).
- **Pin test.** `tests/test_bashwalker_pin.py` checks that each pin is exact, unique, has no marker, extras or URL, and equals both the installed version and bashwalker's own tree-sitter requirements. This enforces ADR-0029's invariant that the gate runs on the walker version the project names. C4 is red before the fix and green after it (`gate-logs/C4-verify.log:53-56`).
- **Threat-model edit.** `threat_model.md:211-217` no longer names a version, so iteration 2's finding is resolved. The claim "the pinned bashwalker also treats `coproc` and misread `[[ … ]]` and redirect forms as untrusted" matches what I observed. It loosens no stated property: the rest of (1) is reworded, not weakened.

## Findings

No finding that breaks a property on the threat model's scale. The bump touches attacker-reachable classification, but the stub command layer bounds the effect at "confirm required". None of the attacker inputs I tried (fd-3 redirects, coproc, `$(…)` inside `[`, malformed `[`/`[[`) is accepted or rejected less strictly in a way that breaks properties (1)–(6).

- NEEDS-HUMAN [human] — Unconfirmed: only 0.2.0 is installed, so I could not compare it with 0.1.5. `pyproject.toml:20` changes how the gate reads every proposal (attacker-controlled, threat model item 5). The brief requires a 0.1.5→0.2.0 verdict diff with every looser verdict listed (ADR-0029 `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`). That diff is in build-notes.md, which this review does not see. The spot-checks above show 0.2.0's verdicts, not the delta. At sign-off, confirm that every looser `rejected` flag, accepted redirect or newly trusted tree in that list is a line 0.1.5 misread. Pay particular attention to any line where a proposal went from `rejected=True` to `False`, or where a redirect went from rejected to accepted.
- Informational, not a finding: bashwalker 0.2.0 was released 2026-12-10, the same day as this review. Dependencies are pinned by version, not by hash, which is existing practice. The threat model's supply-chain attacker (`:55`) is in scope. bashwalker is the project's own upstream (getwyrd), so a same-day adoption is the maintainer's call. AGENTS.md's 7-day cooldown applies only to Actions.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Validation — fitness-to-purpose — Decide whether the 0.1.5→0.2.0 gate-corpus verdict diff is acceptable. ADR-0029:44-46 requires that every looser verdict has a reason. That diff lives only in build notes and the PR body, which I don't receive, and the ADR sentence (`adr/0029…:60-61`) doesn't say whether any verdict loosened. Why it matters: a looser verdict that isn't a line 0.1.5 misread weakens the safety gate. Check the PR's "Verdict comparison" section: the counts (unchanged/stricter/looser), a reason for every looser line, and both `origin="proposal"` and `origin="typed"` covered.
- [x] Unconfirmed: only 0.2.0 is installed, so I could not compare it with 0.1.5. `pyproject.toml:20` changes how the gate reads every proposal (attacker-controlled, threat model item 5). The brief requires a 0.1.5→0.2.0 verdict diff with every looser verdict listed (ADR-0029 `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`). That diff is in build-notes.md, which this review does not see. The spot-checks above show 0.2.0's verdicts, not the delta. At sign-off, confirm that every looser `rejected` flag, accepted redirect or newly trusted tree in that list is a line 0.1.5 misread. Pay particular attention to any line where a proposal went from `rejected=True` to `False`, or where a redirect went from rejected to accepted.
- [x] external dependency: local-sockets — the Do sandbox denies IPv4 loopback and Unix-domain socket operations, so the real local transport tests cannot establish an all-green target suite here.
- [x] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] The verdict diff required by ADR-0029 (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`) is **not covered by any gate**, and I cannot see it: build notes are withheld, and `pr-description.md` is not drafted (T4 is `deferred`, `gate-logs/T4-contribution.log`). The new ADR sentence at `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:60-61` says 0.2.0 "changed verdicts … as listed in the upgrade PR". Nothing in this round's evidence shows that list exists, or that every looser verdict has a reason. Unlike the 0.1.5 sentence just above it, the new one names no loosening classes. Whoever signs off must check the unchanged / stricter / looser counts and each looser reason before accepting. In particular, any loosening from the #80/#83/#86 `[[ ]]`/redirect changes or the #66/#67 assignment-role changes that is not a 0.1.5 misread is a finding under the brief.
- [x] `pyproject.toml:20-21` swaps the gate's parser layer (the trust boundary named in `policy-gate/v1` §1.2). T2 reported `unverifiable` (`gate-logs/T2-threat-model.log`) and `.oss-scanner/threat_model.md` is untouched. A human should decide whether 0.2.0's new untrusted forms (`coproc`, `[[ ]]`/redirect misreads) change any must-hold property worth recording. My guess: probably not, since 0.2.0 tightens. But that depends on the verdict-diff finding above showing no unexplained loosenings.
- [x] external dependency: local server sockets — the builder sandbox denies loopback TCP and filesystem Unix socket operations, blocking a green full-suite result
- [x] `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:60-61`: the new sentence says only that 0.2.0 "changed verdicts … which its PR lists". The 0.1.5 bullet just above it names its loosenings and why each one is acceptable. This patch's sentence doesn't say whether 0.2.0 loosened anything. I could not check the brief's required verdict diff. `build-notes.md` is withheld from me, and the venv has no 0.1.5 to compare against. The ADR invariant is that a bump never loosens a verdict without a listed reason. Whether that holds depends entirely on the build-notes diff: the human should confirm it exists, covers both origins and all five prefixes, and explains every looser verdict. If any looser verdict exists, the ADR sentence should name it the way the 0.1.5 bullet does.
- [x] external dependency: local-socket-transport — the sandbox denies loopback TCP and Unix socket operations, blocking the unchanged reader and teacher integration tests and a green T3 run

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
- By / date: Eduard Ralph / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
