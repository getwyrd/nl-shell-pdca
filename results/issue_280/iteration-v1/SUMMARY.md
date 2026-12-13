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
- T2 security-relevant change also updates the threat model: unverifiable — security-relevant paths changed without a threat-model update: pyproject.toml — decide at sign-off whether .oss-scanner/
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

**Task under review:** issue 280. Bump nl-shell's policy-gate walker from `bashwalker==0.1.5` / `tree-sitter==0.26.1` to `bashwalker==0.2.0` / `tree-sitter==0.27.0` (`tree-sitter-bash==0.25.1` stays) in `pyproject.toml:20-22`. Add `tests/test_bashwalker_pin.py`. Teach the rule-2 oracle `_tree_counts` that a single-bracket `[ … ]` test is a simple command. Record the bump in ADR-0029's Consequences.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief names the defect (`pyproject.toml:20-22`), the failing test and its input, three testable assertions, a red/green leg and a scope fence. The ADR-0029 verdict-diff duty (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`) is stated explicitly. |
| C2 Reproduction (red pre-fix) | PASS | I re-ran it myself after `git stash` in `$PDCA_TARGET`, using the instance venv (bashwalker 0.2.0, tree-sitter 0.27.0, tree-sitter-bash 0.25.1). Two failures, both as the brief predicts: `tests/test_policy_gate.py:376` fails on `[[ $x =~ ^a ]] && [[ -n x ]] && [ -f x ]` with `assert 1 == 0`; `tests/test_bashwalker_pin.py:20` fails with `['bashwalker==0.1.5'] == ['bashwalker==0.2.0']`. |
| C3 Change | PASS | The patch stays in scope. It changes the three pins (`pyproject.toml:20-22`, comment kept) and one `or` clause in `_tree_counts` (`tests/test_policy_gate.py:341-343`). It adds the new pin test and one ADR sentence (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:60-61`). It does not touch `src/` and changes no other expectation. |
| C4 Verification (red→green) | PASS | `gate-logs/C4-verify.log` shows green at 181/181 and red at 1 failed (the pin test). My own re-run agrees: stashed, the pin test is red; after `git stash pop`, `tests/test_policy_gate.py` plus `tests/test_bashwalker_pin.py` pass 181/181 and the pin test passes alone. |
| C5 Causal adequacy | PASS | The cause is removed, not guarded: the pins move to the installed walker, and the oracle now counts `[` test_commands. I probed `_tree_counts`: `[ -f x ]`→1, `[[ -f x ]]`→0, `if [ -f x ]; then :; fi`→2, `echo "$([ -f x ])"`→2, which matches 0.2.0 reporting `[` as an invocation (#50). There is no capability probe or runtime guard, so the smell test does not fire. |
| T1 Structure | PASS | The new test reads `pyproject.toml` with `tomllib` inside the test function and uses only stdlib plus `importlib.metadata`, with no new `nl_shell` import (`tests/test_bashwalker_pin.py:1-26`). It checks (1) exact pins equal the installed versions, (2) the tree-sitter pins equal `requires("bashwalker")`, and (3) bashwalker is pinned to `0.2.0`, exactly as the brief asks. |
| T2 Shape | NEEDS-HUMAN | Decide whether `.oss-scanner/threat_model.md` needs a change. The T2 gate is `unverifiable` because `pyproject.toml` (security-relevant) changed without a threat-model touch (`gate-logs/T2-threat-model.log`). The threat model names no walker version (`.oss-scanner/threat_model.md:26,207-209` mention only "pinned tree-sitter-bash"), so no text goes stale. But the gate's parse layer changes, and whether a property moves depends on the 0.1.5→0.2.0 verdict diff (see Validation). |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: 1506 passed, 1 skipped, 0 failed. That is the brief's 1506 tests at Plan (1504 passed, 1 skipped, 1 failed) plus the one new test, all green, so no other expectation was changed or broken. The forkpty DeprecationWarnings come from `tests/test_session.py` and are unrelated to this change. |
| T4 Contribution | N/A | The `T4-contribution` row is `deferred` (`gate-logs/T4-contribution.log`): `pr-description.md` has not been drafted yet by design, and the gate re-runs it at publish. The companion `host-docs` row passed: docs immutability OK, 0 broken links, ADR index 0 problems (`gate-logs/host-docs.log`), so the in-place ADR-0029 Consequences edit is allowed. |
| T5 Judgment | PASS | The tests are sound. `for_package` splits on the first character that is not a name character, so `tree-sitter==0.27.0` keys to `tree-sitter` and the `pytest>=8; extra == "dev"` requirement is filtered out. Pin equality is checked as exact `==` strings. One minor, non-blocking point: the ADR sentence defers to "the upgrade PR" instead of naming the loosenings, as the 0.1.5 bullet does. Prior-art check: the target is a single-commit copy (`aa36b0b`), so `git log -- pyproject.toml` cannot be re-checked here; the brief cites `e77b113` (#255) and `f1343d6` (#254), with no open PR on the pins. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that the ADR-0029 verdict diff exists and that every looser verdict is a line 0.1.5 misread. ADR-0029:42-46 and the brief make this diff mandatory: corpus = `tests/` literals plus Rule 4 combos × 5 prefixes, `origin` proposal and typed, with unchanged/stricter/looser counts. It lives in the withheld build notes and no gate checks it. I could not reproduce it: the review sandbox has only 0.2.0 installed, and 0.1.5 is not available. If this is not cleared, the bump could silently loosen a security gate. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 280 / bashwalker-0.2.0

I re-ran the proof, read-only, using the instance venv (`nl-shell-pdca/.venv`: bashwalker 0.2.0, tree-sitter 0.27.0, tree-sitter-bash 0.25.1; `requires("bashwalker")` = `['tree-sitter==0.27.0', 'tree-sitter-bash==0.25.1', 'pytest>=8; extra == "dev"']`). `nl_shell` resolved to `$PDCA_TARGET/src`. `tests/test_bashwalker_pin.py` and `tests/test_policy_gate.py -k rule2` are green on the patched target (10 passed).

## What I tried to refute

- **Red→green evidence, attempted and could not refute.** `gate-logs/C4-verify.log` shows the red leg failing at `tests/test_bashwalker_pin.py:20` (`['bashwalker==0.1.5'] != ['bashwalker==0.2.0']`). That is a real metadata-vs-pyproject mismatch, not a tautology. The test reads the real `pyproject.toml` via `parents[1]` and the real installed metadata. It does not mirror production. `pyproject.toml:20-21` is the production hunk under test. The `for_package` split at `tests/test_bashwalker_pin.py:16` keeps `tree-sitter` apart from `tree-sitter-bash` (`-` is kept in the name class), so (1) cannot pass by matching the wrong package. Assertion (2) at `:22-24` compares exact spec strings against `requires()`. It would also go red if bashwalker ever stopped listing `tree-sitter-bash`, because `[]` ≠ `['tree-sitter-bash==…']`. That is the strict direction, which is what we want.
- **The `_tree_counts` oracle (`tests/test_policy_gate.py:341-343`), attempted and could not refute.** I re-implemented the pre-patch oracle and ran it over all 1497 `all_inputs()` against the 0.2.0 walker. It mismatches on exactly one input, the brief's `[[ $x =~ ^a ]] && [[ -n x ]] && [ -f x ]` (0 vs 1). The patched oracle mismatches on none. So the rule2 red at Plan was real, and the change fixes only that. I then compared the patched oracle with `shell_layer(...).invocations` on 31 more bracket edge cases. All 31 agree. They covered:
  - `[ ]`, `! [ x ]`, `[ a ] >out`, `[ a ] | cat`, `[ a ] &`, `coproc [ a ]`, `f() [ a ]`
  - `if`/`while` conditions, and `[` inside `$( )`
  - `[ "$(rm x)" = y ]` (2), `[ -f x ] || [ $(rm y) ]` (3)
  - the escaped and quoted forms `\[ a ]` and `'[' a ]`
  - the malformed forms `[ a`, `[ a ]]`, `[[ a ]`
  
  I found no input where `node.children[0]` breaks (no empty `test_command`, and no leading `extra` child).
- **"Every other test passes unchanged", consistent with the evidence.** At Plan the count was 1504 passed + 1 failed. T3 shows 1506 passed, 1 skipped (`gate-logs/T3-suite.log`). That is the 1505 old tests plus the new pin test, so no other expectation was edited. The diff agrees: the only change to `tests/test_policy_gate.py` is the oracle.

## Findings

- NEEDS-HUMAN [impl] — `tests/test_policy_gate.py:341-343`: the new single-bracket branch is exercised by exactly **one** corpus input, the brief's mixed `[[ … ]] && [ -f x ]` line. No other `all_inputs()` entry contains a single-bracket test. So 0.2.0's new behaviour (#50, one invocation per `[ … ]`) is pinned by one assertion in Rule 2. Regressions that change how `[` is counted when it carries a command substitution (`[ "$(rm x)" = y ]` → 2) or sits in a condition (`if [ -f x ]; then :; fi` → 2) are not covered by the corpus. These inputs all agree today, so this is a coverage gap, not a defect. Cheap fix: add a few of them to `KIND_COVERAGE` or `REGRESSION`.
- NEEDS-HUMAN [human] — The verdict diff required by ADR-0029 (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`) is **not covered by any gate**, and I cannot see it: build notes are withheld, and `pr-description.md` is not drafted (T4 is `deferred`, `gate-logs/T4-contribution.log`). The new ADR sentence at `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:60-61` says 0.2.0 "changed verdicts … as listed in the upgrade PR". Nothing in this round's evidence shows that list exists, or that every looser verdict has a reason. Unlike the 0.1.5 sentence just above it, the new one names no loosening classes. Whoever signs off must check the unchanged / stricter / looser counts and each looser reason before accepting. In particular, any loosening from the #80/#83/#86 `[[ ]]`/redirect changes or the #66/#67 assignment-role changes that is not a 0.1.5 misread is a finding under the brief.
- NEEDS-HUMAN [human] — `pyproject.toml:20-21` swaps the gate's parser layer (the trust boundary named in `policy-gate/v1` §1.2). T2 reported `unverifiable` (`gate-logs/T2-threat-model.log`) and `.oss-scanner/threat_model.md` is untouched. A human should decide whether 0.2.0's new untrusted forms (`coproc`, `[[ ]]`/redirect misreads) change any must-hold property worth recording. My guess: probably not, since 0.2.0 tightens. But that depends on the verdict-diff finding above showing no unexplained loosenings.

## Not refuted

I tried four lines of attack and none succeeded: a tautology in the pin test, a mismatch between the oracle and the walker on bracket edge cases, a hidden change to another test's expectations, and a production path not being exercised. The patch does what the brief asks for the parts I can check. The verdict-diff part rests on evidence I could not see.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Security review (advisory): issue 280, bashwalker 0.2.0

**Attacker-reachable inputs this diff touches:** the model's proposal (threat model "Where untrusted input enters" item 5) and typed input, both indirectly. `pyproject.toml:20-21` swaps the parser/walker that `nl_shell.gate.classify` runs on every command (`src/nl_shell/gate/parse.py:19-34`). The test-helper change (`tests/test_policy_gate.py:341-343`) and the new pin test do not reach runtime. The ADR edit is prose only.

**Verdict: no finding.** Details:

- **What I checked.** The risk with a walker bump is a looser verdict: the gate breaks "the gate assumes nothing is safe until it has proof", or a step gets "classed lower" (High). The command layer is still a stub (`src/nl_shell/gate/rules.py:26-28`, every invocation is `mutating`), so a looser verdict could only come from the shell layer: a rejected proposal that is now accepted, decision C dropping to a plain class, or session-altering dropping to mutating. I ran `classify` from the target source with `origin="proposal"` and `origin="typed"`. I used the instance venv's bashwalker 0.2.0 and compared it with 0.1.5 from the local uv cache, on the same tree-sitter 0.27.0. The probes (28 inputs × 2 origins) covered:
  - assignment roles (#66/#67): `PATH=/tmp/x`, `PATH=/tmp/x ls`, `a=b; PATH=/tmp/x`, `x=1 PATH=/tmp y`, `export`/`declare`/`readonly`/`typeset`/`local PATH=…`, `PATH+=`, `PATH[0]=`, `PROMPT_COMMAND=x`, `BASH_ENV=x bash`;
  - `coproc` (#51);
  - `[ … ]` vs `[[ … ]]`, including with `$(rm x)`, `3>&1` and `>/dev/tcp/…`;
  - `f(){ :; }`.

  No class or `rejected` flag got looser. The changes I found are stricter or only change the reason text:
  - `coproc …` gains the reason "coproc, whose command runs in a subshell the walker does not model". It was already rejected as a proposal and is `mutating` when typed.
  - `[ -f x ]` now gives an invocation for `[`. The reason changes from "no simple command to class" to "not allowlisted", and the class stays `mutating`.
  - Assignment-role inputs: the same verdicts on both versions. `PATH=/tmp/x` stays `session-altering`.

  This is a sample, not the full corpus diff the brief asks for. That diff is in build notes, which I was not given. The human should check its "looser" count at sign-off; I make no claim about it here.
- **Pin integrity (ADR-0029 invariant).** The installed 0.2.0 METADATA requires `tree-sitter==0.27.0` and `tree-sitter-bash==0.25.1`. These match `pyproject.toml:20-22`, so the gate runs on the walker and grammar the pin names. Pins are exact (`==`) but not hash-locked. That was already true before this patch and the diff does not change it, so it is not a finding here.
- **Rule 2 oracle (`tests/test_policy_gate.py:341-343`).** The helper now counts a `test_command` whose first child is `[` as one simple command, and does not count `[[`. This matches bash: `[` is a builtin command, and `[[` is a keyword. The oracle is stricter than before: it now expects an invocation the walker must produce, so a walker that drops the `[` invocation fails the test. `node.children[0]` cannot raise, because a `test_command` always has its opening token. The test does not weaken property (2).
- **New pin test (`tests/test_bashwalker_pin.py:7-26`).** It reads files and metadata only and runs no attacker input. If the requirement format is unexpected, the test fails loudly rather than passing.
- **Forward note, not a finding.** `[ … ]` is now an invocation that reaches `rules.classify`, `live.resolve` and `sensitive.check` (`src/nl_shell/gate/__init__.py:199-206`). Today that is harmless, because the stub makes it `mutating`. When #198 adds the allowlist, an allowlisted `[` (or `test`) will let `[ -r path ]` act as a file-existence and permission oracle. #198 should decide whether that probe counts as a sensitive-location read. It is out of scope for this diff.
- **T2 gate ("unverifiable", `gate-logs/T2-threat-model.log`).** The threat model says only "the pinned tree-sitter-bash" and names no version or walker internals. It lists `coproc` nowhere, and the walker now rejects it, which is stricter. The bump needs no threat-model update.

No NEEDS-HUMAN items.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T2 Shape — Decide whether `.oss-scanner/threat_model.md` needs a change. The T2 gate is `unverifiable` because `pyproject.toml` (security-relevant) changed without a threat-model touch (`gate-logs/T2-threat-model.log`). The threat model names no walker version (`.oss-scanner/threat_model.md:26,207-209` mention only "pinned tree-sitter-bash"), so no text goes stale. But the gate's parse layer changes, and whether a property moves depends on the 0.1.5→0.2.0 verdict diff (see Validation).
- [ ] Validation — fitness-to-purpose — Confirm that the ADR-0029 verdict diff exists and that every looser verdict is a line 0.1.5 misread. ADR-0029:42-46 and the brief make this diff mandatory: corpus = `tests/` literals plus Rule 4 combos × 5 prefixes, `origin` proposal and typed, with unchanged/stricter/looser counts. It lives in the withheld build notes and no gate checks it. I could not reproduce it: the review sandbox has only 0.2.0 installed, and 0.1.5 is not available. If this is not cleared, the bump could silently loosen a security gate.
- [ ] `tests/test_policy_gate.py:341-343`: the new single-bracket branch is exercised by exactly **one** corpus input, the brief's mixed `[[ … ]] && [ -f x ]` line. No other `all_inputs()` entry contains a single-bracket test. So 0.2.0's new behaviour (#50, one invocation per `[ … ]`) is pinned by one assertion in Rule 2. Regressions that change how `[` is counted when it carries a command substitution (`[ "$(rm x)" = y ]` → 2) or sits in a condition (`if [ -f x ]; then :; fi` → 2) are not covered by the corpus. These inputs all agree today, so this is a coverage gap, not a defect. Cheap fix: add a few of them to `KIND_COVERAGE` or `REGRESSION`.
- [ ] The verdict diff required by ADR-0029 (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:42-46`) is **not covered by any gate**, and I cannot see it: build notes are withheld, and `pr-description.md` is not drafted (T4 is `deferred`, `gate-logs/T4-contribution.log`). The new ADR sentence at `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:60-61` says 0.2.0 "changed verdicts … as listed in the upgrade PR". Nothing in this round's evidence shows that list exists, or that every looser verdict has a reason. Unlike the 0.1.5 sentence just above it, the new one names no loosening classes. Whoever signs off must check the unchanged / stricter / looser counts and each looser reason before accepting. In particular, any loosening from the #80/#83/#86 `[[ ]]`/redirect changes or the #66/#67 assignment-role changes that is not a 0.1.5 misread is a finding under the brief.
- [ ] `pyproject.toml:20-21` swaps the gate's parser layer (the trust boundary named in `policy-gate/v1` §1.2). T2 reported `unverifiable` (`gate-logs/T2-threat-model.log`) and `.oss-scanner/threat_model.md` is untouched. A human should decide whether 0.2.0's new untrusted forms (`coproc`, `[[ ]]`/redirect misreads) change any must-hold property worth recording. My guess: probably not, since 0.2.0 tightens. But that depends on the verdict-diff finding above showing no unexplained loosenings.
- [ ] T2 security-relevant change also updates the threat model unverifiable — security-relevant paths changed without a threat-model update: pyproject.toml — decide at sign-off whether .oss-scanner/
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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — T2 Shape — Decide whether `.oss-scanner/threat_model.md` needs a change. The T2 gate is `unverifiable` because `pyproject.toml` (security-relevant) changed without a threat-model touch (`gate-logs/T2-threat-model.log`). The threat model names no walker version (`.oss-scanner/threat_model.md:26,207-209` mention only "pinned tree-sitter-bash"), so no text goes stale. But the gate's parse layer changes, and whether a property moves depends on the 0.1.5→0.2.0 verdict diff (see Validation).; `tests/test_policy_gate.py:341-343`: the new single-bracket branch is exercised by exactly **one** corpus input, the brief's mixed `[[ … ]] && [ -f x ]` line. No other `all_inputs()` entry contains a single-bracket test. So 0.2.0's new behaviour (#50, one invocation per `[ … ]`) is pinned by one assertion in Rule 2. Regressions that change how `[` is counted when it carries a command substitution (`[ "$(rm x)" = y ]` → 2) or sits in a condition (`if [ -f x ]; then :; fi` → 2) are not covered by the corpus. These inputs all agree today, so this is a coverage gap, not a defect. Cheap fix: add a few of them to `KIND_COVERAGE` or `REGRESSION`.. Deferred, not addressed here: 3 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
