# Result — issue 301 / gate-partial-evidence-floor

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The selected Ubuntu Bash `-c` fallback returns decision B for partial input and misses independently established facts such as a completed literal elevation option. On `931247c`, the generic fallback at `src/nl_shell/gate/rules.py:389-418,448-450,498-501` cannot recover these facts from the whole command-text operand. The fallback itself is deliberate: only the exact clean launcher with a literal operand gets full assessment (`:558-568,619-641`), and §4.1 says unreadable words "are never split or evaluated". B′ is a narrow exception to that sentence. It admits specific evidence from the opaque path and keeps the path opaque. Parent #205 authorizes it: "**Decision B′** (raises only): before decision B applies to non-literal text in a parsed grammar, parse the text with each expansion … standing as one unknown word, and class what can be seen. The result is the higher of that class and decision B's `destructive`." Its success criterion names `bash -c "sudo -i $x"` with a bare `bash`. A bare `bash` may contribute because B′ never lowers a verdict or removes the unreadable-code reason, so it needs no proof of the launch environment. #285 carried B′ into this child.
- Success criterion: `tests/test_gate_partial_evidence.py` demonstrates decision B′ on the bounded immediate Bash `-c` forms below. B is at least `destructive` with `runs code the gate cannot read` plus independently earned rejections. B′ keeps that reason, floor and those rejections and adds only facts established in the supported grammar. Require shipped Ubuntu sudo cases for option-specific and unresolved elevated argv reasons, both origins, opaque near misses and decision C on shared-budget exhaustion.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Raises-only policy for the immediate reviewed Bash `-c` forms below, shipped Ubuntu vectors and bounded changes to spec and threat model. As a child of #205, amend the blanket statement at `docs/design/specs/policy-gate/v1.md:147-154` and the uncertainty guarantee at `.oss-scanner/threat_model.md:233-243` to describe which established facts may be added while unresolved text remains opaque. Out of scope are `sh`, `su`, nested/stored code, arbitrary outer interpolation, stdin and file-backed scripts, forwarding and split-string grammar changes, and #206. Decision B′ is defined in #205, which says the spec states it as part of §4.1. It only raises, which §Versioning allows within v1. For the outer-expansion form use the word parts the pinned walker publishes; do not re-lex the source. Update architecture §8.3 (`docs/design/architecture/08-crosscutting-concepts.md`) in the same PR if its description of the gate changes, as `AGENTS.md` (Docs currency) requires. ADRs are not edited and the walker pin does not change (ADR-0029).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (347 of 632 failed), green with it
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

Review decision B′ for Ubuntu Bash `-c`: retain the unreadable-code floor while adding proven privilege and refusal evidence from the two supported command forms.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The two forms have distinct proof requirements and observable outcomes for both input origins, so the acceptance cases distinguish new evidence from a change to the opaque fallback. `docs/design/specs/policy-gate/v1.md:218`, `docs/design/specs/policy-gate/v1.md:247` |
| C2 Reproduction (red pre-fix) | PASS | With the production patch stashed, the bundle produced 347 assertion failures. The hard-option case returned destructive and unrejected where the direct control required a privileged refusal. `tests/test_gate_partial_evidence.py:45`, `gate-logs/C4-verify.log:52` |
| C3 Change | PASS | The two forms can add reasons and refusals without erasing any existing floor, reason or rejection. Eligibility comes from the Ubuntu Bash policy row. `src/nl_shell/gate/__init__.py:118`, `src/nl_shell/gate/__init__.py:251`, `targets/ubuntu-26.04/commands.toml:405` |
| C4 Verification (red→green) | PASS | Restoring the patch took the same 632 tests from 347 failures to 632 passes with the pinned walker and parser, including the shared-work exhaustion assertion. `tests/test_gate_partial_evidence.py:518`, `gate-logs/C4-verify.log:20`, `gate-logs/C4-verify.log:11687` |
| C5 Causal adequacy | PASS | The replay confirms that an earlier completed option still counts across an uncertain boundary, and that a here-doc body or a neighboring invocation cannot supply missing argv proof. `tests/test_gate_partial_evidence.py:142`, `tests/test_gate_partial_evidence.py:159`, `tests/test_gate_partial_evidence.py:231`, `tests/test_gate_partial_evidence.py:335`, `tests/test_gate_partial_evidence.py:560` |
| T1 Structure | PASS | The Bash policy row controls eligibility and all additional assessments use the same classification-wide work allowances. `src/nl_shell/gate/rules.py:199`, `src/nl_shell/gate/__init__.py:240`, `src/nl_shell/gate/__init__.py:268` |
| T2 Shape | PASS | The patch updates the spec, architecture and threat model alongside all six security-relevant paths. The threat model covers both loss of partial evidence and rejection when the second walk exhausts its allowance. `.oss-scanner/threat_model.md:244`, `docs/design/architecture/08-crosscutting-concepts.md:82`, `gate-logs/T2-threat-model.log:10` |
| T3 Runtime | PASS | The gate host ran the full suite with 6,482 passed and 2 skipped. The local policy suite passed 5,177 tests with one skip, and the sandbox denied socket operations in the unchanged reader and teacher suites. `gate-logs/T3-suite.log:112`, `tests/test_reader.py:291`, `tests/test_teacher_client.py:153` |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish. The separate host docs gate passed, and the replay confirmed six checker tests, immutability, link integrity and the ADR index. `gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18` |
| T5 Judgment | PASS | Both origins are exercised at the acceptance and refusal boundaries, with direct controls, opaque near misses, retained rejections and a measured work exhaustion case. `tests/test_gate_partial_evidence.py:45`, `tests/test_gate_partial_evidence.py:387`, `tests/test_gate_partial_evidence.py:494`, `tests/test_gate_partial_evidence.py:518` |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the supported forms give users enough protection when the argument proof is unavailable. The documented fallback can still leave an otherwise recognizable hard refusal at a confirmable destructive verdict. `docs/design/specs/policy-gate/v1.md:226`, `.oss-scanner/threat_model.md:251` |

