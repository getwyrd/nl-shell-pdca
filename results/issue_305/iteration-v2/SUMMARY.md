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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (64 of 243 failed), green with it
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

Review of issue #305, which makes the Ubuntu policy gate reject established stdin feeds that reach elevating commands inside readable shell scripts.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines which invocations inherit fd 0, when replacement stdin takes precedence, and which baseline verdicts must survive for both origins (`brief.md:10`, `brief.md:32`, `brief.md:49`). |
| C2 Reproduction (red pre-fix) | PASS | With the production fix stashed, the classifier returned `privileged` without rejection for the inherited-feed reproducer in both origins (`tests/test_gate_bash_stdin.py:267`, `gate-logs/C4-verify.log:69`, `reviewer-red.log:579`, `reviewer-red.log:601`). |
| C3 Change | PASS | Compared 76 public classifier inputs from the added tests against the folded base. Every baseline reason, class floor and rejection survived, and the base probes confirmed that all three integration cases applied (`src/nl_shell/gate/__init__.py:199`, `tests/test_gate_bash_stdin.py:267`, `brief.md:63`). |
| C4 Verification (red→green) | PASS | Stashing only the production fix gave 64 failures and 179 passes. Restoring it gave 243 passes with the pinned parser and walker, matching the frozen gate (`gate-logs/C4-verify.log:15`, `gate-logs/C4-verify.log:2884`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep the inherited-feed rejection for actions that pass fd 0 through. GNU `find -ok` and `-okdir` give the child `/dev/null`, yet the patch newly rejects both in typed and proposal input for a feed the child never receives (`src/nl_shell/gate/rules.py:1218`, `docs/design/specs/policy-gate/v1.md:231`). |
| T1 Structure | PASS | Nested assessment retains the shared work limits. The pinned-version check and real walker-counter tests passed locally (`src/nl_shell/gate/parse.py:235`, `tests/test_bashwalker_pin.py:28`, `tests/test_gate_bash_command_string.py:288`). |
| T2 Shape | PASS | The path scan and independent diff check agree that the security-sensitive changes have matching threat-model, policy and architecture updates describing the new refusal boundary (`gate-logs/T2-threat-model.log:10`, `.oss-scanner/threat_model.md:283`, `docs/design/specs/policy-gate/v1.md:214`, `docs/design/architecture/08-crosscutting-concepts.md:70`). |
| T3 Runtime | PASS | The frozen full suite reports 7,043 passes and 2 skips. The local rerun passed the gate tests and hit socket permission errors in the reader and teacher tests after retrying dependency-related failures (`gate-logs/T3-suite.log:119`, `tests/test_reader.py:291`, `reviewer-transport.log:16`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and audited at publish. The separate host documentation checks passed both locally and in the frozen run (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:20`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the recorded path-based prior-art search still covers the folded base before relying on its merged and closed-unmerged results. The review copy contains one base commit and no remote history (`brief.md:23`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Sign off on which privileged inputs the gate should refuse, including whether the documented descriptor-0 self-copy false positives and unproven-inheritance gaps are acceptable for both origins (`brief.md:26`, `.oss-scanner/threat_model.md:283`, `docs/design/specs/policy-gate/v1.md:227`). |

Bash 5.3 reported a pipe for the clean launcher's inherited fd 0, including through a nested `-c`, and `/dev/null` after an explicit replacement. With GNU findutils 4.10.0, a harmless `readlink /proc/self/fd/0` child saw `/dev/null` under both confirmation actions and a pipe under `-exec`. The classifier checks used command text as data. For the two confirmation actions the base classified both origins as privileged without rejection, and the patch added `forbidden stdin feed`.

The local full run initially lacked `wcwidth`. Retrying with the cached wheel cleared the affected test failures, and the reader and teacher socket tests reproduced the sandbox's `Operation not permitted` error. Some suite fixtures used the system temporary directory because the run set pytest's base directory but left Python's default temporary directory in effect.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 305

**Outcome: the fix was not refuted.** The code meets the brief. One documentation claim is wrong, and one new false positive goes unmentioned. Both are P3.

## Findings

- NEEDS-HUMAN [impl] — **The threat model's residual-gap list leaves out ordinary cases** (`.oss-scanner/threat_model.md:291-296`). It says the gap "concerns" a function body, a nonliteral command word, a group with its own redirect, `0<&0-`, and words beside unread code. That reads as a complete list, but these scripts under `L <<< '…'` also get no `forbidden stdin feed`. In real bash the elevated command does get the script feed (checked by putting a `readlink /proc/$$/fd/0` probe in place of `sudo`):
  - `exec 2>/dev/null; sudo ls`: `privileged`, not rejected for either origin. A redirect of another descriptor in an earlier statement is enough to avoid the new rejection.
  - `sudo ls | cat &`: `privileged`, not rejected for either origin. Bash gives `/dev/null` to a simple background command, but not to the first command of a background pipeline.
  - `sudo ls </dev/stdin`: `privileged`, not rejected for either origin. The direct `sudo ls <<< x </dev/stdin` is not rejected either.
  - `eval true; sudo ls`: not rejected when typed. The list covers only `eval sudo ls`.

  The gate's behaviour here follows the brief, which says any other `unknown` gains nothing, so no code change is needed. The fix is to add these cases or word the list as examples, as `docs/design/specs/policy-gate/v1.md:224` does with "such as". It matters because the human signs off on this text.

- **New conservative false positive: `xargs -a -`** (`src/nl_shell/gate/rules.py:981`). `L <<< 'xargs -a - sudo ls'` goes from not rejected to rejected when typed. With GNU xargs 4.10.0, `-a -` reads the arguments from stdin and the child gets `/dev/null` (checked with the probe), just as for plain `xargs sudo ls`, which the brief says must not gain the rejection. The gate treats every `-a` value as leaving stdin to the command, and the new test covers only `-a f` (`tests/test_gate_bash_stdin.py:258`). The direct `xargs -a - sudo ls <<< x` was already rejected before the patch, so the cause is older and the new result matches the direct form. A follow-up issue is enough.

## Attempted and not refuted

- **Red→green evidence.** Reproduced with the pinned bashwalker 0.2.1, tree-sitter 0.27.0 and tree-sitter-bash 0.25.1. The new test file on the unpatched source gives 64 failed and 179 passed; on the patched source all 243 pass. This matches `gate-logs/C4-verify.log`. The tests call the public `classify`, with no mocks or copied logic. I did not re-run the full suite; for that I rely on `gate-logs/T3-suite.log`.
- **Lost class, reason or rejection.** I compared the verdicts before and after the patch for about 120 scripts, each in five nestings (`L <<<`, `L -c`, and three two-level combinations) and both origins. None lost anything, including `su`, `sudo su`, `sudo bash` and the inner `-c` launcher.
- **Wrongly proven inheritance** (`_stdin` and `_copies_stdin` in `src/nl_shell/gate/rules.py`). I checked the same scripts against real bash: subshells, loops, `case`, command and process substitutions, background commands, `exec` variants and descriptor copies. Apart from `xargs -a -`, I found no new rejection where bash had replaced the feed. The documented `<&0` limit was not counted.
- **The round 1 finding on forwarded redirects.** `sh -c '$0 ls </dev/null' sudo` and `sh -c '"$@" </dev/null' _ sudo ls` no longer gain the rejection, and tests now cover both.
- **Feeds to partially read `bash -c` text.** `env sudo true "$x"` is rejected with a feed. `xargs sudo true "$x"`, `</dev/null` and `<<< y </dev/null` gain nothing.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable input: model-proposed command text, including nested scripts, stdin redirections, and wrapper arguments.

- No security finding. A steered model controls the command text that reaches `src/nl_shell/gate/__init__.py:255`. Checked how the gate carries an established feed into nested commands and rejects a feed to an elevating command at `src/nl_shell/gate/rules.py:473`, `src/nl_shell/gate/rules.py:863`, and `src/nl_shell/gate/rules.py:1187`. The public classifier tests cover both proposal and typed origins, including nested launchers, forwarding scripts, split strings, replaced stdin, and prior rejection reasons (`tests/test_gate_bash_stdin.py:267`, `tests/test_gate_bash_stdin.py:292`, `tests/test_gate_bash_stdin.py:319`, `tests/test_gate_bash_stdin.py:381`). The frozen C4 run recorded 64 failures with the fix reverted and all 243 tests passing with it applied.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Keep the inherited-feed rejection for actions that pass fd 0 through. GNU `find -ok` and `-okdir` give the child `/dev/null`, yet the patch newly rejects both in typed and proposal input for a feed the child never receives (`src/nl_shell/gate/rules.py:1218`, `docs/design/specs/policy-gate/v1.md:231`).
- [ ] T5 Judgment — Confirm the recorded path-based prior-art search still covers the folded base before relying on its merged and closed-unmerged results. The review copy contains one base commit and no remote history (`brief.md:23`).
- [ ] Validation — fitness-to-purpose — Sign off on which privileged inputs the gate should refuse, including whether the documented descriptor-0 self-copy false positives and unproven-inheritance gaps are acceptable for both origins (`brief.md:26`, `.oss-scanner/threat_model.md:283`, `docs/design/specs/policy-gate/v1.md:227`).
- [ ] **The threat model's residual-gap list leaves out ordinary cases** (`.oss-scanner/threat_model.md:291-296`). It says the gap "concerns" a function body, a nonliteral command word, a group with its own redirect, `0<&0-`, and words beside unread code. That reads as a complete list, but these scripts under `L <<< '…'` also get no `forbidden stdin feed`. In real bash the elevated command does get the script feed (checked by putting a `readlink /proc/$$/fd/0` probe in place of `sudo`):
- [ ] Limit the inheritance guarantee to invocations with a proven inherited fd 0. `brief.md:9,12` says every statement that does not replace fd 0 inherits the feed, but `brief.md:45,52` excludes unresolved cases, and `.oss-scanner/threat_model.md:219-222` says changes to the shell's own stdin can make other invocations `unknown`. The tracker asks to carry the established feed while honoring replacements (`notes.json:1`). State which walker facts qualify, including how the required fd 0 self-copy differs from an unresolved copy inside a redirected group.
- [ ] Make verdict preservation part of the pass criteria. `brief.md:10` checks two reasons on the new rejections and only class and rejection status on most controls, while `brief.md:12` promises to preserve every existing reason and rejection. This matters for operand-free `su`. Its terminal path contributes `opens a shell`, while the nonterminal path takes `code()` (`targets/ubuntu-26.04/commands.toml:120-132`, `src/nl_shell/gate/rules.py:448-456,594-598`). Require baseline reasons to survive on the affected cases and explicitly include the existing rejections listed at `brief.md:50`.
- [ ] Specify the narrow change to `-c` launcher eligibility and require the matching §4.1 revision. `brief.md:38-40` requires an already-reviewed inner `-c` launcher to stay readable with inherited stdin, yet `brief.md:18` allows a §5-only spec edit. §4.1 still specifies ordinary stdin (`docs/design/specs/policy-gate/v1.md:156-163`), and the eligibility check uses `terminal` (`src/nl_shell/gate/rules.py:765-773`). Document the inherited-stdin exception in §4.1 and bound it to the nested context so the plan leaves no ambiguity about widening standalone launcher recognition.
- [ ] Separate the acceptance cases required on the resolved base from the integration cases that depend on the fold. `main`, `origin/main`, and the target HEAD all resolve to `931247c`. `brief.md:11,14-15` declares no build-on dependency but relies on #295 landing first and conditionally requires behavior from #298 and #301. The bundle has no dependency-state record to confirm those placements. The claim that #295 leaves the red result intact also needs verification on the folded head, since launcher recognition matches the environment prefix exactly (`src/nl_shell/gate/rules.py:558-567`). Tie each conditional case to the actual presence of its prerequisite change and specify the required result when a conflict has yet to land.
- [ ] Identify `bashwalker-work-count` in the external dependencies at `brief.md:20`. The target pins `bashwalker==0.2.1` and `tree-sitter-bash==0.25.1` (`pyproject.toml:17-22`), and the gate already accounts for `walked.work` (`src/nl_shell/gate/parse.py:221-232`). Name the existing pinned dependency if that is what the entry refers to, or give the separate prerequisite a resolvable identifier.
- [ ] T5 Judgment — Confirm scope and prior art before sign-off — the #301 pipe and expanding-feed variants also newly reject typed input, and the one-commit target cannot corroborate the brief’s affected-path search of merged and closed/rejected work (`tests/test_gate_bash_stdin.py:282`, `brief.md:23`, `brief.md:66`).
- [ ] **An unreadable command word in a fed script still escapes the §5 rejection.** Typed `L <<< '$x ls'` is `privileged` but not rejected, while direct `$x ls <<< y` is rejected with `forbidden stdin feed`. Spec §5 (`docs/design/specs/policy-gate/v1.md:488-489`) covers "a possibly elevating unreadable command". In real bash, a nonliteral command word in such a script does read the feed. The walker reports `unknown` there, so `_stdin` (`src/nl_shell/gate/rules.py:463-484`) adds nothing. The brief deliberately excludes this ("Every other `unknown` is unproven and gains nothing"), so the builder followed instructions. Decide whether to accept it as a documented residual gap or open a follow-up issue.
- [ ] external dependency: permission to edit the docs — the required updates to policy-gate v1 §4.1/§5, architecture §8.3 and `.oss-scanner/threat_model.md` are NOT in `patch.diff`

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Keep the inherited-feed rejection for actions that pass fd 0 through. GNU `find -ok` and `-okdir` give the child `/dev/null`, yet the patch newly rejects both in typed and proposal input for a feed the child never receives (`src/nl_shell/gate/rules.py:1218`, `docs/design/specs/policy-gate/v1.md:231`).; **The threat model's residual-gap list leaves out ordinary cases** (`.oss-scanner/threat_model.md:291-296`). It says the gap "concerns" a function body, a nonliteral command word, a group with its own redirect, `0<&0-`, and words beside unread code. That reads as a complete list, but these scripts under `L <<< '…'` also get no `forbidden stdin feed`. In real bash the elevated command does get the script feed (checked by putting a `readlink /proc/$$/fd/0` probe in place of `sudo`):. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
