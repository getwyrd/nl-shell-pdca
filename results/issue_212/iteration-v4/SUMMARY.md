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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (129 of 416 failed), green with it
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

Issue #212 aims to keep blocking pipes, here-documents and here-strings that reach elevating commands through redirects while preserving confirmation when a lone `exec` redirects the shell’s input.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether the new outright refusals belong in v1 — the compatibility clause explicitly covers class raises and allowlist additions, and ADR-0013 reserves rule changes for human review (`docs/design/specs/policy-gate/v1.md:837-840`, `docs/design/adr/0013-policy-gate-v2.md:115-116`). |
| C2 Reproduction (red pre-fix) | PASS | With production stashed, the piped `sudo tee /etc/y </dev/stdin` remained confirmable for both origins despite the elevation reason (`tests/test_policy_gate.py:563`, `gate-logs/C4-verify.log:116-126`). |
| C3 Change | NEEDS-HUMAN | Confirm prior work and ordering with #213 before landing — the brief records merged and closed work by path for `parse.py` and `rules.py` only. The disposable repository has one base commit and no remote to verify the remaining paths or upstream state (`brief.md:14`, `brief.md:22`, `patch.diff:111`). |
| C4 Verification (red→green) | PASS | I reproduced 129 failures and 287 passes before restoring production, then 416 passes using the pinned parser and walker. The failures were 128 feed assertions and one budget test (`pyproject.toml:20-22`, `gate-logs/C4-verify.log:17-19`, `gate-logs/C4-verify.log:12440-12445`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve confirmation for a lone `exec -a "job-$!"` — Bash supplies one name, yet the check for any `!` makes the gate attribute an unrelated pipe to the next command in both origins (`brief.md:94`, `src/nl_shell/gate/parse.py:393`, `src/nl_shell/gate/parse.py:411-412`). |
| T1 Structure | PASS | Both origins reach the public Ubuntu classifier with reason checks, and separate walker assertions distinguish an unknown stdin fact from the policy verdict (`tests/test_policy_gate.py:56-59`, `tests/test_policy_gate.py:546-556`). |
| T2 Shape | PASS | The threat model and architecture accompany the §5 change, including the cost of the second walk and limits on what it proves (`gate-logs/T2-threat-model.log:10`, `.oss-scanner/threat_model.md:283-307`, `docs/design/architecture/08-crosscutting-concepts.md:74-77`). |
| T3 Runtime | PASS | The frozen suite recorded 8,015 passes and two skips. My rerun had 7,962 passes, three skips and 52 socket-related failures. All 52 also failed with production stashed under the same sandbox restrictions (`gate-logs/T3-suite.log:133-134`, `tests/test_reader.py:291`, `tests/test_teacher_endpoint.py:193`). |
| T4 Contribution | N/A | The PR description is drafted after Check and publish must rerun the contribution audit. I separately reproduced six documentation test passes, immutability success, 94 valid links and 30 indexed ADRs (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18-23`). |
| T5 Judgment | PASS | The requested controls distinguish option-only `exec` from launching a command, require both reasons for rejected feeds and preserve the full reason set for controls (`tests/test_policy_gate.py:586-599`, `tests/test_policy_gate.py:642-653`, `tests/test_policy_gate.py:699-718`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the broader §5 refusal is worth the cost to users — mismatched walks can refuse unrelated commands and a second walk can halve the usable input budget, while some group feeds remain outside coverage (`brief.md:11`, `.oss-scanner/threat_model.md:291-307`). |

### C5 evidence

For `echo hi | { exec -a "job-$!" </dev/null; sudo ls; }`, the base returned `privileged` with `rejected=False` for both origins. The patch kept the class, rejected the command and added `forbidden stdin feed`. Replacing `$!` with `$$` preserved confirmation. The same false refusal occurred with `-a "${USER:-name@example}"`.

I ran Bash 5.3.9 with `cat` in place of `sudo ls`. With either quoted name, `cat` read zero bytes from `/dev/null` and matched `README.md` byte for byte when redirected there. With `-a "$@"` and no positional parameters, Bash reported a missing argument and `cat` read `hi` from the pipe. Keep that refusal and add both quoted single-name controls for both origins alongside `tests/test_policy_gate.py:707`.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 212 / refuse-feed-behind-stdin-redirect

I could not refute the fix. No finding needs another build round. One policy consequence needs a human decision.

- NEEDS-HUMAN [human] — `src/nl_shell/gate/parse.py:207` (used at `:443`) and `docs/design/specs/policy-gate/v1.md:699`: **the refusal also covers a redirect that moves `sudo` off the pipe onto an ordinary descriptor 2.** `echo hi | sudo ls <&2`, `echo hi | sudo ls </dev/stderr` and `echo hi | { sudo ls; } <&2` were `privileged` and confirmable on the base. They are now rejected with `forbidden stdin feed`, for typed input and for proposals. In real bash the command reads descriptor 2, not the pipe (checked with `cat <&2`). This follows from §4.1 rule 1 (`v1.md:229`, "Any other copy (`<&2`, `0<&0-`) proves nothing"), which the brief chose, so it is not a slip by the builder. The here-document case is more precise: `sudo true 0<&2 2<<EOF` is judged by which descriptor holds the feed (`src/nl_shell/gate/rules.py:589`), and the pipe case is not. No test pins the new `<&2` verdict on a line whose descriptor 2 is not the pipe. Decide at sign-off whether this extra strictness is wanted. The gate cannot see whether an earlier command line made descriptor 2 a copy of a feed, which is an argument for keeping it.

## Attempts that did not refute the patch

- **The red→green evidence holds.** I ran `tests/test_policy_gate.py` in a fresh environment with the pinned `bashwalker==0.2.1`. The result was 416 passed on the patch, and 129 failed / 287 passed on the base with the new test file. That matches `gate-logs/C4-verify.log`. The new verdict tests call the public `classify`, and compare the full set of reasons in the no-change cases (`tests/test_policy_gate.py`, `test_redirect_without_a_kept_feed_changes_nothing`). I did not re-run the full suite; for that I read `gate-logs/T3-suite.log` (8015 passed, 2 skipped).
- **The iteration 3 defect is fixed** (`src/nl_shell/gate/parse.py:399`). A lone `exec` with `--`, `-c` or `-a x` keeps its base verdict in both origins, as does `command exec -c </etc/hostname`. `exec -a x`, `exec -c` and `exec --` before `sudo ls </dev/stdin` are refused, also through `command`, `command -p`, `builtin` and a prefix assignment.
- **Comparison with real bash.** I generated 4,000 lines that pipe into `sudo` with random redirects, groups and `exec` forms, and ran each in bash with a harmless reader in place of `sudo`. In 35 of them the reader got the pipe and the gate did not reject the line. All 35 are gaps the patch already names in `.oss-scanner/threat_model.md:295-307`: a lone `exec` with redirects on the line, or a feed that a group keeps on descriptor 2.
- **Tying the feed to the right command** (`src/nl_shell/gate/parse.py:455`). I combined 24 line shapes, 20 command shapes and 5 unproven redirects, and compared each line with the same line without the redirect. No line gained `FEED` from a pipe that belongs to another command. 89 lines lost `FEED`. The patch still rejects all 89, so they open no bypass. The ones I looked at are lines the walker cannot parse, such as `echo a | { sudo ls; } 0<&0`, which the base rejects too.
- **Backslash-newline between a group's redirects** (`src/nl_shell/gate/parse.py:348`). `_of_groups` treats only blanks as a separator, so a continuation could split one group's redirects in two. It cannot be reached: such a line is already rejected as `unparseable: backslash-newline`.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: model-proposed Bash command text, including redirect operands and file names; hostile session state can affect what those operands name.

No security finding. These inputs reach the policy gate's stdin-feed refusal. I checked command and group redirects, `exec` rewiring, invocation matching, fail-closed paths, and the tests for both origins and no-feed controls. The frozen C4 and T3 gate evidence passes; no attacker-reachable test gap found.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Decide whether the new outright refusals belong in v1 — the compatibility clause explicitly covers class raises and allowlist additions, and ADR-0013 reserves rule changes for human review (`docs/design/specs/policy-gate/v1.md:837-840`, `docs/design/adr/0013-policy-gate-v2.md:115-116`).
- [ ] C3 Change — Confirm prior work and ordering with #213 before landing — the brief records merged and closed work by path for `parse.py` and `rules.py` only. The disposable repository has one base commit and no remote to verify the remaining paths or upstream state (`brief.md:14`, `brief.md:22`, `patch.diff:111`).
- [ ] C5 Causal adequacy — Preserve confirmation for a lone `exec -a "job-$!"` — Bash supplies one name, yet the check for any `!` makes the gate attribute an unrelated pipe to the next command in both origins (`brief.md:94`, `src/nl_shell/gate/parse.py:393`, `src/nl_shell/gate/parse.py:411-412`).
- [ ] Validation — fitness-to-purpose — Decide whether the broader §5 refusal is worth the cost to users — mismatched walks can refuse unrelated commands and a second walk can halve the usable input budget, while some group feeds remain outside coverage (`brief.md:11`, `.oss-scanner/threat_model.md:291-307`).
- [ ] `src/nl_shell/gate/parse.py:207` (used at `:443`) and `docs/design/specs/policy-gate/v1.md:699`: **the refusal also covers a redirect that moves `sudo` off the pipe onto an ordinary descriptor 2.** `echo hi | sudo ls <&2`, `echo hi | sudo ls </dev/stderr` and `echo hi | { sudo ls; } <&2` were `privileged` and confirmable on the base. They are now rejected with `forbidden stdin feed`, for typed input and for proposals. In real bash the command reads descriptor 2, not the pipe (checked with `cat <&2`). This follows from §4.1 rule 1 (`v1.md:229`, "Any other copy (`<&2`, `0<&0-`) proves nothing"), which the brief chose, so it is not a slip by the builder. The here-document case is more precise: `sudo true 0<&2 2<<EOF` is judged by which descriptor holds the feed (`src/nl_shell/gate/rules.py:589`), and the pipe case is not. No test pins the new `<&2` verdict on a line whose descriptor 2 is not the pipe. Decide at sign-off whether this extra strictness is wanted. The gate cannot see whether an earlier command line made descriptor 2 a copy of a feed, which is an argument for keeping it.
- [ ] Separate #212’s fact correction from the proposed §5 change. The maintainer says “Its `</dev/stdin` form is fixed there” and “The gate gets the fix through #245” (`notes.json`). The issue accepts `unknown`. The remaining refusal gap is real (`src/nl_shell/gate/rules.py:563-582,1095-1096`), but §5 gives the presumption of an inherited feed specifically to shell-run text (`docs/design/specs/policy-gate/v1.md:690-695`). Revise `brief.md:8-11` to identify extending that presumption to top-level commands and groups as a policy decision for sign-off.
- [ ] The tracker requires “each input above has a vector with the corrected class or stdin fact.” `brief.md:9,48-51` requires only public verdicts. A return to `terminal` for `coproc` could pass those checks because `Result` exposes no stdin (`src/nl_shell/gate/__init__.py:74-79`). Pin the walker facts for `coproc` and the original redirect through `shell_layer` as in `tests/test_policy_gate.py:500-514`, and specify whether the issue’s vectors belong in the target corpus loaded at `tests/test_policy_gate.py:234-240`.
- [ ] The cases in `brief.md:31-44` let a line-wide feed match pass. §5 requires attribution to the receiving invocation, and the walker publishes no positions (`src/nl_shell/gate/parse.py:504-508`). Add a no-change control for both origins such as `echo hi | cat </dev/stdin; sudo ls </dev/stdin`. Only `cat` receives the pipe. The extra walk suggested at `brief.md:61` must not transfer its feed to `sudo`.
- [ ] Resolve the exception at `brief.md:44`. It freezes all reasons for `</dev/fd/0`, but the §4.1 precedent invoked at line 11 adds `FEED` even when that path already caused rejection (`tests/test_gate_bash_stdin.py:289-294,352-354`). Specify whether the top-level rule applies only to accepted redirects or require both reasons for this case.
- [ ] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] C1 Spec — Decide whether new outright refusals belong in v1 — the compatibility clause explicitly covers class raises, and a refusal removes the option to confirm (`docs/design/specs/policy-gate/v1.md:45`, `docs/design/specs/policy-gate/v1.md:821`, `docs/design/adr/0013-policy-gate-v2.md:115`).
- [ ] C3 Change — Confirm prior art for the remaining paths — `brief.md:22` records merged and closed work for parse.py and rules.py only. The seven-path history query returned only the synthetic base, so precedent for the entry point, tests and three docs remains unsettled (see `src/nl_shell/gate/__init__.py:263`, `tests/test_policy_gate.py:546` and T2).
- [ ] C1 Spec — Decide whether extending §5 to direct commands and groups belongs in v1 — the compatibility rules cover class raises but do not expressly cover new refusals at the same class (`brief.md:11`, `docs/design/specs/policy-gate/v1.md:832-835`, `docs/design/adr/0013-policy-gate-v2.md:115-116`). Confirm prior art by path as detailed below (`brief.md:22`).
- [ ] C3 Change — Decide whether the new refusals inside `bash -c` belong in #212 — the two excluded #305 cases now block typed input and add a reason to already rejected proposals (`brief.md:17`, `src/nl_shell/gate/rules.py:1022`, `tests/test_policy_gate.py:618-619`, `gate-logs/C4-verify.log:7439-7442`).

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
- Iteration delta (if iterating): Fix one false refusal; keep the second-walk approach and the rest of the patch. What is wrong: `_is_one_argument` (`src/nl_shell/gate/parse.py:386` in the patched tree) treats any `!` or `@` in a double-quoted expansion as something that can vanish. So a lone `exec` with a valid quoted NAME is not recognised as a lone one, and an unrelated `sudo` on the line is refused as fed. Reproduced at sign-off for both origins: `echo hi | { exec -a "job-$!" </dev/null; sudo ls; }` and the same with `-a "${USER:-name@example}"` are `privileged` and not rejected on the base, but rejected with `forbidden stdin feed` on the patch. `-a "job-$$"` is not rejected. What to change: tell the expansions that can give zero or several arguments inside double quotes apart from those that only contain the character. Checked in bash with no positional parameters and an empty array: `"$!"`, `"${!}"`, `"job-$!"` and `"${USER:-name@example}"` always give one argument. `"$@"`, `"${@}"`, `"${@:1}"`, `"${a[@]}"`, `"${!r}"` (with r=@ or r='a[@]') and `"${!x@}"` can give none, so they must stay refused. When in doubt, keep refusing. Tests: add `-a "job-$!"` and `-a "${USER:-name@example}"` as no-change controls for both origins, next to the other lone `exec` controls. Keep the `-a "$@"` refused case, and add refused cases for `"${a[@]}"` and `"${!r}"`. Not build work: whether these refusals belong in v1, and whether the extra strictness (`<&2`, the halved length limit, the named gaps) is worth it, are follow-ups for the human. Do not change that behaviour in this round.
- By / date: Eduard Ralph / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up from sign-off (issue_212): decide whether new outright refusals, not just class raises, are a compatible change within policy-gate v1, and say so in its Versioning section (`docs/design/specs/policy-gate/v1.md:832-840`).
- Follow-up from sign-off (issue_212): decide whether the wider §5 refusal is worth its cost: `echo hi | sudo ls <&2` is refused though `sudo` does not read the pipe, the second walk halves the usable length of such lines, and the bypasses named in the threat model remain.