I checked merged history through the folded base separately for all nine affected paths. The history includes the Bash launch, forwarding and split-string predecessors. The sole closed, unmerged PR returned by the repository search touched only the linked-issue workflow, with no affected-path overlap. [Folded base history](https://github.com/getwyrd/nl-shell/commits/dc9355e4d1af5f094db5870bdd3dc96001e26fb3), [closed PR #227](https://github.com/getwyrd/nl-shell/pull/227)

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: decision B′ partial evidence

**Result: refuted on one point.** The argument proof accepts a command whose argv the walk got wrong, and typed input is then wrongly hard-rejected.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/parse.py:332` (`_SKIPPED`/`_DROPS`) and `src/nl_shell/gate/parse.py:381` (`whole_invocations`): **the walk also drops a lone `-` before a numbered redirect, and the proof misses it.**
  - Failing cases: `bash -c - 2>/dev/null 'sudo -S $x'`, and the same with `2>&1` or `1>f`. No escaped or unusual blank is involved.
  - Real bash passes `<-c> <-> <sudo -S $x>`, checked with a recording `bash` function. The command text is therefore `-`, and `sudo -S $x` is only `$0`.
  - The pinned walker publishes `bash -c 'sudo -S $x'` plus the redirect, in a trusted tree.
  - With the patch, both origins give `privileged`, **rejected**, `forbidden stdin option`. On the pre-fix base both give `destructive`, unrejected, opaque only.
  - Cause: `published_in_full` correctly refuses to place the command. `whole_invocations` then finds nothing to mark (`marked == source`), so it reuses the first walk's layer and vouches for it.
  - `bash -c 'sudo -S $x' - 2>&1` fails the same way: bash passes an argument after `TEXT`, which spec §4.1 excludes, but the evidence is still added. The form with a visible argument, `… arg0 2>&1`, correctly keeps the floor.
  - This breaks the spec's "The gate must also know every argument bash passes to this command", and it is the same class as iteration 3 fix 3. `test_hidden_argument_adds_nothing` covers only blanks and closes. Listing one more skipped token would leave the same gap for the next one. A sounder check is that nothing but blanks lies between the published pieces of the command itself. Add both-origin tests, with and without `x=1;`.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:1211`, `docs/design/specs/policy-gate/v1.md:274`, `tests/test_gate_partial_evidence.py:368`: **the stated reason for stopping rule 2 at `-h VALUE` is false for the target's sudo-rs, and it loses a refusal.**
  - The spec and the test comment say sudo-rs reads `true` as the command in `sudo -h true -S $x`. In upstream sudo-rs v0.2.13, `src/sudo/cli/mod.rs:511,571-584`, `h` is in `TAKES_ARGUMENT_SHORT` and consumes the next argument. The parser then refuses the option as invalid. It never runs `true`. The target inventory pins 0.2.13-0ubuntu1.3.
  - Lost evidence: `bash -c "sudo.ws -l -h localhost -S $x"` stays `destructive` and unrejected. The `sudo.ws` row describes one implementation, so "only some implementations" does not apply, and the direct `sudo.ws -l -h localhost -S` is already pinned as forbidden (`tests/test_gate_commands.py`). `bash -c "sudo -l -h localhost -S $x"` is lost too, while its rule 1 twin is rejected.
  - Opposite direction: `bash -c "sudo -h -S $x"` is rejected for `-S` and pinned at `tests/test_gate_partial_evidence.py:313`. sudo-rs 0.2.13 takes `-S` there as the value of `-h`. The spec sentence, which ends reading at `-h`, also contradicts that test.
  - Low severity: the misses fall back to today's floor, and the over-raise hits a command that does nothing useful. The spec must still not state a wrong fact about sudo. Basis: upstream source at the tag. The installed binary refuses to start in this sandbox (`no_new_privs`), and Ubuntu's patches were not checked.

- NEEDS-HUMAN [impl] — `.oss-scanner/threat_model.md:251`: **"Text in another command can still cost the evidence in one case" is not true as written.** Iteration 4 asked for exactly this claim to be accurate.
  - Evidence is skipped whenever the whole input is untrusted (`src/nl_shell/gate/__init__.py:268`), which covers valid bash with no unusual blank. Typed `bash -c 'sudo -S $x'; alias ll=ls` and `bash -c 'sudo -S $x'; cat <<\EOF` (with a body) are `destructive` and unrejected. With `cat <<EOF` the input is `privileged` and rejected.
  - A proposal is still rejected in these cases by the unparseable-input rule, so only typed input is affected. This needs a wording fix, not new behaviour: name untrusted input as a second case. Spec §4.1 says only "The input must parse", which does not tell a reader that an `alias` elsewhere counts.

## Attempted and not refuted

- **Red→green evidence.** Reproduced independently in a scratch environment with the pinned dependencies: 347 failed and 285 passed on the pre-fix base, matching the C4 log. The tests call the public `gate.classify` with the shipped target. The 285 early passes are floor and control cases, so they show no regression but do not demonstrate the fix. The full suite was not re-run; T3 rests on its log.
- **Differential fuzz against real bash.** 160,000 generated inputs; the roughly 106,000 whose tree the walk trusts were compared with the argv a recording `bash` function received (`C.UTF-8` and `C`). The false positives I examined that were not harness artefacts (a failed redirect, a skipped `&&`, `\\` before the text) traced to the lone `-` above. The misses listed were mostly hidden characters or unquoted substitutions, which fall back to the floor.
- **Here-doc delimiters (iteration 4 fix).** Escaped, partly quoted and doubled-backslash delimiters never vouched for a hidden argument. Those that lost the evidence were already untrusted in the first walk.
- **Rule 1 against the direct command.** About 45 commands compared. Apart from code-taking heads and the declaration exceptions the spec names, the differences were direct classes below the floor or texts whose own walk is untrusted or not in the reviewed form.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable input is model-generated Bash `-c` proposal text, including scalar expansion syntax and surrounding shell syntax. A text-only attacker can steer the model through files or command output.

- NEEDS-HUMAN [impl] — **High**, `src/nl_shell/gate/rules.py:730`. A steered proposal can lose an independently established privilege effect or refusal because B′ truncates the argument list before the policy scanner determines what `--` means. The selected grammar can consume `--` as a required option value, including in privileged rows (`targets/ubuntu-26.04/commands.toml:189`). An isolated check of the target methods used an inert `fixture` row with a required `--label` value and a forbidden `-X` flag. For `fixture --label -- -X $x`, direct assessment rejected in both origins and B′ added no evidence. The attached-value control `fixture --label=-- -X $x` retained the refusal in both origins. The tests at `tests/test_gate_partial_evidence.py:231` cover genuine end-of-options markers and miss this required-value case.

The frozen tests cover hidden arguments, here-document boundaries, existing refusals, and shared-budget exhaustion. C4 recorded 632 passing tests with the patch and 347 failures with the production change reverted. The full suite recorded 6,482 passing tests and two skips. The isolated check supplied parsed words to the target methods.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] Validation — fitness-to-purpose — Decide whether the supported forms give users enough protection when the argument proof is unavailable. The documented fallback can still leave an otherwise recognizable hard refusal at a confirmable destructive verdict. `docs/design/specs/policy-gate/v1.md:226`, `.oss-scanner/threat_model.md:251`
- [ ] `src/nl_shell/gate/parse.py:332` (`_SKIPPED`/`_DROPS`) and `src/nl_shell/gate/parse.py:381` (`whole_invocations`): **the walk also drops a lone `-` before a numbered redirect, and the proof misses it.**
- [ ] `src/nl_shell/gate/rules.py:1211`, `docs/design/specs/policy-gate/v1.md:274`, `tests/test_gate_partial_evidence.py:368`: **the stated reason for stopping rule 2 at `-h VALUE` is false for the target's sudo-rs, and it loses a refusal.**
- [ ] `.oss-scanner/threat_model.md:251`: **"Text in another command can still cost the evidence in one case" is not true as written.** Iteration 4 asked for exactly this claim to be accurate.
- [ ] **High**, `src/nl_shell/gate/rules.py:730`. A steered proposal can lose an independently established privilege effect or refusal because B′ truncates the argument list before the policy scanner determines what `--` means. The selected grammar can consume `--` as a required option value, including in privileged rows (`targets/ubuntu-26.04/commands.toml:189`). An isolated check of the target methods used an inert `fixture` row with a required `--label` value and a forbidden `-X` flag. For `fixture --label -- -X $x`, direct assessment rejected in both origins and B′ added no evidence. The attached-value control `fixture --label=-- -X $x` retained the refusal in both origins. The tests at `tests/test_gate_partial_evidence.py:231` cover genuine end-of-options markers and miss this required-value case.
- [ ] `brief.md:4` presents the whole-word fallback as the defect. The target deliberately reserves full operand assessment for the exact clean launcher prefix and a literal operand (`src/nl_shell/gate/rules.py:558–568,619–641`). The current spec also says unreadable payload words “are never split or evaluated” (`docs/design/specs/policy-gate/v1.md:147–159`). Frame B′ as an exception that admits specific evidence from the opaque path, and state what authorizes a bare `bash -c` to contribute that evidence.
- [ ] The three red-to-green cases at `brief.md:6,25–26` all start unrejected, leaving the promise to preserve existing rejections at `brief.md:7` untested. The opaque path itself rejects elevated proposals (`src/nl_shell/gate/rules.py:448–450`), with an existing regression at `tests/test_gate_bash_command_string.py:150–153`. Add an explicit preservation case at the B′ boundary, pinning the prior rejection and its reason alongside any new evidence.
- [ ] The sibling exhaustion check at `brief.md:28` can pass from ordinary root work alone. The root walk charges the shared allowance before dispatch (`src/nl_shell/gate/__init__.py:186–187,233–243`, `src/nl_shell/gate/parse.py:226–232`), and the fallback already charges command work (`src/nl_shell/gate/rules.py:389–392,448–450,460–467`). Pin which counter should run out and its exact reason, and require a same-limit control or work observation demonstrating that the partial assessment consumed the allowance.
- [ ] `brief.md:13,25–27` bundles two distinct recognition rules. The inner case has complete source bytes for a bounded Bash walk. The outer case has only outer word parts and needs its own proof that the literal prefix forms complete tokens in the child Bash syntax. The generic `text` effect receives a single operand (`src/nl_shell/gate/rules.py:498–501`), and the selected shell row shares that effect between `bash` and `rbash` (`targets/ubuntu-26.04/commands.toml:396–405`). Pin launcher aliases and eligible option forms for each rule, and add an outer control where literal whitespace fails to establish a child token boundary.
- [ ] `brief.md:14` lists `bashwalker-work-count` as an external dependency without a resolvable reference. `pyproject.toml:17–22` pins `bashwalker==0.2.1`, and `src/nl_shell/gate/parse.py:228–232` already consumes `walked.work`. Identify this as the existing pinned API if that is the intended dependency. The declared repo and branch match the supplied target at `931247c`, and `dependency-state.json:2–5` confirms #291 is `COMPLETE`.
- [ ] `brief.md:4,13,32` attributes the B′ scope to #205 and #285 and claims tracker support. This run supplied neither `notes.json` nor `sources/`, so the tracker record could not substantiate those claims or reveal prior attempts and maintainer constraints. Add the source excerpts that authorize the literal-inner and expanding-outer cases, especially the bare launcher boundary.
- [ ] size backstop — this slice is behaving oversized: 4 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] T5 Judgment — Confirm the prior-art search covered each affected path before accepting the scope. The brief records merged precedents and no closed unmerged match, but the supplied target has one synthetic commit and no remote, so the path-level search cannot be corroborated from the bundle. `brief.md:19`
- [ ] C1 Spec — Confirm the merged and closed/rejected prior-art search covered every changed path, including the architecture update, so sign-off accounts for overlapping work. The brief records a grouped search and the disposable target has one synthetic base commit. `brief.md:19`, `docs/design/architecture/08-crosscutting-concepts.md:82`.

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
- Iteration delta (if iterating): Keep the current design and both rules; no split. Three narrow fixes remain, then re-run Check. All findings below were reproduced at sign-off on the patched tree. Fix 1 is the main reason for rejecting. 1. Rule 1 treats every `--` as the end-of-options marker, also when it is the value of an option (`rules.py`, `complete_text`, the `fixed[i - 1].text == "--"` loop). `bash -c 'systemd-run --description -- -S $x'` stays `destructive` and unrejected in both origins, while the direct command and the rule 2 twin (double-quoted) are `privileged` with `opens a shell` and reject a proposal. The same loss reaches shipped `sudo`, `sudoedit` and `doas` rows, e.g. `bash -c 'sudo -u -- -S $x'` (direct: rejected). Let the option scanner of the target row decide what `--` means instead of comparing words before the scan. Do not weaken the real marker: `bash -c 'sudo -- -S $x'` and `bash -c 'sudo rm -- -f $x'` must keep only the floor, and `bash -c 'sudo -S -- -x $x'` must stay rejected for `-S`. Add both-origin tests with the `systemd-run` case and one `sudo` case, and correct the marker sentence in spec §4.1. 2. The argument proof misses a lone `-` that the walk drops before a numbered redirect (`parse.py`, `_SKIPPED`/`_DROPS`, `whole_invocations`). `bash -c - 2>/dev/null 'sudo -S $x'` and `bash -c 'sudo -S $x' - 2>&1` are `privileged` and rejected, typed input included. Real bash passes `<-c> <-> <sudo -S $x>` and `<-c> <sudo -S $x> <->`, so both must keep the floor (`destructive`, not rejected). Cause: nothing is marked, so the first walk's layer is reused and vouches for the command that `published_in_full` had refused. Do not just add `-` to the list of skipped text; that leaves the same gap for the next one. Accept a command only if nothing but blanks lies between its own published pieces. Add both-origin tests, with and without `x=1;` in front. `bash -c 'sudo -S $x' 2>&1` must still give evidence, and the iteration 1-4 cases must keep passing. Fallback if this check cannot be made sound: remove the second walk (`whole_invocations`, `_nothing_dropped`) and use only the commands `published_in_full` places. Checked at sign-off: both cases above then keep the floor, and the brief's main cases tried still pass, including `export SUDO_PROMPT=x; bash -c 'sudo -S $x'`. Commands after `x=1;`, inside `if` or in parentheses then keep only the floor. State that limit in spec §4.1 and the threat model, and change the tests that pin those forms. 3. Two false statements in the documents. a. Spec §4.1 (and the test comment) says sudo-rs reads `true` as the command in `sudo -h true -S $x`. Upstream sudo-rs v0.2.13 (`src/sudo/cli/mod.rs`, `TAKES_ARGUMENT_SHORT`) takes `true` as the value of `-h` and then refuses the option as invalid. Correct the reason, and restore the lost refusal: `bash -c "sudo.ws -l -h localhost -S $x"` stays `destructive` and unrejected, while the direct command and the rule 1 twin are rejected with `forbidden stdin option`. Make the spec agree with the pinned `bash -c "sudo -h -S $x"` test, or change that test. b. `.oss-scanner/threat_model.md` says text in another command can cost the evidence "in one case". Untrusted input is a second case: typed `bash -c 'sudo -S $x'; alias ll=ls`, and the same with `cat <<\EOF`, are `destructive` and unrejected. Wording fix only, no new behaviour. Say it in spec §4.1 too, where "The input must parse" does not tell a reader that an `alias` elsewhere counts.
- By / date: Eduard Ralph / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
