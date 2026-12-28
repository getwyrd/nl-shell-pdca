# Result — issue 212 / refuse-feed-behind-stdin-redirect

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: A pipe or here-string into `sudo` is refused, but adding a redirect that changes nothing switches the refusal off. `echo hi | sudo tee /etc/y` is `privileged`, rejected, with `FEED`. `echo hi | sudo tee /etc/y </dev/stdin` is `privileged` and **not** rejected, for typed input and for proposals, although bash gives `sudo` the same pipe. [Issue #212](https://github.com/getwyrd/nl-shell/issues/212) is about wrong facts, and those are right on `main` for all three of its forms (checked at Plan); for this one the fact is now `unknown`, which the issue accepts. What is left is that the §5 refusal does not act on that `unknown`.
- Success criterion: New cases in `tests/test_policy_gate.py`, through the public `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`, pass for both the `typed` and `proposal` origin. Every input under "Must be refused" gives `privileged`, `rejected=True`, with `FEED` and `requests elevation` among its reasons. Every input under "Must not change" keeps exactly the class, rejection and reasons it has on the base. Every input under "Already right" has the class, reason and stdin fact given there.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: The §5 feed refusal for commands on the line itself, when a redirect on the command or on a group around it can keep the incoming pipe, here-string or here-document on descriptor 0. In the same patch, update policy-gate v1 §5, the matching text in `.oss-scanner/threat_model.md`, and the paragraph on feeds into `sudo` in architecture §8.2 (`docs/design/architecture/08-crosscutting-concepts.md:70-81`), which `AGENTS.md` "Docs currency" requires. / out of scope: scripts read inside `-c` text or from stdin (#305, already done); commands whose stdin is unknown for another reason (`exec …;`, `eval`, a function body, an unreadable command word such as `$x`); commands other than the §5 recipients; new rows in `targets/ubuntu-26.04/gate-vectors.toml` (below); changes to bashwalker, which stays pinned at 0.2.1.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (99 of 352 failed), green with it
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

Review issue #212’s fix for stdin redirects that leave a pipe, here-string or here-document feeding an elevating command but remove the refusal.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether extending §5 to direct commands and groups belongs in v1 — the compatibility rules cover class raises but do not expressly cover new refusals at the same class (`brief.md:11`, `docs/design/specs/policy-gate/v1.md:832-835`, `docs/design/adr/0013-policy-gate-v2.md:115-116`). Confirm prior art by path as detailed below (`brief.md:22`). |
| C2 Reproduction (red pre-fix) | PASS | With production changes stashed, both origins allowed confirmation of the piped `/dev/stdin` example. The same 99 cases failed as in the gate (`tests/test_policy_gate.py:563`, `gate-logs/C4-verify.log:95`, `gate-logs/C4-verify.log:172`). |
| C3 Change | NEEDS-HUMAN | Decide whether the new refusals inside `bash -c` belong in #212 — the two excluded #305 cases now block typed input and add a reason to already rejected proposals (`brief.md:17`, `src/nl_shell/gate/rules.py:1022`, `tests/test_policy_gate.py:618-619`, `gate-logs/C4-verify.log:7439-7442`). |
| C4 Verification (red→green) | PASS | After stash pop, the diff matched the bundle byte for byte and all 352 tests passed with the pinned dependencies. Both origins now report elevation and the forbidden feed for the reproducer (`tests/test_policy_gate.py:624-626`, `gate-logs/C4-verify.log:16`, `gate-logs/C4-verify.log:7448-7450`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep an unrelated pipe from blocking confirmation when `exec` is spelled `e\xec` — Bash delivers the original stdin to both spellings, yet only the escaped one gets the feed refusal in both origins (`brief.md:66`, `src/nl_shell/gate/parse.py:441-448`, `tests/test_policy_gate.py:670`, `tests/test_policy_gate.py:717-718`). |
| T1 Structure | PASS | The cases exercise the public Ubuntu classifier for each origin, isolate walker facts and check unchanged reasons on the controls (`tests/test_policy_gate.py:56-59`, `tests/test_policy_gate.py:546-548`, `tests/test_policy_gate.py:677-680`). |
| T2 Shape | PASS | The threat model covers the new refusal, its work limit and remaining gaps. The spec and architecture describe the same core rule (`gate-logs/T2-threat-model.log:10`, `.oss-scanner/threat_model.md:283-299`, `docs/design/specs/policy-gate/v1.md:700-714`, `docs/design/architecture/08-crosscutting-concepts.md:74-77`). |
| T3 Runtime | PASS | The frozen suite passed 7,951 tests with two skips (`gate-logs/T3-suite.log:132-133`). All 52 local socket-related failures reproduced without the fix (`tests/test_reader.py:291`, `tests/test_teacher_client.py:161`, `tests/test_teacher_endpoint.py:193`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The mandatory publish check owns the contribution audit (`gate-logs/T4-contribution.log:10`). The separate host docs checks passed again (`gate-logs/host-docs.log:18-23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Assert `requests elevation` for `coproc` in both origins — removing just that required reason from each result still let the test pass (`brief.md:53`, `tests/test_policy_gate.py:727-734`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the added refusals justify the lower effective length limit and whether the documented gaps are acceptable for this release (`docs/design/specs/policy-gate/v1.md:656-659`, `.oss-scanner/threat_model.md:290-299`). |

### Evidence for sign-off

- **Prior art.** Confirm the path history before relying on the absence of rejected alternatives. `brief.md:22` records merged work and a closed-unmerged search for `parse.py` and `rules.py`. It gives no corresponding result for `src/nl_shell/gate/__init__.py:265-283`. The supplied repository has one synthetic commit and no remotes. Its path log contains only that base, so it cannot independently establish the earlier history or PR dispositions.
- **Recipient identity.** I compared `echo hi | cat; exec sudo ls </dev/stdin` with the escaped spelling in `tests/test_policy_gate.py:717` as classifier inputs only. Both were confirmable on the base. On the patch, the latter is rejected even though the pipe ends at `cat`. In a Bash check using a second `cat` in place of the elevated command, both spellings produced the pipe text followed by the separate original input. The literal replacement at `src/nl_shell/gate/parse.py:422` misses the escaped word, so the fallback at `src/nl_shell/gate/parse.py:445-447` marks every unresolved recipient. Preserve the refusal when the escaped invocation actually receives the pipe (`tests/test_policy_gate.py:588`) and require the unrelated-pipe case to match the plain spelling.
- **Test sensitivity.** The real `coproc` results included both reasons. I removed only `requests elevation` in memory and ran the test against each altered result. Both passed because `tests/test_policy_gate.py:733` checks only the parameterized substring.
- **Rerun conditions.** I used the exact three pins in `pyproject.toml:20-22`. The 99 failing test IDs matched the frozen red leg. The local full suite had 7,898 passes, three skips and 52 failures. The same 52 failed on the base with socket permission errors or assertions about the resulting error messages. The docs rerun passed six tests and immutability, checked 94 links and found no problems in 30 ADRs.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 212, iteration 2

**Result:** I could not find a bypass that the patch leaves undisclosed. I did find one regression: a common here-document spelling makes the gate refuse a `sudo` that receives no feed.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/parse.py:339-349`, used at `:394-396`: **a space in `<< E` anywhere on the line makes the gate reject an unrelated `sudo` as fed.**
  - **Failing case:** `cat << E | cat\nx\nE\nsudo ls </dev/stdin`. The base gives `privileged`, not rejected. The patched tree gives `privileged`, **rejected**, with `forbidden stdin feed`, for both typed input and proposals. The same line with `<<E` is not rejected. No pipe or here-document reaches that `sudo`.
  - **Also fails:** `cat << 'E' | cat\nx\nE\nsudo ls <&0`, `cat << E > /tmp/o\nx\nE\nls | cat; sudo ls </dev/stdin`, and `cat << E\nx\nE\nls | cat; exec sudo ls 2>/dev/null`.
  - **Cause:** bashwalker shows this redirect as `<<E`, without the space. `_span` compares that text with the source, finds no match and returns `None`. `piped_without_unproven` then returns `True` for every invocation, without doing the second walk.
  - **Why it matters:** it breaks the brief's invariant that a feed going to another command must not refuse this one. Typed input is refused outright, so the user cannot confirm it. The documents do not cover it either: `docs/design/specs/policy-gate/v1.md:707` and `.oss-scanner/threat_model.md:289` describe this fallback only for two walks that do not match.
  - **Fix direction:** here-documents are never moved, so a missing span for one need not discard the whole answer. Locate it by its start, or allow blanks after the operator.
  - **Test gap:** every here-document in the new tests is written `<<E`, so the suite cannot catch this. Add the spaced form both as a control (`sudo` not fed) and as a refusal (`cat << E | sudo ls </dev/stdin`). The second is refused today, but only through the fallback.

- `src/nl_shell/gate/parse.py:327-336` (minor, no action required): `_exec_of_command` treats `exec -a x </etc/hostname` as an `exec` that starts a command, because `exec` is not the last word. In bash that `exec` has no command, and its redirect stays on the shell. So `echo hi | (exec -a x </etc/hostname; sudo ls </dev/stdin)` is now rejected with `FEED`, although `sudo` would read the file (checked with `cat` in real bash). The plain form without `-a x` is not rejected. This fails closed and the spelling is rare.

## Attempted and not refuted

- **Red→green evidence:** reproduced in a fresh venv with the pinned parser versions. The patched tree gives 352 passed. The base with the new test file gives 99 failed, 253 passed. Both match `gate-logs/C4-verify.log`. The tests call the public `classify`, not a copy of the logic. I did not re-run the full suite; for T3 I read only the end of its log.
- **Bypass by redirect:** I compared `echo hi | CMD` with the same line plus `</dev/stdin`, `<&0`, `2>/dev/null <&0` or `<$f`, for 39 commands and wrappers in 13 surrounding constructs (two of these, `! true || CMD` and `[ $(CMD) ]`, do not parse for the gate after a pipe, so they show nothing). The `FEED` result never differed. Without the pipe, none of these redirects added `FEED`.
- **Round 1 findings:** the fd 2 here-document, the `|` in a comment and the `exec sudo` bypass are fixed, and each has a test.
- **Other spellings:** descriptor copies and moves through fd 1 and 2, `/proc/self/fd/0`, relative paths after `cd`, quoted targets, nested groups, non-ASCII text and `exec` used as an ordinary word gave no undisclosed miss.
- **Remaining misses are disclosed:** a lone `exec` with redirects, `eval`, an unreadable command word, function bodies, and a feed that a group keeps on fd 2 are all listed at `.oss-scanner/threat_model.md:292-299`.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: model-proposed command text and attacker-influenced redirect path names.

- No finding. These inputs reach stdin-feed classification; checked command and group redirects, descriptor copies, invocation matching across the second walk, fail-closed mismatch and budget handling, and the patch's typed/proposal regression cases. The frozen C4 and T3 gate logs report passing tests.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Decide whether extending §5 to direct commands and groups belongs in v1 — the compatibility rules cover class raises but do not expressly cover new refusals at the same class (`brief.md:11`, `docs/design/specs/policy-gate/v1.md:832-835`, `docs/design/adr/0013-policy-gate-v2.md:115-116`). Confirm prior art by path as detailed below (`brief.md:22`).
- [ ] C3 Change — Decide whether the new refusals inside `bash -c` belong in #212 — the two excluded #305 cases now block typed input and add a reason to already rejected proposals (`brief.md:17`, `src/nl_shell/gate/rules.py:1022`, `tests/test_policy_gate.py:618-619`, `gate-logs/C4-verify.log:7439-7442`).
- [ ] C5 Causal adequacy — Keep an unrelated pipe from blocking confirmation when `exec` is spelled `e\xec` — Bash delivers the original stdin to both spellings, yet only the escaped one gets the feed refusal in both origins (`brief.md:66`, `src/nl_shell/gate/parse.py:441-448`, `tests/test_policy_gate.py:670`, `tests/test_policy_gate.py:717-718`).
- [ ] T5 Judgment — Assert `requests elevation` for `coproc` in both origins — removing just that required reason from each result still let the test pass (`brief.md:53`, `tests/test_policy_gate.py:727-734`).
- [ ] Validation — fitness-to-purpose — Decide whether the added refusals justify the lower effective length limit and whether the documented gaps are acceptable for this release (`docs/design/specs/policy-gate/v1.md:656-659`, `.oss-scanner/threat_model.md:290-299`).
- [ ] `src/nl_shell/gate/parse.py:339-349`, used at `:394-396`: **a space in `<< E` anywhere on the line makes the gate reject an unrelated `sudo` as fed.**
- [ ] Separate #212’s fact correction from the proposed §5 change. The maintainer says “Its `</dev/stdin` form is fixed there” and “The gate gets the fix through #245” (`notes.json`). The issue accepts `unknown`. The remaining refusal gap is real (`src/nl_shell/gate/rules.py:563-582,1095-1096`), but §5 gives the presumption of an inherited feed specifically to shell-run text (`docs/design/specs/policy-gate/v1.md:690-695`). Revise `brief.md:8-11` to identify extending that presumption to top-level commands and groups as a policy decision for sign-off.
- [ ] The tracker requires “each input above has a vector with the corrected class or stdin fact.” `brief.md:9,48-51` requires only public verdicts. A return to `terminal` for `coproc` could pass those checks because `Result` exposes no stdin (`src/nl_shell/gate/__init__.py:74-79`). Pin the walker facts for `coproc` and the original redirect through `shell_layer` as in `tests/test_policy_gate.py:500-514`, and specify whether the issue’s vectors belong in the target corpus loaded at `tests/test_policy_gate.py:234-240`.
- [ ] The cases in `brief.md:31-44` let a line-wide feed match pass. §5 requires attribution to the receiving invocation, and the walker publishes no positions (`src/nl_shell/gate/parse.py:504-508`). Add a no-change control for both origins such as `echo hi | cat </dev/stdin; sudo ls </dev/stdin`. Only `cat` receives the pipe. The extra walk suggested at `brief.md:61` must not transfer its feed to `sudo`.
- [ ] Resolve the exception at `brief.md:44`. It freezes all reasons for `</dev/fd/0`, but the §4.1 precedent invoked at line 11 adds `FEED` even when that path already caused rejection (`tests/test_gate_bash_stdin.py:289-294,352-354`). Specify whether the top-level rule applies only to accepted redirects or require both reasons for this case.
- [ ] C1 Spec — Decide whether new outright refusals belong in v1 — the compatibility clause explicitly covers class raises, and a refusal removes the option to confirm (`docs/design/specs/policy-gate/v1.md:45`, `docs/design/specs/policy-gate/v1.md:821`, `docs/design/adr/0013-policy-gate-v2.md:115`).
- [ ] C3 Change — Confirm prior art for the remaining paths — `brief.md:22` records merged and closed work for parse.py and rules.py only. The seven-path history query returned only the synthetic base, so precedent for the entry point, tests and three docs remains unsettled (see `src/nl_shell/gate/__init__.py:263`, `tests/test_policy_gate.py:546` and T2).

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Keep an unrelated pipe from blocking confirmation when `exec` is spelled `e\xec` — Bash delivers the original stdin to both spellings, yet only the escaped one gets the feed refusal in both origins (`brief.md:66`, `src/nl_shell/gate/parse.py:441-448`, `tests/test_policy_gate.py:670`, `tests/test_policy_gate.py:717-718`).; T5 Judgment — Assert `requests elevation` for `coproc` in both origins — removing just that required reason from each result still let the test pass (`brief.md:53`, `tests/test_policy_gate.py:727-734`).; `src/nl_shell/gate/parse.py:339-349`, used at `:394-396`: **a space in `<< E` anywhere on the line makes the gate reject an unrelated `sudo` as fed.**. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
