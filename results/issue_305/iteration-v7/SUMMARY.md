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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (445 of 798 failed), green with it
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

Fix issue #305 so the policy gate refuses elevation when a command can inherit a shell’s stdin feed.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Both origins have a falsifiable refusal criterion, a defined set of stdin replacements, and explicit limits on which shell text is covered (brief.md:11, brief.md:19, docs/design/specs/policy-gate/v1.md:216). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the typed launcher case remained privileged and could still be confirmed. The frozen trace shows the same failed rejection assertion (tests/test_gate_bash_stdin.py:662, gate-logs/C4-verify.log:60). |
| C3 Change | PASS | The patch stays on the inherited-feed policy surface. All 648 stored case-and-origin baselines matched the supplied base, and the patched suite checked the expected refusal and preservation of reasons (tests/test_gate_bash_stdin.py:241, tests/test_gate_bash_stdin.py:287). |
| C4 Verification (red→green) | PASS | The independent run with the pinned walker and parser gave 445 test failures before the fix and 798 passes after restoration, matching both frozen legs (pyproject.toml:20, gate-logs/C4-verify.log:23, gate-logs/C4-verify.log:12641). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Make the brace scan agree with Bash before using it to judge feed recipients. In a harmless Bash 5.3.9 argv comparison, the middle word of `left{Y..a..3}right` was `leftright` in Bash and `left\right` in the gate. This changes which word the gate can recognize (src/nl_shell/gate/braces.py:146, src/nl_shell/gate/rules.py:785). |
| T1 Structure | PASS | The classifier can account for an inherited feed while retaining the walker’s local stdin facts and the shared work allowance. This preserves the existing launch and refusal boundaries (src/nl_shell/gate/rules.py:527, src/nl_shell/gate/rules.py:755, docs/design/specs/policy-gate/v1.md:618). |
| T2 Shape | PASS | The threat model, policy spec, and architecture cover the new refusal and its limits. The frozen scanner and independent changed-path check agree that the threat model was updated with the security-sensitive paths (gate-logs/T2-threat-model.log:10, .oss-scanner/threat_model.md:283, docs/design/architecture/08-crosscutting-concepts.md:74). |
| T3 Runtime | PASS | The frozen full suite passed 7,598 tests with two skips. The local suite passed 7,545 with three skips and hit 52 sandbox socket permission failures in the unchanged reader and teacher transport tests (gate-logs/T3-suite.log:127, review-suite.log:757, tests/test_reader.py:291). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish. The host documentation check passed, including the independent rerun of immutability, checker tests, links, and ADR index (gate-logs/T4-contribution.log:10, gate-logs/host-docs.log:21). |
| T5 Judgment | NEEDS-HUMAN | Confirm merged and closed/rejected prior art for the parser, brace scanner, and architecture paths before sign-off. The Plan records the search for six affected paths, and the supplied target has only a synthetic base commit to check for the other three (brief.md:24, src/nl_shell/gate/parse.py:162, src/nl_shell/gate/braces.py:28, docs/design/architecture/08-crosscutting-concepts.md:74). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether to accept the documented hard refusals and remaining feed gaps on Ubuntu 26.04, because this changes which commands can reach confirmation for both typed input and proposals (brief.md:27, docs/design/specs/policy-gate/v1.md:313, .oss-scanner/threat_model.md:307). |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 305

**Result:** the red→green evidence holds. I found two defects in the new brace-list code, and both can be fixed by iterating. Scripts below run as `L <<< '<S>'` on the target `ubuntu-26.04`.

## Findings

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:396` (called from `:781` and `:1127`; step cap at `src/nl_shell/gate/braces.py:16`): **brace scanning is not charged to the work allowance, so a short input stalls the gate for about 25 seconds.** Every wrapper with an inherited feed calls `read_lists`, and `_made` then expands every word of the rest of the argv, including lists after the command. A list that makes more than 1,024 words raises `Unfollowed`. `lru_cache` does not cache exceptions, so each wrapper scans that list again. Each scan is capped, but the number of scans is not, and none of it reaches `CommandBudget`.
  - Failing case: `"env " * 200 + "true" + (" " + "{a,b}" * 11) * 60`. The whole input is 4,233 bytes and names no elevating command. It takes 23.9 s with the patch and 0.02 s on the base.
  - It grows as wrappers × lists: 20 × 10 takes 0.4 s, 50 × 20 takes 2.0 s, 100 × 20 takes 4.0 s. 230 × 110 (7,153 bytes) takes 25.4 s and 12,650 expansions before the budget error.
  - The result fails closed, but `src/nl_shell/confirm.py:83` and `src/nl_shell/repl.py:268` call the classifier directly, and a model proposal can carry this input. This is the rubric's "Bounded waits and buffers" class. The policy-gate v1 *Work limits* text says that the extra readings spend the shared allowance, which is not true of this scan.
  - Possible fix: charge the scan steps to the budget, or remember unfollowed lists, and do not expand lists after the first `own` words until one of the own lists shows a command. `test_long_commands_with_a_brace_list_keep_their_verdict` uses only small lists that are followed, so it cannot catch this.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:1411`: **a `find` brace list still hides an action that the source shows, if an empty variable is attached to it.** `find x -name {x,-exec$z} sudo ls \;` stays `destructive`, not rejected, with no `requests elevation` and no `forbidden stdin feed`, for both origins. Typed input can still be confirmed.
  - In real bash 5.3.9 with GNU find and `readlink /proc/self/fd/0` in place of `sudo ls`, the command runs and prints the feed (`pipe:[…]`). The same script without `$z` is refused.
  - Cause: `shows` compares the whole word text with the exec actions and ignores a made word that is not literal. The wrapper path does treat such a word as a possible command (`may_start`, `:789`), so `timeout {5,sudo$z} ls` is refused.
  - The iteration 6 instruction covers "a brace list whose source shows the action". The documented gap at `docs/design/specs/policy-gate/v1.md:335` covers only a variable that holds the *whole* action. Severity is low, because it is a contrived spelling. Either match a made word whose literal prefix is an exec action, or list this form as an open gap in the spec and the threat model.

