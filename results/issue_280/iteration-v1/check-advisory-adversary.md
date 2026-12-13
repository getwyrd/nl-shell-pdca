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
