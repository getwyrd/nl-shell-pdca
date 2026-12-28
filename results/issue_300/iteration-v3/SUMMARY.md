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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (791 of 2035 failed), green with it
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

Review #300’s runtime forwarding policy for reviewed shells, literal Bash stdin, find, and xargs, including the requirement to retain the unreadable-code floor and refusals when argv is uncertain.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines which runtime positions must be proved and specifies the class, reasons, and rejection to expect when proof succeeds or fails (brief.md:25, brief.md:32, docs/design/specs/policy-gate/v1.md:217). |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the forwarding suite gave 791 failures and 1,244 passes. The direct-true and literal-stdin comparisons failed on the decision itself (tests/test_gate_runtime_forwarding.py:70, tests/test_gate_runtime_forwarding.py:361, gate-logs/C4-verify.log:21976). |
| C3 Change | PASS | The change fits the planned forwarding boundary and retains the existing command policy for the selected argv, including the stored-code floor and independent feed refusals (src/nl_shell/gate/rules.py:636, src/nl_shell/gate/rules.py:839, docs/design/specs/policy-gate/v1.md:269). |
| C4 Verification (red→green) | PASS | Restoring the patch brought the same 2,035 cases green using bashwalker 0.2.1, tree-sitter 0.27.0, and tree-sitter-bash 0.25.1. The frozen run agrees (pyproject.toml:20, gate-logs/C4-verify.log:40, gate-logs/C4-verify.log:21976). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Count bare `{}` as one discarded argument for `"$@"` forwarding. Harmless printf controls produced identical output with bare and quoted braces in all three reviewed launchers. Both origins classified the bare form as destructive and opaque (src/nl_shell/gate/rules.py:295, src/nl_shell/gate/rules.py:343, docs/design/specs/policy-gate/v1.md:234). |
| T1 Structure | PASS | The launch proof uses the root walk and command allowances, so nested calls and siblings cannot each claim a fresh allowance. The boundary tests assert the distinct reasons for exhausting either budget (src/nl_shell/gate/__init__.py:240, src/nl_shell/gate/rules.py:832, tests/test_gate_runtime_forwarding.py:695). |
| T2 Shape | PASS | The local path check matched all six gate, policy, and spec paths in the frozen scanner result. The threat model and architecture record when the parser or filename and stdin provenance leave forwarding unresolved (.oss-scanner/threat_model.md:261, docs/design/architecture/08-crosscutting-concepts.md:82, gate-logs/T2-threat-model.log:10). |
| T3 Runtime | PASS | The local rerun passed 2,631 forwarding and adjacent gate tests. This sandbox denied IPv4 and Unix-domain listeners, so the whole-suite result comes from the frozen host run with 4,578 passed and 2 skipped (tests/test_teacher_endpoint.py:185, gate-logs/T3-suite.log:85). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish. The separate host docs check was independently green for six checker tests, immutability, links, and the ADR index (gate-logs/T4-contribution.log:10, gate-logs/host-docs.log:18). |
| T5 Judgment | NEEDS-HUMAN | Decide whether the recorded path-based prior-art check is sufficient for sign-off. The brief records searches of merged and closed work. Per-file query results would establish coverage beyond what the one-commit bundle shows (brief.md:19). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the reviewed simple-list forms and the single stream-preserving stdin executable cover the intended workflows, given the destructive floor for other contexts and the documented limits of inherited session state (docs/design/specs/policy-gate/v1.md:226, docs/design/specs/policy-gate/v1.md:247, .oss-scanner/threat_model.md:272). |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 300, iteration 3

**Verdict: refuted.** The regression that sent iteration 2 back is still reachable through a here-string.

