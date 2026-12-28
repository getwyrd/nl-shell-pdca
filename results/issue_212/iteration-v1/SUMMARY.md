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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (62 of 287 failed), green with it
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

Review #212 — Keep the §5 refusal when a redirect on an elevating command or its group can preserve an incoming stdin feed, while preserving unrelated verdicts.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether new outright refusals belong in v1 — the compatibility clause explicitly covers class raises, and a refusal removes the option to confirm (`docs/design/specs/policy-gate/v1.md:45`, `docs/design/specs/policy-gate/v1.md:821`, `docs/design/adr/0013-policy-gate-v2.md:115`). |
| C2 Reproduction (red pre-fix) | PASS | With production stashed, both origins accepted the piped `</dev/stdin` example without the feed reason. The same 62 tests failed as in the frozen run (`gate-logs/C4-verify.log:70`, `gate-logs/C4-verify.log:124`, `gate-logs/C4-verify.log:3279`). |
| C3 Change | NEEDS-HUMAN | Confirm prior art for the remaining paths — `brief.md:22` records merged and closed work for parse.py and rules.py only. The seven-path history query returned only the synthetic base, so precedent for the entry point, tests and three docs remains unsettled (see `src/nl_shell/gate/__init__.py:263`, `tests/test_policy_gate.py:546` and T2). |
| C4 Verification (red→green) | PASS | Restoring production yielded 287 passes with the pinned parser and walker. The 62 failures included 60 refusal cases, a budget assertion and one missing helper on the base (`pyproject.toml:20`, `gate-logs/C4-verify.log:15`, `gate-logs/C4-verify.log:3212`, `gate-logs/C4-verify.log:3275`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep an unrelated fd 2 here-document from blocking confirmation — both origins now reject `sudo true 2<<E </dev/stdin\nhi\nE` even though Bash retained the original stdin. The feed check counts every descriptor (`src/nl_shell/gate/rules.py:585`, `docs/design/specs/policy-gate/v1.md:696`). |
| T1 Structure | PASS | Both origins exercise the public Ubuntu classifier, with separate checks for walker facts, independent rejection reasons and unchanged controls (`tests/test_policy_gate.py:57`, `tests/test_policy_gate.py:546`, `tests/test_policy_gate.py:610`, `tests/test_policy_gate.py:644`). |
| T2 Shape | PASS | Confirmed the threat model covers the changed policy and residual limits. The spec and architecture distinguish an ordinary file from retained stdin (`gate-logs/T2-threat-model.log:10`, `.oss-scanner/threat_model.md:283`, `docs/design/specs/policy-gate/v1.md:699`, `docs/design/architecture/08-crosscutting-concepts.md:74`). |
| T3 Runtime | PASS | The frozen suite passed 7,886 tests with two skips (`gate-logs/T3-suite.log:131`). Locally 7,833 passed and three skipped. All 52 failures traced to denied socket operations in unrelated tests (`tests/test_reader.py:291`, `tests/test_teacher_client.py:161`, `tests/test_teacher_endpoint.py:193`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution audit runs at publish (`gate-logs/T4-contribution.log:10`). The separate docs rerun passed six tests, immutability, 94 links and 30 ADRs (`gate-logs/host-docs.log:18`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Extend the no-feed budget control to comments — a pipe character in a comment alone changed a confirmable `cat` list into a privileged rejection for both origins (`src/nl_shell/gate/__init__.py:266`, `tests/test_policy_gate.py:651`, `docs/design/specs/policy-gate/v1.md:656`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to extend the inherited-feed presumption to commands and groups on the line — it protects both origins when stdin is uncertain, with extra refusals and a smaller effective work allowance (`brief.md:11`, `docs/design/specs/policy-gate/v1.md:656`, `.oss-scanner/threat_model.md:289`). |

### Reproduced regressions

- **C5 · P2** — On the base, the fd 2 case above was privileged and confirmable. The patch adds `forbidden stdin feed`. With `cat` standing in for `sudo true` and a regular file on stdin, Bash read all 10,279 original bytes. With `</dev/stderr` instead, it read only `hi\n`. Pair these cases in the tests so the genuine feed stays refused (`tests/test_policy_gate.py:582`).
- **T5 · P2** — Classify `"cat </dev/stdin" + "; ls" * 800 + " # |"` on Ubuntu 26.04, with both origins. The base returned `mutating`, confirmable. The patch returned `privileged`, rejected with `work budget exceeded`. Changing the comment to `# x` restored the base verdict. The second walk should spend the shared allowance when needed without counting comment text as a feed.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 212 / refuse-feed-behind-stdin-redirect

One concrete bypass survives the fix (`exec`). The red→green evidence holds.

## Findings

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/parse.py:357` (used at `src/nl_shell/gate/rules.py:598-600`): **the same bypass still works when `sudo` runs through `exec`.** On the patched tree, `echo hi | exec sudo tee /etc/y` is rejected with `FEED`. Each of these is `privileged` and **not rejected**, for typed input and for proposals:
  - `echo hi | exec sudo ls </dev/stdin`
  - `echo hi | exec sudo ls <&0`
  - `echo hi | (exec sudo tee /etc/y </dev/stdin)`
  - `echo hi | command exec sudo ls </dev/stdin`
  - `echo hi | exec env sudo ls <&0`
  - `echo hi | exec sudo tee /etc/y 2>/dev/null`, which does not touch descriptor 0 at all

  Real bash gives the command the pipe: `echo hi | exec cat </dev/stdin` prints `hi`. The cause is that bashwalker reports `unknown` for an `exec` with any redirect. The second walk only moves the redirect to `1<`, so `exec` still has one and the stdin is `unknown` again, never `pipe`. `with_kept_feeds` then reads that as "no feed". This breaks the brief's invariant: a command that is refused loses the refusal when a redirect that proves nothing is added. The brief excludes `exec …;`, the session form that affects *later* commands. Here the redirect is on the elevating command itself. If the builder reads the exclusion as covering this form too, the gap must at least be documented correctly (next bullet). No test in the patch uses `exec` with a command and a redirect.
- NEEDS-HUMAN [impl] — `.oss-scanner/threat_model.md:292`, `docs/design/specs/policy-gate/v1.md:698-705`: **the documents do not disclose that gap.** The threat model lists only a command "after `exec` with a redirect", which does not describe `exec sudo ls </dev/stdin`. The spec says without exception that redirects on the command "end the refusal only when they prove another stdin", which is false for the inputs above. Fix the code, or name this form as a residual gap in both places.

## Notes for the policy sign-off (no action asked of the builder)

- `src/nl_shell/gate/parse.py:163-180`: the rule also refuses redirects that do give another stdin. `echo hi | sudo tee /etc/y <~/in.txt` and `echo hi | sudo ls <&2` were accepted on the base, also when typed, and are now rejected with `FEED`. This follows §4.1 rule 1 as written (`~` and `<&2` prove nothing), so it is not a slip. The brief's lists do not include these two inputs, so they belong in the list of changed verdicts that the human approves.
- `src/nl_shell/gate/__init__.py:263-272`: the second walk also runs on lines with no §5 recipient, and `||` is enough to trigger it. `sort <~/x || true` followed by repeated `; ls` was first rejected ("work budget exceeded") at 5,517 bytes on the base and is now at 2,817 bytes (steps of 100 bytes). The patch documents this in §4.1 "Work limits", and it fails closed.

## Attempted and not refuted

- **Red→green, re-run here** with the pinned dependencies from `pyproject.toml`: `tests/test_policy_gate.py` gives 62 failed and 225 passed on the base sources, and 287 passed with the fix. This matches `gate-logs/C4-verify.log`. The new verdict tests call the public `classify`. One test patches `walk_without_unproven_stdin` to return `None`, only to check the fail-closed path. I did not re-run the full suite and rely on `gate-logs/T3-suite.log`.
- **Losing the refusal:** I put 20 redirect forms into the 37 line shapes of my sweep that are refused with `FEED` without a redirect (groups, subshells, loops, substitutions, process substitutions, functions, wrappers, sibling commands). Only the `exec` shape was accepted with one. The other shapes that lost `FEED` were still rejected, as unparseable. Multi-line here-document shapes were not covered by this sweep; the patch's own tests cover several.
- **Handing the feed to the wrong command:** 45 fed sibling commands in 5 arrangements beside an unfed `sudo ls </dev/stdin` or `<&0`. None gained `FEED`.
- **Changing or lowering other commands:** 21 fed `bash`, `sh`, `python3`, `xargs`, `cat`, `crontab`, unreadable-word and similar forms. Class, rejection and reasons for typed input, and class, rejection and `FEED` for proposals, are the same on base and patch.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs: model-proposed command text and typed shell commands, including redirects, here-documents, here-strings, and pipelines.

No finding. These inputs reach the policy gate at `src/nl_shell/gate/__init__.py:263`; checked the second walk, feed-preserving redirects, conservative fallback, and both-origin tests in `tests/test_policy_gate.py:552`. The frozen C4 evidence reports the new tests red before the fix and green after it; T3 reports the full suite green.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Decide whether new outright refusals belong in v1 — the compatibility clause explicitly covers class raises, and a refusal removes the option to confirm (`docs/design/specs/policy-gate/v1.md:45`, `docs/design/specs/policy-gate/v1.md:821`, `docs/design/adr/0013-policy-gate-v2.md:115`).
- [ ] C3 Change — Confirm prior art for the remaining paths — `brief.md:22` records merged and closed work for parse.py and rules.py only. The seven-path history query returned only the synthetic base, so precedent for the entry point, tests and three docs remains unsettled (see `src/nl_shell/gate/__init__.py:263`, `tests/test_policy_gate.py:546` and T2).
- [ ] C5 Causal adequacy — Keep an unrelated fd 2 here-document from blocking confirmation — both origins now reject `sudo true 2<<E </dev/stdin\nhi\nE` even though Bash retained the original stdin. The feed check counts every descriptor (`src/nl_shell/gate/rules.py:585`, `docs/design/specs/policy-gate/v1.md:696`).
- [ ] T5 Judgment — Extend the no-feed budget control to comments — a pipe character in a comment alone changed a confirmable `cat` list into a privileged rejection for both origins (`src/nl_shell/gate/__init__.py:266`, `tests/test_policy_gate.py:651`, `docs/design/specs/policy-gate/v1.md:656`).
- [ ] Validation — fitness-to-purpose — Decide whether to extend the inherited-feed presumption to commands and groups on the line — it protects both origins when stdin is uncertain, with extra refusals and a smaller effective work allowance (`brief.md:11`, `docs/design/specs/policy-gate/v1.md:656`, `.oss-scanner/threat_model.md:289`).
- [ ] `src/nl_shell/gate/parse.py:357` (used at `src/nl_shell/gate/rules.py:598-600`): **the same bypass still works when `sudo` runs through `exec`.** On the patched tree, `echo hi | exec sudo tee /etc/y` is rejected with `FEED`. Each of these is `privileged` and **not rejected**, for typed input and for proposals:
- [ ] `.oss-scanner/threat_model.md:292`, `docs/design/specs/policy-gate/v1.md:698-705`: **the documents do not disclose that gap.** The threat model lists only a command "after `exec` with a redirect", which does not describe `exec sudo ls </dev/stdin`. The spec says without exception that redirects on the command "end the refusal only when they prove another stdin", which is false for the inputs above. Fix the code, or name this form as a residual gap in both places.
- [ ] Separate #212’s fact correction from the proposed §5 change. The maintainer says “Its `</dev/stdin` form is fixed there” and “The gate gets the fix through #245” (`notes.json`). The issue accepts `unknown`. The remaining refusal gap is real (`src/nl_shell/gate/rules.py:563-582,1095-1096`), but §5 gives the presumption of an inherited feed specifically to shell-run text (`docs/design/specs/policy-gate/v1.md:690-695`). Revise `brief.md:8-11` to identify extending that presumption to top-level commands and groups as a policy decision for sign-off.
- [ ] The tracker requires “each input above has a vector with the corrected class or stdin fact.” `brief.md:9,48-51` requires only public verdicts. A return to `terminal` for `coproc` could pass those checks because `Result` exposes no stdin (`src/nl_shell/gate/__init__.py:74-79`). Pin the walker facts for `coproc` and the original redirect through `shell_layer` as in `tests/test_policy_gate.py:500-514`, and specify whether the issue’s vectors belong in the target corpus loaded at `tests/test_policy_gate.py:234-240`.
- [ ] The cases in `brief.md:31-44` let a line-wide feed match pass. §5 requires attribution to the receiving invocation, and the walker publishes no positions (`src/nl_shell/gate/parse.py:504-508`). Add a no-change control for both origins such as `echo hi | cat </dev/stdin; sudo ls </dev/stdin`. Only `cat` receives the pipe. The extra walk suggested at `brief.md:61` must not transfer its feed to `sudo`.
- [ ] Resolve the exception at `brief.md:44`. It freezes all reasons for `</dev/fd/0`, but the §4.1 precedent invoked at line 11 adds `FEED` even when that path already caused rejection (`tests/test_gate_bash_stdin.py:289-294,352-354`). Specify whether the top-level rule applies only to accepted redirects or require both reasons for this case.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Keep an unrelated fd 2 here-document from blocking confirmation — both origins now reject `sudo true 2<<E </dev/stdin\nhi\nE` even though Bash retained the original stdin. The feed check counts every descriptor (`src/nl_shell/gate/rules.py:585`, `docs/design/specs/policy-gate/v1.md:696`).; T5 Judgment — Extend the no-feed budget control to comments — a pipe character in a comment alone changed a confirmable `cat` list into a privileged rejection for both origins (`src/nl_shell/gate/__init__.py:266`, `tests/test_policy_gate.py:651`, `docs/design/specs/policy-gate/v1.md:656`).; `src/nl_shell/gate/parse.py:357` (used at `src/nl_shell/gate/rules.py:598-600`): **the same bypass still works when `sudo` runs through `exec`.** On the patched tree, `echo hi | exec sudo tee /etc/y` is rejected with `FEED`. Each of these is `privileged` and **not rejected**, for typed input and for proposals:; `.oss-scanner/threat_model.md:292`, `docs/design/specs/policy-gate/v1.md:698-705`: **the documents do not disclose that gap.** The threat model lists only a command "after `exec` with a redirect", which does not describe `exec sudo ls </dev/stdin`. The spec says without exception that redirects on the command "end the refusal only when they prove another stdin", which is false for the inputs above. Fix the code, or name this form as a residual gap in both places.. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
