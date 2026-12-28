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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (515 of 888 failed), green with it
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

Review issue #305, which makes the policy gate refuse an inherited stdin feed to an elevating or unreadable command in shell text the gate can inspect.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Both origins have falsifiable acceptance cases for required refusals and preserved verdicts. The latest carry-forward scopes the brace handling and preserves the documented work limits. `brief.md:11`, `brief.md:214`, `docs/design/specs/policy-gate/v1.md:629` |
| C2 Reproduction (red pre-fix) | PASS | On the folded base, the public classifier’s refusal assertions failed for both origins with the acceptance tests present. This reproduced the missing inherited-feed refusal. `tests/test_gate_bash_stdin.py:288`, `tests/test_gate_bash_stdin.py:694`, `gate-logs/C4-verify.log:14636` |
| C3 Change | NEEDS-HUMAN | Confirm prior-art clearance against merged and closed work. The brief records searches covering all nine affected paths, including the later brace work, and the supplied target contains a single synthetic base commit. `brief.md:24`, `brief.md:221`, `src/nl_shell/gate/braces.py:1` |
| C4 Verification (red→green) | PASS | Independently reran 888 tests with the pinned parser and walker. The pre-fix run had 515 failures and all 888 passed after restoring the patch, matching the gate. `pyproject.toml:20`, `tests/test_gate_bash_stdin.py:734`, `gate-logs/C4-verify.log:14638` |
| C5 Causal adequacy | PASS | The cause is the lost stdin fact at the nested assessment boundary. Carrying it through the known text restores the recipient-level decision and the tests check preservation of base reasons. `src/nl_shell/gate/__init__.py:207`, `src/nl_shell/gate/rules.py:983`, `tests/test_gate_bash_stdin.py:288` |
| T1 Structure | PASS | The deterministic classifier owns the refusal and the shared work allowance covers nested reads and brace processing. The tests exercise the public classification entry point. `src/nl_shell/gate/__init__.py:263`, `src/nl_shell/gate/rules.py:609`, `tests/test_gate_bash_stdin.py:21` |
| T2 Shape | PASS | The spec, architecture and threat model cover the new trust boundary and its residual exposures. The affected-path check confirmed that the policy and threat model changed together. `docs/design/architecture/08-crosscutting-concepts.md:74`, `.oss-scanner/threat_model.md:285`, `gate-logs/T2-threat-model.log:10` |
| T3 Runtime | PASS | The frozen full-suite gate records 7,688 passed and two skipped. The local reruns account for the difference with cached UI dependencies and socket permission errors. `tests/test_reader.py:287`, `gate-logs/T3-suite.log:128` |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit reruns at publish. The independent host docs run passed all six checker tests, immutability, link and ADR-index checks. `gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18` |
| T5 Judgment | NEEDS-HUMAN [impl] | Correct and test explicit plus-sign padding so reconstructed argv matches Bash. The gate expands `{+01..+05}` to `001` through `005`, while Bash 5.3.9 yields `1` through `5`. The current Bash comparison omits this case. `src/nl_shell/gate/braces.py:161`, `tests/test_gate_bash_stdin.py:964` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the documented extra refusals and residual exposure from name resolution and unreadable text are acceptable for both typed and proposed commands. `docs/design/specs/policy-gate/v1.md:324`, `.oss-scanner/threat_model.md:309` |

The independent red leg retained the tests and stashed the production changes. It exercised the pinned bashwalker 0.2.1, tree-sitter 0.27.0 and tree-sitter-bash 0.25.1. Of the 515 red failures, 13 were helper imports for the new brace module. The public classifier’s behavior tests independently went red.

The first local full-suite run had 7,520 passes, 167 failures and three skips. With cached UI dependencies, reruns cleared 115 failures. The 52 remaining failure traces all show socket permission errors, and the local IPv6 case also skipped. The sandbox blocked the reader’s loopback socket and the approval request for rerunning it failed. The frozen gate is the runtime evidence for those cases.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 305, iteration 8

**Result: I could not refute the fix.** No finding needs a human decision or another build round. There is one P3 note.

I ran everything against `$PDCA_TARGET`, with the pinned `bashwalker` 0.2.1, `tree-sitter` 0.27.0 and `tree-sitter-bash` 0.25.1, and bash 5.3.9.

## Attempts that did not refute it

- **Red→green evidence: reproduced.** `tests/test_gate_bash_stdin.py` gives 515 failed and 373 passed on the base sources, and 888 passed on the patch. This matches `gate-logs/C4-verify.log`. The acceptance tables call the public `classify` and compare class, rejection and the exact set of reasons (`tests/test_gate_bash_stdin.py:694`, `:881`, `:1062`), so a lost or extra reason fails them. Many of the 373 are "must not change" cases, which pass on the base by design. I did not re-run the full suite (T3) and relied on its log.
- **Bypass search against real bash.** I ran about 21,700 random fed scripts with a stub `sudo` that records whether its fd 0 is the feed. They mixed wrappers, `find` actions, brace lists, redirects and compound commands. The stub got the feed in about 3,700 of them.
  - Every miss I looked at falls into one of three classes that the gate does not claim to cover. The first two are listed at `docs/design/specs/policy-gate/v1.md:339-356` and in the threat model: a variable among the arguments of an unclassified command (`flock f $s ls`), and an unreadable word behind a forwarding script (`sh -c '"$@"' _ $s ls`).
  - The third is an `env -S` string that the gate already left unread on the base, such as `{ env -S 'sudo ls'; } | cat` or `nice env -S 'sudo ls'`. The brief puts text that is not read today out of scope.
