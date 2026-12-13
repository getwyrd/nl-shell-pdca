# Brief — issue 205 / gate-read-command-text (split parent)

**Plan status — Split accepted.** [#284](https://github.com/getwyrd/nl-shell/issues/284) covers bounded classification of literal Bash text. [#285](https://github.com/getwyrd/nl-shell/issues/285) adds the remaining grammars and runtime command-word handling on top of #284. The [split proposal](split-proposal.md) records the child scopes and verification. The original classification requirements below provide context for the children.

- **Slug:** gate-read-command-text
- **Defect:** [Issue #205](https://github.com/getwyrd/nl-shell/issues/205). The command-table engine from #204 applies its unreadable-code fallback to text it could classify. It also lacks a single budget for the outer walk and any nested analysis. On the saved base, `rules.py:374-380` applies the fallback, while `parse.py:212-217` calls bashwalker's `walk()` with its own limit per call.
- **Success criterion:** GitHub issues #284 and #285 are filed as children of #205, with planned bundles for both. The #284 brief depends on #204, and the #285 brief depends on #284. The children carry the production success criteria and their own C4 regressions.
- **Falsifiability:** Verify the GitHub sub-issue links, the split lineage record, the two child briefs, and their parsed dependencies. The parent criterion fails if either child or either scheduling edge is missing. The children carry the production red→green checks.
- **Invariant to restore:** The gate classifies all readable executed content with the same origin-specific policy as top-level text, preserves conservative treatment of uncertainty, and bounds the total analysis performed for one classification. See `docs/design/specs/policy-gate/v1.md:53` (§1), `:112` (§4), and `:163` (§5), ADR-0013, ADR-0015, ADR-0029 §Decision, and `.oss-scanner/threat_model.md:121`.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Ordering note:** #204 supplies the command table, text effects, and target selection. The saved wave base `eff3be440408` includes the head of [#204's PR](https://github.com/getwyrd/nl-shell/pull/282). #284 also requires a standalone nl-shell pin update under ADR-0029, which depends on [bashwalker #91](https://github.com/getwyrd/bashwalker/issues/91). If the pin update ships in the same run, add its nl-shell issue ID to #284 when assigned. Reconfirm the children's effective bases before letting them enter Do.
- **Surfaces:** data
- **Difficulty:** high
- **Scope:** Immediate text execution in the gate pipeline, text-effect rules, and the reviewed target rows. Cover literal Bash text, literal shell stdin where the row declares it, conservative treatment of unsupported grammars and opaque sources, severity increases from trustworthy partial evidence, the reviewed `env -S` and arithmetic/name grammars, runtime command words, and whole-classification work accounting. Update the policy-gate spec, threat model, vectors, and relevant tests for those behaviors. Out of scope are stored code and the additional protected-variable name handling assigned to #206, #204's table format and inventory work, walker coverage for constructs outside the reviewed command rules, and the upstream API and dependency pin changes themselves.
- **Repro instruction:** The original classification discrepancy was verified on `eff3be440408` with harmless inputs through the public classifier. The child briefs contain their own reproducible assertions.
- **External dependencies:** none
- **Test file:** The child bundles name their C4 regression files.
- **Citations expected:** Cite final-base `path:line` for each changed behavior. Mirror `_classify`'s policy order at `src/nl_shell/gate/__init__.py:152-208`, including the existing assignment check at `:227` and failure translation at `:134-149`. The parser adapter is `src/nl_shell/gate/parse.py:212-229`. The command policy loader and fallback are `src/nl_shell/gate/rules.py:218-230` and `:374-380`. Follow the target setup in `tests/test_gate_commands.py:9-12`. These line numbers are from the saved base and need refreshing after the pin update.
- **Prior-art check (triage cycles):** Searched by path for the gate parser and rules, target command table and vectors, named test suites, policy-gate spec, and threat model. Main includes the bashwalker extraction (#255), its 0.2.0 upgrade (#281), and the word checks (#268). The open overlap is [PR #282](https://github.com/getwyrd/nl-shell/pull/282), the #204 prerequisite. No closed, unmerged PR matched those paths in the check. The upstream work-accounting proposal is [bashwalker #91](https://github.com/getwyrd/bashwalker/issues/91).
- **Milestone / ADRs:** The live issue is in M1 — 26.04 reference system. Its body references the M0 gate work inherited from #197. ADR-0013, ADR-0015, ADR-0023, and ADR-0029 apply.
- **Disposition hint:** split

## Acceptance coverage

Use ordinary pytest functions that exercise the public classifier, with inert classifier inputs and test policy fixtures where a rejection outcome is needed. The named file runs under C4's standard pytest invocation. Assert the relevant class or floor, rejection status where applicable, and a reason showing which decision the gate reached. Ordinary cases must return a verdict without a `could not class` reason.

| Area | Evidence required |
| --- | --- |
| Readable and opaque input | A harmless readable command gets its regular verdict. Exercise immediate text and known literal stdin through reviewed shell entry points. Unknown text, runtime stdin, uninspected scripts, and each unparsed grammar preserve decision B. |
| Partial information | Exercise a partial input that retains usable policy facts and one whose command identity is unresolved, plus malformed partial input. Class and rejection can rise only from facts the parser can establish. The unreadable floor stays in force in all partial cases. |
| Grammar coverage | Check benign inputs in the reviewed `env -S` and Bash-text forms. Cover each arithmetic/name operand family with synthetic data, including writes reported to the existing protected-name policy and unknown content that retains the fallback. |
| Runtime command words | For each reviewed row that forwards command-position values, show that a statically known inert value receives the same policy decision as the corresponding direct input. Exercise unresolved values separately and require the conservative verdict. |
| Whole-pipeline policy | Exercise recursive policy checks beyond command rules, including origin-dependent decisions and assignment handling. Use inert fixtures to distinguish a real policy rejection from a generic classifier failure. |
| Shared budget | Prove through the public verdict that a benign nested input fits on its own and that exhausting the shared allowance across sibling walks yields decision C with its budget reason. Cover bounded completion for deep nesting. Use a loose 10-second hang guard as described in the issue body. The work-budget verdict is the deterministic assertion. |

## Verification before handoff

C4, T3, and T4 gate this bundle. The threat-model touch check is advisory. C4 selects changed `tests/test_*.py` files and keeps them for the red leg. The driver reconstructs the patched worktree on the folded prerequisite base before C4 starts. C4 reverses this bundle's changes in that worktree, so the red leg keeps #204 and the separate pin update. See `engine/scripts/run-verify.sh:130-149`, `:156-166`, `:184-205`, and `src/pdca_harness/worktree.py:76-100`, `:241-287` in the harness.

The child handoffs remain blocked until the supported version is pinned and the `bashwalker-work-count` doctor dependency is registered and passes. Recheck the cited source, the baseline on the reconstructed base, and the whole-budget test there before handing either child to Do.

## STOP discipline

Draft PR only until Check sign-off. The human marks the PR ready and merges it.
