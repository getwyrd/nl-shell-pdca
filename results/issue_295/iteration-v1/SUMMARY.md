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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (85 of 781 failed), green with it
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

Review of #295, which restores the unreadable-code floor when the same input can change the environment seen by the dynamic loader for the Bash launcher’s first executable, `/usr/bin/env`.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines a falsifiable boundary for both launcher forms and both input origins, including preservation of nested verdicts. The spec identifies inherited session state as follow-up work (`brief.md:10`, `docs/design/specs/policy-gate/v1.md:165`, `docs/design/specs/policy-gate/v1.md:180`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the classifier returned `session-altering` where the acceptance test required `destructive`. The two test files had 85 assertion failures (`tests/test_gate_bash_command_string.py:189`, `independent-red.log:17`, `independent-red.log:521`). |
| C3 Change | PASS | The stated writer and preservation cases pass through the public classifier. The nested syntax case retains its parse reason and origin-specific rejection, and the nested sudo-prompt case retains its hard rejection (`tests/test_gate_bash_command_string.py:189`, `tests/test_gate_bash_command_string.py:206`, `independent-comparison.log:12`). |
| C4 Verification (red→green) | PASS | The independent rerun matched the gate with 85 failures before restoration and 781 passes with one skip after restoration. The pinned grammar and the shared walker work counter were exercised directly (`independent-red.log:521`, `independent-green.log:12`, `independent-work.log:2`, `gate-logs/C4-verify.log:3757`, `tests/test_gate_bash_command_string.py:250`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Restrict the `read` check to variable destinations. A display-only prompt beginning with `LD_` changed from `mutating` to `destructive` in both forms and origins, requiring stronger confirmation even though real Bash writes only the answer variable (`src/nl_shell/gate/parse.py:289`, `docs/design/architecture/08-crosscutting-concepts.md:89`, `independent-comparison.log:2`, `independent-comparison.log:11`, `independent-bash.log:3`). |
| T1 Structure | PASS | Ubuntu-specific variable names stay in target policy, and missing, empty, or invalid rules fail closed at the classifier boundary (`targets/ubuntu-26.04/commands.toml:8`, `src/nl_shell/gate/rules.py:228`, `tests/test_gate_commands.py:482`). |
| T2 Shape | PASS | The security-path touch check was confirmed from the changed files. The threat model, spec and architecture describe the same-input boundary and the inherited-state gap (`gate-logs/T2-threat-model.log:10`, `.oss-scanner/threat_model.md:244`, `docs/design/specs/policy-gate/v1.md:180`, `docs/design/architecture/08-crosscutting-concepts.md:74`). |
| T3 Runtime | PASS | The frozen run passed 2,435 tests with two skips. The local rerun passed 2,382, had three skips, and hit 52 socket-permission failures. All 52 also failed on the pre-fix base in this sandbox (`gate-logs/T3-suite.log:55`, `independent-suite.log:2298`, `independent-socket-base.log:169`, `tests/test_reader.py:291`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish. The host docs checks passed independently, including immutability, six checker tests, links, and the ADR index (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18`, `.github/workflows/docs-checks.yml:39`). |
| T5 Judgment | NEEDS-HUMAN | Confirm prior-art coverage for the changed schema tests and docs before sign-off. The brief records the merged and closed-unmerged search for gate sources, command policy and the two Bash-form test files. The one-commit copy cannot establish coverage of the remaining paths (`brief.md:23`, `tests/test_gate_commands.py:462`, `docs/design/specs/policy-gate/v1.md:165`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether same-input protection is sufficient to ship while prior-command and inherited loader state remain unverified, and confirm where the follow-up will track applying the live snapshot to the launch decision (`docs/design/specs/policy-gate/v1.md:180`, `.oss-scanner/threat_model.md:248`, `brief.md:68`). |

The local runtime rerun used the exact pinned parser packages from the package cache. The approval request for the standalone loopback test failed, so the runtime verdict relies on the frozen whole-suite run for the cases that need sockets.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 295

**Outcome:** the red→green evidence and the fix hold for every row and writer form in the brief. I found one in-input bypass outside the brief's writer list. It needs a scope decision.

## Finding for the human

- NEEDS-HUMAN [human] — `src/nl_shell/gate/parse.py:307` (`writes_variable`): `compgen -W` can still change a loader variable with the floor lost. With `L` as the brief's full launcher, `compgen -W '${LD_PRELOAD:=/x}'; L -c 'true'` returns `mutating`, `rejected=False`, without `runs code the gate cannot read`, for both origins. `<<< 'true'` gives the same result.
  - **Real bash 5.3.9:** with the harmless name `ZZLD` already exported and empty, `compgen -W '${ZZLD:=/x}'; printenv ZZLD` prints `/x`. `compgen` expands the single-quoted word list in the current shell. As with `:=` in the brief's own rows, the variable must already be exported for the child to see it.
  - **Cause, already on `main`:** the walker publishes no assignment for this text and does not mark the tree untrusted. Its code-option table covers only `-C` and `-F` for `compgen`, and so does the policy row at `targets/ubuntu-26.04/commands.toml:675-680`. The effect is wider than loader variables: `compgen -W '$(touch m)'` ran `touch` in bash, yet the unpatched gate also classes it `mutating` without the floor.
  - **Decision:** the brief bounds the writer forms and forbids changing the pinned walker, so this is not a missed row. I suggest a separate issue for `compgen -W` as unread code. Also decide whether this PR's residual-gap text should name it: `docs/design/specs/policy-gate/v1.md:180` says the check establishes "what the input itself shows", and `.oss-scanner/threat_model.md:246` lists only earlier or inherited session state as the gap.

## Attempts that did not refute the fix

- **Evidence.** I re-ran both legs with the pinned walker and parser versions. Patched tree, both changed test files: 781 passed, 1 skipped, matching C4's count. New Bash test file on the base source: 82 failed, 90 passed. C4's other 3 red cases are the policy-schema cases in `tests/test_gate_commands.py`. The tests call the public `classify` with nothing mocked (`tests/test_gate_bash_command_string.py:189`), and the red cases fail on assertions, not imports.
- **Writer spellings.** About 120 prefixes, both launch forms, both origins. These all kept the floor: quoted, escaped and brace-expanded names, `+=`, `$'…'`, repeated and attached `-v`, chained `command`/`builtin -p --`, loops, `select`, arithmetic, namerefs, `trap`, `alias`, here-doc and here-string expansions, `@P`, and `declare -a 'a=(…)'`. The forms left without it, other than `compgen -W`, are data uses, forms the brief says not to pin (`unset`, `wait -p`, `mapfile`), or `{LD_PRELOAD}>file`, which is rejected anyway.
- **Launch positions.** The floor holds for an outer `env LD_PRELOAD=/x`, `nohup`, `timeout`, `exec`, `command`, command substitution, and a loader write one `-c` level down.
- **Lost results.** Comparing base with patched over that corpus plus a nested `SUDO_PROMPT` payload, no verdict lost a class, a rejection or a reason (`src/nl_shell/gate/__init__.py:195-200`).
- **Cost.** 1000 repeated `printf -v a` options classify in about 0.04 s, the same as base. Larger input hits the 8 KiB limit.

## Note, no action needed

- `src/nl_shell/gate/parse.py:307` also counts one-command prefix assignments, so `LD_PRELOAD=/x true; L -c 'true'` rises to `destructive` although bash drops the variable after `true`. This follows the brief's "an assignment record whose name is a loader variable" and spec §4.1's "in any role". It fails closed, and no test pins it.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs — model-proposed shell text, including nested Bash scripts and writes to loader environment variables in the same input. Trusted typed commands use the same classification path.

No findings in this diff. I checked how assignment records and literal builtin operands reach the loader check (`src/nl_shell/gate/parse.py:281`) and how the destructive floor is added while preserving nested classes and rejections (`src/nl_shell/gate/__init__.py:195`). Missing or malformed loader-variable policy fails closed (`src/nl_shell/gate/rules.py:217`).

The regression tests submit loader writes through the public classifier for both origins and both launcher forms. They cover nested writes and preservation of independent rejections (`tests/test_gate_bash_command_string.py:189`, `tests/test_gate_bash_command_string.py:197`, `tests/test_gate_bash_command_string.py:206`). The frozen C4 log records 85 failures with the fix reverted and 781 passes with it applied. I verified the wrapped and attached builtin operand forms in Bash 5.3 with an ordinary exported variable. The inherited loader environment remains tracked under #192 (`.oss-scanner/threat_model.md:248`).

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Restrict the `read` check to variable destinations. A display-only prompt beginning with `LD_` changed from `mutating` to `destructive` in both forms and origins, requiring stronger confirmation even though real Bash writes only the answer variable (`src/nl_shell/gate/parse.py:289`, `docs/design/architecture/08-crosscutting-concepts.md:89`, `independent-comparison.log:2`, `independent-comparison.log:11`, `independent-bash.log:3`).
- [ ] T5 Judgment — Confirm prior-art coverage for the changed schema tests and docs before sign-off. The brief records the merged and closed-unmerged search for gate sources, command policy and the two Bash-form test files. The one-commit copy cannot establish coverage of the remaining paths (`brief.md:23`, `tests/test_gate_commands.py:462`, `docs/design/specs/policy-gate/v1.md:165`).
- [ ] Validation — fitness-to-purpose — Decide whether same-input protection is sufficient to ship while prior-command and inherited loader state remain unverified, and confirm where the follow-up will track applying the live snapshot to the launch decision (`docs/design/specs/policy-gate/v1.md:180`, `.oss-scanner/threat_model.md:248`, `brief.md:68`).
- [ ] `src/nl_shell/gate/parse.py:307` (`writes_variable`): `compgen -W` can still change a loader variable with the floor lost. With `L` as the brief's full launcher, `compgen -W '${LD_PRELOAD:=/x}'; L -c 'true'` returns `mutating`, `rejected=False`, without `runs code the gate cannot read`, for both origins. `<<< 'true'` gives the same result.
- [ ] The requested issue is #301, but `brief.md:1` and the URL in `notes.json:1` identify #295. The brief even lists #301 as a separate conflict at `brief.md:14–15`. Align the review issue and bundle before Do. The supplied record supports a review of #295 only.
- [ ] The proposed fix falls short of the tracker’s stated outcome. `notes.json:1` says “Require a verified launch environment before lowering the floor.” `brief.md:18,44,52` excludes inherited settings and requires an unchanged verdict for a bare launcher. `classify` takes no environment snapshot (`src/nl_shell/gate/__init__.py:138–159`), and the current live resolver only raises `read-only` to `mutating` (`src/nl_shell/gate/live.py:15–19`). Label this a partial fix and state how the inherited-environment requirement stays open. The follow-up also needs to account for §7’s `read-only` eligibility and baseline comparison (`docs/design/specs/policy-gate/v1.md:269–285`).
- [ ] The claimed red baseline does not hold for every reading of the launch-form matrix (`brief.md:10–11,30–40`). With the deeper launcher or the syntax-error operand delivered as a here-string, the existing stdin rule already supplies `OPAQUE` when the script fails its preservation check (`src/nl_shell/gate/rules.py:324–348`, `src/nl_shell/gate/__init__.py:187–191`). Spell out the matrix per row. For a red-to-green stdin preservation case, use the rejected `export SUDO_PROMPT=x` operand, whose clean stdin form is already tested to retain its rejection without `OPAQUE` (`tests/test_gate_bash_stdin.py:181–188`).
- [ ] `brief.md:10,30–35` allows newly rejecting the floor-only inputs while still passing the class and reason assertions. The tracker’s repro currently returns `rejected=False` (`brief.md:19`), and the existing assessor can raise the class and add a reason independently of rejection (`src/nl_shell/gate/__init__.py:107–124`). Pin the rejection bit on those cases and assert that the existing reasons survive alongside the new floor.
- [ ] “However the variable is written” (`brief.md:12`) commits Do to resolving indirect write destinations beyond the finite cases in `brief.md:32–35,48`. The shell layer exposes assignment records and invocation words (`src/nl_shell/gate/parse.py:200–213,234–242`), and the existing assignment rule consumes the reported name directly (`src/nl_shell/gate/__init__.py:270–285`). Specify which writer forms this change covers and how it treats unresolved destinations. General Bash variable-state tracking would be a second change.
- [ ] `brief.md:20` lists `bashwalker-work-count` as an external dependency without identifying a separate artifact or prerequisite. The target pins `bashwalker==0.2.1` (`pyproject.toml:17–22`) and already consumes `walked.work` (`src/nl_shell/gate/parse.py:228–232`). Identify an additional dependency only if Do actually needs one. `getwyrd/nl-shell @ main` resolves to the supplied target at `931247c`, and the brief declares no `Depends on` or `Stacks on` IDs.
- [ ] The classifier-only verification at `brief.md:11,33–34` leaves the disputed parser-to-Bash behavior unchecked. The target review rubric explicitly requires checking disputed forms against real Bash (`AGENTS.md:83–85`). Include a Bash check with harmless variable names for the operand-name writers, and distinguish marking a name for export from changing the value of an already-exported variable.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Restrict the `read` check to variable destinations. A display-only prompt beginning with `LD_` changed from `mutating` to `destructive` in both forms and origins, requiring stronger confirmation even though real Bash writes only the answer variable (`src/nl_shell/gate/parse.py:289`, `docs/design/architecture/08-crosscutting-concepts.md:89`, `independent-comparison.log:2`, `independent-comparison.log:11`, `independent-bash.log:3`).. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
