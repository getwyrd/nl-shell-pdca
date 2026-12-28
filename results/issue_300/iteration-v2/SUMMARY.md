# Result — issue 300 / gate-runtime-command-forwarding

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: Reviewed shell forwarding stays opaque even when runtime argv is known. The earlier #285 attempt dropped the unreadable-code reason when the discarded zero slot could change argv cardinality and when a batched find terminator was mistaken for a forwarded word. On `931247c` the opacity is committed in three places: the text effect calls `code()` for every `-c` value (`src/nl_shell/gate/rules.py:498-501`), `code()` applies the unreadable-code floor (`:448-450`), and the clean Bash route accepts only an exact argv with no positional arguments (`:619-642`). The find action parser already leaves a batched `+` out of the argv it dispatches (`:656-667`), so the batched-find case below guards against bringing a terminator back into argv. It is not a defect on `main`.
- Success criterion: `tests/test_gate_runtime_forwarding.py` proves that reviewed `sh` and `dash -c`, clean Bash `-c`, and proven literal Bash stdin assess the effective argv at the wrapper floor. The concrete cases below cover the command-string boundary, positional field counts, find and xargs provenance, direct policy reasons and rejection, stored-code opacity and shared work limits. Unproved effective argv retains at least `destructive` and `runs code the gate cannot read` (decision B), including when the wrapper is already destructive.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: The reviewed positional grammar below, its `find` and `xargs` boundaries, corresponding vectors, and documentation for those boundaries only. In §4.1 define positions by proven runtime argv and state when cardinality or filename/stdin-derived uncertainty keeps decision B. Preserve the §4 nonliteral-inner-command floor. In the threat model’s command-layer guarantee, state that filename and stdin words remain unresolved and that a find terminator supplies no forwarded word. Out of scope are file-backed code, other positional grammars and interpreter modes, new stored-code rules, and B′. Read the script text through the pinned walker's published words and parts; do not re-lex it. This is v1 work: §4 already requires these wrappers to be classed by their inner command, and §4.1 lists the remaining command-text grammars as pending (`docs/design/specs/policy-gate/v1.md:122-125,186-187`). Update architecture §8.3 (`docs/design/architecture/08-crosscutting-concepts.md`) in the same PR if its description of the gate changes, as `AGENTS.md` (Docs currency) requires. ADRs are not edited and the walker pin does not change (ADR-0029).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (568 of 1417 failed), green with it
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

Review #300’s policy-gate change to classify proven shell forwarding by the command it runs while retaining the unreadable-code floor for unresolved forwarding.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The reviewed command-string, stdin, and wrapper cases define when a user should see the direct command’s verdict and when uncertainty still calls for the destructive floor. `docs/design/specs/policy-gate/v1.md:217`, `docs/design/specs/policy-gate/v1.md:256` |
| C2 Reproduction (red pre-fix) | PASS | Stashing the production changes reproduced 104 assertion failures in the selected forwarding cases, including direct `true` equivalence and Bash stdin in both origins. `tests/test_gate_runtime_forwarding.py:70`, `tests/test_gate_runtime_forwarding.py:361` |
| C3 Change | PASS | The change fits the reviewed forwarding grammar and carries the policy, vectors, spec, threat model, and architecture together. Stored code and other shell grammars retain the existing fallback. `src/nl_shell/gate/rules.py:630`, `targets/ubuntu-26.04/commands.toml:423`, `docs/design/architecture/08-crosscutting-concepts.md:82` |
| C4 Verification (red→green) | PASS | After stash pop, all 1,417 forwarding cases and the pin test passed against the real pinned walker and grammar. The frozen run independently records 568 assertion failures on the full red leg and 1,417 passes on green. `tests/test_bashwalker_pin.py:11`, `gate-logs/C4-verify.log:31`, `gate-logs/C4-verify.log:17700` |
| C5 Causal adequacy | PASS | The proof addresses which argv actually runs. Fixed-command controls regain the direct verdict, while a variable-width discarded slot, a file or input supplied as the command, and unproved launch lookup retain opacity. Known forbidden options and feeds remain refusals. `src/nl_shell/gate/rules.py:357`, `tests/test_gate_runtime_forwarding.py:100`, `tests/test_gate_runtime_forwarding.py:422`, `tests/test_gate_runtime_forwarding.py:489` |
| T1 Structure | PASS | The classifier-only tests use the public gate in both origins, compare class, rejection, and reasons, and exercise both shared budgets with real work charging and exact exhaustion reasons. `tests/test_gate_runtime_forwarding.py:23`, `tests/test_gate_runtime_forwarding.py:39`, `tests/test_gate_runtime_forwarding.py:555` |
| T2 Shape | PASS | The threat model covers filename and stdin provenance and the action terminator boundary. The independent changed-path check, docs immutability, link and ADR scanners, and all six checker tests passed. `.oss-scanner/threat_model.md:261`, `gate-logs/T2-threat-model.log:10`, `gate-logs/host-docs.log:18` |
| T3 Runtime | PASS | The frozen whole suite passed 3,960 tests with two skips, and the independent gate and docs suite passed 2,726 with one skip. This sandbox denied IPv4 and Unix-domain sockets, so the listener-dependent verdict rests on the frozen run. `tests/test_reader.py:291`, `tests/test_teacher_endpoint.py:185`, `gate-logs/T3-suite.log:77` |
| T4 Contribution | N/A | The contribution gate found the PR draft absent by design. The required artifact audit runs at publish. `gate-logs/T4-contribution.log:10` |
| T5 Judgment | NEEDS-HUMAN | Confirm the prior-art record covers all affected paths, including the architecture update, against merged history and closed or rejected work — the brief records a grouped search, and the one-commit snapshot has no history or PR records to verify its coverage. `brief.md:19`, `docs/design/architecture/08-crosscutting-concepts.md:82` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the narrow forwarding grammar and conservative handling of lookup uncertainty are appropriate for the confirmation experience on Ubuntu 26.04 — they determine which common wrappers still receive destructive confirmation. `docs/design/specs/policy-gate/v1.md:217`, `docs/design/specs/policy-gate/v1.md:247` |

