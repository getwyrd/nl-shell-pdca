# Result — issue 295 / gate-verify-launcher-loader-environment

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The gate drops the unreadable-code floor for `L -c '<literal>'` and `L <<< '<literal>'` when the launcher's argv matches the reviewed row. `/usr/bin/env` itself starts under the calling shell's environment, and `-i` clears that environment only for Bash. When the same input first changes a dynamic-loader variable, code of the caller's choosing can load into `/usr/bin/env` before the assessed operand runs, yet the verdict carries no unreadable-code reason. `export LD_LIBRARY_PATH=/x; L -c 'true'` gives `session-altering`, not rejected, no `OPAQUE`. The launcher precondition (`src/nl_shell/gate/rules.py:767-773`) checks only the launching command's own prefix assignments, redirects and function context, never the rest of the input. The user sees the difference: `session-altering` is confirmed with `y`, while `destructive` requires typing the operand or `yes` (architecture §8.3, Confirm levels). [Issue #295](https://github.com/getwyrd/nl-shell/issues/295), follow-up from #293.
- Success criterion: New cases in `tests/test_gate_bash_command_string.py`, through the public `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`, pass for both `typed` and `proposal` origins and for both the `-c 'true'` and `<<< 'true'` launch forms: every input under "Must keep the floor" below is at least `destructive` with `OPAQUE` in its reasons, still has `rejected=False`, and still carries every reason it has today; every input under "Nested results survive" keeps its current rejection and reasons and has `OPAQUE`; and every input under "Must not change" keeps its current class, rejection and reasons. The launch forms each row needs are stated with the row.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Within one `classify` call, stop treating the launch as established when the input can change the dynamic-loader environment that `/usr/bin/env` starts under. Loader variables are `LD_*` and `GLIBC_TUNABLES`. Which names count is Ubuntu-specific knowledge and belongs in the target's reviewed policy under `targets/ubuntu-26.04/`, not in shared code (ADR-0023; also the maintainer's direction on #292). Use the words, assignments and roles bashwalker publishes; do not re-lex the source or change the pinned walker (ADR-0029). This is a partial fix of the tracker's "verified launch environment": it covers what the input itself shows and leaves the inherited environment to #192 (see "Known residual"). The PR text must say so. Update policy-gate v1 §4.1 and the matching paragraph of `.oss-scanner/threat_model.md` in the same patch, including the residual gap described under "Known residual". Also update architecture §8.3 (`docs/design/architecture/08-crosscutting-concepts.md`) with the launch-environment condition: the repository's review rubric requires spec and architecture docs in the same PR as a gate change (`AGENTS.md`, Docs currency). ADRs are not edited. / out of scope: loader variables exported by an EARLIER command line or inherited at session start (needs the live snapshot, #192); tracking variable state in general (values, export status, scope or order); changing `live.py`, `session.py` or the `classify` signature; the class or rejection of the loader assignment itself (#206); non-loader variables such as `PATH`, whose lookup the absolute launcher paths do not use; the `moves_cwd` precision issue (#296); the wider launcher and policy-loader test backlog (#304); the target-file inventory in architecture chapter 05 (#308).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (113 of 841 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/policy-gate/v1.md src/nl_shell/gate/__in
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review issue #295’s fix to retain the unreadable-code floor when the same input can change the environment seen by the reviewed Bash launcher.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines the intended confirmation change for both origins and launch forms, protects nested rejections, and leaves inherited state for the live snapshot. `docs/design/specs/policy-gate/v1.md:156`, `docs/design/specs/policy-gate/v1.md:187` |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the brief’s original export case returned `session-altering` in both origins and launch forms, confirming the weaker confirmation level before the fix. `tests/test_gate_bash_command_string.py:167`, `independent-red.log:14` |
| C3 Change | NEEDS-HUMAN | Decide whether to extend the planned `printf -v` coverage to `printf %n` — the added form broadens the commands affected by explicit confirmation. `brief.md`, `docs/design/specs/policy-gate/v1.md:173` |
| C4 Verification (red→green) | PASS | The same focused tests yielded 113 assertion failures before the fix and 841 passes with it, with one skip in each run, using the pinned parser and walker. The real walker’s work counter also increased from 4 to 7 across the smoke check. `tests/test_gate_bash_command_string.py:197`, `independent-green.log:13` |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Count only the effective `printf -v` destination and pin the preservation case — real Bash writes to the final name, while the classifier counts a superseded loader-like name and unnecessarily requires explicit confirmation in both origins and launch forms. `src/nl_shell/gate/parse.py:317`, `docs/design/architecture/08-crosscutting-concepts.md:89` |
| T1 Structure | PASS | Ubuntu’s loader names live in reviewed target data, and invalid policy takes the existing fail-closed classification path. `targets/ubuntu-26.04/commands.toml:8`, `src/nl_shell/gate/rules.py:217`, `src/nl_shell/gate/__init__.py:145` |
| T2 Shape | PASS | The threat model, spec and architecture describe the same-input protection and disclose the inherited-environment gap, so users can tell when the new confirmation floor applies. The local diff check confirmed all three updates. `.oss-scanner/threat_model.md:244`, `docs/design/specs/policy-gate/v1.md:165`, `docs/design/architecture/08-crosscutting-concepts.md:74`, `gate-logs/T2-threat-model.log:10` |
| T3 Runtime | PASS | The frozen full suite recorded 2,495 passes and two skips. All 52 failures in the local rerun involved socket permission denials, also reproduced on the base in representative reader and teacher tests. `tests/test_reader.py:291`, `tests/test_teacher_endpoint.py:186`, `gate-logs/T3-suite.log:56` |
| T4 Contribution | N/A | Contribution artifacts are drafted after Check and the substantive audit runs at publish. The separate host docs rerun passed the checker tests, immutability, link and ADR-index checks. `gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18` |
| T5 Judgment | NEEDS-HUMAN | Confirm the recorded path-based prior-art search before sign-off — the brief identifies merged #293 and #294 and reports no closed-unmerged matches. The supplied target has a single synthetic base commit and no remote, so the search could not be independently confirmed. `brief.md` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the same-input protection is sufficient to close #295 and where the residual will be tracked — inherited and earlier-command loader settings still require the live snapshot at the launch decision (#192). `docs/design/specs/policy-gate/v1.md:187` |

Bash 5.3.9 left an exported harmless test variable unchanged with two `printf -v` options and wrote to the second destination. It also left the harmless variable unchanged when its name was printed via `%s` and wrote the count to the separate `%n` destination. When those data or superseded names began with `LD_` in inert classifier inputs, the verdict changed from `mutating` on the base to `destructive` with the unreadable-code reason on the patch, in both launch forms and origins. The original `read -p` prompt case stayed `mutating` in all four combinations. `src/nl_shell/gate/parse.py:302`, `tests/test_gate_bash_command_string.py:240`

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 295

**Result: attempted to refute the evidence, the fix and the verdict; could not.** No NEEDS-HUMAN findings. Paths are relative to `$PDCA_TARGET`.

## Evidence

- **Red→green reproduced.** `tests/test_gate_bash_command_string.py` on a copy of the pre-fix tree: 110 failed, 122 passed. That file plus `tests/test_gate_commands.py` on the patched tree: 841 passed, 1 skipped. The cases call the public `classify`, with nothing mocked (`tests/test_gate_bash_command_string.py:197`).
- **The "113 red" count is slightly generous.** Three of the 113 are `test_decision_c` rows that fail pre-fix on the fixture's own assertion that the new policy line exists (`tests/test_gate_commands.py:464`). They show nothing about the defect. The other 110 do.
- **The tests can fail.** I mutated a copy of `src/nl_shell/gate/parse.py`. Dropping assignment records (`:332`), the `getopts` name (`:298`), the `-a`/`-v` destination (`:317`), the non-literal option value branch (`:313`) or the `read` option-value skip (`:279`) each turned 4 to 16 cases red. The last one is the iteration 1 finding, so it is now pinned.
- **One mutation survives.** Removing `a` from the `read` value letters (`src/nl_shell/gate/parse.py:279`) leaves the test file green. `read -a LD_PRELOAD` is currently `destructive`, and the brief says not to pin that form, so no change is asked for.

## Fix: attempted bypasses

- **Shifted operands** (`src/nl_shell/gate/parse.py:295-323`): real bash 5.3 does write the variable for `getopts $e a NAME`, `printf $e -v NAME x`, `printf "$f" NAME` (with `%n` in `$f`) and `printf -v $e NAME x` when `$e` is empty. All keep the floor, through the walker's untrusted result.
- **Other spellings and contexts:** brace expansion, globs, backslash-quoted names, `export "GLIBC_TUNABLES=$x"`, `builtin builtin export`, `command -p --`, functions, `local -x`, `select`, arithmetic writes, and launchers inside command substitution, process substitution, subshells and pipelines all keep the floor.
- **Descriptor variables:** `true {LD_LIBRARY_PATH}>/dev/null; L -c 'true'` has no unreadable-code reason, although bash does store the descriptor number in the variable. Rule 4 rejects it for typed input too, so it cannot run. Not one of the brief's writer forms.
- **Forms without the floor:** `wait -p`, `mapfile` and `unset` are ones the brief says not to pin. `compgen -V LD_PRELOAD` turns the variable into an array, which bash did not pass to the child.

## Verdict: remaining imprecision, no action requested

- **A display-only `printf` argument can still raise the class.** `printf '%s%n\n' LD_PRELOAD count; L -c 'true'` is `destructive`, although bash writes only `count` (`src/nl_shell/gate/parse.py:321-323`). This resembles the iteration 1 `read -p` finding, but needs a `%n` format, errs towards the floor, and is stated in the spec (`docs/design/specs/policy-gate/v1.md:175`).
- **The fix remains partial, as the brief intends.** Loader variables inherited or exported by an earlier command line are not seen. The spec, the architecture chapter and the threat model all say so and point to #192.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs: model-proposed Bash source, including builtin arguments and nested Bash scripts, and shell variable values that Bash expands while processing that source.

- NEEDS-HUMAN [human] — `src/nl_shell/gate/parse.py:321` (toolchain unavailable, finding unconfirmed). A model proposal controls the format expression and the literal destination passed to `printf`. The new check scans the walker's format text for `%n` and drops the remaining operands when it finds no match. In Bash 5.3, the harmless probe `export REVIEW_MARKER=before; review_format='a%n'; printf "$review_format" REVIEW_MARKER` makes a child process see `REVIEW_MARKER=1`. The changed helper returns no destination when given the corresponding nonliteral format and literal name. If the pinned walker accepts that shape, a write to a loader variable could lose the destructive floor at `src/nl_shell/gate/__init__.py:198`. The tests at `tests/test_gate_bash_command_string.py:185` cover literal formats. An assessment-only regression test should exercise an expanded format with a literal destination for both launch forms and assert the unreadable-code floor. The pinned bashwalker was unavailable for the public classifier check.

The frozen C4 log shows the bundled cases pass with the fix and fail when it is reverted. Those cases cover same-input assignments, literal destination operands, nested assessment, and preservation of nested rejections. The frozen T3 log shows the full suite passed.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Decide whether to extend the planned `printf -v` coverage to `printf %n` — the added form broadens the commands affected by explicit confirmation. `brief.md`, `docs/design/specs/policy-gate/v1.md:173`
- [ ] C5 Causal adequacy — Count only the effective `printf -v` destination and pin the preservation case — real Bash writes to the final name, while the classifier counts a superseded loader-like name and unnecessarily requires explicit confirmation in both origins and launch forms. `src/nl_shell/gate/parse.py:317`, `docs/design/architecture/08-crosscutting-concepts.md:89`
- [ ] T5 Judgment — Confirm the recorded path-based prior-art search before sign-off — the brief identifies merged #293 and #294 and reports no closed-unmerged matches. The supplied target has a single synthetic base commit and no remote, so the search could not be independently confirmed. `brief.md`
- [ ] Validation — fitness-to-purpose — Decide whether the same-input protection is sufficient to close #295 and where the residual will be tracked — inherited and earlier-command loader settings still require the live snapshot at the launch decision (#192). `docs/design/specs/policy-gate/v1.md:187`
- [ ] `src/nl_shell/gate/parse.py:321` (toolchain unavailable, finding unconfirmed). A model proposal controls the format expression and the literal destination passed to `printf`. The new check scans the walker's format text for `%n` and drops the remaining operands when it finds no match. In Bash 5.3, the harmless probe `export REVIEW_MARKER=before; review_format='a%n'; printf "$review_format" REVIEW_MARKER` makes a child process see `REVIEW_MARKER=1`. The changed helper returns no destination when given the corresponding nonliteral format and literal name. If the pinned walker accepts that shape, a write to a loader variable could lose the destructive floor at `src/nl_shell/gate/__init__.py:198`. The tests at `tests/test_gate_bash_command_string.py:185` cover literal formats. An assessment-only regression test should exercise an expanded format with a literal destination for both launch forms and assert the unreadable-code floor. The pinned bashwalker was unavailable for the public classifier check.
- [ ] The requested issue is #301, but `brief.md:1` and the URL in `notes.json:1` identify #295. The brief even lists #301 as a separate conflict at `brief.md:14–15`. Align the review issue and bundle before Do. The supplied record supports a review of #295 only.
- [ ] The proposed fix falls short of the tracker’s stated outcome. `notes.json:1` says “Require a verified launch environment before lowering the floor.” `brief.md:18,44,52` excludes inherited settings and requires an unchanged verdict for a bare launcher. `classify` takes no environment snapshot (`src/nl_shell/gate/__init__.py:138–159`), and the current live resolver only raises `read-only` to `mutating` (`src/nl_shell/gate/live.py:15–19`). Label this a partial fix and state how the inherited-environment requirement stays open. The follow-up also needs to account for §7’s `read-only` eligibility and baseline comparison (`docs/design/specs/policy-gate/v1.md:269–285`).
- [ ] The claimed red baseline does not hold for every reading of the launch-form matrix (`brief.md:10–11,30–40`). With the deeper launcher or the syntax-error operand delivered as a here-string, the existing stdin rule already supplies `OPAQUE` when the script fails its preservation check (`src/nl_shell/gate/rules.py:324–348`, `src/nl_shell/gate/__init__.py:187–191`). Spell out the matrix per row. For a red-to-green stdin preservation case, use the rejected `export SUDO_PROMPT=x` operand, whose clean stdin form is already tested to retain its rejection without `OPAQUE` (`tests/test_gate_bash_stdin.py:181–188`).
- [ ] `brief.md:10,30–35` allows newly rejecting the floor-only inputs while still passing the class and reason assertions. The tracker’s repro currently returns `rejected=False` (`brief.md:19`), and the existing assessor can raise the class and add a reason independently of rejection (`src/nl_shell/gate/__init__.py:107–124`). Pin the rejection bit on those cases and assert that the existing reasons survive alongside the new floor.
- [ ] “However the variable is written” (`brief.md:12`) commits Do to resolving indirect write destinations beyond the finite cases in `brief.md:32–35,48`. The shell layer exposes assignment records and invocation words (`src/nl_shell/gate/parse.py:200–213,234–242`), and the existing assignment rule consumes the reported name directly (`src/nl_shell/gate/__init__.py:270–285`). Specify which writer forms this change covers and how it treats unresolved destinations. General Bash variable-state tracking would be a second change.
- [ ] `brief.md:20` lists `bashwalker-work-count` as an external dependency without identifying a separate artifact or prerequisite. The target pins `bashwalker==0.2.1` (`pyproject.toml:17–22`) and already consumes `walked.work` (`src/nl_shell/gate/parse.py:228–232`). Identify an additional dependency only if Do actually needs one. `getwyrd/nl-shell @ main` resolves to the supplied target at `931247c`, and the brief declares no `Depends on` or `Stacks on` IDs.
- [ ] The classifier-only verification at `brief.md:11,33–34` leaves the disputed parser-to-Bash behavior unchecked. The target review rubric explicitly requires checking disputed forms against real Bash (`AGENTS.md:83–85`). Include a Bash check with harmless variable names for the operand-name writers, and distinguish marking a name for export from changing the value of an already-exported variable.
- [ ] T5 Judgment — Confirm prior-art coverage for the changed schema tests and docs before sign-off. The brief records the merged and closed-unmerged search for gate sources, command policy and the two Bash-form test files. The one-commit copy cannot establish coverage of the remaining paths (`brief.md:23`, `tests/test_gate_commands.py:462`, `docs/design/specs/policy-gate/v1.md:165`).
- [ ] `src/nl_shell/gate/parse.py:307` (`writes_variable`): `compgen -W` can still change a loader variable with the floor lost. With `L` as the brief's full launcher, `compgen -W '${LD_PRELOAD:=/x}'; L -c 'true'` returns `mutating`, `rejected=False`, without `runs code the gate cannot read`, for both origins. `<<< 'true'` gives the same result.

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Count only the effective `printf -v` destination and pin the preservation case — real Bash writes to the final name, while the classifier counts a superseded loader-like name and unnecessarily requires explicit confirmation in both origins and launch forms. `src/nl_shell/gate/parse.py:317`, `docs/design/architecture/08-crosscutting-concepts.md:89`. Deferred, not addressed here: 10 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