- NEEDS-HUMAN [impl] — High: `src/nl_shell/gate/parse.py:261` (`text_end`) trusts `r.display` as redirect text, but the grammar can swallow the next argument into a here-string. `published_in_full` (`src/nl_shell/gate/parse.py:278`) then returns True although an argument is missing.
  - **Failing case:** `sh -c '"$@"' <<<$ _ sudo -S true`. The walker publishes the redirect as `<<<$ _`, drops the word `_`, and leaves the tree trusted. The gate takes `sudo` as the discarded slot and `-S` as the command. Bash passes `_` as `$0` and runs `sudo -S true`.
  - **Verdict lost:** with the patch it is `mutating`, not rejected, `not allowlisted` only, in both origins. On the base it is `privileged` and rejected in both origins, with `forbidden stdin option`, `forbidden stdin feed` and the unreadable-code reason.
  - **Other spellings:** `<<<\  _` (escaped space, then a space) and `<<<\<TAB> _` give the same result.
  - **Other routes:** `dash`, the clean launcher `-c` and `xargs sh -c` lose the class and the rejection the same way. `sh -c '"$@"' <<<$ _ rm -r x` falls from `destructive` to `mutating` and loses `recursive removal`. `find . -exec sh -c '"$@"' <<<$ _ rm -r x \;` loses the unreadable-code and removal reasons. The `$0` form is hit too: `sh -c '$0' <<<\  rm true` is `mutating`, while bash runs `rm`.
  - **Checked against bash 5.3.9** with harmless commands: `sh -c '"$@"' <<<$ _ printf '%s|' true` prints `true|`, so the word after `_` is the command. The same holds for `<<<\ ` through `sh` and the clean launcher.
  - **Related:** `>/dev/null$\  _ sudo -S true` also loses `privileged`, the unreadable-code floor and `forbidden stdin option`. It stays rejected only because the redirect target is not literal.
  - **Fix direction:** a redirect should count as covered only when its text is one operator and one bash word. If an unquoted blank, or an escaped one the grammar may skip, is followed by more text inside the redirect, `published_in_full` should be False.
- NEEDS-HUMAN [impl] — `tests/test_gate_runtime_forwarding.py:540` (`SKIPPED`) and `tests/test_gate_runtime_forwarding.py:594` (`test_skipped_text_anywhere_in_the_command`) put the hidden blank only between words or beside a complete redirect, never inside a redirect's published text. All 2035 tests therefore pass with the defect above present. Add `<<<$ _`, `<<<\  _` and `<<<\<TAB> _` before `sudo -S true` and `rm -r x`, in both origins, through `sh`, `dash`, the clean launcher, `find` and `xargs`. Keep `<<< x` and `<<< 'a b'` as proven controls.
- Unwarranted claim: `docs/design/specs/policy-gate/v1.md` §4.1 ("The walk must also show every argument bash passes") and `.oss-scanner/threat_model.md` say the floor and every refusal stay unless the text is exactly the published words and redirects. The case above meets that test and still hides an argument, so the published redirect text is not a safe unit. The wording needs to follow the fix. The C4 and T3 passes in `check-gates.json` do not cover this input.

## Attempted, could not refute

- **Red to green:** reproduced independently. 791 of 2035 tests fail on the base and all pass with the patch. They use the public `gate.classify`. The unproven-argv tests are preservation guards, as the brief says.
- **Forwarded against direct verdicts:** about 100 commands through `sh` and the clean launcher. No class was lower than the direct one. The direct-only rejections missing from the forwarded form concern session state in a short-lived child (`hash -p`, `shopt -s expand_aliases`, `declare -n`) or shell syntax that is not syntax as an argument (`coproc`, `if`, `{`).
- **Changed lookup or launch:** `BASH_CMDS`, `BASH_ALIASES`, `set -k`, `select PATH`, escaped spellings of `PATH`, and loader-variable writes. No lost floor found.
- **`find` and `xargs`:** repeated and mixed replacement options, `--replace=`, `{} +` followed by further actions, and file names or input words reaching `env`, `sh` or `sudo`. No lost floor found.
- **Word positions:** a random comparison of published words with real bash argv. Every mismatch came from a redirect that swallowed text, which is the first finding.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory review — security-review — NOT COMPLETED

