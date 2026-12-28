# Result — issue 305 / gate-inherit-stdin-feed-in-nested-script

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: A script the gate reads from a literal here-string or here-document runs with that same feed as its stdin, and a statement inherits it unless something replaces its stdin. The nested walk (`src/nl_shell/gate/__init__.py:193-206`) starts afresh and reports those statements' stdin as `terminal`. The §5 rejection of a feed into an elevating command therefore never fires: `L <<< 'sudo ls'` is `privileged` but not rejected, while `sudo ls <<< x` is rejected with `forbidden stdin feed`. This is a missed hard rejection on the path #294 added, not a regression. [Issue #305](https://github.com/getwyrd/nl-shell/issues/305).
- Success criterion: New cases in `tests/test_gate_bash_stdin.py`, through the public `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`, pass for both `typed` and `proposal` origins: every script under "Must be rejected" below gives `privileged`, `rejected=True`, with `forbidden stdin feed` and `requests elevation` in its reasons, every input under "Must not gain the rejection" has no `forbidden stdin feed` reason and keeps its current class and rejection, and every input under "Already rejected" stays rejected with that reason. On all of them, including the newly rejected ones, every reason the input has today is still present.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Make the established here-feed of a script read from stdin the starting stdin of the statements assessed inside it, through further nested `-c` strings and stdin scripts, while a statement's own redirect or pipe still replaces it. The same applies to a here-feed on a command whose nested text #298 or #301 makes readable, when those are on the base. Update policy-gate v1 §4.1 (the "ordinary stdin" condition of the `-c` launcher, with the nested exception below), §5 where it states who receives a feed, and the matching paragraph of `.oss-scanner/threat_model.md` in the same patch. Also update architecture §8.3 (`docs/design/architecture/08-crosscutting-concepts.md`) where it lists pipes into sudo as rejected: the repository's review rubric requires spec and architecture docs in the same PR as a gate change (`AGENTS.md`, Docs currency). bashwalker keeps ownership of stdin facts within one walk (ADR-0029): combine the outer feed with the facts it publishes, and do not re-lex the source or change the pinned walker. ADRs are not edited. / out of scope: which scripts count as stream-preserving (`preserves_script_stdin`, #306); pipes or non-literal feeds into the launcher, whose script text stays unread and keeps `OPAQUE`; statements whose stdin the walker cannot establish, such as inside function bodies; what the direct form of a command does today; the launcher's environment (#295); the wider test backlog (#304).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (86 of 317 failed), green with it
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

Review issue #305, which extends the policy gate’s stdin-feed refusal to elevating commands that inherit a feed from nested shell text.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Both origins have testable rules for fd 0 inheritance, replacement, and preservation of existing reasons. The brief bounds the `-c` exception and identifies all three prerequisite probes (`brief.md:10`, `brief.md:32`, `brief.md:49`, `brief.md:63`). |
| C2 Reproduction (red pre-fix) | PASS | With the same tests on the folded base, 86 of 317 failed, including the original nested feed in both origins (`tests/test_gate_bash_stdin.py:277`, `gate-logs/C4-verify.log:4662`). |
| C3 Change | PASS | Both origins cover the required refusals and replacements, the bounded `-c` exception, and the forwarding, split-string, and partial-text integrations present on the folded base (`tests/test_gate_bash_stdin.py:238`, `tests/test_gate_bash_stdin.py:294`, `tests/test_gate_bash_stdin.py:337`, `tests/test_gate_bash_stdin.py:422`). |
| C4 Verification (red→green) | PASS | The independent rerun went from 86 failures to 317 passes using the pinned parser and walker. The frozen gate also ran all 317 tests in each leg with zero setup or collection errors (`pyproject.toml:20`, `gate-logs/C4-verify.log:17`, `gate-logs/C4-verify.log:4663`). |
| C5 Causal adequacy | PASS | Bash fd 0 probes confirmed inheritance through a here-feed and nested `-c`, and replacement by `/dev/null`. In 106 paired classifier verdicts the patch preserved all prior classes, rejections, and reasons. The change addresses the missing stdin context at the nested assessment boundary (`src/nl_shell/gate/__init__.py:199`, `src/nl_shell/gate/rules.py:475`, `src/nl_shell/gate/rules.py:867`). |
| T1 Structure | PASS | Descriptor facts stay with the walker and recursive assessment shares the existing work allowances. The pinned walker reported seven work units and the gate debited seven (`src/nl_shell/gate/__init__.py:205`, `src/nl_shell/gate/parse.py:235`, `tests/test_gate_bash_stdin.py:202`). |
| T2 Shape | NEEDS-HUMAN | Sign off on the threat model’s evidence boundary. Unproven stdin can leave elevation at confirmation, and a descriptor self-copy can cause a conservative refusal. The affected-path check confirmed the threat-model update alongside the spec and architecture edits (`.oss-scanner/threat_model.md:283`, `.oss-scanner/threat_model.md:293`, `docs/design/specs/policy-gate/v1.md:214`, `docs/design/architecture/08-crosscutting-concepts.md:70`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen full suite passed 7,117 tests with two skips. The local gate tests passed 5,621 with one skip. The local full-suite run hit 52 socket permission failures, and all 52 repeated on the unpatched base (`gate-logs/T3-suite.log:120`, `tests/test_reader.py:291`, `tests/test_teacher_client.py:219`, `tests/test_teacher_endpoint.py:526`). |
| T4 Contribution | N/A | The contribution audit runs at publish because the PR description is drafted after Check. The separately configured host documentation checks passed on rerun (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:20`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the `systemd-run` stdin rules on the Ubuntu 26.04 reference host. The service-manager bus was unavailable in the review sandbox, so the wrapper verdicts rest on classifier tests without a live transient service (`targets/ubuntu-26.04/commands.toml:185`, `tests/test_gate_bash_stdin.py:267`, `tests/test_gate_bash_stdin.py:333`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the added hard refusal is fit to ship with the documented proof limits. It closes the tested nested-feed path for both origins and still allows privileged confirmation where the gate cannot establish inheritance (`brief.md:26`, `.oss-scanner/threat_model.md:293`, `docs/design/specs/policy-gate/v1.md:548`). |

## Review evidence

- Prior art was checked by affected file path against `main` and the folded base, including both Bash gate test files. The relevant merged work includes the literal-stdin change and outer-cwd precedent. The three overlapping open PRs are the planned stack and their integration probes passed on the folded base. The sole closed-unmerged PR touched only the linked-issue workflow. [#294](https://github.com/getwyrd/nl-shell/pull/294), [outer-cwd precedent](https://github.com/getwyrd/nl-shell/commit/faf4a6d72), [#313](https://github.com/getwyrd/nl-shell/pull/313), [#314](https://github.com/getwyrd/nl-shell/pull/314), [#315](https://github.com/getwyrd/nl-shell/pull/315), [#227](https://github.com/getwyrd/nl-shell/pull/227).
- Harmless Bash 5.3 probes observed the feed on fd 0 through a here-string, a quoted here-document, a descriptor self-copy, and a nested `-c`. An explicit `/dev/null` replacement reached the child. GNU `find -exec` and `xargs -a FILE` passed the descriptor through. `find -ok`, `find -okdir`, and `xargs -a -` gave the child `/dev/null`.
- To verify the outstanding service-manager behavior, run the commands below from a logged-in user session on the Ubuntu 26.04 reference VM. The first should exit zero and the second should report that `grep` exited with status 1. Repeat the first with `--pty` and `--pty-late` in place of `--pipe`, and with `--scope` in place of `--wait --collect --pipe`. Check whether the marker reaches the child in each mode.

  ```bash
  timeout 10s systemd-run --user --wait --collect --pipe /usr/bin/grep -qx pdca <<< pdca
  timeout 10s systemd-run --user --wait --collect /usr/bin/grep -qx pdca <<< pdca
  ```

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 305, iteration 3

**Result:** I could not refute the fix or the red→green evidence. Two residual behaviours need a human decision. There is also one small documentation inaccuracy.

## Findings

- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:655`: **a word that is only data can switch the new rejection off.** Under `L <<< '…'`, typed `flock f sudo ls` is rejected with `forbidden stdin feed`. `flock /bin/sh sudo ls`, `flock bash sudo ls` and `strace -o sh sudo ls` are not (`privileged`, `rejected=False`). In real bash 5.3 a `readlink /proc/self/fd/0` probe in place of `sudo ls` shows that `flock /bin/sh` passes the script's pipe on, so the command does receive the feed.
  - Proposals for these inputs are still rejected, but for another reason, as before the patch. The gap therefore affects typed input. It is not a regression, and the direct form `flock bash sudo ls <<< y` is still rejected.
  - The spec states the rule at `docs/design/specs/policy-gate/v1.md:249`. The threat model's list (`.oss-scanner/threat_model.md:298-306`) only mentions words beside *code the gate does not read*, and here `bash` is a lock file name, not code. That list does say it is incomplete.
  - Decision: accept this gap, or treat such a word as unproven only when it can really be the program that starts the rest.
- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:627`: **scripts that only mention `sudo` are now hard-rejected for typed input.** `L <<< '[ -x /usr/bin/sudo ] && true'`, `L <<< 'which sudo'`, `L <<< 'man sudo'` and `L <<< 'apt install sudo'` go from `privileged`, not rejected, to `rejected=True` with `forbidden stdin feed`. None of them feeds an elevating command.
  - This is conservative and matches the direct forms (`which sudo <<< y` was already rejected). The threat model documents it with `echo sudo`.
  - The cost is new: the user could confirm these scripts before and now cannot. Decide whether that is acceptable for typed input.
- `docs/design/specs/policy-gate/v1.md:238` (minor, not blocking): the text says the feed does not count for `systemd-run` "without `--pipe`, `--pty`, `--pty-late` or `--scope`". It does not cover options the gate cannot read. systemd 259 accepts the abbreviation `--pip`, but typed `L <<< 'systemd-run --pip sudo ls'` and `L <<< 'systemd-run $o sudo ls'` get no feed rejection, because `rules.py:908` treats a missing recognised option as `/dev/null`. The spec states this limit for `xargs` only. One sentence would fix it.

## Attempted and not refuted

- **Red→green.** I re-ran the bundle test in my own environment with bashwalker 0.2.1. The base gives 86 failed and 231 passed, and the patched tree gives 317 passed. This matches `gate-logs/C4-verify.log`. The tests call the public `classify`, not a copy.
- **"May only raise a verdict".** I compared base and patched output for 19,707 generated commands in both origins: wrappers, nested wrappers, both launcher nestings, and `bash -c '… "$x"' <<< y`. No class dropped, no reason or rejection was lost, and the only new reason was `forbidden stdin feed`.
- **Test strength.** Of 16 single-line mutations of the new logic in `rules.py`, 12 were killed. The other 4 passed the bundle test. I replayed three of them over the same corpus and saw no difference in output. I did not replay the fourth, which drops the `terminal` check at `rules.py:783`.
- **Inheritance in real bash.** `find -exec`, `xargs -a f`, `$(…)`, `<(…)`, `nohup`, `setsid`, `timeout` and `env -S` pass the feed on. `xargs`, `find -ok` and `cmd &` give `/dev/null`. The patch agrees on each. It also rejects `sudo ls <&0 &`, and bash does pass the feed there.
- **Unusual redirects.** `<&0 0>/tmp/f`, `<&0 {x}<&0-`, `<&0 <>/tmp/f` and `</dev/null sudo ls <&0` do not gain the feed reason.
- **Launcher exception.** The root `-c` launcher with a feed stays `destructive` and not rejected, as the brief requires.

## Not verified

- I did not re-run the full suite (T3) or the host docs checks. I relied on their gate results.
- I did not run `systemd-run` with a service. Its `/dev/null` and `--pipe` behaviour is taken from the patch's documentation.
- My scripts left ignored `__pycache__` directories under `$PDCA_TARGET/src/nl_shell`. No tracked file changed.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched — model-proposed command text, including nested scripts, stdin feeds, redirects, and wrapper arguments. A text-only attacker can steer that text through material read by the model. The same classification paths handle trusted typed commands.

- No security findings in this diff. I checked how the gate carries an established feed into nested text, handles descriptor 0 copies and replacement, and passes the feed through reviewed wrappers before applying the §5 rejection. I also checked the partial `bash -c` path and the shared assessment budgets. See `src/nl_shell/gate/__init__.py:199`, `src/nl_shell/gate/rules.py:475`, `src/nl_shell/gate/rules.py:759`, `src/nl_shell/gate/rules.py:867`, and `src/nl_shell/gate/rules.py:1199`.
- The classifier tests cover both proposal and typed origins, including feeds that reach elevation, wrappers and redirects that replace stdin, and direct feeds whose existing rejection must survive. See `tests/test_gate_bash_stdin.py:277`, `tests/test_gate_bash_stdin.py:303`, `tests/test_gate_bash_stdin.py:337`, and `tests/test_gate_bash_stdin.py:388`. Frozen C4 evidence records 317 passes with the fix and 86 failures when the fix is reverted. Frozen T3 records 7,117 passes and 2 skips.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T2 Shape — Sign off on the threat model’s evidence boundary. Unproven stdin can leave elevation at confirmation, and a descriptor self-copy can cause a conservative refusal. The affected-path check confirmed the threat-model update alongside the spec and architecture edits (`.oss-scanner/threat_model.md:283`, `.oss-scanner/threat_model.md:293`, `docs/design/specs/policy-gate/v1.md:214`, `docs/design/architecture/08-crosscutting-concepts.md:70`, `gate-logs/T2-threat-model.log:10`).
- [ ] T5 Judgment — Confirm the `systemd-run` stdin rules on the Ubuntu 26.04 reference host. The service-manager bus was unavailable in the review sandbox, so the wrapper verdicts rest on classifier tests without a live transient service (`targets/ubuntu-26.04/commands.toml:185`, `tests/test_gate_bash_stdin.py:267`, `tests/test_gate_bash_stdin.py:333`).
- [ ] Validation — fitness-to-purpose — Decide whether the added hard refusal is fit to ship with the documented proof limits. It closes the tested nested-feed path for both origins and still allows privileged confirmation where the gate cannot establish inheritance (`brief.md:26`, `.oss-scanner/threat_model.md:293`, `docs/design/specs/policy-gate/v1.md:548`).
- [ ] `src/nl_shell/gate/rules.py:655`: **a word that is only data can switch the new rejection off.** Under `L <<< '…'`, typed `flock f sudo ls` is rejected with `forbidden stdin feed`. `flock /bin/sh sudo ls`, `flock bash sudo ls` and `strace -o sh sudo ls` are not (`privileged`, `rejected=False`). In real bash 5.3 a `readlink /proc/self/fd/0` probe in place of `sudo ls` shows that `flock /bin/sh` passes the script's pipe on, so the command does receive the feed.
- [ ] `src/nl_shell/gate/rules.py:627`: **scripts that only mention `sudo` are now hard-rejected for typed input.** `L <<< '[ -x /usr/bin/sudo ] && true'`, `L <<< 'which sudo'`, `L <<< 'man sudo'` and `L <<< 'apt install sudo'` go from `privileged`, not rejected, to `rejected=True` with `forbidden stdin feed`. None of them feeds an elevating command.
- [ ] Limit the inheritance guarantee to invocations with a proven inherited fd 0. `brief.md:9,12` says every statement that does not replace fd 0 inherits the feed, but `brief.md:45,52` excludes unresolved cases, and `.oss-scanner/threat_model.md:219-222` says changes to the shell's own stdin can make other invocations `unknown`. The tracker asks to carry the established feed while honoring replacements (`notes.json:1`). State which walker facts qualify, including how the required fd 0 self-copy differs from an unresolved copy inside a redirected group.
- [ ] Make verdict preservation part of the pass criteria. `brief.md:10` checks two reasons on the new rejections and only class and rejection status on most controls, while `brief.md:12` promises to preserve every existing reason and rejection. This matters for operand-free `su`. Its terminal path contributes `opens a shell`, while the nonterminal path takes `code()` (`targets/ubuntu-26.04/commands.toml:120-132`, `src/nl_shell/gate/rules.py:448-456,594-598`). Require baseline reasons to survive on the affected cases and explicitly include the existing rejections listed at `brief.md:50`.
- [ ] Specify the narrow change to `-c` launcher eligibility and require the matching §4.1 revision. `brief.md:38-40` requires an already-reviewed inner `-c` launcher to stay readable with inherited stdin, yet `brief.md:18` allows a §5-only spec edit. §4.1 still specifies ordinary stdin (`docs/design/specs/policy-gate/v1.md:156-163`), and the eligibility check uses `terminal` (`src/nl_shell/gate/rules.py:765-773`). Document the inherited-stdin exception in §4.1 and bound it to the nested context so the plan leaves no ambiguity about widening standalone launcher recognition.
- [ ] Separate the acceptance cases required on the resolved base from the integration cases that depend on the fold. `main`, `origin/main`, and the target HEAD all resolve to `931247c`. `brief.md:11,14-15` declares no build-on dependency but relies on #295 landing first and conditionally requires behavior from #298 and #301. The bundle has no dependency-state record to confirm those placements. The claim that #295 leaves the red result intact also needs verification on the folded head, since launcher recognition matches the environment prefix exactly (`src/nl_shell/gate/rules.py:558-567`). Tie each conditional case to the actual presence of its prerequisite change and specify the required result when a conflict has yet to land.
- [ ] Identify `bashwalker-work-count` in the external dependencies at `brief.md:20`. The target pins `bashwalker==0.2.1` and `tree-sitter-bash==0.25.1` (`pyproject.toml:17-22`), and the gate already accounts for `walked.work` (`src/nl_shell/gate/parse.py:221-232`). Name the existing pinned dependency if that is what the entry refers to, or give the separate prerequisite a resolvable identifier.
- [ ] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] T5 Judgment — Confirm scope and prior art before sign-off — the #301 pipe and expanding-feed variants also newly reject typed input, and the one-commit target cannot corroborate the brief’s affected-path search of merged and closed/rejected work (`tests/test_gate_bash_stdin.py:282`, `brief.md:23`, `brief.md:66`).
- [ ] **An unreadable command word in a fed script still escapes the §5 rejection.** Typed `L <<< '$x ls'` is `privileged` but not rejected, while direct `$x ls <<< y` is rejected with `forbidden stdin feed`. Spec §5 (`docs/design/specs/policy-gate/v1.md:488-489`) covers "a possibly elevating unreadable command". In real bash, a nonliteral command word in such a script does read the feed. The walker reports `unknown` there, so `_stdin` (`src/nl_shell/gate/rules.py:463-484`) adds nothing. The brief deliberately excludes this ("Every other `unknown` is unproven and gains nothing"), so the builder followed instructions. Decide whether to accept it as a documented residual gap or open a follow-up issue.
- [ ] external dependency: permission to edit the docs — the required updates to policy-gate v1 §4.1/§5, architecture §8.3 and `.oss-scanner/threat_model.md` are NOT in `patch.diff`
- [ ] T5 Judgment — Confirm the recorded path-based prior-art search still covers the folded base before relying on its merged and closed-unmerged results. The review copy contains one base commit and no remote history (`brief.md:23`).

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Plan
- Iteration delta (if iterating): The refusal works where the gate can prove that `sudo` inherits the script's feed (gates green, no verdict lowered). Rejected because the boundary the brief draws around it is not acceptable. The next brief must decide these four points; a rebuild from the current brief would repeat them. `L` is the reviewed clean launcher. 1. Elevation whose stdin is unproven. `L <<< 'exec 2>/dev/null; sudo ls'` is only confirmed, for proposals too, and so is typed `L <<< '$x ls'`, although bash passes the feed on. The brief excludes these ("Every other `unknown` is unproven and gains nothing"). Decide which of them must be refused, and how. Note the conflict: the walker also reports `unknown` for `sudo ls &` and `{ sudo ls; } </dev/null`, which the brief says must not gain the refusal, and the brief forbids re-lexing or changing the pinned walker. So either the walker must publish more, or some false positives must be accepted. 2. Scripts that only mention `sudo`. Typed `L <<< 'which sudo'`, `man sudo`, `apt install sudo` and `echo sudo` could be confirmed before and are now refused (`src/nl_shell/gate/rules.py:627`). Decide when a name is only data to a command and must not trigger the inherited-feed refusal. Add these to the acceptance cases. The direct forms (`which sudo <<< y`) are already refused today. 3. A data word that switches the refusal off. Typed `L <<< 'flock f sudo ls'` is refused but `flock bash sudo ls`, `flock /bin/sh sudo ls` and `strace -o sh sudo ls` are not, although bash passes the feed on (`rules.py:655`, spec v1.md:249). Decide when such a word can really be the program that starts the rest, without refusing `setsid xargs sudo ls`, where the command gets `/dev/null`. 4. Which feeds count for partly readable `bash -c TEXT`. The patch also refuses pipes and expanding feeds (`echo y | bash -c 'sudo ls $x'`), while the brief's scope says "here-feed" and ADR-0015 point 5 names pipes. State explicitly whether they are in scope. Also settle in the spec text: `systemd-run --pip` (an accepted abbreviation of `--pipe`) passes the feed on, but the gate does not recognise it and v1.md:240 does not say so. Checked at sign-off on Ubuntu 26.04.1, systemd 259: `systemd-run` passes the feed with `--pipe` and `--scope`, and with `--pty` and `--pty-late` when the feed is delayed; it does not by default.
- By / date: Eduard Ralph / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
