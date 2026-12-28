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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (564 of 971 failed), green with it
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

Issue #305 fixes missing Ubuntu 26.04 policy-gate refusals when an elevating command can inherit a feed from shell text the gate reads.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines which inputs require hard refusal, what proves stdin was replaced, and which original verdicts must survive for both origins (`brief.md:11`, `brief.md:36`). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the classifier ran and failed the inherited-feed assertions. The typed elevation case returned `privileged` with `rejected=False` (`tests/test_gate_bash_stdin.py:293`, `review-red.log:21`). |
| C3 Change | PASS | The rejected and accepted controls cover the requested nested stdin and complete `bash -c` boundaries, and check that original reasons survive (`tests/test_gate_bash_stdin.py:289`, `tests/test_gate_bash_stdin.py:766`, `tests/test_gate_bash_stdin.py:933`). |
| C4 Verification (red→green) | PASS | On the folded base, 564 of 971 tests failed with the production patch stashed. After restoration, all 971 passed with the pinned parser and walker. The frozen gate recorded the same counts (`gate-logs/C4-verify.log:25`, `gate-logs/C4-verify.log:16030`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve target names formed by interior numbers while keeping brace work bounded. Endpoint sampling can drop a digit-bearing wrapper name before the feed check considers it (`src/nl_shell/gate/braces.py:174`, `src/nl_shell/gate/rules.py:835`, `targets/ubuntu-26.04/commands.toml:188`). |
| T1 Structure | PASS | Nested assessments share the walk and command budgets, and malformed wrapper proofs fail closed at policy load (`src/nl_shell/gate/__init__.py:207`, `src/nl_shell/gate/rules.py:239`, `tests/test_gate_bash_stdin.py:1158`). |
| T2 Shape | PASS | The changed security surface has matching sections in the threat model, spec and architecture. The threat-model path check and host docs checks passed on rerun (`.oss-scanner/threat_model.md:283`, `docs/design/specs/policy-gate/v1.md:216`, `docs/design/architecture/08-crosscutting-concepts.md:74`). |
| T3 Runtime | PASS | The frozen suite passed 7,771 tests with two skips. The local suite passed 7,718, with 52 socket-related failures that also reproduced on the base and three skips (`gate-logs/T3-suite.log:129`, `review-suite.log:2372`, `tests/test_reader.py:291`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check. The contribution audit runs at publish, and the separate host docs gate passed (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:21`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether the Ubuntu target can rely on the documented name and wrapper proofs, given the remaining assumptions about inherited functions, replaced executables, symlinks and service-manager stdin (`.oss-scanner/threat_model.md:289`, `.oss-scanner/threat_model.md:310`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the added hard refusals protect elevation while leaving the supported interactive workflows usable with the documented stdin redirect and wrapper exceptions (`docs/design/specs/policy-gate/v1.md:228`, `docs/design/specs/policy-gate/v1.md:348`). |

**Brace range evidence.** With the harmless word `item{-10..10}`, Bash 5.3.9 emitted 21 words including `item0`. The scanner emitted eight and omitted `item0`. The signed-endpoint comparison keeps its inputs at eight members or fewer, and the `run0` case has a single member. The threat model’s claim that a brace list cannot hide a target name needs to account for interior members (`tests/test_gate_bash_stdin.py:521`, `tests/test_gate_bash_stdin.py:1056`, `.oss-scanner/threat_model.md:300`).

**Prior art and ordering.** Checked main’s commit history for all nine affected paths. The relevant merged changes include the original feed rule, readable stdin scripts, inherited cwd and the loader floor. The sole closed-unmerged PR, #227, touched a workflow outside those nine paths. The matching prerequisite PRs #313, #314 and #315 were open at review time. The disposable review target contained their folded base `4786094`, and the restored patch matched the supplied diff. [#282](https://github.com/getwyrd/nl-shell/pull/282) · [#294](https://github.com/getwyrd/nl-shell/pull/294) · [#312](https://github.com/getwyrd/nl-shell/pull/312) · [#227](https://github.com/getwyrd/nl-shell/pull/227) · [#313](https://github.com/getwyrd/nl-shell/pull/313) · [#314](https://github.com/getwyrd/nl-shell/pull/314) · [#315](https://github.com/getwyrd/nl-shell/pull/315)

**Wrapper evidence.** Harmless descriptor probes saw `/dev/null` for default `xargs` and `find -ok`, and the original pipe for `xargs -a FILE`. The sandbox denied access to the systemd user bus. The systemd mode evidence comes from classifier fixtures and the prior live check on systemd 259 recorded in `brief.md:76`. To repeat the two basic modes on the reference host with a running user manager, run these from a writable scratch directory. Expect a `pipe:[…]` in the first case and `/dev/null` in the second.

```sh
printf 'probe\n' | systemd-run --user --wait --collect --quiet --pipe /usr/bin/readlink /proc/self/fd/0
printf 'probe\n' | systemd-run --user --wait --collect --quiet \
  --property="StandardOutput=append:$PWD/review-systemd-fd.log" /usr/bin/readlink /proc/self/fd/0
tail -n 1 review-systemd-fd.log
```

**Local runtime caveat.** The sandbox denied TCP and Unix socket creation. All 52 affected reader and teacher tests failed again with the patch stashed. The request to rerun the loopback test outside the sandbox was rejected (`review-socket-baseline.log`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 305, iteration 9

`S` runs as `L <<< '<S>'`, as in the brief. Lines are from the patched target.

## Refuted

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/braces.py:20-21`, `:168-169`: **a range number with 19 or more digits hides the command, and the feed refusal is lost.** `_INTEGERS` and `_LETTERS` accept at most 18 digits. For a longer number `_range` returns `None`, which means "bash takes it for text". But bash 5.3.9 ignores the leading zeros and expands the list, so the gate fails open where it should raise `Unfollowed`.
  - `flock {a..Z..0000000000000000005}sudo ls` (19 digits) is `destructive`, not rejected and without `forbidden stdin feed`, for `typed` and `proposal`. The same script with 18 digits is refused.
  - In real bash the 19-digit list makes `asudo` and `sudo`. With a harmless stub named `sudo` on `PATH`, `bash --norc <<< "$S"` started the stub, and its fd 0 was the script's pipe.
  - The same hole reopens both range fixes that earlier sign-offs asked for. `flock run{+0000000000000000000..+0} $y ls` makes `run0` in bash and is not refused. Neither is `find . -name {a..Z..0000000000000000005}-exec sudo ls \;`, nor `setsid {a..Z..0000000000000000005}sudo ls`.
  - Suggested fix: ignore leading zeros when reading the number (keep them for the padding width), and raise `Unfollowed` for a body that has the shape of a range but a number the scan does not read. Pin the first two scripts for both origins.
- NEEDS-HUMAN [impl] — `tests/test_gate_bash_stdin.py:1056-1066`, `:1048-1053`: **the comparison with real bash cannot find the defect above.** The padding test uses at most two leading zeros and only the step `+02`. The random test builds its words from short fixed pieces. Add ends and steps with 18, 19 and more digits, for number and letter ranges.

## Notes, no action required

- `docs/design/specs/policy-gate/v1.md:269-271` and `.oss-scanner/threat_model.md:304` say that the gate makes the words bash makes and rejects a list it cannot follow. That is not true for the ranges above. It becomes true with the code fix, so no separate docs change is needed.
- The listed gaps name only *a variable* among the arguments of an unclassified command. A glob does the same: `flock f /usr/bin/sud? ls` stays `destructive` and is not refused. The base gives the same verdict, and both documents say their lists are not complete.

## Attempted to refute; could not

- **Red to green.** I reproduced it with the pinned `bashwalker` 0.2.1 and tree-sitter versions: 971 passed on the patch, 564 failed and 407 passed on the base. This matches `gate-logs/C4-verify.log`. The refusal and no-overreach tests go through the public `classify`.
- **The expected base verdicts in the test tables.** I ran all 402 table cases for both origins on the base (804 verdicts). All equal the recorded `Before` values, so these tests do check that base reasons survive.
- **"The feed only adds".** 15,000 random commands in both origins (30,000 verdicts), base against patch: no reason lost, no lower class, no rejection dropped, and no new reason except `forbidden stdin feed`.
- **Brace expansion.** About 18,400 random words from short pieces, compared with real bash. The mismatches I inspected came from my harness (`$$`, `$-`, and quoting the words a second time), not from the gate. The harness had no numbers of 19 or more digits.
- **Rule 1 redirects.** Copies through descriptor 4 (`exec 4<&0; cd /dev/fd; sudo ls <4`), `/proc` paths and quoted `stdin` are all rejected, some by an existing redirect rule instead of the feed rule.
- **Trust in names.** `BASH_CMDS`, `printf -v`, `read`, namerefs, `set -k`, `enable -f` and `LD_PRELOAD` built from parts: whenever the gate still saw `sudo`, the feed refusal was added.
- **Stalls.** 17 crafted inputs of 1 to 7 KB each finished in 0.1 s or less on the patch.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory review — security-review — NOT COMPLETED

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-advisory-security-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Preserve target names formed by interior numbers while keeping brace work bounded. Endpoint sampling can drop a digit-bearing wrapper name before the feed check considers it (`src/nl_shell/gate/braces.py:174`, `src/nl_shell/gate/rules.py:835`, `targets/ubuntu-26.04/commands.toml:188`).
- [ ] T5 Judgment — Decide whether the Ubuntu target can rely on the documented name and wrapper proofs, given the remaining assumptions about inherited functions, replaced executables, symlinks and service-manager stdin (`.oss-scanner/threat_model.md:289`, `.oss-scanner/threat_model.md:310`).
- [ ] Validation — fitness-to-purpose — Decide whether the added hard refusals protect elevation while leaving the supported interactive workflows usable with the documented stdin redirect and wrapper exceptions (`docs/design/specs/policy-gate/v1.md:228`, `docs/design/specs/policy-gate/v1.md:348`).
- [ ] `src/nl_shell/gate/braces.py:20-21`, `:168-169`: **a range number with 19 or more digits hides the command, and the feed refusal is lost.** `_INTEGERS` and `_LETTERS` accept at most 18 digits. For a longer number `_range` returns `None`, which means "bash takes it for text". But bash 5.3.9 ignores the leading zeros and expands the list, so the gate fails open where it should raise `Unfollowed`.
- [ ] `tests/test_gate_bash_stdin.py:1056-1066`, `:1048-1053`: **the comparison with real bash cannot find the defect above.** The padding test uses at most two leading zeros and only the step `+02`. The random test builds its words from short fixed pieces. Add ends and steps with 18, 19 and more digits, for number and letter ranges.
- [ ] leaf produced no usable verdict (needs a human) — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.
- [ ] size backstop — this slice is behaving oversized: 5 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Human decision: one final narrow build round. Keep the iteration 9 design, tests and docs; change only the following. Line numbers are from the iteration 9 patch. Scripts run as `L <<< '<S>'`. 1. Long range numbers (`src/nl_shell/gate/braces.py:20-21`, `:168-169`): the patterns read at most 18 digits, and for a longer number `_range` returns None, which means "text". Bash 5.3.9 ignores leading zeros and expands the list, so the gate fails open. A body that has the shape of a number or letter range but holds an end or step with more digits than the scan reads must raise `Unfollowed`, so that the command is refused; reading the number without its leading zeros is fine too, if the padding width stays right. Refuse with `forbidden stdin feed`, for both origins and with every base reason kept: `flock {a..Z..0000000000000000005}sudo ls`, `setsid {a..Z..0000000000000000005}sudo ls`, `find . -name {a..Z..0000000000000000005}-exec sudo ls \;` and `y=sudo; flock run{+0000000000000000000..+0} $y ls`. 2. Test (`tests/test_gate_bash_stdin.py:1048-1066`): in the comparison with real bash, add ends and steps with 18, 19 and more digits, with and without a sign, for number and letter ranges. A list the gate does not follow counts as a pass there; a list it takes for text while bash expands it is a failure. At sign-off about 6,950 range forms were compared with bash 5.3.9: all 1,036 mismatches held a number of 19 or more digits, so no other change to the range reader is expected. 3. Docs only: the gate reads the first four and last four numbers of a range with more than eight, so an inner number can hide a name such as `run0` before an unreadable command word (`y=sudo; flock run{-10..10} $y ls`). Do not change the sampling. Correct the sentence "A brace list cannot hide an action or a command that it holds" in `.oss-scanner/threat_model.md:300`, and name this gap there and under *Open gaps* in policy-gate v1 §4.1. Check: the security-review leaf crashed on iterations 8 and 9 and last completed on iteration 7. The next sign-off needs a completed security review of the result. Stopping rule: this is meant to be the last round for brace handling. A later brace finding whose verdict is no worse than on the base goes to a follow-up issue, not to another build round.
- By / date: Eduard Ralph / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