- **Lost findings and overreach.** I compared base and patch on about 11,000 random commands, each as a fed script and as root input, for both origins. No class was lowered, no reason or rejection was lost, the only new reason was `forbidden stdin feed`, and no root-input verdict changed.
- **Carry-forward point 1, stall** (`src/nl_shell/gate/rules.py:621`, `src/nl_shell/gate/braces.py:58`). The reported 4 KB input now takes 0.03 s. Seventeen other inputs, up to the 8 KiB limit, took at most 0.05 s.
- **Carry-forward point 2, letter ranges** (`src/nl_shell/gate/braces.py:172`). `flock {a..Z..5}sudo ls` and `find . -name {a..Z..5}-exec sudo ls \;` are refused. I also tried to build a hidden `` `sudo` `` from the backtick that a range makes. Bash stops with "bad substitution" on an earlier word, so nothing runs.
- **Carry-forward point 3, `find`** (`src/nl_shell/gate/rules.py:1437`). `find x -name {x,-exec$z} sudo ls \;` is refused, and `find . -name {a,b} -name sudo` keeps its base verdict.
- **Proof by name (rules 2 to 4).** All of these are refused before `which sudo`: `BASH_CMDS[which]=…`, the same through a nameref, `printf -v` or `mapfile`, `read "PA"TH`, `export PA{TH,X}=…` and `export ${x}PRELOAD=…`. So is `which sudo` behind `chroot`, `unshare -R`, `nsenter -r`, `bwrap` and `systemd-nspawn`.
- **Proof by redirect (rule 1).** Copying the feed to another descriptor and opening it by a relative name (`exec 5<&0; cd /dev/fd; sudo ls <5`) gets no `FEED` reason, but the base already rejects it for using a descriptor above 2.

## Note (P3, not blocking)

- `docs/design/specs/policy-gate/v1.md:634` says that a harmless fed command loses its reasons to the exhausted allowance only when it is "very long", and names long prefix chains and nested brace lists. A short command can do it too. `possible_command` reads the rest of an action again for each nested `-exec` after an expansion (`src/nl_shell/gate/rules.py:1513-1518`), so the work multiplies with depth. Concrete case, about 120 characters: `find $a -exec find $b -exec find $c -exec find $d -exec find $e -exec find $f -exec find $g -exec find $h -exec true \;`. The base gives `destructive`, not rejected, with four reasons. The patch gives `privileged`, rejected, with only `command work budget exhausted`. It fails closed and the window is narrow: seven nested `find $x` keep their verdict, and the base itself runs out at ten. One more example in that paragraph would be enough, and it can go to a follow-up issue.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory review — security-review — NOT COMPLETED

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-advisory-security-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Confirm prior-art clearance against merged and closed work. The brief records searches covering all nine affected paths, including the later brace work, and the supplied target contains a single synthetic base commit. `brief.md:24`, `brief.md:221`, `src/nl_shell/gate/braces.py:1`
- [ ] T5 Judgment — Correct and test explicit plus-sign padding so reconstructed argv matches Bash. The gate expands `{+01..+05}` to `001` through `005`, while Bash 5.3.9 yields `1` through `5`. The current Bash comparison omits this case. `src/nl_shell/gate/braces.py:161`, `tests/test_gate_bash_stdin.py:964`
- [ ] Validation — fitness-to-purpose — Decide whether the documented extra refusals and residual exposure from name resolution and unreadable text are acceptable for both typed and proposed commands. `docs/design/specs/policy-gate/v1.md:324`, `.oss-scanner/threat_model.md:309`
- [ ] leaf produced no usable verdict (needs a human) — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.
- [ ] size backstop — this slice is behaving oversized: 4 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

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
- Iteration delta (if iterating): Human decision: one more narrow build round. Keep the iteration 8 design, tests and docs; change only the following. Line numbers are from the iteration 8 patch. Scripts run as `L <<< '<S>'`. 1. Plus-sign ranges (`src/nl_shell/gate/braces.py:161`): bash does not count a zero after a `+` as padding, so `{+01..+05}` gives `1` to `5`, but the gate makes `001` to `005`. Refuse `flock run{+00..+00} $y ls` with `forbidden stdin feed` for both origins, as `flock run0 $y ls` is, and keep every base reason. `{+01..05}` stays padded, because `05` is. In the comparison with real bash (`tests/test_gate_bash_stdin.py:964`), cover every pair of range ends that combines no sign, `+` or `-` with zero, one or two leading zeros. 2. Word splitting (`src/nl_shell/gate/rules.py:402`, `:1437`): an unquoted expansion can split a word of a brace list. When the source shows the action beside the expansion, count it as an action. Refuse `z=" "; y=sudo; find . -maxdepth 0 -name {.,-true$z-exec} $y ls \;` with `forbidden stdin feed` for both origins and keep every base reason. Do the same for `-execdir` and the `-ok` forms, as their rules say. The "do not overreach" cases of the iteration 6 carry-forward (`find . -name {a,b} -name sudo` and the others) keep their exact base verdict. 3. Docs only: an action that is wholly inside a variable (`{.,-true$z}` with `z=" -exec"`) stays a documented gap. Say in policy-gate v1 §4.1 and `.oss-scanner/threat_model.md` that this also holds inside a brace list. At `docs/design/specs/policy-gate/v1.md:635`, say that a short command can also use up the allowance, for example eight nested `find $x -exec`. Do not change the allowance. AI-decided: the line between points 2 and 3. A visible action is refused; one wholly inside a variable is not.
- By / date: Eduard Ralph / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
