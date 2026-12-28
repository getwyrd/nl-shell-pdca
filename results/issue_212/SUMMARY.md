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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (139 of 436 failed), green with it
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

Issue #212 aims to keep piped or inline input to elevating commands blocked across redirects while preserving confirmation for unrelated commands, for both typed input and proposals.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether extending the inherited-feed rule to commands and groups on the line belongs in v1 — v1 explicitly permits class raises but leaves new outright refusals unspecified (`docs/design/specs/policy-gate/v1.md:699`, `docs/design/specs/policy-gate/v1.md:838`, `docs/design/adr/0013-policy-gate-v2.md:115`). |
| C2 Reproduction (red pre-fix) | PASS | With production stashed, both origins classified the piped `</dev/stdin` example as privileged but left it confirmable with no feed reason. Bash passed the pipe contents to a stand-in reader (`tests/test_policy_gate.py:563`, `gate-logs/C4-verify.log:125`, `gate-logs/C4-verify.log:228`). |
| C3 Change | NEEDS-HUMAN | Confirm prior art for `src/nl_shell/gate/__init__.py:265` — `brief.md:22` records merged history and closed unmerged work by path for `parse.py` and `rules.py` only. The disposable repository has one base commit and no remote to check earlier decisions about scheduling the second walk. |
| C4 Verification (red→green) | PASS | With the pinned parser and walker (`pyproject.toml:20-22`), I reproduced the same 139 failures out of 436 and then 436 passes after restoring the patch. The assertions require both feed and elevation reasons (`tests/test_policy_gate.py:650-652`, `gate-logs/C4-verify.log:18`, `gate-logs/C4-verify.log:14251-14252`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep a valid lone `exec -a` confirmable when `$@` is escaped or inside a quoted command substitution — both origins falsely report a feed even though Bash passes one name and the next command reads from `/dev/null` (`src/nl_shell/gate/parse.py:388`, `src/nl_shell/gate/parse.py:402`, `brief.md:107`). |
| T1 Structure | PASS | All 82 no-change results matched the base, including reason order. Recipients share one cached second walk charged to the existing budget (`src/nl_shell/gate/__init__.py:265-283`, `src/nl_shell/gate/parse.py:505-522`, `tests/test_policy_gate.py:694-699`). |
| T2 Shape | PASS | The changed paths match the threat-model check. The spec, architecture and threat model cover the refusal, and the threat model names residual gaps (`gate-logs/T2-threat-model.log:10`, `docs/design/specs/policy-gate/v1.md:699`, `docs/design/architecture/08-crosscutting-concepts.md:74`, `.oss-scanner/threat_model.md:295`). |
| T3 Runtime | PASS | The frozen suite passed 8,035 tests with two skips (`gate-logs/T3-suite.log:133-134`). My rerun had 7,982 passes, three skips and 52 failures. The same 52 reader and teacher tests failed on the base because the sandbox denied sockets (`tests/test_reader.py:291`, `tests/test_teacher_client.py:158-161`, `tests/test_teacher_endpoint.py:185`). |
| T4 Contribution | N/A | The PR description is drafted after Check, so publish must rerun the substantive contribution audit (`gate-logs/T4-contribution.log:10`). The separate docs rerun passed six tests and checked immutability, 94 links and 30 ADRs (`gate-logs/host-docs.log:18-23`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether the stricter refusals are worth the loss of confirmation — in both origins I saw `<&2` on piped `sudo ls` gain the feed refusal and the 800 appended `ls` commands trigger budget exhaustion. Both were confirmable on the base (`brief.md:111`, `docs/design/specs/policy-gate/v1.md:656-658`, `tests/test_policy_gate.py:766-769`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the protection is sufficient for #212 given the documented cases that remain confirmable, including a group fed by a here-document alone and a feed retained on another descriptor (`.oss-scanner/threat_model.md:295-310`). |

### C5 reproduction

I passed these strings to `classify` for `ubuntu-26.04` with each origin. No privileged command was executed.

```text
echo hi | { exec -a "${USER:-\$@}" </dev/null; sudo ls; }
echo hi | { exec -a "$(printf %s "$@")" </dev/null; sudo ls; }
```

Both were `privileged` and confirmable on the base. Both gained `forbidden stdin feed` and were rejected on the patch. With `USER` unset and either zero or two positional parameters, Bash passed exactly one name in each case. With `wc -c` standing in for the recipient, `exec` succeeded and the reader reported zero bytes.

The regular expression searches the whole quoted part. In the first case the dollar sign is escaped. In the second, only the inner `printf` sees the positional parameters. Add both inputs to the no-change controls at `tests/test_policy_gate.py:724-725` while keeping the direct `"$@"` and array cases refused (`tests/test_policy_gate.py:599-602`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 212, iteration 5

**Result: I tried to refute the evidence, the fix and the verdict, and could not.** There are no NEEDS-HUMAN findings from this pass. Paths are on the patched target.

## Evidence

- **The red→green proof reproduces.** I ran `tests/test_policy_gate.py` in a fresh venv with the pinned `bashwalker==0.2.1`. With the patch, 436 passed. With the new tests on the base source, 139 failed and 297 passed. Both match `gate-logs/C4-verify.log`. The tests call the public `classify`, not a copy of it. I did not re-run the full suite; `gate-logs/T3-suite.log` shows 8035 passed.
- **One new test is not red→green evidence, and says so.** `tests/test_policy_gate.py:663` (`exec -a "${!r}"`) also passes on the base, because the walker already rejects that line as unparseable. Its comment states this. The `"${!x@}"` case is the one that exercises the `${!` branch of `_MANY_ARGUMENTS` (`src/nl_shell/gate/parse.py:388`).

## The fix

- **The iteration-4 defect is fixed.** `-a "job-$!"` and `-a "${USER:-name@example}"` are no longer refused, and both are pinned (`tests/test_policy_gate.py:724-725`). `"$@"`, `"${a[@]}"` and `"${!x@}"` stay refused with `FEED`.
- **I found no undisclosed NAME that vanishes in bash but passes `_is_one_argument` (`src/nl_shell/gate/parse.py:391`).** I tried brace expansion (`{,}`), globs that `nullglob` removes, expansions nested in `${x-…}`, slices, and `$`, newline, `@` split by a backslash-newline. All are rejected. Bash gives one argument for every accepted `$*` and `${x@…}` form I tested. The nameref case does give none, and the documents name it.
- **I found no missed feed in a generated matrix** of pipe or here-feed contexts × elevating commands × redirects, except where the rejection has another cause or the redirect is a proof:
  - `<>/dev/stdin` is rejected as unparseable, without `FEED`.
  - `<@` is a literal file name, so it proves another stdin.
  - Where the same command without the redirect is not refused as fed (a backslash-newline after the pipe, or `time x=1 sudo`), I did not test the redirects. The patch does not change those.
- **I found no false refusal in a second matrix**: a pipeline that feeds another command, before or after an unfed `sudo` with an unproven redirect. The two walks (`src/nl_shell/gate/parse.py:464`) matched on each line.

## Noted, no action asked

- **Some lone `exec` forms are still refused although bash always passes one argument.** Examples are `echo hi | { exec -a "$(echo $@)" </dev/null; sudo ls; }` and the same with `"${a[0]}"`. Both are accepted on the base. This follows the sign-off instruction "when in doubt, keep refusing", and `docs/design/specs/policy-gate/v1.md:710` describes the rule by its spelling. Only the unusual `exec -a` form is affected.
- **A lone `exec` elsewhere on the line still turns the refusal off.** `echo hi | sudo ls </dev/stdin; exec 2>/dev/null` is not rejected, in either origin. The base does the same with and without the redirect, the brief puts it out of scope, and `.oss-scanner/threat_model.md:305` names it as a residual gap.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: model-proposed command text and its redirects, command names, pipe and here-feed syntax; session-controlled shell state can affect their execution.

No finding. Checked direct, grouped, and `exec` feed paths; the second walk's mismatch and work-budget handling; and the patch's typed/proposal regression cases against the frozen C4 log (436 passed). No attacker-reachable bypass or test gap established.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Decide whether extending the inherited-feed rule to commands and groups on the line belongs in v1 — v1 explicitly permits class raises but leaves new outright refusals unspecified (`docs/design/specs/policy-gate/v1.md:699`, `docs/design/specs/policy-gate/v1.md:838`, `docs/design/adr/0013-policy-gate-v2.md:115`).
- [x] C3 Change — Confirm prior art for `src/nl_shell/gate/__init__.py:265` — `brief.md:22` records merged history and closed unmerged work by path for `parse.py` and `rules.py` only. The disposable repository has one base commit and no remote to check earlier decisions about scheduling the second walk.
- [x] C5 Causal adequacy — Keep a valid lone `exec -a` confirmable when `$@` is escaped or inside a quoted command substitution — both origins falsely report a feed even though Bash passes one name and the next command reads from `/dev/null` (`src/nl_shell/gate/parse.py:388`, `src/nl_shell/gate/parse.py:402`, `brief.md:107`).
- [x] T5 Judgment — Decide whether the stricter refusals are worth the loss of confirmation — in both origins I saw `<&2` on piped `sudo ls` gain the feed refusal and the 800 appended `ls` commands trigger budget exhaustion. Both were confirmable on the base (`brief.md:111`, `docs/design/specs/policy-gate/v1.md:656-658`, `tests/test_policy_gate.py:766-769`).
- [x] Validation — fitness-to-purpose — Decide whether the protection is sufficient for #212 given the documented cases that remain confirmable, including a group fed by a here-document alone and a feed retained on another descriptor (`.oss-scanner/threat_model.md:295-310`).
- [x] Separate #212’s fact correction from the proposed §5 change. The maintainer says “Its `</dev/stdin` form is fixed there” and “The gate gets the fix through #245” (`notes.json`). The issue accepts `unknown`. The remaining refusal gap is real (`src/nl_shell/gate/rules.py:563-582,1095-1096`), but §5 gives the presumption of an inherited feed specifically to shell-run text (`docs/design/specs/policy-gate/v1.md:690-695`). Revise `brief.md:8-11` to identify extending that presumption to top-level commands and groups as a policy decision for sign-off.
- [x] The tracker requires “each input above has a vector with the corrected class or stdin fact.” `brief.md:9,48-51` requires only public verdicts. A return to `terminal` for `coproc` could pass those checks because `Result` exposes no stdin (`src/nl_shell/gate/__init__.py:74-79`). Pin the walker facts for `coproc` and the original redirect through `shell_layer` as in `tests/test_policy_gate.py:500-514`, and specify whether the issue’s vectors belong in the target corpus loaded at `tests/test_policy_gate.py:234-240`.
- [x] The cases in `brief.md:31-44` let a line-wide feed match pass. §5 requires attribution to the receiving invocation, and the walker publishes no positions (`src/nl_shell/gate/parse.py:504-508`). Add a no-change control for both origins such as `echo hi | cat </dev/stdin; sudo ls </dev/stdin`. Only `cat` receives the pipe. The extra walk suggested at `brief.md:61` must not transfer its feed to `sudo`.
- [x] Resolve the exception at `brief.md:44`. It freezes all reasons for `</dev/fd/0`, but the §4.1 precedent invoked at line 11 adds `FEED` even when that path already caused rejection (`tests/test_gate_bash_stdin.py:289-294,352-354`). Specify whether the top-level rule applies only to accepted redirects or require both reasons for this case.
- [x] size backstop — this slice is behaving oversized: 4 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Decide whether new outright refusals belong in v1 — the compatibility clause explicitly covers class raises, and a refusal removes the option to confirm (`docs/design/specs/policy-gate/v1.md:45`, `docs/design/specs/policy-gate/v1.md:821`, `docs/design/adr/0013-policy-gate-v2.md:115`).
- [x] C3 Change — Confirm prior art for the remaining paths — `brief.md:22` records merged and closed work for parse.py and rules.py only. The seven-path history query returned only the synthetic base, so precedent for the entry point, tests and three docs remains unsettled (see `src/nl_shell/gate/__init__.py:263`, `tests/test_policy_gate.py:546` and T2).
- [x] C1 Spec — Decide whether extending §5 to direct commands and groups belongs in v1 — the compatibility rules cover class raises but do not expressly cover new refusals at the same class (`brief.md:11`, `docs/design/specs/policy-gate/v1.md:832-835`, `docs/design/adr/0013-policy-gate-v2.md:115-116`). Confirm prior art by path as detailed below (`brief.md:22`).
- [x] C3 Change — Decide whether the new refusals inside `bash -c` belong in #212 — the two excluded #305 cases now block typed input and add a reason to already rejected proposals (`brief.md:17`, `src/nl_shell/gate/rules.py:1022`, `tests/test_policy_gate.py:618-619`, `gate-logs/C4-verify.log:7439-7442`).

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
- By / date: Eduard Ralph / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up from sign-off (issue_212): file an issue for a structured approach to the `exec` false refusals, instead of patching `exec -a` names one by one: either bashwalker reports stdin for lines with `exec`, or the gate defines which false refusals are acceptable.
- Follow-up from sign-off (issue_212): for the `exec` issue above, the human chose the bashwalker route: it reports each command's stdin on lines with `exec`, and the gate drops its own `exec` logic.
- Follow-up from sign-off (issue_212): decide whether new outright refusals, not just class raises, are a compatible change within policy-gate v1, and say so in its Versioning section (`docs/design/specs/policy-gate/v1.md:832-840`).
- Follow-up from sign-off (issue_212): decide whether the wider §5 refusal is worth its cost: `echo hi | sudo ls <&2` is refused though `sudo` does not read the pipe, the second walk halves the usable length of such lines, and the bypasses named in the threat model remain.
