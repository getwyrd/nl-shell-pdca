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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (101 of 189 failed), green with it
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

Review #298, which teaches the Ubuntu policy gate to classify reviewed uutils `env` split strings while preserving wrapper floors, independent refusals, and shared work limits.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a falsifiable contract for class, reasons, and rejection in both origins and ties the lower floor to the target grammar. The direct controls exercise that contract (`tests/test_gate_env_split.py:51`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the short, long, and empty split controls failed in both origins because the pre-fix classifier returned `destructive` where the direct control returned `mutating` (`tests/test_gate_env_split.py:35`). |
| C3 Change | NEEDS-HUMAN | Decide whether #298 should also lower the floor for Bash scripts read from fd 0 — the split-decoded here-string probe changed from `destructive` to `mutating` in both origins, while the brief leaves stdin unpinned and the new spec promises the literal `-c` route (`src/nl_shell/gate/rules.py:789`, `src/nl_shell/gate/rules.py:962`, `docs/design/specs/policy-gate/v1.md:341`). |
| C4 Verification (red→green) | PASS | The same 189 focused cases produced 101 assertion failures on the stashed tree and all passed after restoration, including independent walker and command-budget exhaustion (`tests/test_gate_env_split.py:285`). |
| C5 Causal adequacy | PASS | For the reviewed argv and `-c` cases, decoding resolves the original loss of inner policy. The matched direct controls, loader writes, and shared-limit probes distinguish that result from suppressing the fallback unconditionally (`tests/test_gate_env_split.py:91`, `tests/test_gate_env_split.py:261`, `tests/test_gate_env_split.py:285`). |
| T1 Structure | PASS | The target opts into a text-only decoder and the shared assessor retains policy decisions. Invalid grammar declarations exercise the normal fail-closed classifier entry point (`targets/ubuntu-26.04/commands.toml:246`, `src/nl_shell/gate/uutils_env.py:1`, `tests/test_gate_env_split.py:305`). |
| T2 Shape | PASS | The security-relevant paths have corresponding threat-model, spec, and architecture updates. The threat model records the proven-argv conditions and the installed-version assumption (`.oss-scanner/threat_model.md:276`, `docs/design/architecture/08-crosscutting-concepts.md:89`). |
| T3 Runtime | PASS | The [frozen suite](gate-logs/T3-suite.log) reports 5,700 passed and 2 skipped. The local run reached 5,647 passes and 3 skips, with 52 reader and teacher failures attributable to denied sockets. The real pinned walker passed the focused budget tests locally (`tests/test_gate_env_split.py:285`). |
| T4 Contribution | N/A | The [contribution audit](gate-logs/T4-contribution.log) found the draft artifacts absent by design and runs at publish. The host documentation checks passed independently (`scripts/docs_checks.py:6`). |
| T5 Judgment | PASS | Both branches preserve the existing whole-word elevation refusal, and the spec states that conservative behavior explicitly. The prior-art check covered every affected path (`tests/test_gate_env_split.py:191`, `docs/design/specs/policy-gate/v1.md:316`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that Ubuntu's shipped uutils 0.10.0 grammar is the right boundary for lowering confirmation requirements — the shipped vectors exercise that boundary and the gate relies on the target's version assumption (`targets/ubuntu-26.04/commands.toml:244`, `.oss-scanner/threat_model.md:284`). |

- The stdin scope probe passed the inert string `/usr/bin/env -S '-i LC_MESSAGES=C /usr/bin/bash --noprofile --norc' <<< ':'` to `gate.classify` for Ubuntu in both origins. The pre-fix split form retained `runs code the gate cannot read`. The patched split form matched the direct stdin launcher at `mutating` with that reason absent. The reviewed decoded `-c ':'` control also became `mutating`.
- The local run loaded bashwalker 0.2.1, tree-sitter 0.27.0, and tree-sitter-bash 0.25.1. The walker reported 4 units for `:` and 7 for `:; :`. The local socket rerun approval request failed. The frozen T3 run supplies the listener-dependent evidence.
- The independent documentation run passed immutability, all six checker tests, 94 relative links, and the index of 30 ADRs, matching the [frozen documentation run](gate-logs/host-docs.log). The changed-path check matched the [frozen threat-model check](gate-logs/T2-threat-model.log).
- The GitHub history check queried all eight affected paths. Merged history includes the per-target policy and the Bash launcher and loader prerequisites. The two added paths had no merged history. The only closed, unmerged PR touched a workflow outside this patch. [Per-target policy](https://github.com/getwyrd/nl-shell/pull/282) · [Walker pin](https://github.com/getwyrd/nl-shell/pull/290) · [Closed workflow PR](https://github.com/getwyrd/nl-shell/pull/227)

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue #298, `env -S` split strings

I did not find an input that the split decoder reads wrongly. There are two findings: one policy question for the human, and one test gap where the code itself is correct.

## Findings

- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:888` — **A loader variable set inside the split string now loses the unreadable-code floor.**
  - `env -S 'LD_PRELOAD=/x true'` and `env -S '' LD_PRELOAD=/x true` are `destructive` with `runs code the gate cannot read` on the pre-fix base. With the patch they are `mutating` with only `not allowlisted`, in both origins.
  - The dynamic loader would put `/x` into the child, so this is unread code at a lower class than before.
  - The check uses only `launch.loader_written`, which covers what the shell input writes. The names collected at `rules.py:760` are tested for loader variables only to decide whether an *inner* `env -S` stays readable (`rules.py:832`).
  - Neighbouring forms keep the floor: `LD_PRELOAD=/x env -S 'true'`, `env -S 'PATH=/x true'` and `env -S 'LD_PRELOAD=/x env -S true'`.
  - For the patch: the direct form `env LD_PRELOAD=/x true` is already `mutating`, and the brief asks for equality with the direct form.
  - Against it: the brief also calls a split string "a new route to a lower floor" that must obey the #295 loader rule. Its listed cases cover `export` and the wrapped launcher, not this one. Neither the spec bullet (`docs/design/specs/policy-gate/v1.md:339`) nor the threat model names this drop.
  - Decision needed: accept parity and record the gap (the direct form would need its own issue), or keep the floor when the decoded argv assigns a loader variable.

- NEEDS-HUMAN [impl] — `tests/test_gate_env_split.py:65` — **The single-quote escape rules have no test, and one of them can lower a verdict unnoticed.**
  - The spec publishes these rules at `docs/design/specs/policy-gate/v1.md:306-308`. The tests cover a line continuation only outside quotes.
  - I changed `src/nl_shell/gate/uutils_env.py:44` so that a backslash and line break inside single quotes is kept instead of removed. All gate test files still passed (4394 passed, 1 skipped).
  - With that change, the payload `'r\<newline>m' -r x` (single quotes inside the string) falls from `destructive`/`recursive removal` to `mutating`. The real uutils 0.10.0 `env` joins the two halves, which I checked with a `printf` payload, so the current code is right.
  - Dropping the backslash of an unknown escape in single quotes (`uutils_env.py:46-47`) also passes every gate test.
  - Fix: add the single-quoted continuation case against `env rm -r x`, and a case showing that single-quoted `r\m` is not read as `rm`.

## Attempted, could not refute

- **Red→green evidence.** `tests/test_gate_env_split.py` gives 189 passed on the patched target. The frozen `gate-logs/C4-verify.log` shows 101 of 189 failing without the fix, with 0 collection errors. The tests call the public `gate.classify`, not a copy of the decoder. I did not re-run the red side as a test run, but I classified a large corpus on both trees and saw the base verdicts the brief describes.
- **Split grammar (`uutils_env.py:31-81`).** I compared 6,000 random strings with the installed uutils 0.10.0 `env`, using `printf` payloads. There was one mismatch, and it came from `printf` dropping `--`, not from the decoder. The code also matches the tagged `split_iterator.rs`.
- **Single-pass expansion (`uutils_env.py:91-142`).** 12,000 random argvs mixed split options, value options, `--` and assignments. In the 4,418 comparable cases, the original and the expanded argv behaved the same under the real `env`.
- **Bash quoting into the decoder.** 1,566 generated command lines that the gate treated as readable were run through real bash. Every decoded argv matched, apart from cases where `env` itself refused a repeated `-i`.
- **Split form weaker than the direct form.** I ran 52,096 comparisons of a split command with its expanded argv. The split form lacked a class, rejection or reason of the direct form only when the text held `PATH` or the expansion left another split option. The examples I read were unread fallbacks that kept the `destructive` floor.
- **Lost rejections against the base.** I read the shortest samples of each group where a rejection or a `privileged` class disappeared. They followed from the decoded argv, for example an assignment that is really an operand of the inner command.
- **Guards.** 9 of 17 mutations of the decoder and the new rules made a test fail. Of the 8 survivors, two are the single-quote ones above. I probed three more (`not elevated`, `not unknown`, `forwarding=not expanded`) with one command each, and none lowered the class. I did not probe the other three: the `~` operand check, `$` in single quotes, and `direct` in the launcher argument.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory review — security-review — NOT COMPLETED

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-advisory-security-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Decide whether #298 should also lower the floor for Bash scripts read from fd 0 — the split-decoded here-string probe changed from `destructive` to `mutating` in both origins, while the brief leaves stdin unpinned and the new spec promises the literal `-c` route (`src/nl_shell/gate/rules.py:789`, `src/nl_shell/gate/rules.py:962`, `docs/design/specs/policy-gate/v1.md:341`).
- [ ] Validation — fitness-to-purpose — Confirm that Ubuntu's shipped uutils 0.10.0 grammar is the right boundary for lowering confirmation requirements — the shipped vectors exercise that boundary and the gate relies on the target's version assumption (`targets/ubuntu-26.04/commands.toml:244`, `.oss-scanner/threat_model.md:284`).
- [ ] `src/nl_shell/gate/rules.py:888` — **A loader variable set inside the split string now loses the unreadable-code floor.**
- [ ] `tests/test_gate_env_split.py:65` — **The single-quote escape rules have no test, and one of them can lower a verdict unnoticed.**
- [ ] leaf produced no usable verdict (needs a human) — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.
- [ ] The source supports the `env` fallback diagnosis (`targets/ubuntu-26.04/commands.toml:229–240`, `src/nl_shell/gate/rules.py:448–450,498–501`), but the brief identifies its tracker item as #298 (`brief.md:19`) and lists #301 as a conflict (`brief.md:10–11`). The requested review is for #301. Reconcile the issue and brief, and supply its tracker snapshot. `notes.json` and `sources/` are absent, so the claimed tracker support at `brief.md:34` and any maintainer constraints remain unverified.
- [ ] The red-to-green cases can pass while dropping options that precede the split. `brief.md:5` promises inherited and decoded option handling, but every specified split probe starts with the split option (`brief.md:6,25–30`). The current scan returns previously collected options separately from the remaining operands (`src/nl_shell/gate/rules.py:672–674,749–751`). Require a direct-argv comparison with an original option before the split whose policy effect the test can observe.
- [ ] The nested Bash acceptance cases expand the launcher proof. `brief.md:13` scopes the work to `env` split handling, while `brief.md:28,30` expect a decoded route to reach Bash assessment. Today the launcher proof starts from a shell invocation and requires the exact clean prefix. Ordinary argv recursion drops that proof (`src/nl_shell/gate/rules.py:424,446,560–578,765–774`). Name which decoded launcher shapes qualify and require a paired clean control for the loader-assignment case. Its opaque result alone also passes when decoded launchers never reach Bash assessment.
- [ ] The acceptance base for the loader cases is underspecified. The target resolves to `getwyrd/nl-shell @ main` at `931247c`, and #291 resolves as `COMPLETE` (`dependency-state.json:1–6`). `brief.md:10–11` treats #295 as an earlier conflicting wave, but `brief.md:30` assumes its behavior on the effective base. Make #295 an explicit prerequisite if those cases are required for acceptance, or give separate expectations for bases with and without its guard.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — `tests/test_gate_env_split.py:65` — **The single-quote escape rules have no test, and one of them can lower a verdict unnoticed.**. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