## Attempted and not refuted

- **Evidence.** I re-ran it in a fresh environment with the pinned dependencies: 798 passed with the patch, and 445 failed / 353 passed on the base with the new test file. This matches `gate-logs/C4-verify.log`. The tests call the public `nl_shell.gate.classify`, compare full reason sets with the base verdict, and check brace expansion against real bash. I did not re-run the full suite (T3); I relied on its log.
- **"Only raises a verdict."** A differential run of 12,000 generated commands (both origins, nested and root) found no lost reason, no lost rejection, no new reason other than `FEED`, and no origin where `FEED` differs. No root input changed from not rejected to rejected with `FEED`.
- **Data names.** I tried to make an exempt command run its operand with the feed. `exec -a env ls …` does not switch the uutils program on this host. apt 3.2.2 does not take the next word as the value of `-o X::=`, so it has no separate-word form like `dpkg --pre-invoke su`.
- **Name trust.** Changes to `PATH` or loader variables through `read`, `printf -v`, `declare -n`, `mapfile`, `getopts`, `let`, `for`, `${PATH:=…}` and quoted spellings all end the exemption, as do `enable -f` and a `DEBUG` trap.
- **Redirects.** Copies to other descriptors, `<>`, quoted and ANSI-C spellings of `/dev/stdin`, `/proc/1/fd/0`, and `exec 5<&0` followed by a relative `<5` are all refused.
- **Wrappers, `find` and command text.** Combined short options (`systemd-run -Gt`), nested `env -S`, forwarding scripts, `{} +` variants, and pipes into compound commands around `bash -c TEXT` behaved as specified.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched — model proposals steered by untrusted text, including nested shell source, wrapper arguments, redirects, and bytes supplied by pipes, here-documents, or here-strings. The same gate rules apply to typed commands.

- NEEDS-HUMAN [impl] — **High** — `targets/ubuntu-26.04/commands.toml:39`, `src/nl_shell/gate/rules.py:803`. Whoever steers a proposal controls APT's arguments. The new data-name exemption clears inherited stdin evidence for every `apt` or `apt-get` argument list, including options that select configuration with executable hooks. A hook that inherits stdin can therefore escape the §5 hard refusal. A classifier-only test can pass the literal arguments `["--config-file", "review-fixture.conf", "check"]` to `input_after` with inherited stdin and assert that the evidence remains set. An isolated check of the target function returned `inherited=False` for `apt-get`. The APT fixtures at `tests/test_gate_bash_stdin.py:759` cover ordinary installs. Preserve those cases and require a reviewed argument form before applying the exemption.

