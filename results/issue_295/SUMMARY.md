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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (129 of 889 failed), green with it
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

Issue #295 restores the unreadable-code floor when the same assessed input can change the loader environment of the reviewed Bash launcher.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Both launch forms and origins have observable class, rejection, and reason requirements, with inherited session state tracked under #192 (`brief.md:10`, `docs/design/specs/policy-gate/v1.md:193`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the primary loader-write case returned `session-altering` where explicit confirmation was required (`tests/test_gate_bash_command_string.py:205`, `review-red.log:15`). |
| C3 Change | NEEDS-HUMAN | Decide whether to extend the planned `printf -v` coverage to `%n` — format interpretation changes the confirmation level for additional inputs and already has a verified false positive (`brief.md:40`, `src/nl_shell/gate/parse.py:291`, `review-probes.log:10`). |
| C4 Verification (red→green) | PASS | The exact pinned parser dependencies yielded 129 failures before the fix and 889 passes after it, with one skip in each run, matching the gate. The real nested walker work counter also passed (`review-red.log:787`, `review-green.log:14`, `gate-logs/C4-verify.log:7310`, `tests/test_gate_bash_command_string.py:288`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve the ordinary confirmation level when a quoted scalar prompt occupies exactly one argument — a loader-like second prompt became `destructive` in both forms and origins even though Bash writes only to the answer variable (`src/nl_shell/gate/parse.py:337`, `docs/design/architecture/08-crosscutting-concepts.md:89`, `review-probes.log:12`). |
| T1 Structure | PASS | Loader names stay in the target policy, and a higher launcher floor preserves independent nested rejection and parse results (`targets/ubuntu-26.04/commands.toml:8`, `src/nl_shell/gate/__init__.py:197`, `tests/test_gate_bash_command_string.py:229`). |
| T2 Shape | PASS | The threat model, spec, and architecture describe the changed confirmation boundary and inherited-environment exposure (`gate-logs/T2-threat-model.log:10`, `.oss-scanner/threat_model.md:244`, `docs/design/specs/policy-gate/v1.md:165`, `docs/design/architecture/08-crosscutting-concepts.md:74`). |
| T3 Runtime | PASS | The frozen full suite reports 2,543 passed and 2 skipped. The local run hit the review sandbox's socket restrictions in reader and teacher tests (`gate-logs/T3-suite.log:57`, `review-suite.log:214`, `tests/test_reader.py:291`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and rejected history for the final affected paths — the brief records the path search that found #293 and #294 and no closed-unmerged hits on its listed paths, while the one-commit target cannot corroborate that search or show coverage for the documentation and policy-schema test paths (`brief.md:23`, `tests/test_gate_commands.py:462`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the explicit-confirmation boundary for typed and proposed commands is sufficient to close #295 with the remaining inherited-environment exposure tracked at the launcher decision under #192 (`brief.md:26`, `brief.md:68`, `docs/design/specs/policy-gate/v1.md:193`). |

The quoted `read -p "$prompt" -p LD_REVIEW_MARKER answer` case was `mutating` before the patch and `destructive` after it, unrejected in both launch forms for both origins. With an ordinary variable in Bash 5.3.9, the quoted empty prompt occupied one argument and Bash wrote only `answer=response`. The unquoted control let the empty expansion disappear and wrote the marker. The previous repeated-`printf -v` preservation case stayed `mutating`. (`src/nl_shell/gate/parse.py:337`, `review-probes.log:2`, `review-probes.log:7`, `review-probes.log:9`, `review-probes.log:12`.)

For the scope decision, Bash stops at the `\c` in `printf '%b%n' 'stop\c' REVIEW_MARKER`, leaving the marker unchanged. The public classifier with the equivalent loader-like operand moved from `mutating` to `destructive` in both forms and origins. (`src/nl_shell/gate/parse.py:301`, `review-probes.log:5`, `review-probes.log:10`, `review-probes.log:15`.)

The local full suite finished with 2,490 passes, 3 skips, and 52 failures associated with socket permission errors. The isolated reader test reproduced the socket creation error, and the request to rerun it with socket access failed. The T3 verdict uses the frozen suite result. (`review-suite.log:38`, `review-suite.log:148`, `review-suite.log:214`, `gate-logs/T3-suite.log:57`.)

The separate host-docs gate passed locally and in its frozen log. Six checker tests passed, the immutability check passed, 94 relative links resolved, and the 30-entry ADR index reported no problems. (`gate-logs/host-docs.log:18`, `gate-logs/host-docs.log:21`.)

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 295

**Result:** I found no input in the brief's writer forms that bypasses the new floor. One over-block remains. It is low severity and errs on the safe side.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/parse.py:337-339`: a display-only `read` prompt still raises the class when an earlier option value is a **quoted** expansion.
  - **Failing case:** `read -t "$t" -p 'LD_PRELOAD? ' answer; L -c 'true'`, and the same with `L <<< 'true'`. The base gives `mutating`. The patch gives `destructive` with `OPAQUE`, for both forms and both origins (I ran both trees).
  - **Why it is wrong:** `"$t"` always yields exactly one word, so it cannot vanish and shift the operands. In real bash 5.3, `t=1; read -t "$t" -p LD_X -n1 answer` writes only `answer`.
  - **Unwarranted claim:** the branch treats every non-literal value as one that may disappear. Spec §4.1 (`docs/design/specs/policy-gate/v1.md:186-188`) justifies this with "the gate cannot tell which word bash takes", which is not true for a quoted scalar.
  - **Possible fix:** the pinned walker publishes `Word.parts[].quoting`, so quoted and unquoted values can be told apart without re-lexing. `"$@"` and `"${a[@]}"` must stay conservative, because they can yield no word.
  - **Test gap:** `tests/test_gate_bash_command_string.py:182-184` covers `"$p"` only with a real loader destination, and `$p` only unquoted. No case pins the quoted, display-only form.
  - **Severity:** P3. It is the same class as the round 1 finding (a prompt counted as a destination), but narrower. The only cost is a stronger confirmation, so a follow-up issue would also settle it.

## Attempted to refute, could not

- **Red→green evidence.** I reproduced it with bashwalker 0.2.1.
  - The patched tree gives 889 passed, 1 skipped.
  - The new tests on the base sources give 129 failures, the same number as `gate-logs/C4-verify.log`: 126 in the launcher tests and 3 in the policy-schema tests.
  - The tests call the public `classify`, with no mocks. The preservation cases are correctly not part of the red.
- **Operand parser against real bash** (`src/nl_shell/gate/parse.py:291-360`). I generated 7,314 `printf`, `read`, `declare`/`typeset`, `export` and `getopts` commands. For each I compared the parser's answer with whether bash 5.3 changed or exported the variable.
  - The only 29 differences were `export -n` forms. They remove the variable from the child's environment, so they are safe.
  - The run covered repeated `-v`, format reuse, `*` widths, `%n` modifiers, time formats and invalid conversions.
- **Other ways to write the variable** (about 90 hand-written inputs).
  - Arithmetic, `let`, brace and glob names, namerefs, `trap`, `alias`, `hash -p`, `exec {LD_…}>` and `getopts $e a LD_PRELOAD` all keep `OPAQUE`.
  - `builtin --`, `command command`, `time`, pipelines, loops and command substitutions are seen through.
  - `wait -p LD_PRELOAD` is not caught, but the brief explicitly leaves it unpinned.
- **Nested results** (`src/nl_shell/gate/__init__.py:195-200`). The floor is added and the nested text is still assessed, so the nested rejection and parse reasons survive.

## Not a new finding

- `docs/design/specs/policy-gate/v1.md:193-198`: a loader variable exported by an earlier command line, or inherited by the session, is still invisible. The brief scopes this out, and the spec, architecture and threat model all say so. The brief already leaves the `Fixes #295` tracking question to sign-off.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched — model-proposed Bash text and shell variables that affect expansion of its builtin operands.

- NEEDS-HUMAN [impl] — **Medium** — `src/nl_shell/gate/parse.py:337` keeps only later literal operands when a `read` option value is dynamic. A model proposal can supply an unquoted value that splits into the option argument and a variable destination. The walker accepts the tree, and the gate omits the destructive floor when the destination is a loader variable, weakening the confirmation required by the verdict. The shipped CLI is assessment-only. In a harmless Bash test, `set -a; prompt='label REVIEW_RESULT'; read -p $prompt <<< value` exports `REVIEW_RESULT=value`. With `REVIEW_RESULT` in the fixture policy's loader set, adding either reviewed launcher form gives `session-altering`, unrejected and without the unreadable-code reason, for both origins. Spelling the prompt and destination as separate literals gives `destructive`. The test at `tests/test_gate_bash_command_string.py:184` covers an expansion that disappears. Add the split-into-multiple-words case alongside it.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C3 Change — Decide whether to extend the planned `printf -v` coverage to `%n` — format interpretation changes the confirmation level for additional inputs and already has a verified false positive (`brief.md:40`, `src/nl_shell/gate/parse.py:291`, `review-probes.log:10`).
- [x] C5 Causal adequacy — Preserve the ordinary confirmation level when a quoted scalar prompt occupies exactly one argument — a loader-like second prompt became `destructive` in both forms and origins even though Bash writes only to the answer variable (`src/nl_shell/gate/parse.py:337`, `docs/design/architecture/08-crosscutting-concepts.md:89`, `review-probes.log:12`).
- [x] T5 Judgment — Confirm merged and rejected history for the final affected paths — the brief records the path search that found #293 and #294 and no closed-unmerged hits on its listed paths, while the one-commit target cannot corroborate that search or show coverage for the documentation and policy-schema test paths (`brief.md:23`, `tests/test_gate_commands.py:462`).
- [x] Validation — fitness-to-purpose — Decide whether the explicit-confirmation boundary for typed and proposed commands is sufficient to close #295 with the remaining inherited-environment exposure tracked at the launcher decision under #192 (`brief.md:26`, `brief.md:68`, `docs/design/specs/policy-gate/v1.md:193`).
- [x] `src/nl_shell/gate/parse.py:337-339`: a display-only `read` prompt still raises the class when an earlier option value is a **quoted** expansion.
- [x] **Medium** — `src/nl_shell/gate/parse.py:337` keeps only later literal operands when a `read` option value is dynamic. A model proposal can supply an unquoted value that splits into the option argument and a variable destination. The walker accepts the tree, and the gate omits the destructive floor when the destination is a loader variable, weakening the confirmation required by the verdict. The shipped CLI is assessment-only. In a harmless Bash test, `set -a; prompt='label REVIEW_RESULT'; read -p $prompt <<< value` exports `REVIEW_RESULT=value`. With `REVIEW_RESULT` in the fixture policy's loader set, adding either reviewed launcher form gives `session-altering`, unrejected and without the unreadable-code reason, for both origins. Spelling the prompt and destination as separate literals gives `destructive`. The test at `tests/test_gate_bash_command_string.py:184` covers an expansion that disappears. Add the split-into-multiple-words case alongside it.
- [x] The requested issue is #301, but `brief.md:1` and the URL in `notes.json:1` identify #295. The brief even lists #301 as a separate conflict at `brief.md:14–15`. Align the review issue and bundle before Do. The supplied record supports a review of #295 only.
- [x] The proposed fix falls short of the tracker’s stated outcome. `notes.json:1` says “Require a verified launch environment before lowering the floor.” `brief.md:18,44,52` excludes inherited settings and requires an unchanged verdict for a bare launcher. `classify` takes no environment snapshot (`src/nl_shell/gate/__init__.py:138–159`), and the current live resolver only raises `read-only` to `mutating` (`src/nl_shell/gate/live.py:15–19`). Label this a partial fix and state how the inherited-environment requirement stays open. The follow-up also needs to account for §7’s `read-only` eligibility and baseline comparison (`docs/design/specs/policy-gate/v1.md:269–285`).
- [x] The claimed red baseline does not hold for every reading of the launch-form matrix (`brief.md:10–11,30–40`). With the deeper launcher or the syntax-error operand delivered as a here-string, the existing stdin rule already supplies `OPAQUE` when the script fails its preservation check (`src/nl_shell/gate/rules.py:324–348`, `src/nl_shell/gate/__init__.py:187–191`). Spell out the matrix per row. For a red-to-green stdin preservation case, use the rejected `export SUDO_PROMPT=x` operand, whose clean stdin form is already tested to retain its rejection without `OPAQUE` (`tests/test_gate_bash_stdin.py:181–188`).
- [x] `brief.md:10,30–35` allows newly rejecting the floor-only inputs while still passing the class and reason assertions. The tracker’s repro currently returns `rejected=False` (`brief.md:19`), and the existing assessor can raise the class and add a reason independently of rejection (`src/nl_shell/gate/__init__.py:107–124`). Pin the rejection bit on those cases and assert that the existing reasons survive alongside the new floor.
- [x] “However the variable is written” (`brief.md:12`) commits Do to resolving indirect write destinations beyond the finite cases in `brief.md:32–35,48`. The shell layer exposes assignment records and invocation words (`src/nl_shell/gate/parse.py:200–213,234–242`), and the existing assignment rule consumes the reported name directly (`src/nl_shell/gate/__init__.py:270–285`). Specify which writer forms this change covers and how it treats unresolved destinations. General Bash variable-state tracking would be a second change.
- [x] `brief.md:20` lists `bashwalker-work-count` as an external dependency without identifying a separate artifact or prerequisite. The target pins `bashwalker==0.2.1` (`pyproject.toml:17–22`) and already consumes `walked.work` (`src/nl_shell/gate/parse.py:228–232`). Identify an additional dependency only if Do actually needs one. `getwyrd/nl-shell @ main` resolves to the supplied target at `931247c`, and the brief declares no `Depends on` or `Stacks on` IDs.
- [x] The classifier-only verification at `brief.md:11,33–34` leaves the disputed parser-to-Bash behavior unchecked. The target review rubric explicitly requires checking disputed forms against real Bash (`AGENTS.md:83–85`). Include a Bash check with harmless variable names for the operand-name writers, and distinguish marking a name for export from changing the value of an already-exported variable.
- [x] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] T5 Judgment — Confirm prior-art coverage for the changed schema tests and docs before sign-off. The brief records the merged and closed-unmerged search for gate sources, command policy and the two Bash-form test files. The one-commit copy cannot establish coverage of the remaining paths (`brief.md:23`, `tests/test_gate_commands.py:462`, `docs/design/specs/policy-gate/v1.md:165`).
- [x] `src/nl_shell/gate/parse.py:307` (`writes_variable`): `compgen -W` can still change a loader variable with the floor lost. With `L` as the brief's full launcher, `compgen -W '${LD_PRELOAD:=/x}'; L -c 'true'` returns `mutating`, `rejected=False`, without `runs code the gate cannot read`, for both origins. `<<< 'true'` gives the same result.
- [x] C3 Change — Decide whether to extend the planned `printf -v` coverage to `printf %n` — the added form broadens the commands affected by explicit confirmation. `brief.md`, `docs/design/specs/policy-gate/v1.md:173`
- [x] T5 Judgment — Confirm the recorded path-based prior-art search before sign-off — the brief identifies merged #293 and #294 and reports no closed-unmerged matches. The supplied target has a single synthetic base commit and no remote, so the search could not be independently confirmed. `brief.md`
- [x] `src/nl_shell/gate/parse.py:321` (toolchain unavailable, finding unconfirmed). A model proposal controls the format expression and the literal destination passed to `printf`. The new check scans the walker's format text for `%n` and drops the remaining operands when it finds no match. In Bash 5.3, the harmless probe `export REVIEW_MARKER=before; review_format='a%n'; printf "$review_format" REVIEW_MARKER` makes a child process see `REVIEW_MARKER=1`. The changed helper returns no destination when given the corresponding nonliteral format and literal name. If the pinned walker accepts that shape, a write to a loader variable could lose the destructive floor at `src/nl_shell/gate/__init__.py:198`. The tests at `tests/test_gate_bash_command_string.py:185` cover literal formats. An assessment-only regression test should exercise an expanded format with a literal destination for both launch forms and assert the unreadable-code floor. The pinned bashwalker was unavailable for the public classifier check.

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
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up to file: loader-variable check misses `read -p $prompt` word splitting and `compgen -W`; over-warns on `read` with a quoted option value and on `printf` `%b` with `\c`.
