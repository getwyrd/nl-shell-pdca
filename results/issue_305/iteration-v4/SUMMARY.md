# Result — issue 305 / gate-inherit-stdin-feed-in-nested-script

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: When the gate reads a script that a shell gets on its stdin, the commands in that script inherit the same feed, but the nested walk starts afresh and does not know about it. The §5 rejection of a feed into an elevating command therefore never fires: `L <<< 'sudo ls'` is `privileged` but not rejected, while `sudo ls <<< x` is rejected with `FEED`. The same happens for a feed into `bash -c TEXT` when decision B′ reads the text. This is a missed hard rejection, not a regression. [Issue #305](https://github.com/getwyrd/nl-shell/issues/305).
- Success criterion: New cases in `tests/test_gate_bash_stdin.py`, through the public `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`, pass for both the `typed` and `proposal` origin. Every input under "Must be refused" gives `privileged`, `rejected=True`, with `FEED` and `requests elevation` among its reasons (for the two end-of-options cases, `FEED` and `OPAQUE`). Every input under "Must not gain the refusal" has no `FEED` reason and keeps the class and rejection it has on the base. Every input under "Already refused" stays so. On all of them, every reason the input has on the base is still present.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Apply the invariant to scripts read from a here-string or here-document by `L`, to further `-c` strings and stdin scripts inside them, to the split strings and forwarding scripts read there, and to a feed into `bash -c TEXT` whose complete text decision B′ reads. For the last one, a pipe and an expanding here-string or here-document count as well as a literal one, and the end-of-options cutoff of B′ does not hold the feed refusal back. Update in the same patch: policy-gate v1 §4.1 and §5, the matching paragraphs of `.oss-scanner/threat_model.md`, and architecture §8.3 (`docs/design/architecture/08-crosscutting-concepts.md:70`), as `AGENTS.md` (Docs currency) requires. / out of scope: what the direct form of a command does today, including `sudo ls &`, `which sudo <<< y` and `L -c 'sudo ls' <<< x` in the root input; which scripts count as stream-preserving (#306); reading any text the gate does not read today; the expanding-text form of B′ (`bash -c "sudo ls $x" <<< y`), where only completed options count; changing or re-implementing the pinned walker; ADR edits; the wider test backlog (#304).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (256 of 521 failed), green with it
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

Review #305, which makes the Ubuntu policy gate refuse inherited stdin feeds to elevating commands in scripts it can read.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Complete the prior-art search for `src/nl_shell/gate/parse.py` and architecture §8.3 so a previously rejected redirect or parser approach can inform sign-off. The brief records path-based merged and closed-work results for six of the eight changed files, and the supplied target has only the folded base commit (brief.md:24). |
| C2 Reproduction (red pre-fix) | PASS | Both origins failed the plain nested case on the reverted base. The typed trace shows `privileged` with `rejected=False` at the refusal assertion (tests/test_gate_bash_stdin.py:339, gate-logs/C4-verify.log:139, gate-logs/C4-verify.log:22768). |
| C3 Change | NEEDS-HUMAN | Decide whether to accept the extra refusal for ordinary relative files named `stdin` or `0` because those names can also resolve to descriptor paths. Bash opened the ordinary file for `./stdin` in the local check, while the gate excludes the name from its redirect proof (brief.md:40, src/nl_shell/gate/parse.py:162, docs/design/specs/policy-gate/v1.md:228). |
| C4 Verification (red→green) | PASS | The frozen run of the same bundle test file recorded 256 test failures on the reverted production tree and 521 passes with the fix, with zero setup or collection errors. Local collection stopped at the missing `bashwalker` import (gate-logs/C4-verify.log:19, gate-logs/C4-verify.log:22946). |
| C5 Causal adequacy | PASS | The gate carries the shell’s inherited feed separately from its local stdin classification, so uncertain stdin reaches the §5 refusal while the original shell-recognition rules still apply. The feed check also runs before the B′ cutoff (src/nl_shell/gate/rules.py:493, src/nl_shell/gate/rules.py:975, src/nl_shell/gate/rules.py:885). |
| T1 Structure | PASS | The reviewed exceptions are declared in the target policy, and the decoder checks their schema and wrapper option references before use (targets/ubuntu-26.04/commands.toml:34, src/nl_shell/gate/rules.py:235, src/nl_shell/gate/rules.py:329). |
| T2 Shape | PASS | The changed security paths have a matching threat-model update covering the rejection boundary and residual risks. The local changed-path check matched the scanner log (gate-logs/T2-threat-model.log:10, .oss-scanner/threat_model.md:283). |
| T3 Runtime | PASS | The frozen full suite recorded 7,321 passed and 2 skipped. The suite includes an unconditional installed-version check for the pinned walker and grammars (gate-logs/T3-suite.log:123, tests/test_bashwalker_pin.py:10). |
| T4 Contribution | N/A | Contribution metadata is drafted after Check and audited at publish. The separate host docs gate passed, and the six checker tests, links, ADR index, and immutability check also passed locally (gate-logs/T4-contribution.log:10, gate-logs/host-docs.log:20). |
| T5 Judgment | NEEDS-HUMAN [impl] | Assert preservation of the folded-base reasons for the same command and origin. The test for ordinary nested scripts compares a different root input, and several groups check only selected reasons or the absence of the feed reason. The green suite can therefore miss a reason removed from the original verdict (brief.md:11, tests/test_gate_bash_stdin.py:339, tests/test_gate_bash_stdin.py:362, tests/test_gate_bash_stdin.py:509). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Accept the revised privilege boundary for typed input and proposals, including the documented residual trust in program names and the false positives that now prevent confirmation (.oss-scanner/threat_model.md:283, docs/design/specs/policy-gate/v1.md:275). |

The supplied patch matched the target on folded base `4786094`. Bash 5.3.9 exposed the inherited feed as a pipe and the command-local relative redirect as the ordinary file. GNU findutils 4.10.0 showed `/dev/null` for the tested `xargs` and `find -ok` children. These checks used `readlink /proc/self/fd/0` as the child.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 305

**Result: refuted on one confirmed leak, with two smaller gaps.** I rebuilt the pinned toolchain in the scratch directory (bashwalker 0.2.1, tree-sitter 0.27.0, tree-sitter-bash 0.25.1). In the findings, `L` is the reviewed launcher and `FEED` is `forbidden stdin feed`.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:1325`: **the feed reaches `sudo` after a `find … {} +` action, and the gate does not refuse it.**
  - Failing cases, all `privileged`, `rejected=False`, no `FEED`, origin `typed`:
    - `L <<< 'x=1; find . -exec echo {} + -exec sudo ls \;'`
    - `L <<< '(find . -exec echo {} + -exec sudo ls \;)'`
    - `L <<< 'if true; then find . -type f -exec grep -l x {} + -exec sudo ls {} \; ; fi'`
  - The same `find` as a plain statement is refused, so the verdict depends only on the surrounding syntax.
  - Cause: `{} +` ends an action only when `self.in_full` is true, which it is not inside a compound command or after an assignment. The first action then swallows `+ -exec sudo ls`. Its command is `echo`, so rule 4 takes the real `sudo` for data. `placed` starts from `self.shown` and stays true, and `{}` passes `_fixed`, so neither guard fires.
  - Any data name triggers it (`echo`, `which`, `printf`, `ls`, `grep`), and so do `xargs` and `systemd-run` as the first command.
  - Ground truth on Ubuntu 26.04.1, bash 5.3.9, GNU find 4.10.0: with `readlink /proc/self/fd/0` in place of `sudo ls`, the first two shapes print the here-string's `pipe:[…]`.
  - A fuzz run with a harmless stand-in for `sudo` found 92 leaks in 9,843 scripts, all containing this construct. A second run without it found none in 11,443.
  - Likely repair: accept `{} +` as the terminator when `self.shown` holds too, or treat an action with an undecided `+` as not placed. Pin the compound forms; the new tests only use `\;` between actions.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:769`: **a loader variable set through a systemd property is missed.**
  - `L <<< 'systemd-run --pipe -p Environment=LD_PRELOAD=/x which sudo'` is not refused. The equivalent `-E LD_PRELOAD=/x` is refused, and pinned at `tests/test_gate_bash_stdin.py:408`.
  - Also not refused: `--property=Environment=LD_PRELOAD=/x`, `-p EnvironmentFile=/tmp/e`, `run0 --property=Environment=LD_PRELOAD=/x which sudo`, and `systemd-run --pipe -p "Environment=LD_PRELOAD=/x" xargs sudo ls`.
  - This contradicts the new spec text at `docs/design/specs/policy-gate/v1.md:267`: behind a wrapper that sets `PATH` or a loader variable for its command, neither rule 2 nor rule 4 holds. Only the `assignment`, `child-variable` and `environment-file` effects are checked, and `-p`/`--property` has no effect in the rows.
  - Same gap for another machine or root: `systemd-run --pipe -M c which sudo`, `systemd-run --pipe --root-directory=/x which sudo` and `run0 --machine=c which sudo` are not refused, although the spec withdraws both rules for `machinectl shell` for that reason (`v1.md:270`).
  - The gate verdicts were run. The systemd side was not: this session blocked `systemd-run`, so it rests on the documented meaning of these options.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/parse.py:172`: **rule 1 accepts relative names that can be the feed (minor).**
  - `L <<< 'sudo ls 2<&0 <stderr'` is not refused. With the working directory at `/dev`, `stderr` is descriptor 2, which `2<&0` has just made a copy of the feed. In real bash, `cd /dev; readlink /proc/self/fd/0 2<&0 <stderr` prints the here-string's pipe.
  - The code and `v1.md:233` already exclude relative `stdin` and `0` because the directory can be `/dev` or `/dev/fd`. `stderr`, `stdout`, `1` and `2` need the same treatment. This needs the session to be in `/dev` already: a `cd /dev` in the script is rejected for another reason.

## Attempted and not refuted

- **Red→green evidence.** Reproduced: 521 passed with the fix; 256 failed and 265 passed on the base with the new test file, matching `gate-logs/C4-verify.log`. The tests call the public `gate.classify`, not a copy. T3 (7,321 passed) was read from its log, not re-run. Both gates are genuine; they miss the first finding because no test puts `{} +` in a compound command.
- **"Learning about the feed only raises a verdict."** 15,000 generated commands compared with the base, both origins: no lower class, no lost reason, no lost rejection. Root inputs without `bash -c` were unchanged.
- **Name lookup.** `for PATH in …`, `${PATH:=…}`, `$'\x50ATH'`, `set -a` with a `for` loop over `LD_PRELOAD`, `read`/`printf -v`/`declare` on `BASH_CMDS[which]`, and `exec -a which sudo ls` are all refused.
- **Hidden arguments and wrappers.** Escaped blanks, `$` and `{}` words, interposed redirects, `xargs -oa f`, `env -S 'xargs -a f' sudo ls` and `setsid xargs -a f sudo ls` gave no further leak.
- **B′ feeds.** Pipes, `0<<<y`, `<<< y <&0`, and feeds into `{ …; }` or `( … )` around `bash -c 'sudo ls $x'` are refused.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched — model-proposed command text and argv, nested shell text and stdin feeds, file and directory names used in redirects or wrapper options, and environment and shell state that affect command lookup.

- NEEDS-HUMAN [impl] — **High** `src/nl_shell/gate/rules.py:766` and `targets/ubuntu-26.04/commands.toml:203`. Whoever steers a proposal can supply service settings through `systemd-run --property`. The new stdin proof clears trust in the child’s program name for loader settings passed through `--setenv`, while `--property` has no corresponding effect. A service `Environment` property can change what code the child loads. In a mode that forwards stdin, the gate can still use the child’s name to clear the inherited feed, losing the §5 hard refusal. Add a classifier-only parity test beside `tests/test_gate_bash_stdin.py:408` that supplies the same inert loader setting through a service property and expects `forbidden stdin feed` for both origins.

Checked redirect order, unknown stdin, pipes and here-feeds, nested launchers, forwarding and split strings, and wrapper argv boundaries. The frozen C4 log records 521 tests passing with the fix and 256 failures with it reverted. The frozen T3 log records 7,321 passed and 2 skipped. The finding is based on the policy and code paths in the reviewed source.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Complete the prior-art search for `src/nl_shell/gate/parse.py` and architecture §8.3 so a previously rejected redirect or parser approach can inform sign-off. The brief records path-based merged and closed-work results for six of the eight changed files, and the supplied target has only the folded base commit (brief.md:24).
- [ ] C3 Change — Decide whether to accept the extra refusal for ordinary relative files named `stdin` or `0` because those names can also resolve to descriptor paths. Bash opened the ordinary file for `./stdin` in the local check, while the gate excludes the name from its redirect proof (brief.md:40, src/nl_shell/gate/parse.py:162, docs/design/specs/policy-gate/v1.md:228).
- [ ] T5 Judgment — Assert preservation of the folded-base reasons for the same command and origin. The test for ordinary nested scripts compares a different root input, and several groups check only selected reasons or the absence of the feed reason. The green suite can therefore miss a reason removed from the original verdict (brief.md:11, tests/test_gate_bash_stdin.py:339, tests/test_gate_bash_stdin.py:362, tests/test_gate_bash_stdin.py:509).
- [ ] Validation — fitness-to-purpose — Accept the revised privilege boundary for typed input and proposals, including the documented residual trust in program names and the false positives that now prevent confirmation (.oss-scanner/threat_model.md:283, docs/design/specs/policy-gate/v1.md:275).
- [ ] `src/nl_shell/gate/rules.py:1325`: **the feed reaches `sudo` after a `find … {} +` action, and the gate does not refuse it.**
- [ ] `src/nl_shell/gate/rules.py:769`: **a loader variable set through a systemd property is missed.**
- [ ] `src/nl_shell/gate/parse.py:172`: **rule 1 accepts relative names that can be the feed (minor).**
- [ ] **High** `src/nl_shell/gate/rules.py:766` and `targets/ubuntu-26.04/commands.toml:203`. Whoever steers a proposal can supply service settings through `systemd-run --property`. The new stdin proof clears trust in the child’s program name for loader settings passed through `--setenv`, while `--property` has no corresponding effect. A service `Environment` property can change what code the child loads. In a mode that forwards stdin, the gate can still use the child’s name to clear the inherited feed, losing the §5 hard refusal. Add a classifier-only parity test beside `tests/test_gate_bash_stdin.py:408` that supplies the same inert loader setting through a service property and expects `forbidden stdin feed` for both origins.
- [ ] `brief.md:10,19` treats B′ as another instance of the tracker defect. `notes.json:1` describes “the first command of a proven literal stdin script” and a nested `_assess` that starts with terminal stdin. That diagnosis fits `src/nl_shell/gate/__init__.py:197-213,252-262`. B′ runs separately on the outer input (`src/nl_shell/gate/__init__.py:268-285`), explicitly discards the feed (`src/nl_shell/gate/rules.py:742-743`), and is specified to do so (`docs/design/specs/policy-gate/v1.md:302-305`). Give the B′ policy change its own tracker scope or remove it from this fix.
- [ ] The invariant and the acceptance cases give opposite answers about `systemd-run sudo ls` inside the stdin script. `brief.md:13` requires refusal of any elevating command that receives the feed, while `brief.md:102-104` requires no `FEED` for this case. `systemd-run` itself has a `privileged` floor and receives the feed before it starts a child, but its target row has no `feed` flag (`targets/ubuntu-26.04/commands.toml:185-194`). The existing refusal checks that flag (`src/nl_shell/gate/rules.py:821-825`). State which recipients trigger §5 and pin the wrapper’s own verdict separately from its child’s stdin.
- [ ] The proposed B′ tests leave a decision open. `brief.md:19,85-86` covers expanding here-documents in scope but exercises only a pipe and here-strings. It also gives no expected result for a complete literal `TEXT` that hits B′’s end-of-options cutoff. The cutoff suppresses ordinary verdict additions, including `FEED` (`src/nl_shell/gate/rules.py:571-573,745-762,824-825`), and the base pins `sudo -- -S $x` to the opaque floor without a feed (`tests/test_gate_partial_evidence.py:357,381-382`). If B′ stays, pin an expanding here-document and say whether the existing cutoff still governs feed evidence.
- [ ] `brief.md:38,49-52,103,131` treats a wrapper-shaped word behind an unclassified command as proof of the child’s stdin, then acknowledges that the word can be a filename in `flock xargs sudo ls` and leaves that case unpinned. The base scans recognizable words for independent raises and has no proof that an unclassified command runs the argv suffix (`src/nl_shell/gate/rules.py:585-616,671-679`). The `setsid` exceptions require a separate wrapper-recognition decision. Require a reviewed command boundary for those exceptions or defer them, and pin the admitted ambiguous case if this behavior is retained.
- [ ] The review request names #301, while `brief.md:1,15` and `notes.json:1` identify #305 as the work and #301 as a prerequisite. Reconcile the issue label before handoff. `getwyrd/nl-shell @ main` resolves, `dependency-state.json:2-15` records all three prerequisites as `COMPLETE`, and the resolved HEAD `4786094` contains #298, #300 and #301. Use that folded base for the acceptance run, since `origin/main` resolves to `fb482a4`.
- [ ] The name-as-data exemption drops a constraint from the tracker’s #294 predecessor. `brief.md:53-61,105-108` uses `L` clearing inherited functions to trust bare program names, including behind `env`. The resolved spec says “A cleared environment gives no guarantee about default PATH lookup” (`docs/design/specs/policy-gate/v1.md:208-214`), and the `env` row explicitly recognizes options that change the child environment (`targets/ubuntu-26.04/commands.toml:233-249`). Require a reviewed command identity and a child environment that preserves it before suppressing `FEED`, or narrow the exemptions to identities the gate can establish.
- [ ] T5 Judgment — Confirm scope and prior art before sign-off — the #301 pipe and expanding-feed variants also newly reject typed input, and the one-commit target cannot corroborate the brief’s affected-path search of merged and closed/rejected work (`tests/test_gate_bash_stdin.py:282`, `brief.md:23`, `brief.md:66`).
- [ ] **An unreadable command word in a fed script still escapes the §5 rejection.** Typed `L <<< '$x ls'` is `privileged` but not rejected, while direct `$x ls <<< y` is rejected with `forbidden stdin feed`. Spec §5 (`docs/design/specs/policy-gate/v1.md:488-489`) covers "a possibly elevating unreadable command". In real bash, a nonliteral command word in such a script does read the feed. The walker reports `unknown` there, so `_stdin` (`src/nl_shell/gate/rules.py:463-484`) adds nothing. The brief deliberately excludes this ("Every other `unknown` is unproven and gains nothing"), so the builder followed instructions. Decide whether to accept it as a documented residual gap or open a follow-up issue.
- [ ] external dependency: permission to edit the docs — the required updates to policy-gate v1 §4.1/§5, architecture §8.3 and `.oss-scanner/threat_model.md` are NOT in `patch.diff`
- [ ] Limit the inheritance guarantee to invocations with a proven inherited fd 0. `brief.md:9,12` says every statement that does not replace fd 0 inherits the feed, but `brief.md:45,52` excludes unresolved cases, and `.oss-scanner/threat_model.md:219-222` says changes to the shell's own stdin can make other invocations `unknown`. The tracker asks to carry the established feed while honoring replacements (`notes.json:1`). State which walker facts qualify, including how the required fd 0 self-copy differs from an unresolved copy inside a redirected group.
- [ ] Make verdict preservation part of the pass criteria. `brief.md:10` checks two reasons on the new rejections and only class and rejection status on most controls, while `brief.md:12` promises to preserve every existing reason and rejection. This matters for operand-free `su`. Its terminal path contributes `opens a shell`, while the nonterminal path takes `code()` (`targets/ubuntu-26.04/commands.toml:120-132`, `src/nl_shell/gate/rules.py:448-456,594-598`). Require baseline reasons to survive on the affected cases and explicitly include the existing rejections listed at `brief.md:50`.
- [ ] Specify the narrow change to `-c` launcher eligibility and require the matching §4.1 revision. `brief.md:38-40` requires an already-reviewed inner `-c` launcher to stay readable with inherited stdin, yet `brief.md:18` allows a §5-only spec edit. §4.1 still specifies ordinary stdin (`docs/design/specs/policy-gate/v1.md:156-163`), and the eligibility check uses `terminal` (`src/nl_shell/gate/rules.py:765-773`). Document the inherited-stdin exception in §4.1 and bound it to the nested context so the plan leaves no ambiguity about widening standalone launcher recognition.
- [ ] Separate the acceptance cases required on the resolved base from the integration cases that depend on the fold. `main`, `origin/main`, and the target HEAD all resolve to `931247c`. `brief.md:11,14-15` declares no build-on dependency but relies on #295 landing first and conditionally requires behavior from #298 and #301. The bundle has no dependency-state record to confirm those placements. The claim that #295 leaves the red result intact also needs verification on the folded head, since launcher recognition matches the environment prefix exactly (`src/nl_shell/gate/rules.py:558-567`). Tie each conditional case to the actual presence of its prerequisite change and specify the required result when a conflict has yet to land.
- [ ] Identify `bashwalker-work-count` in the external dependencies at `brief.md:20`. The target pins `bashwalker==0.2.1` and `tree-sitter-bash==0.25.1` (`pyproject.toml:17-22`), and the gate already accounts for `walked.work` (`src/nl_shell/gate/parse.py:221-232`). Name the existing pinned dependency if that is what the entry refers to, or give the separate prerequisite a resolvable identifier.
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
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 3): rebuilding for the implementation-level findings — T5 Judgment — Assert preservation of the folded-base reasons for the same command and origin. The test for ordinary nested scripts compares a different root input, and several groups check only selected reasons or the absence of the feed reason. The green suite can therefore miss a reason removed from the original verdict (brief.md:11, tests/test_gate_bash_stdin.py:339, tests/test_gate_bash_stdin.py:362, tests/test_gate_bash_stdin.py:509).; `src/nl_shell/gate/rules.py:1325`: **the feed reaches `sudo` after a `find … {} +` action, and the gate does not refuse it.**; `src/nl_shell/gate/rules.py:769`: **a loader variable set through a systemd property is missed.**; `src/nl_shell/gate/parse.py:172`: **rule 1 accepts relative names that can be the feed (minor).**; **High** `src/nl_shell/gate/rules.py:766` and `targets/ubuntu-26.04/commands.toml:203`. Whoever steers a proposal can supply service settings through `systemd-run --property`. The new stdin proof clears trust in the child’s program name for loader settings passed through `--setenv`, while `--property` has no corresponding effect. A service `Environment` property can change what code the child loads. In a mode that forwards stdin, the gate can still use the child’s name to clear the inherited feed, losing the §5 hard refusal. Add a classifier-only parity test beside `tests/test_gate_bash_stdin.py:408` that supplies the same inert loader setting through a service property and expects `forbidden stdin feed` for both origins.. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
