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

# Check review — issue 280 / bashwalker-0.2.0

**Task under review:** move nl-shell's policy gate from bashwalker 0.1.5 (tree-sitter 0.26.1) to bashwalker 0.2.0 (tree-sitter 0.27.0). Add a pin test (`tests/test_bashwalker_pin.py`). Make Rule 2's `_tree_counts` count a single-bracket `[ … ]` test as one simple command. Record the ADR-0029 0.1.5→0.2.0 verdict diff.

**How I checked this.** `$PDCA_TARGET` is a disposable copy: base `ebac952` with the patch applied on top. bashwalker, tree-sitter and tree-sitter-bash are not installed on this host (`importlib.metadata.version('bashwalker')` → `PackageNotFoundError`), so I could not re-run the tests. I judged the gated rows from the frozen `gate-logs/`. Each log's header shows it ran in `/home/eddie/development/nl-shell/nl-shell.pdca-wt`, under the instance venv that has 0.2.0 installed.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief states what to change (`pyproject.toml:20-22`), a three-part success criterion, how red/green is shown, the invariant (ADR-0029 `:42-46`) and the scope, all on base `ebac952`. Nothing is left open that the builder would have to decide. |
| C2 Reproduction (red pre-fix) | PASS | `gate-logs/C4-verify.log` red leg: with `pyproject.toml` reverted, `tests/test_bashwalker_pin.py:19` fails (`'bashwalker==0.1.5' != 'bashwalker==0.2.0'`), 1 of 181. The Rule 2 failure on `main` (`[[ … ]] && [ -f x ]`, `assert 1 == 0`) is only claimed by the brief. The fix is a test-side change, so no gate shows it red and I could not reproduce it without bashwalker 0.2.0. |
| C3 Change | PASS | The patch stays within the brief's scope. It changes the two pins at `pyproject.toml:20-21` and keeps the comment at `:17-19`. It adds a branch in `_tree_counts` (`tests/test_policy_gate.py:345-347`), two coverage inputs (`:248-249`), the new pin test, one sentence in the ADR-0029 Consequences (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:60-61`), and a threat-model edit. Nothing in `src/` changes and no 0.2.0 API is used. |
| C4 Verification (red→green) | PASS | `gate-logs/C4-verify.log`: green leg 181 passed; red leg (production hunk reverted) 1 failed at `test_bashwalker_pin.py:19`. The assertion text shows 0.2.0 is the installed version, so the external dependency `bashwalker-0.2.0` was really present, not replaced by a shim. I could not re-run it here because the packages are missing (host caveat, not a defect). |
| C5 Causal adequacy | PASS | No capability probe or runtime guard is added. The production change is the pin itself, and `_tree_counts` now matches 0.2.0's model (one invocation per `[` test, #50). `node.child(0).type == "["` excludes `[[`, as the brief requires. `requirements_for`'s lookahead `(?![\w.-])` keeps `tree-sitter` from matching `tree-sitter-bash`, so assertions (1) and (2) are not vacuous. |
| T1 Structure | PASS | No gate is configured. By reading: the new test file follows the existing `tests/` layout, and `tomllib` is imported inside the test function as the brief asks. No new `nl_shell` imports, so the red leg imports cleanly (confirmed by the C4 red leg running all 181 tests). |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log` passes. This fixes the round-1 `unverifiable` result: `.oss-scanner/threat_model.md:26-30,207-219` now names the pinned bashwalker and its matching tree-sitter pins. The new text matches the brief's 0.2.0 changes: `coproc` untrusted (#51), more test/redirect forms untrusted (#80/#83/#86), and `[ … ]` counted but not `[[ … ]]` (#50). Rewording "otherwise" to "For untrusted text" keeps the meaning of property (1). |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: 1506 passed, 1 skipped on the patched worktree under 0.2.0. Main had 1504 passed, 1 skipped, 1 failed (1506 tests). Adding the pin test and fixing Rule 2 gives 1506 passed, so no other expectation had to change, which fits the brief's "every other test unchanged". |
| T4 Contribution | N/A | Split row. `T4-contribution` is `deferred` (`gate-logs/T4-contribution.log`: pr-description.md is not drafted yet; the gate re-runs at publish). `host-docs` passes (`gate-logs/host-docs.log`: immutability OK, 91 links / 0 broken, 30 ADRs / 0 problems), so the ADR-0029 edit is allowed by the docs gate. |
| T5 Judgment | PASS | Round-1 coverage gap is closed. `'[ "$(rm x)" = y ]'` and `"if [ -f x ]; then :; fi"` are now in `all_inputs()` (`tests/test_policy_gate.py:248-249`), so `[` inside a substitution and inside a condition are both checked by Rule 2. Nit, not blocking: `KIND_COVERAGE`'s docstring (`:243`) says it covers node kinds, but these two inputs are counting checks. The pin test checks the dependency rule itself, not just the version string. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the 0.1.5→0.2.0 verdict diff is acceptable to sign off. ADR-0029 `:44-46` requires every changed verdict to be listed, and every loosening explained. This patch only says the PR "lists" them (`adr/0029…:60-61`). The diff is in build-notes and the PR body, which I am not given, and no gate checks it. A looser verdict that is not a 0.1.5 misread would weaken the gate's safety. Also clear the 3 round-1 findings deferred to the human (`deferred-findings.json`). Also confirm the prior-art claim (`e77b113` #255, `f1343d6` #254; no open PR touching the pins): the target has one squashed commit, so I could not check it with `git log -- pyproject.toml`. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 280 / bashwalker-0.2.0

I tried to break the fix and could not find a defect a gate should block on. Below are what I tried, plus two items for the human. Everything was re-run against `$PDCA_TARGET` (patch applied) with the instance venv `nl-shell-pdca/.venv`, which has bashwalker 0.2.0, tree-sitter 0.27.0 and tree-sitter-bash 0.25.1. `nl_shell` was imported from `target/src`.

## Attempts that did not refute

- **Red→green evidence, `tests/test_bashwalker_pin.py:19`.** I re-ran it: `tests/test_bashwalker_pin.py` plus `tests/test_policy_gate.py` gave 181 passed, which matches `gate-logs/C4-verify.log`. The red leg in that log fails for the right reason (`['bashwalker==0.1.5'] != ['bashwalker==0.2.0']`). The test reads the real `pyproject.toml` and the real installed metadata. It is not a tautology or a mock. One caveat: assertion (1) fires first in the red leg, so assertions (2) at `:23-25` and (3) at `:27` are never shown red. Both would also fail against 0.1.5/0.26.1, because `requires("bashwalker")` gives `tree-sitter==0.27.0` and the pin is `0.1.5`. So this does not weaken the proof.
- **Could the pin matcher pass with nothing to compare (`tests/test_bashwalker_pin.py:13-14`)?** A spelling like `tree_sitter==…` or `Tree-Sitter==…`, or an entry with a marker, makes `requirements_for` return `[]`. The comparison against `[f"{name}=={version(name)}"]` then fails loudly, so it cannot pass with nothing to compare. The lookahead `(?![\w.-])` correctly stops `tree-sitter` from matching `tree-sitter-bash`. The installed `requires("bashwalker")` is `['tree-sitter==0.27.0', 'tree-sitter-bash==0.25.1', 'pytest>=8; extra == "dev"']`, so assertion (2) compares real strings. One fragility, not a defect: if a later bashwalker adds an environment marker to its tree-sitter requirement, (2) fails on string comparison even when the versions match.
- **Does the new `_tree_counts` branch (`tests/test_policy_gate.py:345-347`) disagree with the walker?** I compared the oracle count with `shell_layer(...).invocations` on 24 bracket edge cases, and all 24 matched. The cases were: `[ ]`, `[ -f x ] 2>/dev/null`, `! [ -f x ]`, `[ a ] | [ b ]`, `while [ x ]; do :; done`, `[[ $(echo [ -f x ]) ]]`, `x=[`, `[ -f x`, `[ -n "$([ x ])" ]`, `"[" -f x ]`, `\[ -f x ]`, `command [ -f x ]`, `[ -f x ] ]`, `f() [ -f x ]`, `coproc [ -f x ]`, `[ $(( [ x ] )) ]`, `time [ -f x ]`, `[ x ] <<<y`, `[ -f x ]&`, `[[ -f x ]]` and others. `node.child(0)` is never `None` for a `test_command` node.
- **New corpus entries (`tests/test_policy_gate.py:248-249`).** These fill the coverage gap from iteration 1. `[ "$(rm x)" = y ]` and `if [ -f x ]; then :; fi` each count 2, and the walker agrees. They do not displace any first-seen kind in `test_rule2_removed_handler_is_decision_c`, which passes.
- **Threat-model claim at `.oss-scanner/threat_model.md:212-213`.** The text says 0.2.0 treats `coproc` as untrusted. I checked: `coproc [ -f x ]` with `origin="proposal"` is rejected (class `mutating`), so the claim holds.

## Findings

- **Advisory, no action needed: the oracle copies the walker's own predicate** (`tests/test_policy_gate.py:345`). The new branch `node.type == "test_command" and node.child(0).type == "["` is the same predicate as bashwalker's own at `.venv/.../bashwalker/core.py:1490` (`node.children[0].type == "["`). So Rule 2 cannot catch a case where tree-sitter-bash and bash disagree about what counts as a `[` simple command. The two sides will always agree because they share the definition. The brief prescribed this definition, so it is not a defect. It does mean the "one invocation per simple command" check for `[` is weaker than it looks.
- NEEDS-HUMAN [impl] — `.oss-scanner/threat_model.md:212`: the patch writes the version "bashwalker 0.2.0" into the threat model's property (1). Before this patch the threat model named no walker version. Iteration 1's reasoning relied on that: no version in the text meant no text could go stale on a bump. Now the next bump (0.2.1 is already planned: bashwalker#90, #91) leaves this sentence out of date, or forces a threat-model edit for every bump. Fix: describe the property without a version, for example "the pinned bashwalker treats `coproc` and the misread `[[ ]]` / redirect forms as untrusted". The version-specific history belongs in ADR-0029, which this patch already updates.
- NEEDS-HUMAN [human] — `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:60-61`: the new sentence says only that 0.2.0 "changed verdicts … which its PR lists". The 0.1.5 bullet just above it names its loosenings and why each one is acceptable. This patch's sentence doesn't say whether 0.2.0 loosened anything. I could not check the brief's required verdict diff. `build-notes.md` is withheld from me, and the venv has no 0.1.5 to compare against. The ADR invariant is that a bump never loosens a verdict without a listed reason. Whether that holds depends entirely on the build-notes diff: the human should confirm it exists, covers both origins and all five prefixes, and explains every looser verdict. If any looser verdict exists, the ADR sentence should name it the way the 0.1.5 bullet does.

Overall: I tried to refute the red→green proof, the pin matcher, the `[`-count oracle (24 edge inputs) and the threat-model claim, and could not. The remaining items are a wording-durability nit and a sign-off check on the verdict diff that I cannot reproduce here.
<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory security review: issue 280 / bashwalker-0.2.0

**Attacker-reachable inputs this diff touches:** threat model "Where untrusted input enters" item 5, the model's proposal. Typed input goes down the same path. The patch adds no new code on that path. It changes how the gate parses: the pinned walker goes from bashwalker 0.1.5 / tree-sitter 0.26.1 to 0.2.0 / 0.27.0 (`pyproject.toml:20-21`), and every `nl_shell.gate.classify` call depends on that parser. The rest of the patch is tests (`tests/test_bashwalker_pin.py`, `tests/test_policy_gate.py:248-249,345-347`) and docs (`.oss-scanner/threat_model.md:26-30,206-219`, ADR-0029 `:60-61`). Nothing an attacker controls reaches those.

## What I checked

- **Did any verdict get looser?** This is the "What must hold" property at risk: "the gate assumes nothing is safe until it has proof", plus ADR-0029's rule that a bump never loosens a verdict without a listed reason. I did not see build-notes, so I ran my own diff:
  - **Setup.** The target's `nl_shell.gate.classify` ran under bashwalker 0.1.5 + tree-sitter 0.26.1 (the uv cache, Python 3.13) and under 0.2.0 + 0.27.0 (`nl-shell-pdca/.venv`, Python 3.14).
  - **Corpus.** 6,603 strings: every string literal in `tests/`, plus the brief's five prefixes × 10 redirect operators × 7 descriptors × 10 targets. The targets include `/dev/fd/3`, `/proc/self/fd/3`, `$x`, `../f` and `/dev/tcp`. I added my own probes: `coproc …`, `[ "$(rm x)" = y ]`, `[ -f x ] 2>&3`, `[ -f x ] > /dev/fd/3`, `[ a ] && sudo rm -rf /`, `a=$(coproc cat)`.
  - **Origins.** Each string ran with `origin="proposal"` and with `origin="typed"`, 13,206 verdicts in all.
  - **Result:**

    | Unchanged | Reasons changed only | Stricter | Looser |
    |---|---|---|---|
    | 13,100 | 86 | 20 | **0** |

    All 20 stricter verdicts are proposals that are now rejected:
    - 18 are `[ … ] test the walker cannot split into words`, mostly TOML text such as `[model]`.
    - 2 are `assignment to a name that is not a bash identifier`.
    - 1 is `word joined to the [ or ] of a [ ] test`. It appears together with the first reason on one input, so it is not counted again.
  - **Caveat.** The command layer is still a stub (`src/nl_shell/gate/rules.py:26-28`, every invocation is `mutating`), so few verdicts could move at the class level. The real exposure is in reject flags and in redirect and untrusted-feature handling, and those are what the corpus exercises.
- **The new `[` invocation.** `[ -f x ]` now gives one invocation (reason `not allowlisted` instead of `no simple command to class`). The class stays `mutating`. Redirects on a `[` test (`2>&3`, `> /dev/fd/3`) are still rejected under 0.2.0, so fd 3 stays unreachable (property 4). `coproc` is now flagged as untrusted, which confirms the threat-model sentence added at `.oss-scanner/threat_model.md:212-213`.
- **The new test (`tests/test_bashwalker_pin.py:13-27`).** Every way it can break makes the test fail, never pass by mistake:
  - The lookahead regex keeps `tree-sitter` from matching `tree-sitter-bash`.
  - If `requires()` returns nothing, or lists a different spelling or a marker, the equality fails.
  - C4 shows it red on the old pins and green on the new ones (`gate-logs/C4-verify.log`).
- **The `_tree_counts` change and its new corpus entries (`tests/test_policy_gate.py:248-249,345-347`).** They now cover a `[` test that holds a command substitution and a `[` test inside an `if`. That closes the coverage gap raised in round 1. The full suite is green: 1506 passed, 1 skipped (`gate-logs/T3-suite.log`).
- **The threat-model edit.** It describes what the code does. It moves no trust boundary and weakens no "must hold" property. T2 passes (`gate-logs/T2-threat-model.log`).

## Findings

No security findings for this diff: no looser verdict, no new reachable failure, no trust boundary moved.

The rest is outside this diff's scope and is not filed as a finding. `[ a ] && sudo rm -rf /` is classed `mutating` under both versions, only because the command layer is still a stub (#197/#198). That is existing, tracked work, not something this bump caused.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] Validation — fitness-to-purpose — Decide whether the 0.1.5→0.2.0 verdict diff is acceptable to sign off. ADR-0029 `:44-46` requires every changed verdict to be listed, and every loosening explained. This patch only says the PR "lists" them (`adr/0029…:60-61`). The diff is in build-notes and the PR body, which I am not given, and no gate checks it. A looser verdict that is not a 0.1.5 misread would weaken the gate's safety. Also clear the 3 round-1 findings deferred to the human (`deferred-findings.json`). Also confirm the prior-art claim (`e77b113` #255, `f1343d6` #254; no open PR touching the pins): the target has one squashed commit, so I could not check it with `git log -- pyproject.toml`.
- [ ] `.oss-scanner/threat_model.md:212`: the patch writes the version "bashwalker 0.2.0" into the threat model's property (1). Before this patch the threat model named no walker version. Iteration 1's reasoning relied on that: no version in the text meant no text could go stale on a bump. Now the next bump (0.2.1 is already planned: bashwalker#90, #91) leaves this sentence out of date, or forces a threat-model edit for every bump. Fix: describe the property without a version, for example "the pinned bashwalker treats `coproc` and the misread `[[ ]]` / redirect forms as untrusted". The version-specific history belongs in ADR-0029, which this patch already updates.
- [ ] `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:60-61`: the new sentence says only that 0.2.0 "changed verdicts … which its PR lists". The 0.1.5 bullet just above it names its loosenings and why each one is acceptable. This patch's sentence doesn't say whether 0.2.0 loosened anything. I could not check the brief's required verdict diff. `build-notes.md` is withheld from me, and the venv has no 0.1.5 to compare against. The ADR invariant is that a bump never loosens a verdict without a listed reason. Whether that holds depends entirely on the build-notes diff: the human should confirm it exists, covers both origins and all five prefixes, and explains every looser verdict. If any looser verdict exists, the ADR sentence should name it the way the 0.1.5 bullet does.
- [ ] external dependency: local-socket-transport — the sandbox denies loopback TCP and Unix socket operations, blocking the unchanged reader and teacher integration tests and a green T3 run
- [ ] The verdict diff required by ADR-0029 (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`) is **not covered by any gate**, and I cannot see it: build notes are withheld, and `pr-description.md` is not drafted (T4 is `deferred`, `gate-logs/T4-contribution.log`). The new ADR sentence at `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:60-61` says 0.2.0 "changed verdicts … as listed in the upgrade PR". Nothing in this round's evidence shows that list exists, or that every looser verdict has a reason. Unlike the 0.1.5 sentence just above it, the new one names no loosening classes. Whoever signs off must check the unchanged / stricter / looser counts and each looser reason before accepting. In particular, any loosening from the #80/#83/#86 `[[ ]]`/redirect changes or the #66/#67 assignment-role changes that is not a 0.1.5 misread is a finding under the brief.
- [ ] `pyproject.toml:20-21` swaps the gate's parser layer (the trust boundary named in `policy-gate/v1` §1.2). T2 reported `unverifiable` (`gate-logs/T2-threat-model.log`) and `.oss-scanner/threat_model.md` is untouched. A human should decide whether 0.2.0's new untrusted forms (`coproc`, `[[ ]]`/redirect misreads) change any must-hold property worth recording. My guess: probably not, since 0.2.0 tightens. But that depends on the verdict-diff finding above showing no unexplained loosenings.
- [ ] external dependency: local server sockets — the builder sandbox denies loopback TCP and filesystem Unix socket operations, blocking a green full-suite result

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — `.oss-scanner/threat_model.md:212`: the patch writes the version "bashwalker 0.2.0" into the threat model's property (1). Before this patch the threat model named no walker version. Iteration 1's reasoning relied on that: no version in the text meant no text could go stale on a bump. Now the next bump (0.2.1 is already planned: bashwalker#90, #91) leaves this sentence out of date, or forces a threat-model edit for every bump. Fix: describe the property without a version, for example "the pinned bashwalker treats `coproc` and the misread `[[ ]]` / redirect forms as untrusted". The version-specific history belongs in ADR-0029, which this patch already updates.. Deferred, not addressed here: 2 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