The disposable target matched the patch in a reverse-apply check before and after the rerun. The red leg kept the test and vector artifacts and stashed the gate source and command policy. The frozen C4 log has the full red leg.

Harmless runtime probes on the review host exercised positional forwarding in dash and clean Bash, the `/usr/bin/true` stdin route, a batched find action, and xargs replacement. The classifier agreed with the expected wrapper floors in both origins. The review host has the exact parser pins from `pyproject.toml:20`. Its socket restriction was also reproduced independently by the reader test, which failed on socket creation before exercising the reader protocol.

The brief’s prior-art record names #282, #290, #293 and #294 as merged, reports no matching closed unmerged PR, and identifies the #285 review as the source of the two preservation guards. The path-scoped local history query covered the gate, Ubuntu policy and vectors, spec, architecture, threat model, and new regression file. It returned only synthetic base commit `2d2195a`. The bundle carries no path-level search evidence for the architecture file.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: runtime command forwarding (#300, iteration 2)

**Outcome: I could not refute the fix.** One scope question is for the human. Two observations need no action in this patch.

## Findings

- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:834` (`run_forwarded`), `targets/ubuntu-26.04/commands.toml:691`. With `L` as the clean Bash launcher, `L -c '"$@"' _ compgen -W '$(echo RAN)'` runs the substitution: bash 5.3 prints `RAN`. The patch lowers this input from `destructive` with `runs code the gate cannot read` to plain `mutating`, for both origins. The brief says forwarded stored code keeps the opaque reason. The cause is older than this patch: the `compgen` row does not treat a `-W` value as code, so direct `compgen -W '…'` and `L -c "compgen -W …"` were already `mutating` on the base. New stored-code rules are out of the brief's scope (#206). Decide whether a note on #206 is enough, or whether the row should be fixed first because forwarding now also reaches it.

## Observations (no action needed in this patch)

- `src/nl_shell/gate/rules.py:580`: the changed-`PATH` floor reaches only wrappers the target table models. `export PATH=/tmp; /usr/bin/sh -c '"$@"' _ /usr/bin/setsid uname` gives `session-altering` without the opaque reason, although `setsid` looks up `uname` in `/tmp`. `ionice -c3` behaves the same; `nice`, `timeout` and `watch` keep the floor. The direct form `export PATH=/tmp; /usr/bin/timeout 5 uname` is also `session-altering`, and `docs/design/specs/policy-gate/v1.md:252` promises the floor only for `env`, `find` and `xargs`. This matches the documented unknown-wrapper gap.
- `tests/test_gate_runtime_forwarding.py`: 849 of the 1417 tests also pass on the base. They are preservation guards, as the brief says, so the evidence for the new behaviour is the 568 that fail.

## Evidence re-run

- I used a scratch environment with the pinned `bashwalker` 0.2.1, `tree-sitter` 0.27.0 and `tree-sitter-bash` 0.25.1. The bundle test gives **568 failed, 849 passed** on the base and **1417 passed** with the patch, which matches `gate-logs/C4-verify.log`.
- The tests call the public `gate.classify` with the shipped target files. The budget tests lower only the starting allowance and keep the real work charging.
- I did not re-run the whole suite. `gate-logs/T3-suite.log` shows 3960 passed and 2 skipped.

## Attempted and not refuted

- **Previous round's findings** (`src/nl_shell/gate/parse.py:375`, `src/nl_shell/gate/rules.py:558`): `PATH` written through `mapfile`, `wait -p`, `compgen -V`, `coproc`, `select`, arithmetic, `${!x:=…}`, `$'\x50ATH'`, brace expansion or a split name (`${x}TH`) keeps the floor. So do writes to `BASH_CMDS` in six forms, and `--process-slot-var` naming `PATH`.
- **Script read as bash but run by dash** (`src/nl_shell/gate/rules.py:357`): dash 0.5.12 passes `$'-name'` as `$-name`, which makes `find` parse the next words differently. This would hide an action, but the walker does not treat `$'…'` as literal, so the script stays opaque.
- **Code hidden in a subscript**: forwarded `test -v`, `printf -v`, `read`, `unset`, `let` and `declare` with `a[$(…)]`, also written with `\x24`, keep the floor and the proposal rejection.
- **Discarded slot** (`src/nl_shell/gate/rules.py:335`): `$?` unquoted, `"${10}"`, `$"x"`, `~`, `~x`, `[a]` and `"$(ls)"` stay opaque. The accepted `"$*"`, `"$!$-"`, `"$1"` and `"$10"` are each one argument.
- **`find` and `xargs`** (`src/nl_shell/gate/rules.py:906`): I tried misplaced and quoted `+` and `{}`, several actions, repeated or conflicting `-I`/`-i`/`-L`/`-n`, and markers that match the shell, the script, `-c` or the command. No accepted case let a file name or input word become the command.
- **Lost rejections**: I compared about 65 commands in direct, `L -c` and forwarded form. The forwarded form was weaker only where the child shell does not give the words their direct meaning (`if`, `SUDO_PROMPT=x`, `coproc`), where the effect ends with the child (`hash -p`), where forwarded `enable -f` loses the proposal rejection but keeps the floor and the opaque reason, and for `let 'x=y'`, whose operand is unset under `env -i`.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory review — security-review — NOT COMPLETED

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-advisory-security-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Confirm the prior-art record covers all affected paths, including the architecture update, against merged history and closed or rejected work — the brief records a grouped search, and the one-commit snapshot has no history or PR records to verify its coverage. `brief.md:19`, `docs/design/architecture/08-crosscutting-concepts.md:82`
- [ ] Validation — fitness-to-purpose — Decide whether the narrow forwarding grammar and conservative handling of lookup uncertainty are appropriate for the confirmation experience on Ubuntu 26.04 — they determine which common wrappers still receive destructive confirmation. `docs/design/specs/policy-gate/v1.md:217`, `docs/design/specs/policy-gate/v1.md:247`
- [ ] `src/nl_shell/gate/rules.py:834` (`run_forwarded`), `targets/ubuntu-26.04/commands.toml:691`. With `L` as the clean Bash launcher, `L -c '"$@"' _ compgen -W '$(echo RAN)'` runs the substitution: bash 5.3 prints `RAN`. The patch lowers this input from `destructive` with `runs code the gate cannot read` to plain `mutating`, for both origins. The brief says forwarded stored code keeps the opaque reason. The cause is older than this patch: the `compgen` row does not treat a `-W` value as code, so direct `compgen -W '…'` and `L -c "compgen -W …"` were already `mutating` on the base. New stored-code rules are out of the brief's scope (#206). Decide whether a note on #206 is enough, or whether the row should be fixed first because forwarding now also reaches it.
- [ ] leaf produced no usable verdict (needs a human) — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.
- [ ] Confirm which issue this brief serves. The review is for #301, while `brief.md:19` links to #300 and `brief.md:10–11` treats #301 as a separate overlapping child. The supplied workspace has neither `notes.json` nor `sources/`, so the tracker match and the parent sign-off claimed at `brief.md:36` cannot be verified. Supply the tracker snapshot for the intended issue before carrying these acceptance cases forward.
- [ ] Pin the defect to where the target commits to opacity. `brief.md:4` points at the scanner and find action parser, but `src/nl_shell/gate/rules.py:656–667` already excludes the batched `+` from the dispatched argv. The text effect calls `code()` unconditionally (`rules.py:498–501`), and `code()` applies the opaque floor (`rules.py:448–450`). The clean Bash path separately requires an exact argv shape (`rules.py:623–636`). Name those proof boundaries in the defect statement and describe the batched-find case as a guard against reintroducing a terminator into argv.
- [ ] Specify the opacity assertion for the privileged Bash stdin case. `brief.md:26` requires opacity when stdin preservation is unproved, while `brief.md:31` groups the Bash stdin case with feed refusals that survive dropping opacity. The current proof accepts `/usr/bin/true` as the reviewed external leaf (`targets/ubuntu-26.04/commands.toml:407–415`), and `src/nl_shell/gate/__init__.py:187–191` records opacity on failed proof while continuing to assess independent refusals. State explicitly whether the Bash stdin case must report both `runs code the gate cannot read` and `forbidden stdin feed` in both origins.
- [ ] Define which shell invocations may use the new proof. `brief.md:25–26` checks script shape and argument positions, but the selected policy shares one row across `sh`, `dash`, `zsh`, `ksh`, `fish` and `static-sh` (`targets/ubuntu-26.04/commands.toml:417–425`), and lookup uses the basename (`src/nl_shell/gate/rules.py:383–386`). A rule attached to that row could pass the named positives while broadening eligibility to other shells or unreviewed paths. Specify the executable boundary and add opacity controls for an excluded shell and an unreviewed path.
- [ ] Make #295’s role in the test base explicit. `brief.md:11,32` expects #295 on the folded base and ties an acceptance case to its environment rule. `brief.md:9–10` declares it only as a conflict, and `dependency-state.json:1–12` verifies only #291 and #292. The declared repo and `main` resolve at `931247c` and contain both of those merges. Declare the required folded-base relationship for #295 or spell out how the acceptance case runs when that wave is absent.
- [ ] T5 Judgment — Confirm prior-art coverage includes the changed architecture path and closed or rejected work. The brief records searches by affected gate, target, spec, threat-model, and test paths, and the review target contains one snapshot commit (`brief.md:19`, `docs/design/architecture/08-crosscutting-concepts.md:82`).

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
- Iteration delta (if iterating): Security review at sign-off (manual; the codex leaf was stopped by the vendor's content filter) found a High regression. The rest of the approach held up: keep it. What is wrong: `sh -c '"$@"' \ sudo -S true` (backslash-space, then a second space) is `mutating` and not rejected for a proposal. On the base it is `privileged` and rejected. In bash `\ ` is a real one-space argument and becomes $0, so `sudo` runs. tree-sitter-bash drops a word made only of escaped blanks and bashwalker 0.2.1 does not mark the tree untrusted, so the gate takes `sudo` as the discarded slot and `true` as the command. The clean Bash launcher and `xargs` lose the class and the rejection the same way; `find -exec` loses the unreadable-code and removal reasons. An escaped tab does the same. What to change: do not treat forwarding as proven when the outer command's source text is not fully covered by its published words and plain blanks. Then keep the unreadable-code floor and every refusal that exists today. Do this in the gate; the walker pin stays at 0.2.1 (ADR-0029). Tests to add, in both origins: a word of only an escaped space, only an escaped tab, and two of them in a row, as the discarded slot before `sudo -S true` and `rm -r x`, through sh, dash, the clean launcher (`-c`), find (`;` and `+`) and xargs. Assert the floor and the unreadable-code reason, and for sudo also `privileged` and rejected. Keep a control that stays proven, such as `x\ ` or `''` as the discarded slot. Out of scope here (noted in SUMMARY section 10): the `compgen -W` policy row, and the same dropped word in direct commands such as `env -u \ sudo true`.
- By / date: Eduard Ralph / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- `compgen -W` values are expanded by bash and can run code, but are classed `mutating`, directly and when forwarded. Gate policy gap from #282, not bashwalker; add to #206.
- bashwalker 0.2.1 drops words made only of escaped blanks (`\ `, escaped tab) without marking the tree untrusted; also affects `env -u \  sudo true` without #300 (classed `mutating`); report upstream.
- Add a randomized check that compares the gate's predicted command with what real shells run; it found the escaped-blank bug that the reviewer, adversary and security review missed.
