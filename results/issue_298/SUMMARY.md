# Result — issue 298 / gate-env-split-string

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The Ubuntu `env` rule declares split-string options but passes their literal payload to the generic code fallback. On `931247c` see `targets/ubuntu-26.04/commands.toml:229-240` and `src/nl_shell/gate/rules.py:448-450,498-501,749-752`.
- Success criterion: `tests/test_gate_env_split.py` proves that reviewed uutils split strings contribute the effective inner policy at the `env` wrapper floor, after processing inherited and decoded options and assignments. Unproven syntax or runtime values retain at least `destructive` with `runs code the gate cannot read` (decision B) and independent rejections. Preserve the existing proposal rejection for possible elevation that the pre-existing whole-word split fallback independently identifies, including `env -S sudo true`. Verify class, reasons and rejection for both origins and shared walker and command exhaustion through a reviewed nested Bash route.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Reviewed Ubuntu uutils `env` split handling, matching target vectors, and the supported boundary in spec §4.1 and the threat model. The fallback covers unreviewed grouped flags, optional forms and uncertain command boundaries. Out of scope are arithmetic/name operands, new runtime forwarding forms, B′, #206 and version pins. The split grammar is Ubuntu's uutils behaviour, so the target row selects it and shared code names no OS (ADR-0023). This is v1 work: §4 already requires these wrappers to be classed by their inner command, and §4.1 lists the remaining command-text grammars as pending (`docs/design/specs/policy-gate/v1.md:122-125,186-187`). Update architecture §8.3 (`docs/design/architecture/08-crosscutting-concepts.md`) in the same PR if its description of the gate changes, as `AGENTS.md` (Docs currency) requires. ADRs are not edited and the walker pin does not change (ADR-0029).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (179 of 339 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/policy-gate/v1.md src/nl_shell/gate/rule
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review #298, which makes the Ubuntu policy gate classify reviewed uutils `env` split strings by their effective argv while preserving conservative floors, refusals, and shared work limits.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm prior art by affected path before sign-off — the brief records the merged and closed-work review, while the disposable target has one synthetic commit and provides no independent history for the gate, policy, test, and documentation paths. The acceptance boundary is explicit (`brief.md:19`, `docs/design/specs/policy-gate/v1.md:301`). |
| C2 Reproduction (red pre-fix) | PASS | With the production changes stashed, the short, long, and empty-with-trailing-argv cases failed on class and reasons in both origins while the direct `true` control passed (`tests/test_gate_env_split.py:54`). |
| C3 Change | PASS | The Ubuntu target owns the grammar selection, and the change stays within the split-string policy and its evidence. Other targets retain the existing fallback (`targets/ubuntu-26.04/commands.toml:247`, `src/nl_shell/gate/rules.py:666`). |
| C4 Verification (red→green) | PASS | The independent rerun produced 179 assertion failures before the fix and all 339 split tests passed after restoration. The separate dependency-pin test passed, and both origins reached decision C with the specific walker or command budget reason in either sibling order (`tests/test_gate_env_split.py:531`, `tests/test_bashwalker_pin.py:10`, `gate-logs/C4-verify.log:7466`). |
| C5 Causal adequacy | PASS | Decoding gives the ordinary assessor the effective argv, so the benign control recovers while uncertain positions and possible launcher contamination retain the floor. Whole-word elevation and decoded assignment and stdin refusals still hold (`src/nl_shell/gate/rules.py:770`, `src/nl_shell/gate/rules.py:895`, `tests/test_gate_env_split.py:339`, `tests/test_gate_env_split.py:347`, `tests/test_gate_env_split.py:360`). |
| T1 Structure | PASS | The decoder works on text and returns argv as data. Bash remains the executor, and classification and budget accounting stay in the shared assessor (`src/nl_shell/gate/uutils_env.py:1`, `src/nl_shell/gate/rules.py:663`). |
| T2 Shape | PASS | The path scan found matching spec, architecture, and threat-model updates. The documented boundary for declared wrappers and the residual gap for undeclared wrappers agree with the policy and tests (`docs/design/specs/policy-gate/v1.md:329`, `docs/design/architecture/08-crosscutting-concepts.md:92`, `.oss-scanner/threat_model.md:298`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The listener-capable gate ran 5,850 tests successfully with two skips. The local rerun had 5,797 passes, 52 socket-permission failures, and three skips. IPv4 socket creation and Unix socket bind were denied in the review sandbox (`gate-logs/T3-suite.log:103`, `tests/test_reader.py:291`, `tests/test_teacher_endpoint.py:186`). |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check and the substantive audit runs at publish. The separate host docs gate and the local rerun passed immutability, all six checker tests, the 94-link check, and the 30-ADR index check (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18`). |
| T5 Judgment | PASS | Tests distinguish undeclared-wrapper parity from the floor for declared wrappers and values reached by the original split pass. Inert argv probes against installed uutils 0.10.0 also agreed on the reviewed quoting, escapes, and comment boundaries (`tests/test_gate_env_split.py:215`, `tests/test_gate_env_split.py:225`, `src/nl_shell/gate/uutils_env.py:28`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm the documented direct-form parity for undeclared wrappers is acceptable for Ubuntu users and that #313 has landed before publishing #298 — the parity leaves child argv unclassified and the ordering determines the base this evidence covers (`docs/design/specs/policy-gate/v1.md:357`, `brief.md:98`). |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: Ubuntu env split-string policy

**I tried to refute the fix and could not.** There are no NEEDS-HUMAN findings. The notes at the end are not defects and do not justify another round.

## Refutation attempts

- **Red→green evidence: holds.** I re-ran it in a scratch venv with the project's pinned dependencies. `tests/test_gate_env_split.py` gives 179 failed and 160 passed on the pre-fix source, and all pass on the patched target, matching the C4 log. The tests call the public `gate.classify` (`tests/test_gate_env_split.py:22-23`), with no mock or copy of the logic. The 160 tests that pass before the fix are mostly preservation cases, as the brief asks.
- **Split decoder (`src/nl_shell/gate/uutils_env.py:28`): could not break it.** I ran about 6,000 accepted random strings through `split` and through the real uutils `env` 0.10.0. They mixed quotes, escapes, `#`, `\c`, `\_`, blanks and line continuations. There were 0 mismatches.
- **Single-pass expansion (`src/nl_shell/gate/uutils_env.py:87`): no unsafe difference.** Of about 4,900 random argument lists compared with the real `env`, 53 differed. Every difference I inspected contained `-u=`, which the real `env` refuses with exit 125, so nothing runs.
- **End to end: no dangerous command was missed.** Of 25,000 random `/usr/bin/env` lines, 4,631 really ran the marker command with `-r` among its arguments. The gate classed 6 of these below `destructive`, all of the form `rm -- … rm -r k`, where `-r` is a file name.
- **Quoting between bash and the gate: no mismatch.** I compared 728 randomly quoted `env -S` lines that the gate accepts with the arguments real bash passes, and all were equal.
- **Lost refusals against the base: none unjustified in the cases I read.** In 25,283 generated lines, 85 lost a rejection or the `privileged` class. I read the 28 shortest. They follow from the decoded argv, for example `env -S 'rm -r x' SUDO_PROMPT=x`, where `SUDO_PROMPT=x` is now an operand of `rm`.
- **Iteration 4 request: met.** `env -S 'ionice -c' 3 -c $Y printf x` equals its direct form, and the declared-wrapper pair keeps the floor (`tests/test_gate_env_split.py:215`). The spec, threat model and architecture §8.3 now limit the claim to wrappers with an `argv` or `replace-argv` row. The other documented examples I ran behave as written, including `A=1 env -S 'sudo -S true'` and `HOME=-Srm; env ~ -r x`.

## Notes (no action needed for this PR)

- **One documented rule has no test.** I made 27 one-line changes to the fix, and 23 were caught by the split and command tests. If `expanded and` is removed at `src/nl_shell/gate/rules.py:772`, all gate and target tests still pass (4,415). Plain `env --argv0=x true` would then rise from `mutating` to `destructive`, although spec §4.1 (`docs/design/specs/policy-gate/v1.md:344-345`) says such options are classed as in the direct form. This can only raise a class, so it is at most a P3 follow-up.
- **The other three surviving changes look harmless.** From reading the code, they are redundant with another check or can only keep the floor more often. They are the `not elevated` check in `split_string`, the `takes_value` reset at `src/nl_shell/gate/uutils_env.py:106`, and the `a`/`f` entries in `_VALUE_LETTERS`.

## Limits

- I did not re-run the full T3 suite. I relied on its log (5,850 passed, 2 skipped).
- The comparison covers only the `env` installed here, which reports uutils 0.10.0. The threat model already records that the gate does not check the installed version.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory review — security-review — NOT COMPLETED

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-advisory-security-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm prior art by affected path before sign-off — the brief records the merged and closed-work review, while the disposable target has one synthetic commit and provides no independent history for the gate, policy, test, and documentation paths. The acceptance boundary is explicit (`brief.md:19`, `docs/design/specs/policy-gate/v1.md:301`).
- [x] Validation — fitness-to-purpose — Confirm the documented direct-form parity for undeclared wrappers is acceptable for Ubuntu users and that #313 has landed before publishing #298 — the parity leaves child argv unclassified and the ordering determines the base this evidence covers (`docs/design/specs/policy-gate/v1.md:357`, `brief.md:98`).
- [x] leaf produced no usable verdict (needs a human) — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.
- [x] The source supports the `env` fallback diagnosis (`targets/ubuntu-26.04/commands.toml:229–240`, `src/nl_shell/gate/rules.py:448–450,498–501`), but the brief identifies its tracker item as #298 (`brief.md:19`) and lists #301 as a conflict (`brief.md:10–11`). The requested review is for #301. Reconcile the issue and brief, and supply its tracker snapshot. `notes.json` and `sources/` are absent, so the claimed tracker support at `brief.md:34` and any maintainer constraints remain unverified.
- [x] The red-to-green cases can pass while dropping options that precede the split. `brief.md:5` promises inherited and decoded option handling, but every specified split probe starts with the split option (`brief.md:6,25–30`). The current scan returns previously collected options separately from the remaining operands (`src/nl_shell/gate/rules.py:672–674,749–751`). Require a direct-argv comparison with an original option before the split whose policy effect the test can observe.
- [x] The nested Bash acceptance cases expand the launcher proof. `brief.md:13` scopes the work to `env` split handling, while `brief.md:28,30` expect a decoded route to reach Bash assessment. Today the launcher proof starts from a shell invocation and requires the exact clean prefix. Ordinary argv recursion drops that proof (`src/nl_shell/gate/rules.py:424,446,560–578,765–774`). Name which decoded launcher shapes qualify and require a paired clean control for the loader-assignment case. Its opaque result alone also passes when decoded launchers never reach Bash assessment.
- [x] The acceptance base for the loader cases is underspecified. The target resolves to `getwyrd/nl-shell @ main` at `931247c`, and #291 resolves as `COMPLETE` (`dependency-state.json:1–6`). `brief.md:10–11` treats #295 as an earlier conflicting wave, but `brief.md:30` assumes its behavior on the effective base. Make #295 an explicit prerequisite if those cases are required for acceptance, or give separate expectations for bases with and without its guard.
- [x] size backstop — this slice is behaving oversized: 4 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C3 Change — Decide whether #298 should also lower the floor for Bash scripts read from fd 0 — the split-decoded here-string probe changed from `destructive` to `mutating` in both origins, while the brief leaves stdin unpinned and the new spec promises the literal `-c` route (`src/nl_shell/gate/rules.py:789`, `src/nl_shell/gate/rules.py:962`, `docs/design/specs/policy-gate/v1.md:341`).
- [x] `src/nl_shell/gate/rules.py:888` — **A loader variable set inside the split string now loses the unreadable-code floor.**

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
- By / date: Eduard Ralph / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
