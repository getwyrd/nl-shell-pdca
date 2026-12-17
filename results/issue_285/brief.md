# Brief — issue 285 / gate-classify-text-operands

- **Slug:** gate-classify-text-operands
- **Defect:** Reviewed Ubuntu 26.04 command forms still receive an unreadable-code fallback or lack an independently supported policy decision. The last sign-off identified four separately reviewable changes after two rebuilds.
- **Success criterion:** Four GitHub sub-issues of #285 each have a child brief naming an independently testable public-classifier regression for C4. Together they cover reviewed `env` split strings, arithmetic and subscripted names, runtime command forwarding, and raises-only B′ partial evidence under the existing work bounds.
- **Falsifiability:** On the saved #291/#292 integration base `7269ca2`, the public classifier gives benign literal env and shell forwarding the unreadable-code reason, rejects a literal arithmetic expression in proposal origin, and leaves independently reviewable facts in partial text at decision B. The four child briefs name separate pytest files and assertion-level red cases on that base.
- **Invariant to restore:** A reviewed operand contributes only policy facts established by its grammar. Uncertainty retains the applicable floor and existing rejections, and all nested assessments share one classification-wide work bound. See `docs/design/specs/policy-gate/v1.md:53-77`, `:122-154`, `:181-187` on `7269ca2` and ADR-0013, ADR-0015 and ADR-0029.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Ordering note:** The split is reviewed against the integration tip `7269ca2`, containing the accepted results for #291 and #292. The child waves are [#298 — env split strings](https://github.com/getwyrd/nl-shell/issues/298), [#299 — arithmetic and names](https://github.com/getwyrd/nl-shell/issues/299), [#300 — runtime forwarding](https://github.com/getwyrd/nl-shell/issues/300), and [#301 — B′ partial evidence](https://github.com/getwyrd/nl-shell/issues/301), in that order. The children share gate, target and spec paths.
- **Surfaces:** data
- **Difficulty:** high
- **Scope:** Decompose the tracker scope into four independently tested child briefs. Out of scope are a combined implementation in this bundle, standalone walker changes, dependency pinning, file-backed script contents, and #206's stored code and additional protected names.
- **Repro instruction:** Classify `env -S 'true'` on `7269ca2` with proposal origin and `target_id="ubuntu-26.04"` and compare class and reasons with direct `true`. Record the assertion-level reproductions separately in the child briefs.
- **External dependencies:** none
- **Test file:** The four child files named in `split-proposal.md`.
- **Citations expected:** On `7269ca2`, use `src/nl_shell/gate/__init__.py:138-159` for the public entry point and `:167-201` for the shared nested assessment. The split gives each child its relevant rows and peer callsites.
- **Prior-art check:** Gate code, Ubuntu command rows and vectors, spec, threat model and regression paths show merged PRs #282 and #290 and open prerequisite PRs #293 and #294. The GitHub path filter returned no closed, unmerged matching PR. The saved effective base contains both prerequisite diffs.
- **Milestone / ADRs:** M1. ADR-0013, ADR-0015, ADR-0023, ADR-0029.
- **Disposition hint:** split

## STOP discipline

Draft PRs remain draft until human Check sign-off.
