# Result — issue 298 / gate-env-split-string

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The Ubuntu `env` rule declares split-string options but passes their literal payload to the generic code fallback. On `931247c` see `targets/ubuntu-26.04/commands.toml:229-240` and `src/nl_shell/gate/rules.py:448-450,498-501,749-752`.
- Success criterion: `tests/test_gate_env_split.py` proves that reviewed uutils split strings contribute the effective inner policy at the `env` wrapper floor, after processing inherited and decoded options and assignments. Unproven syntax or runtime values retain at least `destructive` with `runs code the gate cannot read` (decision B) and independent rejections. Preserve the existing proposal rejection for possible elevation that the pre-existing whole-word split fallback independently identifies, including `env -S sudo true`. Verify class, reasons and rejection for both origins and shared walker and command exhaustion through a reviewed nested Bash route.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Reviewed Ubuntu uutils `env` split handling, matching target vectors, and the supported boundary in spec §4.1 and the threat model. The fallback covers unreviewed grouped flags, optional forms and uncertain command boundaries. Out of scope are arithmetic/name operands, new runtime forwarding forms, B′, #206 and version pins. The split grammar is Ubuntu's uutils behaviour, so the target row selects it and shared code names no OS (ADR-0023). This is v1 work: §4 already requires these wrappers to be classed by their inner command, and §4.1 lists the remaining command-text grammars as pending (`docs/design/specs/policy-gate/v1.md:122-125,186-187`). Update architecture §8.3 (`docs/design/architecture/08-crosscutting-concepts.md`) in the same PR if its description of the gate changes, as `AGENTS.md` (Docs currency) requires. ADRs are not edited and the walker pin does not change (ADR-0029).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (145 of 255 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/policy-gate/v1.md src/nl_shell/gate/rule
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Review Ubuntu 26.04 `env` split-string classification so proven argv gets its inner policy and uncertain forms retain the unreadable-code floor.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines when the Ubuntu grammar may lower classification and preserves independent refusals and shared budgets. The acceptance cases distinguish decoded argv, literal stdin and forwarding (`brief.md:5`, `brief.md:23`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed, the short, long and empty-string cases failed on `destructive` versus `mutating` in both origins (`tests/test_gate_env_split.py:54`). |
| C3 Change | PASS | The change stays within the target grammar, classifier, regression tests and required policy docs. The loader-assignment and literal-stdin tests pin the carry-forward decisions (`targets/ubuntu-26.04/commands.toml:246`, `tests/test_gate_env_split.py:343`, `tests/test_gate_env_split.py:365`). |
| C4 Verification (red→green) | PASS | The independent run produced 145 assertion failures before the fix and all 255 split cases passed after restoration. The separate pinned-walker check passed, and the frozen gate agrees (`gate-logs/C4-verify.log:15`, `gate-logs/C4-verify.log:6274`). |
| C5 Causal adequacy | PASS | Recovering effective argv addresses the loss of inner policy facts. Whole-word elevation, forbidden stdin and shared budget exhaustion still produce their own refusals (`src/nl_shell/gate/rules.py:875`, `tests/test_gate_env_split.py:238`, `tests/test_gate_env_split.py:251`, `tests/test_gate_env_split.py:422`). |
| T1 Structure | PASS | The target selects the grammar and invalid policy fails closed, keeping target syntax out of shared policy decisions (`targets/ubuntu-26.04/commands.toml:246`, `tests/test_gate_env_split.py:442`). |
| T2 Shape | PASS | The policy spec, threat model and architecture describe the conditions for a lower confirmation class. An independent path comparison confirmed the threat-model update alongside all affected policy files (`gate-logs/T2-threat-model.log:10`, `.oss-scanner/threat_model.md:276`, `docs/design/architecture/08-crosscutting-concepts.md:89`). |
| T3 Runtime | PASS | The frozen whole suite recorded 5,766 passed and two skipped. After loading the missing display dependencies and retrying the local failures, the remaining 52 failures all traced to sandbox socket permissions (`gate-logs/T3-suite.log:102`, `reviewer-suite-retry.log:644`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish. The independent host docs rerun passed immutability, link and ADR checks (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:21`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Restore and test the planned fallback for unreviewed optional signal forms — `env --block-signal=INT -S 'true'` and the same option inside the split each returned `mutating` with no unreadable-code reason in both origins (`brief.md:13`, `targets/ubuntu-26.04/commands.toml:238`, `src/nl_shell/gate/rules.py:762`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Confirm that uutils 0.10.0 semantics are the right deployment boundary and that the documented loader and lookup assumptions are acceptable for a lower confirmation class. Sign off on the stacked change after its forwarding prerequisite lands (`.oss-scanner/threat_model.md:288`, `brief.md:59`). |

The disposable base had the same tree as the head of the still-open forwarding prerequisite. The independent red-to-green run used that folded base. [PR #313](https://github.com/getwyrd/nl-shell/pull/313)

Prior art was checked on all eight affected paths in merged main history and against the file list of the sole closed, unmerged PR. The merged history supplies the target policy, literal Bash assessment and loader protections. The closed PR touched only the linked-issue workflow. [Target policy PR](https://github.com/getwyrd/nl-shell/pull/282) · [Walker pin PR](https://github.com/getwyrd/nl-shell/pull/290) · [Closed PR files](https://github.com/getwyrd/nl-shell/pull/227/files)

The local suite initially lacked `prompt_toolkit` and `wcwidth`. With the cached dependencies supplied, 115 of the 167 failed cases passed on retry. The other 52 failed when opening, binding or connecting to local sockets. The escalation request to rerun those tests with sockets enabled could not be completed. The T3 verdict uses the full frozen run, where the reader and teacher suites ran. Separate target, vector and architecture checks passed locally with 678 passed and one skipped.

Inert `printf` probes on the installed uutils 0.10.0 matched the decoder for quoting, escaped delimiters, comments, truncation and rejected double-quoted `\c`. [Tagged uutils grammar](https://github.com/uutils/coreutils/blob/0.10.0/src/uu/env/src/split_iterator.rs#L128-L330)

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: gate-env-split-string (round 3)

Two findings and one test note. The decoder itself held up.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/uutils_env.py:105` (called with `_tilde` from `src/nl_shell/gate/rules.py:878`): **a tilde word ends the split search, but its value can still be an option or an assignment.**
  - Failing case: `HOME=A=1; env ~ -S 'sudo -S true'` is `mutating`, unrejected and without the unreadable-code reason, in both origins. The direct form `HOME=A=1; env ~ sudo -S true` is `privileged` and rejected with `forbidden stdin option`. `HOME=A=1; env ~ -S 'rm -r x'` is also only `mutating`.
  - Checked on the installed uutils 0.10.0: `HOME=A=1; env ~ -S 'printf [%s]\n split'` prints `[split]`, and `HOME=-i` does the same. `env` does split the string there.
  - The base gives the same verdict, so this is not a regression. The patch does add claims that are false for it: the `expand` docstring ("still cannot be an option or an assignment", `uutils_env.py:90-91`), spec `docs/design/specs/policy-gate/v1.md:326` and `.oss-scanner/threat_model.md:279` (the floor stays for a runtime value where `env` still looks for options). `tests/test_gate_env_split.py:126` pins the lenient result for the plain `~/x` form.
  - Possible fix: keep the floor when a split option follows a tilde word, at least when the input writes `HOME`, and add this case in both origins. The alternative is to state the exception in the spec and the threat model.

- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:884-891`: **when the split text decodes fully but `env` is not "established", the decoded argv is discarded, and its refusals go with it.**
  - `A=1 env -S 'sudo -S true'` is `destructive` and unrejected in both origins. `A=1 env sudo -S true` is `privileged` and rejected (`forbidden stdin option`).
  - `env -S 'PATH=/x SUDO_ASKPASS=/x sudo true'` is `destructive` and unrejected. Its direct form is rejected for `SUDO_ASKPASS`, and so is the same string behind `/usr/bin/env`.
  - `env -S 'PATH=/x sudo ls' <<< x` loses `forbidden stdin feed` in the same way.
  - A harmless prefix or the text `PATH` therefore hides a refusal. The loader case behaves differently: `export LD_PRELOAD=/x; env -S 'sudo -S true'` keeps the floor and also assesses the decoded argv, so it is rejected.
  - The base gives the same verdicts, and the spec does say that the floor stays for such an `env`. The brief sets `destructive` as the floor for unproven syntax or runtime values, and these strings are neither. Decide whether to assess the decoded argv beside the floor here too, or to accept the gap and name it as residual in the threat model. This is tagged for you because the last sign-off said to keep the policy code.

- Minor, no action required: `src/nl_shell/gate/uutils_env.py:16`. Removing `\r` and `\f` from `_BLANKS` leaves the split tests and `tests/test_gate_commands.py` green. The shipped set is correct: the real `env` splits on both. Two more parameters in `test_split_equals_the_argv_it_gives` would pin it.

## Attempted and not refuted

- **Red to green.** Reproduced with the pinned dependencies: 255 pass with the fix, and the same file on the pre-fix base gives 145 failed and 110 passed, which matches the C4 log. The tests call the public `gate.classify`, not a copy of it. I did not re-run the whole suite. For that I rely on `gate-logs/T3-suite.log` (5766 passed, 2 skipped).
- **Split grammar.** 15,000 random strings (quotes, escapes, comments, line breaks, blanks) gave the same argv, or the same refusal, as the installed uutils 0.10.0.
- **Argument pass.** For 8,364 random option, assignment and split mixes that the gate treats as readable, the real `env` never succeeded with a result different from that of the decoded argv.
- **Parity with the direct form.** In 9,804 generated pairs, the lower verdicts I inspected were of two kinds: the `PATH` case above, and `env -S '… sudo' -S true`. The second is correct, because `env` consumes that second `-S` too.
- **Wrappers and options.** Nested `env`, `find`, `xargs` (including `-I`), forwarding scripts, abbreviated options (`--split=`, `--argv=`) and `LD_*` handed to a child `env` gave no wrongly lowered verdict.
- **Test strength.** I tried 28 mutations of the new code. Four survived: the two blank ones above, and two that look equivalent (`not elevated` in `split_string`, and `a`/`f` in `_VALUE_LETTERS`), because another check already keeps the floor.
- **Round 2 requests.** The loader-variable, `LD_LIBRARY_PATH`, stdin-launcher and forwarding-on-stdin cases are all documented and tested, and the mutation that let the forwarding script through is now killed.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched — model-proposed `env` options, split strings and trailing arguments, including runtime values from shell variables that repository tooling can set.

- NEEDS-HUMAN [impl] — **High**, `src/nl_shell/gate/uutils_env.py:147` and `src/nl_shell/gate/rules.py:1094`. The split pass copies the remaining arguments once it sees an original operand. A decoded option can consume that operand as its value, so the final option parser is still active in the copied arguments. It then treats a shell expansion as exactly one required option value. A model can supply the command text and repository tooling can set the expanded variable. Bash can supply zero or multiple arguments there, changing which command runs. The patch drops the unreadable-code floor in this case, so a destructive or privileged step can escape its required classification.

  An inert regression case is `/usr/bin/env -i -S '-u' X -u $Y /usr/bin/printf --version`. Bash with uutils 0.10.0 printed the `env` version with `Y` unset and the `printf` version with `Y=X`. The pinned classifier returned `mutating`, unrejected, in both origins. The opaque fallback returned `destructive` with `runs code the gate cannot read`. The runtime-value cases at `tests/test_gate_env_split.py:180` miss expansions consumed as option values after the split pass stops. Assert that this case retains the unreadable-code floor in both origins.

The existing tests cover decoded sudo stdin and prompt-variable refusals, literal Bash stdin, forwarding exclusions, loader floors and shared budgets. The frozen C4 and T3 gates passed.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Restore and test the planned fallback for unreviewed optional signal forms — `env --block-signal=INT -S 'true'` and the same option inside the split each returned `mutating` with no unreadable-code reason in both origins (`brief.md:13`, `targets/ubuntu-26.04/commands.toml:238`, `src/nl_shell/gate/rules.py:762`).
- [ ] Validation — fitness-to-purpose — Confirm that uutils 0.10.0 semantics are the right deployment boundary and that the documented loader and lookup assumptions are acceptable for a lower confirmation class. Sign off on the stacked change after its forwarding prerequisite lands (`.oss-scanner/threat_model.md:288`, `brief.md:59`).
- [ ] `src/nl_shell/gate/uutils_env.py:105` (called with `_tilde` from `src/nl_shell/gate/rules.py:878`): **a tilde word ends the split search, but its value can still be an option or an assignment.**
- [ ] `src/nl_shell/gate/rules.py:884-891`: **when the split text decodes fully but `env` is not "established", the decoded argv is discarded, and its refusals go with it.**
- [ ] **High**, `src/nl_shell/gate/uutils_env.py:147` and `src/nl_shell/gate/rules.py:1094`. The split pass copies the remaining arguments once it sees an original operand. A decoded option can consume that operand as its value, so the final option parser is still active in the copied arguments. It then treats a shell expansion as exactly one required option value. A model can supply the command text and repository tooling can set the expanded variable. Bash can supply zero or multiple arguments there, changing which command runs. The patch drops the unreadable-code floor in this case, so a destructive or privileged step can escape its required classification.
- [ ] The source supports the `env` fallback diagnosis (`targets/ubuntu-26.04/commands.toml:229–240`, `src/nl_shell/gate/rules.py:448–450,498–501`), but the brief identifies its tracker item as #298 (`brief.md:19`) and lists #301 as a conflict (`brief.md:10–11`). The requested review is for #301. Reconcile the issue and brief, and supply its tracker snapshot. `notes.json` and `sources/` are absent, so the claimed tracker support at `brief.md:34` and any maintainer constraints remain unverified.
- [ ] The red-to-green cases can pass while dropping options that precede the split. `brief.md:5` promises inherited and decoded option handling, but every specified split probe starts with the split option (`brief.md:6,25–30`). The current scan returns previously collected options separately from the remaining operands (`src/nl_shell/gate/rules.py:672–674,749–751`). Require a direct-argv comparison with an original option before the split whose policy effect the test can observe.
- [ ] The nested Bash acceptance cases expand the launcher proof. `brief.md:13` scopes the work to `env` split handling, while `brief.md:28,30` expect a decoded route to reach Bash assessment. Today the launcher proof starts from a shell invocation and requires the exact clean prefix. Ordinary argv recursion drops that proof (`src/nl_shell/gate/rules.py:424,446,560–578,765–774`). Name which decoded launcher shapes qualify and require a paired clean control for the loader-assignment case. Its opaque result alone also passes when decoded launchers never reach Bash assessment.
- [ ] The acceptance base for the loader cases is underspecified. The target resolves to `getwyrd/nl-shell @ main` at `931247c`, and #291 resolves as `COMPLETE` (`dependency-state.json:1–6`). `brief.md:10–11` treats #295 as an earlier conflicting wave, but `brief.md:30` assumes its behavior on the effective base. Make #295 an explicit prerequisite if those cases are required for acceptance, or give separate expectations for bases with and without its guard.
- [ ] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] C3 Change — Decide whether #298 should also lower the floor for Bash scripts read from fd 0 — the split-decoded here-string probe changed from `destructive` to `mutating` in both origins, while the brief leaves stdin unpinned and the new spec promises the literal `-c` route (`src/nl_shell/gate/rules.py:789`, `src/nl_shell/gate/rules.py:962`, `docs/design/specs/policy-gate/v1.md:341`).
- [ ] `src/nl_shell/gate/rules.py:888` — **A loader variable set inside the split string now loses the unreadable-code floor.**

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
- Iteration delta (if iterating): The decoder (`split` in `uutils_env.py`) and the spec structure are sound; keep them. Make three narrow policy fixes and one doc change. Work from the uutils 0.10.0 source instead of guessing its behaviour: `src/uu/env/src/env.rs`, `process_all_string_arguments` (the single split pass) and `uu_app` (the option parse that follows it). Adapt the logic in Python as `split` already does; add no Rust or Bash dependency. 1. Runtime value as an option value after the split pass (High, security review). `/usr/bin/env -S '-u' X -u $Y printf x` fell from `destructive` to `mutating`. Confirmed at sign-off: with `Y='X printf INJECTED:'` the real env runs the injected command. - Cause: the split pass stops at `X`, but the final parse takes `X` as the value of `-u` and goes on reading options. Bash can turn an unquoted expansion into zero, one or many arguments, and the gate counts it as exactly one. - Fix: when a split string was read, keep the unreadable-code floor if any argument that is not literal comes before the command word in the FINAL parse, including as an option value or in an assignment. That is what the spec already promises. - Tests in both origins: `-u $Y`, `-C $Y`, and the review's case `/usr/bin/env -i -S '-u' X -u $Y /usr/bin/printf --version`. 2. Signal options. `env --block-signal=INT -S 'true'` and `env -S '--block-signal=INT true'` are now `mutating`; the brief keeps unreviewed optional forms at the floor. Add `--block-signal`, `--default-signal` and `--ignore-signal` to `split_unproven`, name them in the spec, and test them before and inside the string, with and without a value. 3. Tilde word before a split option. `HOME=A=1; env ~ -S 'sudo -S true'` is `mutating`, but env does split it. `~/x` has the same problem: with `HOME=A=1` it becomes the assignment `A=1/x` (confirmed with the real env). Keep the floor when a split option follows a tilde word, at least when the input writes `HOME`. Correct the `expand` docstring, the spec and the threat model to match, adjust `test_no_split_after_a_tilde_command` if needed, and test both forms in both origins. 4. Lost refusals: document only, do not change the behaviour. When the string decodes but `env` is not established, the decoded argv is not assessed, so `A=1 env -S 'sudo -S true'` is `destructive` and not rejected, while `A=1 env sudo -S true` is rejected. Name this as a residual gap in the threat model. Settled, do not reopen: scripts on stdin and loader variables inside the string (iteration 2), and the four plan-review findings, which the revised brief answers. The slice is still one outcome, so no split. Not build work, follow-ups for the human: the direct form `/usr/bin/env -u X -u $Y printf x` has the same gap as point 1 on the base, and point 4 may deserve its own fix. #313 must merge before this one.
- By / date: Eduard Ralph / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 4 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
