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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (368 of 681 failed), green with it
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

Review issue #305, which makes the policy gate refuse inherited stdin feeds to elevating commands in shell text the gate reads.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines which invocations must be refused, which stdin replacements count as proof, and which original verdict details must survive for both origins. `brief.md:11`, `brief.md:19`, `docs/design/specs/policy-gate/v1.md:216`. |
| C2 Reproduction (red pre-fix) | PASS | The same fed-launcher input on the folded base was privileged and confirmable for typed input. Both origin cases failed the new refusal assertion. `tests/test_gate_bash_stdin.py:603`, `replay-red.log:32`, `gate-logs/C4-verify.log:23`. |
| C3 Change | PASS | The change stays within the approved scope for readable nested shell text and complete B′ text. The direct-input and unreadable-text controls kept their base verdicts in the focused replay. `src/nl_shell/gate/rules.py:897`, `src/nl_shell/gate/rules.py:1317`, `tests/test_gate_bash_stdin.py:764`. |
| C4 Verification (red→green) | PASS | With the same tests and pinned parser and walker, the folded base had 368 failures out of 681 and the patched target passed all 681. The replay matched the frozen gate. `pyproject.toml:20`, `replay-red.log:10612`, `replay-green.log:11`, `gate-logs/C4-verify.log:10637`. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve the base verdict when the existing 128-prefix `find -exec … {} +` fixture is wrapped in parentheses. For both origins, the extra pass spends the shared command budget and changes this benign fed script from destructive and confirmable to privileged and rejected, replacing all original reasons with the budget error. `src/nl_shell/gate/rules.py:1345`, `tests/test_gate_bash_stdin.py:758`. |
| T1 Structure | PASS | The public classifier remains the entry point, with wrapper exceptions in target policy and malformed-policy coverage. I also compared all 544 stored baseline verdicts to the pre-fix classifier for the same inputs and origins. `src/nl_shell/gate/__init__.py:138`, `targets/ubuntu-26.04/commands.toml:37`, `tests/test_gate_bash_stdin.py:828`. |
| T2 Shape | PASS | The spec, architecture and threat model cover the new refusal and its proof boundaries. The changed-path check confirmed that the security-sensitive changes include the threat model. `docs/design/specs/policy-gate/v1.md:607`, `docs/design/architecture/08-crosscutting-concepts.md:74`, `.oss-scanner/threat_model.md:283`, `gate-logs/T2-threat-model.log:10`. |
| T3 Runtime | PASS | The frozen suite recorded 7,481 passes and two skips. The local suite had 52 socket-related failures under the review sandbox, all reproduced on the folded base. `tests/test_reader.py:291`, `tests/test_teacher_endpoint.py:186`, `gate-logs/T3-suite.log:125`. |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and publish reruns `contribcheck`. The separate host-docs replay passed all six checker tests, immutability, link checks and the ADR index. `gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18`. |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and closed or rejected work by affected path before sign-off. The six-path Plan record omits the parser and architecture files, and the supplied single-commit snapshot cannot establish that history. `brief.md:24`, `src/nl_shell/gate/parse.py:162`, `docs/design/architecture/08-crosscutting-concepts.md:74`. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the Ubuntu 26.04 stdin proofs, documented residual risks and accepted false positives are suitable for a hard refusal in both origins — these determine which elevation requests users can still confirm. The evidence for real systemd stdin modes comes from the Plan observations. `brief.md:75`, `docs/design/specs/policy-gate/v1.md:295`, `.oss-scanner/threat_model.md:303`. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 305, iteration 5 rework

**Result:** the red→green proof holds. One concrete input breaks the fix, and two points need a human decision.

