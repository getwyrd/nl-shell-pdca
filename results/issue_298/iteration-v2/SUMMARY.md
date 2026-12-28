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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (129 of 233 failed), green with it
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

Review Ubuntu 26.04 `env` split-string classification so proven inner commands get the correct confirmation level and uncertain forms keep the conservative floor and independent refusals.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Both origins have falsifiable expectations for the class, reasons and rejection, with explicit boundaries for undecodable strings, stdin and shared work limits (`brief.md:5`, `brief.md:25`, `brief.md:30`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the short, long and empty-string cases failed the public-classifier assertions in both origins. The baseline required destructive confirmation for a benign command (`tests/test_gate_env_split.py:39`, `tests/test_gate_env_split.py:52`, `gate-logs/C4-verify.log:48`). |
| C3 Change | PASS | The evidence supports lowering the floor for proven Ubuntu argv while retaining destructive confirmation for uncertain forms and preserving the independent stdin and proposal refusals (`targets/ubuntu-26.04/commands.toml:246`, `tests/test_gate_env_split.py:222`, `tests/test_gate_env_split.py:235`, `tests/test_gate_env_split.py:248`). |
| C4 Verification (red→green) | PASS | With pinned bashwalker 0.2.1 and tree-sitter-bash 0.25.1 on the disposable base, the independent run went from 129 assertion failures to 233 passes after stash pop, matching both frozen legs (`gate-logs/C4-verify.log:16`, `gate-logs/C4-verify.log:5640`). |
| C5 Causal adequacy | PASS | The evidence supports the missing argv interpretation as the cause. The clean-launcher tests distinguish supported quote escapes, and both exhaustion tests prove that the recovered command stays under the root budgets (`tests/test_gate_env_split.py:293`, `tests/test_gate_env_split.py:348`, `src/nl_shell/gate/rules.py:875`). |
| T1 Structure | PASS | The reviewed grammar is target-selected and assessed through the existing option, assignment and command policy, so the new route shares the enforcement rules and work limits (`targets/ubuntu-26.04/commands.toml:241`, `src/nl_shell/gate/rules.py:661`, `src/nl_shell/gate/rules.py:894`). |
| T2 Shape | PASS | The spec, architecture and threat model describe the conditions under which the confirmation level can drop and the remaining version assumption. The affected-path and threat-model touch check agrees with the frozen scanner (`docs/design/specs/policy-gate/v1.md:301`, `docs/design/architecture/08-crosscutting-concepts.md:89`, `.oss-scanner/threat_model.md:276`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The reviewer gate suite passed 4,248 tests with one skip, and the shipped vectors passed separately. The reviewer sandbox denied IPv4 and Unix-domain listeners, so the full-suite verdict rests on the frozen run of 5,744 passes and two skips (`tests/test_policy_gate.py:870`, `gate-logs/T3-suite.log:101`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit reruns at publish. The separate host docs check passed independently, including immutability, links and the ADR index (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether #298 can land after #300 or needs a rebuild on the intended base — the verified base already includes forwarding from still-open PR #313, which the brief places after this cycle and which the split tests use (`brief.md:10`, `brief.md:11`, `tests/test_gate_env_split.py:91`). [Verified base compared with main](https://github.com/getwyrd/nl-shell/compare/main...a3bec9631c245909dabb562ed769f9439061f686), [PR #313](https://github.com/getwyrd/nl-shell/pull/313). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Sign off on standard confirmation for proven splits and stronger confirmation for uncertain forms — this changes what users must confirm on the shipped uutils target, whose installed grammar version the gate takes as a deployment assumption (`docs/design/architecture/08-crosscutting-concepts.md:89`, `.oss-scanner/threat_model.md:284`). |

Prior art checked by affected path in `main` commit history and GitHub PR file lists. The six existing paths have merged policy, launcher, loader and docs history. The decoder and its test file have no `main` history. No closed, unmerged PR touched any of the eight paths. The open forwarding PR overlaps six paths and is present in the disposable base. [Target policy PR #282](https://github.com/getwyrd/nl-shell/pull/282), [Bash launcher PR #293](https://github.com/getwyrd/nl-shell/pull/293), [loader policy PR #312](https://github.com/getwyrd/nl-shell/pull/312), [forwarding PR #313](https://github.com/getwyrd/nl-shell/pull/313).

The installed Ubuntu 26.04 uutils 0.10.0 matched 28 harmless split-payload probes and seven effective-argv checks, including the clean Bash launcher printing a marker. The real pinned walker counted four work units for one `true` and seven for two. The patched classifier independently reproduced both shared-budget exhaustion outcomes (`src/nl_shell/gate/uutils_env.py:29`, `src/nl_shell/gate/parse.py:230`, `tests/test_gate_env_split.py:348`). [uutils 0.10.0 argv processing](https://github.com/uutils/coreutils/blob/0.10.0/src/uu/env/src/env.rs#L542-L679).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: gate-env-split-string

The red→green evidence stands. One policy question needs a human. I found no input where the decoder or the option pass misreads what `env` does.

## Findings

- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:888` (and `:825`): a loader variable set *inside* the split string now lowers the verdict. `env -S 'LD_PRELOAD=/x true'`, `env -S 'LD_PRELOAD=/x rm x'` and `/usr/bin/env -S 'LD_AUDIT=/x true'` are `destructive` with `runs code the gate cannot read` on the base. With the patch they are `mutating`, unrejected, with only `not allowlisted`.
  - For the patch: the result equals the direct `env LD_PRELOAD=/x true`, which was already `mutating`. That is what the success criterion ("effective inner policy") asks for.
  - Against it: the brief also says a split string "is a new route to a lower floor and obeys the same rule" (#295). The new spec bullet (`docs/design/specs/policy-gate/v1.md:339`) keeps the floor for "an input that writes or exports a loader variable", and a reader can take that to cover this case. The code only checks variables the calling shell writes, plus those handed to a *nested* `env`.
  - The result is also uneven. `env -S 'LD_LIBRARY_PATH=/x true'` keeps the floor, but only because the lookup check matches the text `PATH` (`src/nl_shell/gate/parse.py:458`).
  - No test pins the plain form. Decide between parity with the direct form (then say so in the spec and add a test) and keeping the floor for loader names among the decoded assignments.
- Minor, no rebuild needed: some branches have no test that fails when they are changed. The new test file stays green when I
  - remove `\r`, `\f`, `\v`, `\#` or `\$` from `_ESCAPES`, or CR, VT and FF from `_BLANKS` (`src/nl_shell/gate/uutils_env.py:16`, `:19`). A missing escape only falls back to the floor, and the shipped values match the real `env`;
  - pass `forwarding=True` at `src/nl_shell/gate/rules.py:789`, the stdin form of a forwarding script reached through a split. The brief leaves the stdin form unpinned.

## Attempted to refute, could not

- **Evidence.** I re-ran `tests/test_gate_env_split.py` on the patched target: 233 passed. I did not re-run the red leg. `gate-logs/C4-verify.log` shows 129 of 233 failing without the fix, with no setup or import errors. The 104 that pass in both legs are not evidence of red. The tests call the public `gate.classify`, with no mocks of the logic under test. T3 was not re-run; its log shows 5744 passed.
- **Previous round's finding (single-quote escapes).** Addressed: three separate faults in the quote-dependent escape handling (line break, other backslashes, `\'` in double quotes) each make the new tests fail.
- **Split grammar** (`src/nl_shell/gate/uutils_env.py:29`). 6,000 random strings of quotes, escapes, comments, blanks and non-ASCII text, compared with the installed uutils `env` 0.10.0 running a harmless argument printer: no mismatch, and nothing refused that `env` accepts.
- **Option pass** (`src/nl_shell/gate/uutils_env.py:88`). 45,000 random argument lists compared with the same `env`. In about 11,000 the gate gave a verdict without the unreadable-code floor and the command ran. No case lowered a base verdict while the gate assessed a different argv from the one that ran. The mismatches that remain (`env - CMD`, `env 1=2 CMD`, `env =x CMD`) have the same verdict on the base, so they are outside this diff.
- **Bypasses.** Aliases, `hash -p`, `enable -f`, `source`, `eval`, `PATH` writes, `command`/`exec`, elevation wrappers, ANSI-C and glob payloads, and runtime operands all keep the floor or the rejection. `env -S 'ARGV'` matched `env ARGV` in both origins for 21 of 22 sensitive commands. The exception, `passwd`, gets the documented whole-word refusal.

Method note: the target's pinned dependencies were installed into a virtual environment in this scratch directory. The target was not changed.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory review — security-review — NOT COMPLETED

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-advisory-security-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Decide whether #298 can land after #300 or needs a rebuild on the intended base — the verified base already includes forwarding from still-open PR #313, which the brief places after this cycle and which the split tests use (`brief.md:10`, `brief.md:11`, `tests/test_gate_env_split.py:91`). [Verified base compared with main](https://github.com/getwyrd/nl-shell/compare/main...a3bec9631c245909dabb562ed769f9439061f686), [PR #313](https://github.com/getwyrd/nl-shell/pull/313).
- [ ] Validation — fitness-to-purpose — Sign off on standard confirmation for proven splits and stronger confirmation for uncertain forms — this changes what users must confirm on the shipped uutils target, whose installed grammar version the gate takes as a deployment assumption (`docs/design/architecture/08-crosscutting-concepts.md:89`, `.oss-scanner/threat_model.md:284`).
- [ ] `src/nl_shell/gate/rules.py:888` (and `:825`): a loader variable set *inside* the split string now lowers the verdict. `env -S 'LD_PRELOAD=/x true'`, `env -S 'LD_PRELOAD=/x rm x'` and `/usr/bin/env -S 'LD_AUDIT=/x true'` are `destructive` with `runs code the gate cannot read` on the base. With the patch they are `mutating`, unrejected, with only `not allowlisted`.
- [ ] leaf produced no usable verdict (needs a human) — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.
- [ ] The source supports the `env` fallback diagnosis (`targets/ubuntu-26.04/commands.toml:229–240`, `src/nl_shell/gate/rules.py:448–450,498–501`), but the brief identifies its tracker item as #298 (`brief.md:19`) and lists #301 as a conflict (`brief.md:10–11`). The requested review is for #301. Reconcile the issue and brief, and supply its tracker snapshot. `notes.json` and `sources/` are absent, so the claimed tracker support at `brief.md:34` and any maintainer constraints remain unverified.
- [ ] The red-to-green cases can pass while dropping options that precede the split. `brief.md:5` promises inherited and decoded option handling, but every specified split probe starts with the split option (`brief.md:6,25–30`). The current scan returns previously collected options separately from the remaining operands (`src/nl_shell/gate/rules.py:672–674,749–751`). Require a direct-argv comparison with an original option before the split whose policy effect the test can observe.
- [ ] The nested Bash acceptance cases expand the launcher proof. `brief.md:13` scopes the work to `env` split handling, while `brief.md:28,30` expect a decoded route to reach Bash assessment. Today the launcher proof starts from a shell invocation and requires the exact clean prefix. Ordinary argv recursion drops that proof (`src/nl_shell/gate/rules.py:424,446,560–578,765–774`). Name which decoded launcher shapes qualify and require a paired clean control for the loader-assignment case. Its opaque result alone also passes when decoded launchers never reach Bash assessment.
- [ ] The acceptance base for the loader cases is underspecified. The target resolves to `getwyrd/nl-shell @ main` at `931247c`, and #291 resolves as `COMPLETE` (`dependency-state.json:1–6`). `brief.md:10–11` treats #295 as an earlier conflicting wave, but `brief.md:30` assumes its behavior on the effective base. Make #295 an explicit prerequisite if those cases are required for acceptance, or give separate expectations for bases with and without its guard.
- [ ] C3 Change — Decide whether #298 should also lower the floor for Bash scripts read from fd 0 — the split-decoded here-string probe changed from `destructive` to `mutating` in both origins, while the brief leaves stdin unpinned and the new spec promises the literal `-c` route (`src/nl_shell/gate/rules.py:789`, `src/nl_shell/gate/rules.py:962`, `docs/design/specs/policy-gate/v1.md:341`).
- [ ] `src/nl_shell/gate/rules.py:888` — **A loader variable set inside the split string now loses the unreadable-code floor.**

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
- Iteration delta (if iterating): The decoder and the policy code are sound; keep them. Rebuild only to make the docs match the behaviour and to pin it with tests. 1. Loader variable inside the split string: keep parity with the direct form. `env -S 'LD_PRELOAD=/x true'` stays equal to `env LD_PRELOAD=/x true` (`mutating`, unrejected, no unreadable-code reason). - The spec §4.1 "Split strings" bullet ("an input that writes or exports a loader variable") and the threat model ("when the input writes a loader variable") read as if they cover this case. Say that the floor is for a loader variable the calling shell writes or exports, or one an outer `env` hands to a nested `env`, and that one assigned to the command inside the string is classed as in the direct form. - Add a test in both origins for the plain form (`LD_PRELOAD` and `LD_AUDIT`) against its direct form. - `env -S 'LD_LIBRARY_PATH=/x true'` keeps the floor today only because the lookup check matches the text `PATH`, while its direct form is `mutating`. Name this conservative exception in the spec and pin it; do not widen the change to remove it. 2. Launcher script on stdin: keep the behaviour. `/usr/bin/env -S '-i LC_MESSAGES=C /usr/bin/bash --noprofile --norc' <<< ':'` equals its direct form (`mutating`). - The spec promises only the literal `-c` operand. State that the reviewed literal-stdin form qualifies too, and check the threat model wording agrees. - Add a test in both origins against the direct form, with a policy-significant script (`<<< 'rm -r x'` keeps `recursive removal`). Also pin that a forwarding script on stdin reached through a split is not followed (`forwarding=not expanded`, the surviving mutant). This settles the stdin form the brief left unpinned. Not build work: the security-review leaf failed in both rounds without a clear cause, so it needs to complete in the next Check. The patch builds on #313 (issue 300), which must merge before this one.
- By / date: Eduard Ralph / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
