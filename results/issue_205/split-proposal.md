<!-- pdca:split-proposal v1 -->
# Split proposal — issue 205

## Why this slice is oversized

The third attempt still touched 11 files and had grown from about 37 KB to about 55 KB across two rebuilds. Split the core Bash classification and its budget from the additional command-table semantics. Each child has its own public-classifier regression and can ship with the conservative fallback for forms still outside its coverage.

**Preflight result.** The dependency ordering passes validation. The size advisory rates both children `watch`, the same band as the parent, because each still has high difficulty and two dependency tokens. The split reduces how much behavior each review must establish. It has yet to demonstrate that either child falls into a lower size band.

## Wave sketch

The first child needs both #204 and an nl-shell pin that includes the public work accounting tracked by [bashwalker #91](https://github.com/getwyrd/bashwalker/issues/91). PDCA holds both child bundles before Do until their doctor dependency is registered and passes. Confirm both prerequisites are on the effective Do/Check base before clearing that hold. The proposal's scheduling fields encode edges between its children. Carry #204 into the first child's materialised brief. The second child depends on the first because it uses the same classifier and shared budget. Both touch the rule file and reviewed command data, so build them in successive waves. Before admitting #206 to a subsequent wave, confirm that its base contains both accepted children.

<!-- pdca:child child-1 -->
# Brief — bounded classification of literal Bash text

- **Slug:** gate-classify-literal-bash-text
- **Defect / goal:** Readable Bash text currently receives the unreadable-code floor. The gate needs to apply the full policy to supported literal text while keeping the work for one classification bounded.
- **Success criterion:** `tests/test_gate_text.py` shows that proven literal Bash command text and supported literal shell stdin get their origin-specific verdict through the public classifier. Unknown input keeps the decision B fallback, and a single work budget covers the top-level walk and every nested walk. A benign workload fits on its own and reports decision C with its budget reason when the combined allowance is exhausted. Tests distinguish policy reasons from generic classifier failures.
- **Falsifiability:** On saved base `eff3be440408`, `bash -c 'true'` reaches the unreadable-code floor, while `true` gets its ordinary verdict. Repeat this precheck after the standalone pin update and confirm the aggregate budget check can also fail on that base. C4 runs the new test file through pytest, retains the tests during reversal, and keeps both prerequisites on the red leg. Run the new file independently of updates to existing tests.
- **Invariant to restore:** Proven executable Bash text receives the full gate policy under its original context. The gate preserves conservative treatment of uncertainty and applies one work bound per top-level classification. See `docs/design/specs/policy-gate/v1.md:53`, ADR-0013, ADR-0015, and ADR-0029.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Ordering note:** Requires #204 and the standalone nl-shell pin update for [bashwalker #91](https://github.com/getwyrd/bashwalker/issues/91). Plan exit stays blocked until the new dependency check passes and the effective base contains both changes.
- **Reproduction:** Compare public classifier results for `true` and `bash -c 'true'` with proposal origin and `target_id="ubuntu-26.04"`. Run the classification without invoking a shell.
- **Scope (one logical fix) / out of scope:** Cover full-pipeline classification of proven immediate literal Bash text and known literal shell stdin, preservation of the reviewed fallback for forms whose semantics remain unresolved, and shared work accounting. Update the pertinent rows, vectors, spec, threat model, and tests. The standalone dependency pin, extra grammars, runtime command-word handling, decision B′, and #206's stored code and protected variable work are out of scope.
- **External dependencies:** `tree-sitter-bash`, `bashwalker-work-count`
- **Test file:** tests/test_gate_text.py
- **Difficulty:** high
- **Surfaces:** data
- **Citations expected:** Mirror the order of `_classify` and its failure semantics in `src/nl_shell/gate/__init__.py:134-208` and use the explicit target setup in `tests/test_gate_commands.py:9-12`. `src/nl_shell/gate/parse.py:212-229` is the current walker adapter. Recheck line numbers on the effective base.
- **Prior-art check:** See the parent brief's path-based results and the #204 implementation in PR #282. Recheck the walker adapter and the exact pin on the effective base.
- **Milestone / ADRs:** M1. ADR-0013, ADR-0015, ADR-0023, ADR-0029.
- **Disposition hint:** new-feature
<!-- pdca:end child-1 -->

<!-- pdca:child child-2 -->
# Brief — classify additional text forms and runtime command words

- **Slug:** gate-classify-text-operands
- **Defect / goal:** The conservative fallback still covers text and runtime values whose relevant policy facts can sometimes be proven. Extend the reviewed command rules to classify those facts while preserving the fallback for uncertainty.
- **Success criterion:** `tests/test_gate_text_operands.py` verifies the reviewed grammars, runtime command-word handling, and decision B′ through the public classifier. A fully understood operand gets the matching policy verdict. Partial information can only raise the decision B floor, using facts the parser can establish. Unresolved or unsupported input keeps conservative treatment. The shared budget still covers any newly supported nested classification.
- **Falsifiability:** The saved #204 base gives benign `env -S 'true'` the unreadable-code floor. The first child's scope leaves that grammar on decision B, so the new grammar test must still fail with this child's production changes reverted. Confirm this on the first child's accepted base. Use ordinary pytest tests with an explicit Ubuntu 26.04 target, inert operands, and test policy fixtures for rejection assertions. Exercise the new file independently of edits to earlier assertions. C4 keeps the new tests and reverts only this child's production changes.
- **Invariant to restore:** Each reviewed operand gets the policy decision supported by its grammar and the available facts. The gate applies its conservative floor to remaining uncertainty and preserves the per-classification work bound. See `docs/design/specs/policy-gate/v1.md:53` and `:112`, ADR-0013, and ADR-0015.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Ordering note:** Build after the first child on its accepted result, including the shared work budget and its prerequisites.
- **Reproduction:** Compare public classifier results for `true` and `env -S 'true'` with proposal origin and `target_id="ubuntu-26.04"`. Assert the readable operand agrees with its ordinary policy verdict when the proposed support is installed. No command execution is needed.
- **Scope (one logical fix) / out of scope:** Extend the reviewed rows for partial evidence, the reviewed `env -S` and arithmetic/name grammars, and runtime command words. Cover conservative results for unsupported or unresolved operands. Adjust vectors, spec, threat model, and tests for those rows. Keep #206's stored code and additional protected variable handling, new walker coverage, and the standalone dependency pin out of this slice.
- **External dependencies:** `tree-sitter-bash`, `bashwalker-work-count`
- **Test file:** tests/test_gate_text_operands.py
- **Difficulty:** high
- **Surfaces:** data
- **Citations expected:** Use the public classifier and target fixture cited in the first child. Cite the accepted first child's classification entry point and the relevant reviewed command rows on this child's effective base.
- **Prior-art check:** See the parent brief's path-based results and the #204 rule-table work in PR #282. Check affected paths again on the first child's accepted base.
- **Milestone / ADRs:** M1. ADR-0013, ADR-0015, ADR-0023, ADR-0029.
- **Disposition hint:** new-feature
- **Depends on:** child-1
<!-- pdca:end child-2 -->