## Findings

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:1401-1411` (and `:1358-1361`): **a brace expansion supplies the `-exec`, and `sudo` gets the feed without a refusal.**
  - Failing case, inside `L <<< '…'`: `find . -name {x,-exec} sudo ls \;`. Bash passes `-name x -exec sudo ls ;`. The gate returns `destructive`, `rejected=False` for both origins, with neither `FEED` nor `requests elevation`.
  - Checked in real bash and find with `readlink /proc/self/fd/0` as the command: it printed the same pipe as the script's own stdin.
  - Cause: the option-value branch only acts when `value.text in exec_actions`. The text of `{x,-exec}` is not in that set, so the words after it are never judged.
  - The unreadable form also passes: `y=sudo; find . -name {x,-exec} $y ls \;` and `y=sudo; find . -maxdepth 0 {-exec,env} $y ls \;` are only `destructive`. The second goes through `:1358`, where `conservative` skips `$y`. Written without braces, `find . -name x -exec $y ls \;` is refused.
  - This contradicts sign-off item 1 and the new spec sentence that a word after such an expansion "counts as a command, also when the gate cannot read it". The threat model's residual gap (`.oss-scanner/threat_model.md:312-314`) covers only a *variable* that holds the action. Here `-exec` is visible in the source.
  - Suggested fix: treat a brace word whose parts can yield an exec action like an exec action, in both branches, and pin these three scripts for both origins.
- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:765` and `:902`: **the work-limit regression is fixed for plain `find` only.** Two other new `feed_only` readings still use up the shared allowance and lose the base verdict and reasons.
  - `L <<< 'setsid find . -exec <126 × "/usr/bin/env -i "> /usr/bin/true \;'`
  - `bash -c '<127 × "/usr/bin/env -i "> true $x' <<< y`
  - With 128 prefixes, the base gives `destructive`, not rejected, for both. The patch gives `privileged`, rejected, with only `could not class` and `command work budget exhausted`. Nothing in them elevates.
  - `x=1; find . -exec <128 prefixes> /usr/bin/true {} +` does the same, but sign-off item 3 allows a second reading when there is a `+`.
  - `test_long_find_action_keeps_its_verdict` (`tests/test_gate_bash_stdin.py:758`) covers only a plain top-level `find`, so the green suite does not show this. It contradicts the brief's "no input … loses a reason".
  - It fails closed and needs an absurdly long command. Decide whether to accept and document it, or ask for another round.
- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:723` (no such reading for an unresolved forwarding script): **an unreadable command word behind a forwarding script is not refused.**
  - `L <<< 'y=sudo; sh -c '\''"$@"'\'' _ "$y" ls'` is `destructive`, not rejected, and so is `sh -c '$0 ls' "$y"`. In the same script, `"$y" ls` and `sh -c '"$@"' _ env "$y" ls` are refused. With `readlink` as the value, the feed reached the command.
  - The spec requires a literal command word for these forms, and the brief excludes text the gate does not read today, so this may be intended. The threat model's residual list does not name it. Decide whether to document the gap or bring it into scope.

## Attempted and not refuted

