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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (173 of 331 failed), green with it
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

Review #298, which classifies reviewed Ubuntu uutils `env` split strings by the command they launch and keeps conservative policy for unproven forms.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The acceptance criteria identify when a literal command earns the ordinary wrapper floor and when uncertainty or an existing refusal must still govern confirmation (`docs/design/specs/policy-gate/v1.md:301`, `docs/design/specs/policy-gate/v1.md:316`). |
| C2 Reproduction (red pre-fix) | PASS | On the stashed base, the short, long and empty-with-trailing-argv controls failed verdict equality in both origins with `destructive` instead of `mutating` (`tests/test_gate_env_split.py:54`). |
| C3 Change | PASS | Both origins retain the unreadable-code floor for unresolved option values and signal forms, and the decoded command still receives the independent stdin refusal (`tests/test_gate_env_split.py:177`, `tests/test_gate_env_split.py:197`, `tests/test_gate_env_split.py:324`). |
| C4 Verification (red→green) | PASS | With the test retained, the independent stash rerun reproduced 173 assertion failures before the fix and all 331 tests passed after restoration, matching `gate-logs/C4-verify.log:7196` and `gate-logs/C4-verify.log:16`. |
| C5 Causal adequacy | PASS | A proven split now reaches ordinary argv policy, which addresses the lost command semantics while preserving uncertainty and independent refusals. Real uutils 0.10.0 agreed on the inert delimiter, comment, termination and split-pass controls (`src/nl_shell/gate/rules.py:765`, `src/nl_shell/gate/rules.py:882`). |
| T1 Structure | PASS | Target selection keeps the version-specific grammar confined to the Ubuntu policy, and the decoder handles text without running a program (`targets/ubuntu-26.04/commands.toml:243`, `src/nl_shell/gate/uutils_env.py:28`). |
| T2 Shape | PASS | The spec, architecture and threat model describe the new trust boundary and its residual risks. The inspected security-path changes and threat-model update agree with `gate-logs/T2-threat-model.log:10` (`docs/design/architecture/08-crosscutting-concepts.md:89`, `.oss-scanner/threat_model.md:276`). |
| T3 Runtime | PASS | The local gate suite passed 4,346 tests with one skip, including shared walker and command exhaustion with the pinned parser and walker. The frozen full suite passed 5,842 tests with two skips and supplies the listener-dependent evidence (`tests/test_gate_env_split.py:495`, `gate-logs/T3-suite.log:103`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit reruns at publish. Independently rerun host docs checks passed (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:21`). |
| T5 Judgment | NEEDS-HUMAN | Confirm [PR #313](https://github.com/getwyrd/nl-shell/pull/313) lands first. It was open at review time, and the verified base already contains its Bash stdin support (`src/nl_shell/gate/rules.py:967`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the documented refusal gap for an unestablished `env` is acceptable for #298 — the unreadable-code floor still applies and an input whose refusal depends solely on decoded argv can remain confirmable (`.oss-scanner/threat_model.md:296`). |

Prior art was checked against main's history for all eight affected files and against the changed paths of the only closed, unmerged PR, #227. The existing target policy and launcher work appear in merged history. Both new files have no main history, and #227 touched only a workflow file. [Main history](https://github.com/getwyrd/nl-shell/commits/main/) · [PR #227 files](https://github.com/getwyrd/nl-shell/pull/227/files)

The local sandbox denied IPv4 socket creation and failed the Unix-domain teacher fixture during socket setup (`tests/test_teacher_client.py:158`). The frozen full-suite result is the evidence for that part of T3. The local red and green runs exercised real tree-sitter-bash 0.25.1 and bashwalker 0.2.1, including its work counter (`src/nl_shell/gate/parse.py:230`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 298, `env -S` split strings

I could not refute the red→green evidence or the decoder. One case falls below the base verdict and contradicts the wording of the new docs. It needs a decision.

- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:770`: the floor for runtime values does not hold for a wrapper the target has no row for.
  - **Case:** `env -S 'ionice -c' 3 -c $Y printf x` is `destructive` with `runs code the gate cannot read` on the base. With the patch it is `mutating`, not rejected in either origin, with only `not allowlisted`.
  - **Confirmed for real:** with `Y='2 <inert script> INJ'`, bash and uutils `env` 0.10.0 ran the injected script instead of `printf`. This is the same injection as sign-off point 1 of iteration 3, one program further in.
  - **Cause:** the check needs a row with mode `argv` or `replace-argv`. `ionice`, `stdbuf`, `setsid`, `flock` and `unshare` have no row, so `command` treats them as ordinary unknown programs.
  - **Unwarranted claim:** `.oss-scanner/threat_model.md:284-286` says the floor stays for every non-literal argument up to the command word, also "in a wrapper that the string starts". `docs/design/specs/policy-gate/v1.md:329` says the same. Neither limits this to wrappers with a row, and the residual gaps do not name it.
  - **Decision:** the direct form `env ionice -c 3 -c $Y printf x` is also `mutating`, so the verdict follows the direct-form rule. Either accept that and limit both sentences to wrappers the target declares, naming the gap, or keep the floor when an unknown command in a decoded argv has a non-literal argument. I would take the first; the second would also raise harmless commands with a variable argument.

## Attempted and not refuted

- **Evidence.** I re-ran `tests/test_gate_env_split.py` on the target with the pinned bashwalker and tree-sitter: 331 passed. I did not re-run the red leg as a whole. `gate-logs/C4-verify.log` shows 173 of 331 failing on assertions with no collection errors, and I confirmed on the base source that `env -S 'true'` is `destructive` and opaque. The tests call the public `gate.classify`, not a copy.
- **Decoder (`src/nl_shell/gate/uutils_env.py:27`, `:85`).** I compared about 14,500 random decoded argument lists with the installed uutils `env` 0.10.0. There were 117 differences. The 14 I looked at all involve the malformed option `-u=`. In most of them the real `env` refuses to run; in the one where it ran, it took `=` as the value of `-u`, as the gate does.
- **Whole path.** I ran 180,000 random lines through the gate and, where it dropped the floor, through real bash and `env`, with hostile values for `$Y` and `HOME`. The inert script started in about 76,000 of those runs. I compared the ones where the gate saw a split option, and the command that ran always matched the one the gate assessed. The lines used only `env`, `nice`, `timeout` and an inert script, so this does not cover the case above.
- **Tests.** I tried 29 mutations of the new code against the bundle test, and 21 were caught. I judged the eight survivors redundant guards, display text or low-value branches, and found no lowered verdict behind any of them.
- **Resources.** Long chains of `env -S ''` and repeated `sudo` words up to 8 KB end in decision C within 0.1 s.
- **Loader, `PATH`, `find`, `xargs`, stdin and launcher variants.** None of the variants I tried by hand gave a verdict below the direct form.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs this diff touches include model-proposed command text and stdin redirections, values from shell variables and session state, and file names and command output passed as arguments by `find` and `xargs`.

- No finding. Checked the split decoder and resulting command boundary in `src/nl_shell/gate/uutils_env.py:87` and `src/nl_shell/gate/rules.py:765`. The tests cover runtime values in option operands and assignments, tilde expansion, inherited loader variables, and preservation of the unreadable-code floor in both origins (`tests/test_gate_env_split.py:141`, `tests/test_gate_env_split.py:177`, `tests/test_gate_env_split.py:470`).
- Checked that decoded commands retain elevation refusals and stdin restrictions, and that nested Bash shares the root assessment budgets (`tests/test_gate_env_split.py:311`, `tests/test_gate_env_split.py:324`, `tests/test_gate_env_split.py:495`). Harmless argv probes on uutils 0.10.0 agreed with the decoder on the quote, comment, and continuation boundaries sampled. Frozen C4 and T3 logs record 331 targeted tests passed and 5,842 suite tests passed with 2 skipped.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Confirm [PR #313](https://github.com/getwyrd/nl-shell/pull/313) lands first. It was open at review time, and the verified base already contains its Bash stdin support (`src/nl_shell/gate/rules.py:967`).
- [ ] Validation — fitness-to-purpose — Decide whether the documented refusal gap for an unestablished `env` is acceptable for #298 — the unreadable-code floor still applies and an input whose refusal depends solely on decoded argv can remain confirmable (`.oss-scanner/threat_model.md:296`).
- [ ] `src/nl_shell/gate/rules.py:770`: the floor for runtime values does not hold for a wrapper the target has no row for.
- [ ] The source supports the `env` fallback diagnosis (`targets/ubuntu-26.04/commands.toml:229–240`, `src/nl_shell/gate/rules.py:448–450,498–501`), but the brief identifies its tracker item as #298 (`brief.md:19`) and lists #301 as a conflict (`brief.md:10–11`). The requested review is for #301. Reconcile the issue and brief, and supply its tracker snapshot. `notes.json` and `sources/` are absent, so the claimed tracker support at `brief.md:34` and any maintainer constraints remain unverified.
- [ ] The red-to-green cases can pass while dropping options that precede the split. `brief.md:5` promises inherited and decoded option handling, but every specified split probe starts with the split option (`brief.md:6,25–30`). The current scan returns previously collected options separately from the remaining operands (`src/nl_shell/gate/rules.py:672–674,749–751`). Require a direct-argv comparison with an original option before the split whose policy effect the test can observe.
- [ ] The nested Bash acceptance cases expand the launcher proof. `brief.md:13` scopes the work to `env` split handling, while `brief.md:28,30` expect a decoded route to reach Bash assessment. Today the launcher proof starts from a shell invocation and requires the exact clean prefix. Ordinary argv recursion drops that proof (`src/nl_shell/gate/rules.py:424,446,560–578,765–774`). Name which decoded launcher shapes qualify and require a paired clean control for the loader-assignment case. Its opaque result alone also passes when decoded launchers never reach Bash assessment.
- [ ] The acceptance base for the loader cases is underspecified. The target resolves to `getwyrd/nl-shell @ main` at `931247c`, and #291 resolves as `COMPLETE` (`dependency-state.json:1–6`). `brief.md:10–11` treats #295 as an earlier conflicting wave, but `brief.md:30` assumes its behavior on the effective base. Make #295 an explicit prerequisite if those cases are required for acceptance, or give separate expectations for bases with and without its guard.
- [ ] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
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
- Iteration delta (if iterating): The code is sound; keep it unchanged (`rules.py`, `uutils_env.py`, `commands.toml`). This round corrects the docs and adds one test that pins the documented behaviour. 1. The docs promise more than the code does. Spec §4.1 "Split strings" (the "argument that is not literal" bullet: "It holds too for a wrapper that the decoded argv starts") and the threat model ("or in a wrapper that the string starts") claim the unreadable-code floor for any wrapper. The check only covers wrappers that have a row with mode `argv` or `replace-argv` in the target file. - Case: `env -S 'ionice -c' 3 -c $Y printf x` is `destructive` with the unreadable-code reason on the base and `mutating` with the patch, unrejected in both origins. A hostile `$Y` can replace the command (the adversary confirmed it with the real env). The direct form `env ionice -c 3 -c $Y printf x` is also `mutating`, so the behaviour is accepted as parity with the direct form. - Limit both sentences to wrappers the target declares. Check the `~` word and leading `-` command-word bullets, and architecture §8.3, for the same overclaim. - Name the gap in the threat model's residual gaps: a wrapper without a row (for example `ionice`, `stdbuf`, `setsid`, `flock`, `unshare`) is classed as an ordinary unknown command, as in the direct form. 2. Add a test in both origins: `env -S 'ionice -c' 3 -c $Y printf x` equals its direct form, next to a declared wrapper that keeps the floor (`env -S 'nice -n' 3 -n $Y printf x`). Do not raise the class for unknown commands with a variable argument; that would also raise harmless commands. Settled, do not reopen: scripts on stdin and loader variables inside the string (iteration 2), the four plan-review findings, no split of the slice, and the lost-refusal gap for an `env` that is not established (documented in iteration 3; the base gives the same result). #313 must still merge before this one.
- By / date: Eduard Ralph / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
