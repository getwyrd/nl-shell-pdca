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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (107 of 376 failed), green with it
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

Issue #212 asks the policy gate to keep refusing an established stdin feed behind a redirect while leaving unrelated commands eligible for confirmation.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether v1 may extend the inherited-feed presumption to top-level commands and groups — the change adds outright refusals for both origins, while compatibility explicitly covers class raises (`brief.md:11`, `docs/design/specs/policy-gate/v1.md:699`, `docs/design/specs/policy-gate/v1.md:833`, `docs/design/adr/0013-policy-gate-v2.md:115`). |
| C2 Reproduction (red pre-fix) | PASS | With production changes stashed, the piped `sudo tee` with `</dev/stdin` remained confirmable for both origins and lacked the feed reason (`tests/test_policy_gate.py:631`, `gate-logs/C4-verify.log:104`, `gate-logs/C4-verify.log:188`). |
| C3 Change | NEEDS-HUMAN | Confirm prior work on the remaining changed paths, especially `src/nl_shell/gate/__init__.py:265` — `brief.md:22` records merged and closed work for parse.py and rules.py only, and the disposable copy has one base commit and no PR history. |
| C4 Verification (red→green) | PASS | I reproduced 107 failures and 269 passes before restoring the fix, then 376 passes with the exact patch and all three parser pins (`pyproject.toml:20`, `gate-logs/C4-verify.log:17`, `gate-logs/C4-verify.log:8928`). |
| C5 Causal adequacy | PASS | Bash with `cat` retained the pipe through direct and group redirects. Both classifier origins refused those cases and kept the unrelated pipe, escaped `exec`, spaced delimiter and fd 2 controls confirmable (`tests/test_policy_gate.py:632`, `tests/test_policy_gate.py:663`, `tests/test_policy_gate.py:669`, `tests/test_policy_gate.py:681`). |
| T1 Structure | PASS | Each invocation uses its own position in the cached second walk, and mismatched command lists cannot silently transfer a permissive verdict (`src/nl_shell/gate/__init__.py:283`, `src/nl_shell/gate/parse.py:485`). |
| T2 Shape | PASS | The threat model names residual risks and the architecture explains when ordinary file input stays confirmable, satisfying the documentation requirement (`AGENTS.md:69`, `.oss-scanner/threat_model.md:293`, `docs/design/architecture/08-crosscutting-concepts.md:74`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen suite recorded 7,975 passes and two skips (`gate-logs/T3-suite.log:132`). After restoring terminal dependencies, sandbox socket denials still prevented 52 local tests from passing (`tests/test_reader.py:291`, `tests/test_teacher_endpoint.py:186`). |
| T4 Contribution | N/A | The PR description is drafted after Check and publish reruns the contribution audit (`gate-logs/T4-contribution.log:10`). I separately reproduced six passing docs tests, successful immutability checks, 94 working links and a clean 30-ADR index (`gate-logs/host-docs.log:18`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Avoid the extra unbudgeted tree walk and test actual work — both origins visited 5,459 nodes with zero allowance remaining, yet the no-pipe test checks only the verdict (`brief.md:66`, `src/nl_shell/gate/parse.py:368`, `src/nl_shell/gate/parse.py:455`, `tests/test_policy_gate.py:717`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the remaining gaps and false refusals are acceptable for release — group here-documents without a pipe can still reach confirmation, while a mismatch between walks can refuse unrelated commands (`.oss-scanner/threat_model.md:289`, `.oss-scanner/threat_model.md:298`). |

**T5 reproduction.** I called the public classifier for `ubuntu-26.04` with `"sudo ls file </dev/stdin" + "; ls" * 1362 + " # | >("`, counting yields from the original `_nodes` and reading `WalkBudget.remaining` at entry to and return from `piped_without_unproven`. For both typed and proposed input the balance stayed at zero and the result was confirmable. The only pipe character was in the comment. The preliminary traversal finishes before the pipe check, so the charge for the later bashwalker call never applies (`src/nl_shell/gate/parse.py:455`, `src/nl_shell/gate/parse.py:474`). Preserve the no-feed verdict while avoiding the extra traversal.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 212

**Result:** no input under "Must be refused" gets past the fix, and the red→green evidence is genuine. I found one new false refusal the builder can fix, and one policy effect for sign-off.

## Findings

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/parse.py:382-391` (used at `:451-453`): **a lone `exec` that has options is mistaken for `exec COMMAND`, so an unrelated `sudo` is refused as fed.** `_exec_of_command` only checks that `exec` is not the last word. It therefore accepts `exec --`, `exec -c` and `exec -a x`, which start no command and leave their redirects on the shell.
  - Failing case: `echo hi | { exec -- </etc/hostname; sudo ls; }` was `privileged`, not rejected, on the base. It is now rejected with `forbidden stdin feed` in both origins. `exec -a x </etc/hostname` and `exec -c </etc/hostname` in the same place do the same.
  - The refusal is wrong. With `cat` for `sudo ls`, real bash prints the content of `/etc/hostname`, not `hi`, for the `--` and `-a x` forms.
  - The plain spelling `echo hi | { exec </etc/hostname; sudo ls; }` is still not rejected, so the verdict depends on an option that changes nothing.
  - This contradicts the function's docstring, the "False for all when … a lone `exec`" promise at `parse.py:446-448`, and `docs/design/specs/policy-gate/v1.md:710-712`. The brief also puts a lone `exec …;` out of scope. The tests cover only `exec 2>/dev/null; sudo ls`.
  - It errs on the strict side and the input is rare, so severity is low. Fix: skip `exec`'s own options (`-c`, `-l`, `-a NAME`, `--`) before deciding that a command follows, and add these forms as controls.
- NEEDS-HUMAN [human] — `src/nl_shell/gate/parse.py:216-219`, `docs/design/specs/policy-gate/v1.md:699-701`: **with a pipe on the line, a copy of a descriptor that is not the feed is now refused too.** `echo hi | sudo ls <&2` was confirmable on the base and is now rejected with `forbidden stdin feed` in both origins, although bash gives `sudo` the original stderr (checked with `cat <&2`). This follows from §4.1 rule 1 ("Any other copy (`<&2`, `0<&0-`) proves nothing"), which the brief adopts, so it is not a coding error. It does refuse a command that no feed reaches, while the brief's similar control `sudo true 0<&2 2<<EOF` stays confirmable. Accept it knowingly as part of the policy decision the brief leaves to sign-off.

## Attempted to refute; could not

- **The evidence.** I re-ran `tests/test_policy_gate.py` with the pinned bashwalker 0.2.1, tree-sitter 0.27.0 and tree-sitter-bash 0.25.1. On the base source with the new tests, 107 failed and 269 passed. On the patched source, 376 passed. Both match `gate-logs/C4-verify.log`. The tests call the public `classify`, not a copy of the logic (`tests/test_policy_gate.py:629-630`). I did not re-run the full suite; for that I rely on `gate-logs/T3-suite.log`.
- **Bypasses.** I ran about 250 lines through both trees, in both origins. They covered wrappers, `exec` spellings, groups, loops, substitutions, `>(…)`, `|&`, target spellings, descriptor shuffles, here-feeds on descriptors 1 and 2, and backslash-newlines. The confirmable cases I found where a feed can still reach `sudo` are the residual gaps named at `.oss-scanner/threat_model.md:294-305`.
- **The carried-forward findings.** An unrelated descriptor 2 here-document, a `|` in a comment, `e\xec`, and `<< E` with a blank no longer cause a false refusal.
- **`bash -c TEXT` with the pipe inside the text.** The verdict is the same with and without the redirect, and unchanged from the base.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs: model proposed commands and typed command text; command words, redirects, here-feeds, and shell syntax they contain.

No finding. These inputs reach the new stdin feed inference and §5 refusal in `src/nl_shell/gate/parse.py:433` and `src/nl_shell/gate/rules.py:1120`. Checked command and group redirects, `exec` forms, feed transfer between descriptors, unrelated pipes, no-feed controls, both origins, and shared work-budget exhaustion against the patch tests and frozen gate logs. The patch's attacker-reachable cases are covered; the full suite passed (7,975 passed, 2 skipped).

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Decide whether v1 may extend the inherited-feed presumption to top-level commands and groups — the change adds outright refusals for both origins, while compatibility explicitly covers class raises (`brief.md:11`, `docs/design/specs/policy-gate/v1.md:699`, `docs/design/specs/policy-gate/v1.md:833`, `docs/design/adr/0013-policy-gate-v2.md:115`).
- [ ] C3 Change — Confirm prior work on the remaining changed paths, especially `src/nl_shell/gate/__init__.py:265` — `brief.md:22` records merged and closed work for parse.py and rules.py only, and the disposable copy has one base commit and no PR history.
- [ ] T5 Judgment — Avoid the extra unbudgeted tree walk and test actual work — both origins visited 5,459 nodes with zero allowance remaining, yet the no-pipe test checks only the verdict (`brief.md:66`, `src/nl_shell/gate/parse.py:368`, `src/nl_shell/gate/parse.py:455`, `tests/test_policy_gate.py:717`).
- [ ] Validation — fitness-to-purpose — Decide whether the remaining gaps and false refusals are acceptable for release — group here-documents without a pipe can still reach confirmation, while a mismatch between walks can refuse unrelated commands (`.oss-scanner/threat_model.md:289`, `.oss-scanner/threat_model.md:298`).
- [ ] `src/nl_shell/gate/parse.py:382-391` (used at `:451-453`): **a lone `exec` that has options is mistaken for `exec COMMAND`, so an unrelated `sudo` is refused as fed.** `_exec_of_command` only checks that `exec` is not the last word. It therefore accepts `exec --`, `exec -c` and `exec -a x`, which start no command and leave their redirects on the shell.
- [ ] `src/nl_shell/gate/parse.py:216-219`, `docs/design/specs/policy-gate/v1.md:699-701`: **with a pipe on the line, a copy of a descriptor that is not the feed is now refused too.** `echo hi | sudo ls <&2` was confirmable on the base and is now rejected with `forbidden stdin feed` in both origins, although bash gives `sudo` the original stderr (checked with `cat <&2`). This follows from §4.1 rule 1 ("Any other copy (`<&2`, `0<&0-`) proves nothing"), which the brief adopts, so it is not a coding error. It does refuse a command that no feed reaches, while the brief's similar control `sudo true 0<&2 2<<EOF` stays confirmable. Accept it knowingly as part of the policy decision the brief leaves to sign-off.
- [ ] Separate #212’s fact correction from the proposed §5 change. The maintainer says “Its `</dev/stdin` form is fixed there” and “The gate gets the fix through #245” (`notes.json`). The issue accepts `unknown`. The remaining refusal gap is real (`src/nl_shell/gate/rules.py:563-582,1095-1096`), but §5 gives the presumption of an inherited feed specifically to shell-run text (`docs/design/specs/policy-gate/v1.md:690-695`). Revise `brief.md:8-11` to identify extending that presumption to top-level commands and groups as a policy decision for sign-off.
- [ ] The tracker requires “each input above has a vector with the corrected class or stdin fact.” `brief.md:9,48-51` requires only public verdicts. A return to `terminal` for `coproc` could pass those checks because `Result` exposes no stdin (`src/nl_shell/gate/__init__.py:74-79`). Pin the walker facts for `coproc` and the original redirect through `shell_layer` as in `tests/test_policy_gate.py:500-514`, and specify whether the issue’s vectors belong in the target corpus loaded at `tests/test_policy_gate.py:234-240`.
- [ ] The cases in `brief.md:31-44` let a line-wide feed match pass. §5 requires attribution to the receiving invocation, and the walker publishes no positions (`src/nl_shell/gate/parse.py:504-508`). Add a no-change control for both origins such as `echo hi | cat </dev/stdin; sudo ls </dev/stdin`. Only `cat` receives the pipe. The extra walk suggested at `brief.md:61` must not transfer its feed to `sudo`.
- [ ] Resolve the exception at `brief.md:44`. It freezes all reasons for `</dev/fd/0`, but the §4.1 precedent invoked at line 11 adds `FEED` even when that path already caused rejection (`tests/test_gate_bash_stdin.py:289-294,352-354`). Specify whether the top-level rule applies only to accepted redirects or require both reasons for this case.
- [ ] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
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
- Iteration delta (if iterating): Fix one bug before this is accepted; keep the second-walk approach and the rest of the patch. What is wrong: `_exec_of_command` (`src/nl_shell/gate/parse.py:382-391` in the patched tree) only checks that `exec` is not the last word. A lone `exec` with options but no command is therefore taken for `exec COMMAND`, and an unrelated `sudo` on the line is refused as fed. Reproduced at sign-off for both origins: `echo hi | { exec -- </etc/hostname; sudo ls; }`, and the same with `exec -c` and `exec -a x`, are `privileged` and not rejected on the base, but rejected with `forbidden stdin feed` on the patch. In real bash the next command reads /etc/hostname, not the pipe. The plain `exec </etc/hostname` form is not rejected. This contradicts the function's docstring and the new §5 text in `docs/design/specs/policy-gate/v1.md` about a lone `exec` with redirects. What to change: account for `exec`'s own options (`-c`, `-l`, `-a NAME`, `--`, and combined forms) before deciding that a command follows. A lone `exec` with options must get the same verdict as a plain lone `exec`. Tests: add the three forms above as no-change controls for both origins. `echo hi | exec -a x sudo ls </dev/stdin` must stay refused; add refused cases for `exec -c sudo ...` and `exec -- sudo ...` too.
- By / date: Eduard Ralph / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