The frozen C4 evidence shows 798 passing patched tests and 445 failures after reverting the fix. The bundle covers both origins, inherited feeds, wrapper exceptions, and brace expansion. The isolated check exercised the gate's exemption decision without running APT.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Make the brace scan agree with Bash before using it to judge feed recipients. In a harmless Bash 5.3.9 argv comparison, the middle word of `left{Y..a..3}right` was `leftright` in Bash and `left\right` in the gate. This changes which word the gate can recognize (src/nl_shell/gate/braces.py:146, src/nl_shell/gate/rules.py:785).
- [x] T5 Judgment — Confirm merged and closed/rejected prior art for the parser, brace scanner, and architecture paths before sign-off. The Plan records the search for six affected paths, and the supplied target has only a synthetic base commit to check for the other three (brief.md:24, src/nl_shell/gate/parse.py:162, src/nl_shell/gate/braces.py:28, docs/design/architecture/08-crosscutting-concepts.md:74).
- [ ] Validation — fitness-to-purpose — Decide whether to accept the documented hard refusals and remaining feed gaps on Ubuntu 26.04, because this changes which commands can reach confirmation for both typed input and proposals (brief.md:27, docs/design/specs/policy-gate/v1.md:313, .oss-scanner/threat_model.md:307).
- [ ] `src/nl_shell/gate/rules.py:396` (called from `:781` and `:1127`; step cap at `src/nl_shell/gate/braces.py:16`): **brace scanning is not charged to the work allowance, so a short input stalls the gate for about 25 seconds.** Every wrapper with an inherited feed calls `read_lists`, and `_made` then expands every word of the rest of the argv, including lists after the command. A list that makes more than 1,024 words raises `Unfollowed`. `lru_cache` does not cache exceptions, so each wrapper scans that list again. Each scan is capped, but the number of scans is not, and none of it reaches `CommandBudget`.
- [ ] `src/nl_shell/gate/rules.py:1411`: **a `find` brace list still hides an action that the source shows, if an empty variable is attached to it.** `find x -name {x,-exec$z} sudo ls \;` stays `destructive`, not rejected, with no `requests elevation` and no `forbidden stdin feed`, for both origins. Typed input can still be confirmed.
- [x] **High** — `targets/ubuntu-26.04/commands.toml:39`, `src/nl_shell/gate/rules.py:803`. Whoever steers a proposal controls APT's arguments. The new data-name exemption clears inherited stdin evidence for every `apt` or `apt-get` argument list, including options that select configuration with executable hooks. A hook that inherits stdin can therefore escape the §5 hard refusal. A classifier-only test can pass the literal arguments `["--config-file", "review-fixture.conf", "check"]` to `input_after` with inherited stdin and assert that the evidence remains set. An isolated check of the target function returned `inherited=False` for `apt-get`. The APT fixtures at `tests/test_gate_bash_stdin.py:759` cover ordinary installs. Preserve those cases and require a reviewed argument form before applying the exemption.
- [ ] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C3 Change — Decide whether to accept the extra refusal for ordinary relative files named `stdin` or `0` because those names can also resolve to descriptor paths. Bash opened the ordinary file for `./stdin` in the local check, while the gate excludes the name from its redirect proof (brief.md:40, src/nl_shell/gate/parse.py:162, docs/design/specs/policy-gate/v1.md:228).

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
- Iteration delta (if iterating): Human decision: one more narrow build round, limited to the brace handling added in iteration 7. Keep the iteration 7 design, tests and docs; change only the following. All scripts below run as `L <<< '<S>'`, line numbers are from the iteration 7 patch. 1. Stall (`src/nl_shell/gate/rules.py:396`, called from `:781` and `:1127`; `src/nl_shell/gate/braces.py:16`): brace scanning is not charged to the command allowance, and a list that makes more than 1,024 words is scanned again by every wrapper, because `lru_cache` does not cache the exception. `"env " * 200 + "true" + (" " + "{a,b}" * 11) * 60` (about 4 KB, nothing elevating) takes 20 s on the patch and 0.02 s on the base, for a proposal too. Charge the scan steps to the shared allowance, remember lists that were not followed, and do not expand lists after a wrapper's own words until one of its own lists shows a command. Add a test that bounds the work for this input without depending on wall-clock time. `test_long_find_action_keeps_its_verdict` and the documented prefix limits must not get worse. Make the *Work limits* text in policy-gate v1 match. 2. Letter ranges (`src/nl_shell/gate/braces.py:146`): the gate escapes the backslash that a range between `Z` and `a` makes, but bash leaves it unquoted, so it quotes the next character and disappears. In bash 5.3.9 `left{Y..a..3}right` gives `leftright` as its middle word, and `{a..Z..5}sudo` gives `asudo sudo`. So `flock {a..Z..5}sudo ls` and `find . -name {a..Z..5}-exec sudo ls \;` hide a real command or action and are only `destructive`, not refused. Refuse both with `forbidden stdin feed` for both origins, keep every base reason, and add such ranges, with text after the list, to the comparison with real bash. 3. `find` (`src/nl_shell/gate/rules.py:1411`): `find x -name {x,-exec$z} sudo ls \;` is not refused, although bash passes the feed on when `z` is empty. A word made by a brace list that is not literal and may be an exec action must count as one, for `-exec`, `-execdir` and the `-ok` forms as their rules say. Refuse it for both origins. The point 3 cases of the iteration 7 instruction (`find . -name {a,b} -name sudo` and the others) must keep their exact base verdict, and `find . -name $x sudo ls \;` stays the documented gap. Do not change the `apt`/`apt-get` exemption: apt 3.2.2 rejects a hook given as a separate word (`-o DPkg::Pre-Invoke::= su` fails with "Invalid operation su"), and a hook in a configuration file or inside a longer word is text the gate does not read, which is a documented gap. Leave the refusal of relative files named `stdin` or `0` as it is. Prior art is checked for `gate/parse.py`, `gate/braces.py` and architecture §8.3: no pull request on these paths was closed unmerged.
- By / date: Eduard Ralph / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