- **Evidence.** I re-ran the bundle test with the pinned dependencies: 681 passed on the patch, and 368 failed / 313 passed on the base with the new test file. This matches `gate-logs/C4-verify.log`. The tests call the public `classify`, and the expected base verdicts are written out per command. I did not re-run the full suite; I only read its log.
- **Sign-off items 1, 2 and 4.** The `$x -name -exec $y` forms are refused, also behind `setsid` and `env`. `dpkg --pre-invoke su` is refused in every quoting I tried, and `dpkg -l sudo` is not. The backslash-newline false positive is documented and pinned.
- **Rule 1 (redirects).** Tried `{x}</dev/null`, `<&0-`, `<>`, `0<&1`, `<self/fd/0`, `$'…'` targets, globs, and `4<&0 <fd/4`. The last is rejected by the redirect rules.
- **Rules 2 and 3 (wrappers).** Tried clustered and attached options of `xargs` and `systemd-run`, abbreviations, `StandardInput…` properties, `chroot`, `ssh-agent` and `busybox`.
- **Names and loader variables.** Tried `BASH_CMDS`, `printf -v`, `declare`, `${!n:=…}`, `set -a` with `for`, `read` and `:=`, and `set -k`. I found no form that kept a data-name exemption it should have lost.
- **Data names.** I suspected that `apt-get -o KEY= su` runs `su` as a hook. In apt 3.2.2, `apt-config dump` shows that apt does not take the next word as the value, so this is not a finding.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory review — security-review — NOT COMPLETED

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-advisory-security-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Preserve the base verdict when the existing 128-prefix `find -exec … {} +` fixture is wrapped in parentheses. For both origins, the extra pass spends the shared command budget and changes this benign fed script from destructive and confirmable to privileged and rejected, replacing all original reasons with the budget error. `src/nl_shell/gate/rules.py:1345`, `tests/test_gate_bash_stdin.py:758`.
- [ ] T5 Judgment — Confirm merged and closed or rejected work by affected path before sign-off. The six-path Plan record omits the parser and architecture files, and the supplied single-commit snapshot cannot establish that history. `brief.md:24`, `src/nl_shell/gate/parse.py:162`, `docs/design/architecture/08-crosscutting-concepts.md:74`.
- [ ] Validation — fitness-to-purpose — Decide whether the Ubuntu 26.04 stdin proofs, documented residual risks and accepted false positives are suitable for a hard refusal in both origins — these determine which elevation requests users can still confirm. The evidence for real systemd stdin modes comes from the Plan observations. `brief.md:75`, `docs/design/specs/policy-gate/v1.md:295`, `.oss-scanner/threat_model.md:303`.
- [ ] `src/nl_shell/gate/rules.py:1401-1411` (and `:1358-1361`): **a brace expansion supplies the `-exec`, and `sudo` gets the feed without a refusal.**
- [ ] `src/nl_shell/gate/rules.py:765` and `:902`: **the work-limit regression is fixed for plain `find` only.** Two other new `feed_only` readings still use up the shared allowance and lose the base verdict and reasons.
- [ ] `src/nl_shell/gate/rules.py:723` (no such reading for an unresolved forwarding script): **an unreadable command word behind a forwarding script is not refused.**
- [ ] leaf produced no usable verdict (needs a human) — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.
- [ ] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] C3 Change — Decide whether to accept the extra refusal for ordinary relative files named `stdin` or `0` because those names can also resolve to descriptor paths. Bash opened the ordinary file for `./stdin` in the local check, while the gate excludes the name from its redirect proof (brief.md:40, src/nl_shell/gate/parse.py:162, docs/design/specs/policy-gate/v1.md:228).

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
- Iteration delta (if iterating): Human decision: one more build round, to close the brace gap (point 1) "and others that make sense". The choice of points 2 to 5 is AI-decided under that instruction. Keep the iteration 6 design and tests; change only the following. All scripts below run as `L <<< '<S>'`, line numbers are from the iteration 6 patch. 1. Braces, main fix (`src/nl_shell/gate/rules.py:1358-1361`, `:1401-1411`): a brace list whose source shows the action or the command must not hide the feed. The gate compares the whole word (`{x,-exec}`) with the exec actions, so it judges none of the words after it. Add `forbidden stdin feed`, `privileged` and the rejection for both origins, and keep every base reason, for: - `find . -name {x,-exec} sudo ls \;` - `y=sudo; find . -name {x,-exec} $y ls \;` - `y=sudo; find . -maxdepth 0 {-exec,env} $y ls \;` - `find . {-exec,sudo} ls \;` and `find . -name {x,-exec,sudo} ls \;` (the list also holds the command) The same applies to `-execdir`, and to a list that only builds the action, such as `-exe{c,c}` as an option value. 2. Braces behind a wrapper: `timeout {5,sudo} ls` has `requests elevation` but no `forbidden stdin feed`, so typed input can still be confirmed. In real bash the command gets the feed. Refuse it for both origins. `env {-i,sudo} ls` and `nohup {sudo,ls}` are refused already; pin them. 3. Do not overreach. These keep their exact base verdict and reasons in both origins; pin them: `find . -name {a,b} -name sudo`, `find . -name {x,-name} sudo`, `find /usr/{bin,sbin} -name x`, `find /usr/{bin,sbin} -exec true \;`. A variable that holds the whole action (`find . -name $x sudo ls \;`) stays the documented gap. 4. Docs, no code: name these open gaps in the residual list of `.oss-scanner/threat_model.md` and in policy-gate v1 §4.1. (a) An unreadable command word behind a forwarding script: `y=sudo; sh -c '"$@"' _ "$y" ls` and `sh -c '$0 ls' "$y"`. The gate needs a literal command word there. (b) `y=sudo; xargs -a {f,-E} x $y ls`, beside the listed `xargs -a $x -I $y ls`. Also make the §4.1 sentence on an expansion that becomes an action ("The word after it then counts as a command") match what the code does after points 1 and 2. 5. Work limit, docs only: do not change the allowance or the readings for it. State in policy-gate v1, where the command allowance is described, that the extra reading for the feed spends the same allowance. So a harmless fed command with about 126 or more chained `/usr/bin/env -i` prefixes can be refused with only the budget error, in `(find . -exec … {} +)`, `setsid find . -exec … \;` and `bash -c '… $x' <<< y`. It fails closed. This is an explicit exception to "no input loses a reason" in the brief. `test_long_find_action_keeps_its_verdict` must stay green, and point 1 must not lower these limits. Leave the refusal of relative files named `stdin` or `0` as it is.
- By / date: Eduard Ralph / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