<!-- pdca:leaf-status human-empty -->

Failure class: **substantive — needs a human.** The leaf ran but did not yield a usable verdict; do not assume an infra blip. See `check-advisory-security-review.error.log` in this bundle for the captured error.

- NEEDS-HUMAN — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Count bare `{}` as one discarded argument for `"$@"` forwarding. Harmless printf controls produced identical output with bare and quoted braces in all three reviewed launchers. Both origins classified the bare form as destructive and opaque (src/nl_shell/gate/rules.py:295, src/nl_shell/gate/rules.py:343, docs/design/specs/policy-gate/v1.md:234).
- [ ] T5 Judgment — Decide whether the recorded path-based prior-art check is sufficient for sign-off. The brief records searches of merged and closed work. Per-file query results would establish coverage beyond what the one-commit bundle shows (brief.md:19).
- [ ] Validation — fitness-to-purpose — Decide whether the reviewed simple-list forms and the single stream-preserving stdin executable cover the intended workflows, given the destructive floor for other contexts and the documented limits of inherited session state (docs/design/specs/policy-gate/v1.md:226, docs/design/specs/policy-gate/v1.md:247, .oss-scanner/threat_model.md:272).
- [ ] High: `src/nl_shell/gate/parse.py:261` (`text_end`) trusts `r.display` as redirect text, but the grammar can swallow the next argument into a here-string. `published_in_full` (`src/nl_shell/gate/parse.py:278`) then returns True although an argument is missing.
- [ ] `tests/test_gate_runtime_forwarding.py:540` (`SKIPPED`) and `tests/test_gate_runtime_forwarding.py:594` (`test_skipped_text_anywhere_in_the_command`) put the hidden blank only between words or beside a complete redirect, never inside a redirect's published text. All 2035 tests therefore pass with the defect above present. Add `<<<$ _`, `<<<\  _` and `<<<\<TAB> _` before `sudo -S true` and `rm -r x`, in both origins, through `sh`, `dash`, the clean launcher, `find` and `xargs`. Keep `<<< x` and `<<< 'a b'` as proven controls.
- [ ] leaf produced no usable verdict (needs a human) — advisory leaf 'security-review' did not produce findings (leaf failed: Command '['systemd-run', '--user', '--scope', '--quiet', '--collect', '--property', 'MemoryMax=16G', '--property', 'MemorySwapMax=0', '--property', 'ManagedOOMMemoryPressure=kill', '--', 'codex', 'exec', '--sandbox', 'workspace-write', '--skip-git-repo-check', '-m', 'gpt-6.2-sol', '-c', 'model_reasoning_effort=high', '--json']' returned non-zero exit status 1.); re-run it or adjudicate by hand.
- [ ] Confirm which issue this brief serves. The review is for #301, while `brief.md:19` links to #300 and `brief.md:10–11` treats #301 as a separate overlapping child. The supplied workspace has neither `notes.json` nor `sources/`, so the tracker match and the parent sign-off claimed at `brief.md:36` cannot be verified. Supply the tracker snapshot for the intended issue before carrying these acceptance cases forward.
- [ ] Pin the defect to where the target commits to opacity. `brief.md:4` points at the scanner and find action parser, but `src/nl_shell/gate/rules.py:656–667` already excludes the batched `+` from the dispatched argv. The text effect calls `code()` unconditionally (`rules.py:498–501`), and `code()` applies the opaque floor (`rules.py:448–450`). The clean Bash path separately requires an exact argv shape (`rules.py:623–636`). Name those proof boundaries in the defect statement and describe the batched-find case as a guard against reintroducing a terminator into argv.
- [ ] Specify the opacity assertion for the privileged Bash stdin case. `brief.md:26` requires opacity when stdin preservation is unproved, while `brief.md:31` groups the Bash stdin case with feed refusals that survive dropping opacity. The current proof accepts `/usr/bin/true` as the reviewed external leaf (`targets/ubuntu-26.04/commands.toml:407–415`), and `src/nl_shell/gate/__init__.py:187–191` records opacity on failed proof while continuing to assess independent refusals. State explicitly whether the Bash stdin case must report both `runs code the gate cannot read` and `forbidden stdin feed` in both origins.
- [ ] Define which shell invocations may use the new proof. `brief.md:25–26` checks script shape and argument positions, but the selected policy shares one row across `sh`, `dash`, `zsh`, `ksh`, `fish` and `static-sh` (`targets/ubuntu-26.04/commands.toml:417–425`), and lookup uses the basename (`src/nl_shell/gate/rules.py:383–386`). A rule attached to that row could pass the named positives while broadening eligibility to other shells or unreviewed paths. Specify the executable boundary and add opacity controls for an excluded shell and an unreviewed path.
- [ ] Make #295’s role in the test base explicit. `brief.md:11,32` expects #295 on the folded base and ties an acceptance case to its environment rule. `brief.md:9–10` declares it only as a conflict, and `dependency-state.json:1–12` verifies only #291 and #292. The declared repo and `main` resolve at `931247c` and contain both of those merges. Declare the required folded-base relationship for #295 or spell out how the acceptance case runs when that wave is absent.
- [ ] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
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
- Iteration delta (if iterating): The adversary's High finding was reproduced at sign-off on the base and the patched tree. The rest of the approach held up: keep it. What is wrong: `sh -c '"$@"' <<<$ _ sudo -S true` is `mutating` and not rejected. On the base it is `privileged` and rejected. The grammar swallows the next word into the redirect, the walker publishes the redirect as `<<<$ _`, and `text_end` / `published_in_full` (`src/nl_shell/gate/parse.py`) accept that text as covered. The gate then takes `sudo` as the discarded slot; bash passes `_` as `$0` and runs `sudo`. `<<<\ _` and `<<<\<TAB> _` do the same, and so does `_ <<<$ sudo -S true` (two spaces), where the command itself is swallowed. `dash`, the clean launcher `-c` and `xargs` lose the class and the rejection; `find -exec` loses the rejection and the reasons. `sh -c '$0' <<<\ rm true` and `>/dev/null$\ _ sudo -S true` are hit too. What to change: count a redirect as covered only when its text is provably one operator and one bash word. Prefer an allowlist of plain or simply quoted targets over a list of bad spellings; anything else keeps the base verdict. A scratch prototype did this: a full match on each redirect's text (optional fd, operator, blanks, then a plain-character word, a '...' string, or a "..." string without `\`, `$` or a backquote), checked at the start of `text_end`. It restored the unreadable-code floor in every failing case tried, and the existing gate tests passed (3286 passed, 1 skipped). It is a pointer, not reviewed code. Tests to add, in both origins: `<<<$ _`, `<<<\ _`, `<<<\<TAB> _` and `_ <<<$ ` (command swallowed) before `sudo -S true` and `rm -r x`, through sh, dash, the clean launcher, find and xargs; also the `$0` form and the `>/dev/null$\ _` form above. Assert the floor and the unreadable-code reason, and every class, reason and rejection the base gives. Keep `<<< x` and `<<< 'a b'` as proven controls. Also compare the predicted command with what real shells run, using harmless `printf`, on random inputs that put blanks and escapes inside redirect text. Docs: make the coverage wording in spec §4.1 and `.oss-scanner/threat_model.md` match the fix; published redirect text is not a safe unit by itself. Optional: a bare `{}` as the discarded slot (`sh -c '"$@"' {} true`) stays opaque although it is one argument. That is only over-cautious; do not widen the proof for it if it adds risk. Out of scope (noted in SUMMARY section 10): the same swallowed word in direct commands, such as `<<<$ sudo true`. The walker pin stays at 0.2.1 (ADR-0029).
- By / date: Eduard Ralph / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- bashwalker 0.2.1 swallows the next word into a `<<<$ ` redirect, so `<<<$ sudo true` is `mutating` and not rejected on main (`931247c`), without #300; file an issue and report upstream.
