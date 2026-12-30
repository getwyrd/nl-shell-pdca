# Result — issue 339 / gate-stdin-of-opened-shells

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: Some programs start a shell, or queue shell text, when they get no command of their own, and that shell reads its script from stdin. The gate has no row for them, so `unshare <<<'sudo -i'`, `chroot / <<<'sudo -i'`, `echo 'rm -rf ~' | unshare` and `at now <<<'sudo rm -rf /'` are all `mutating` with only "not allowlisted", for proposals and typed input. No reason mentions the code on stdin. `sg` and `newgrp` are right already ([issue #339](https://github.com/getwyrd/nl-shell/issues/339), split from #205).
- Success criterion: `tests/test_gate_opened_shell_stdin.py`, through the public `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`, passes for both the `typed` and `proposal` origin. Every input under "Must be raised" gets the class, rejection and reasons given there. Every input under "Must not change" keeps exactly the class, rejection and reasons it has on the base. No result has "could not class". Policy-gate v1 §4.1 has the review list described under "Review list", and `gate-vectors.toml` has the issue's `unshare`, `chroot` and `at now` examples.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: The class of a command that opens a shell, or queues shell text, because it has no command of its own, when its stdin is a feed, a file or unknown. This covers `unshare`, `chroot`, `at`, `batch`, `setarch` with its installed aliases, `nsenter` and `script`, plus the review list. This is gate logic as well as target data: the rows, and the code in `src/nl_shell/gate/` that decides when text on stdin is a script (see "Facts Do needs"). In the same patch: policy-gate v1 §4.1, including the sentence that names `unshare` as a wrapper without a row (`:630`) and the "remains pending" sentence (`:680-681`); the threat model's list of wrappers without a row (`.oss-scanner/threat_model.md:446`) and any gap this leaves; the matching paragraph of architecture §8.3 (`docs/design/architecture/08-crosscutting-concepts.md:96-107`). / out of scope: the verdict for a plain `bash <<<…`, `sh <<<…` or `bash -c …`, which stays at the `destructive` floor on purpose (#205); typed arithmetic and name operands (#340); stored code (#206); live execution (#266); bashwalker.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (594 of 857 failed), green with it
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

Issue #339 asks the Ubuntu 26.04 policy gate to recognize scripts read by implicitly opened shells and queued jobs while preserving ordinary command input and existing refusals.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Both origins have testable outcomes for literal scripts, unreadable sources, visible commands and listing modes, including the accepted quoted-option tradeoff (`brief.md:30–48`, `brief.md:98–106`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed, `unshare <<<'sudo -i'` returned `mutating`, accepted, with only “not allowlisted” for both origins (`tests/test_gate_opened_shell_stdin.py:45`, `gate-logs/C4-verify.log:209–222`). |
| C3 Change | PASS | The change stays within the approved classifier scope. The requested examples have vectors and the Ubuntu review list gives a disposition for each program (`targets/ubuntu-26.04/gate-vectors.toml:439–489`, `docs/design/specs/policy-gate/v1.md:498–511`, `brief.md:108`). |
| C4 Verification (red→green) | PASS | I reproduced 594 failures and 263 passes before the fix, then 857 passes with it, with 10 skips in each run. Enabling the Ubuntu reference checks gave 867 passes with the pinned parser and walker (`gate-logs/C4-verify.log:24`, `gate-logs/C4-verify.log:26406`, `pyproject.toml:20–22`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Distinguish literal `@` inside quoted substitutions from expansions that can yield several arguments — both origins still reject ordinary `cat` input and a proven `at -l` listing as scripts (`src/nl_shell/gate/rules.py:650`, `src/nl_shell/gate/rules.py:1256`, `src/nl_shell/gate/rules.py:1266`). |
| T1 Structure | PASS | Nested scripts share the outer verdict and both work budgets, so a new script cannot reset the assessment limits or discard an earlier refusal (`src/nl_shell/gate/__init__.py:298–318`). |
| T2 Shape | PASS | The threat model and spec both disclose the accepted job-file symlink limitation, and the architecture describes the visible-command case (`.oss-scanner/threat_model.md:492–497`, `docs/design/specs/policy-gate/v1.md:519–523`, `docs/design/architecture/08-crosscutting-concepts.md:104–114`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen run passed 9,320 tests with 12 skips (`gate-logs/T3-suite.log:151`). My run passed 9,265 with 13 skips and 54 socket-related failures. The same 54 tests failed on the base under sandbox socket restrictions (`tests/test_reader.py:291`, `tests/test_teacher_client.py:163`). |
| T4 Contribution | N/A | The PR description is drafted after Check and the required contribution audit runs at publish (`gate-logs/T4-contribution.log:10`). I separately reproduced all six documentation tests, immutability, 94 valid links and 30 indexed ADRs (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the recorded prior-art review still covers the target base — `brief.md:23` records merged history by both affected paths and closed work including #227, but the single-commit copy contains none of the three cited commits or PR history to verify overlap independently. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether retaining the destructive floor without reporting elevation is acceptable when a quoted operand is itself an option — a user can still confirm a command whose feed reaches a shell (`docs/design/specs/policy-gate/v1.md:469–471`). |

### C5 evidence · P2

Bash `--noprofile --norc` with `set --` and `printf` confirmed that the quoted substitutions below each supply one argument. Only the classifier received the sample commands. On the base, both inputs were `mutating` and accepted for both origins.

- `chroot "$(printf /srv/root@v1)" cat <<<'foo > bar'` supplies the single root path `/srv/root@v1`. The patch rejects `> bar` as a relative redirect. Replacing `@` with `-` gives the expected `destructive` floor without rejection (`docs/design/specs/policy-gate/v1.md:453–462`).
- `at -q "$(printf %.1s a@b)" -l <<<'sudo ls'` supplies queue `a`. The patch returns `privileged` and “forbidden stdin feed”. Moving `-l` before `-q` restores the expected `mutating` result. With `</dev/null` in the original order the patch still raises the listing to `destructive` (`docs/design/specs/policy-gate/v1.md:488–496`).

Cover these single-argument cases alongside the existing multi-argument controls for `"$@"` and `"${p[@]}"` in `tests/test_gate_opened_shell_stdin.py:169`, `tests/test_gate_opened_shell_stdin.py:209–210` and `tests/test_gate_opened_shell_stdin.py:291–311`.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 339, iteration 4

Evidence basis: I re-ran the bundle test on an export of the base (`HEAD`) and on the patched target, in a fresh venv with the pinned parser versions. Base: 594 failed, 263 passed. Patched: 857 passed, 10 skipped (the `reference_host` audits). This matches `gate-logs/C4-verify.log`. The full suite result is taken from `gate-logs/T3-suite.log`; I did not re-run it.

Limit: the sandbox's permission check refused my batch of extra classifier probes, so I ran none. Both findings below come from **reading the code** and were not executed.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:1212` (`self.moves_cwd |= …`): a working directory changed by a wrapper *in front of* the opener is lost. Only an opener's own facts, or another opener behind it (`:1417`), set `moves_cwd`. The `env` row accepts `-C`/`--chdir` (`targets/ubuntu-26.04/commands.toml:346`) but gives it no effect, and `find -execdir` (`:379`) sets nothing either. Concrete case: `env -C /dev unshare <<<'echo x > sda'`. The opened shell starts in `/dev` and writes `/dev/sda`, but the script is assessed with `cwd_unplaced` false (`src/nl_shell/gate/__init__.py:315`). By reading, the result is `destructive` and not rejected. The equivalent `unshare -w /dev <<<'echo x > sda'` must be rejected (`tests/test_gate_opened_shell_stdin.py:473`). `find /dev -maxdepth 0 -execdir unshare \; <<<…` and `unshare env -C /dev unshare <<<…` have the same shape. The base does not reject these either, so this is a missed case and not a regression. It does fall under the rubric's "Path resolution" class, and `docs/design/specs/policy-gate/v1.md:411` describes only the opener's own options. Fix: treat a directory-changing wrapper option as moving the shell and add these forms to the test at `:473`, or name the gap in the spec and the threat model.
- Minor, no action required from a human — `src/nl_shell/gate/rules.py:1293` (`names_shell`): behind a quoted word and a wrapper without a row, only mode `shell` rows and openers with `command = true` count. So `chroot "$d" ionice script <<<'sudo -i'`, and the same with `ionice newgrp` or `ionice runuser - bob`, should show only the floor, although a shell reads the feed. `chroot "$d" ionice bash <<<'sudo -i'` is rejected. The choice looks deliberate, because `chroot "$d" tee script` must stay unassessed (`tests/test_gate_opened_shell_stdin.py:178`), and `docs/design/specs/policy-gate/v1.md:466` hints at it. The gap lists (`v1.md:521-523`, `.oss-scanner/threat_model.md:495`) name only "a shell without a row". One more clause there would make them complete.

Attempted to refute by reading; could not:

- **Tests bypass production or are tautological.** They call the public `gate.classify`, import inside the functions, compare exact class, rejection and reasons for the "must not change" list, and go red on the base.
- **Sign-off point 1 (visible command).** `shows_command` (`rules.py:1260`) needs every earlier word to be one argument and rejects shells, openers and hidden commands. The five commands from the sign-off are tested in both origins.
- **Sign-off point 2 (listing mode).** `open_shell` now returns when `reads_no_script` proves the mode (`rules.py:1196`). Both orders are tested with a literal feed and a file redirect.
- **Sign-off point 3 (dropped elevation).** `refusal_seen` lets the trial's verdict through (`rules.py:1411`). I looked for an elevation hidden by the reset in `unknown` (`:996`) and found none: a split string beside a non-literal word is not decoded and keeps the floor, and visible words are still judged by the opener's own `conservative` pass (`:1148`).
- **Sign-off point 4 (`capsh --shell`).** The last value wins, and a value that is not literal gives the floor (`rules.py:520`). The review table is updated.
- **Sign-off point 5 (symlinked job file).** Named in both `v1.md` and the threat model.
- **The patch lowers a base verdict.** `open_shell` runs after the unchanged row or no-row assessment and only calls `add` (`rules.py:1169`). I found no path that removes a finding.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs: model-proposed command text, stdin feeds, file and path names, and shell-variable expansions in command arguments.

- No security finding. Checked shell-opener option parsing, unknown arguments, visible commands, inherited feeds, and nested assessment in `src/nl_shell/gate/rules.py:1169` and `src/nl_shell/gate/__init__.py:298`. The patch's tests exercise hostile inputs for both typed and proposal origins; frozen C4 reports 857 passed and T3 reports 9,320 passed.
- NEEDS-HUMAN [human] — Independent classifier reproduction was unavailable because this sandbox lacks `bashwalker`; no additional finding was confirmed. The frozen gate logs provide the available runtime evidence.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C5 Causal adequacy — Distinguish literal `@` inside quoted substitutions from expansions that can yield several arguments — both origins still reject ordinary `cat` input and a proven `at -l` listing as scripts (`src/nl_shell/gate/rules.py:650`, `src/nl_shell/gate/rules.py:1256`, `src/nl_shell/gate/rules.py:1266`).
- [x] T5 Judgment — Confirm the recorded prior-art review still covers the target base — `brief.md:23` records merged history by both affected paths and closed work including #227, but the single-commit copy contains none of the three cited commits or PR history to verify overlap independently.
- [x] Validation — fitness-to-purpose — Decide whether retaining the destructive floor without reporting elevation is acceptable when a quoted operand is itself an option — a user can still confirm a command whose feed reaches a shell (`docs/design/specs/policy-gate/v1.md:469–471`).
- [x] `src/nl_shell/gate/rules.py:1212` (`self.moves_cwd |= …`): a working directory changed by a wrapper *in front of* the opener is lost. Only an opener's own facts, or another opener behind it (`:1417`), set `moves_cwd`. The `env` row accepts `-C`/`--chdir` (`targets/ubuntu-26.04/commands.toml:346`) but gives it no effect, and `find -execdir` (`:379`) sets nothing either. Concrete case: `env -C /dev unshare <<<'echo x > sda'`. The opened shell starts in `/dev` and writes `/dev/sda`, but the script is assessed with `cwd_unplaced` false (`src/nl_shell/gate/__init__.py:315`). By reading, the result is `destructive` and not rejected. The equivalent `unshare -w /dev <<<'echo x > sda'` must be rejected (`tests/test_gate_opened_shell_stdin.py:473`). `find /dev -maxdepth 0 -execdir unshare \; <<<…` and `unshare env -C /dev unshare <<<…` have the same shape. The base does not reject these either, so this is a missed case and not a regression. It does fall under the rubric's "Path resolution" class, and `docs/design/specs/policy-gate/v1.md:411` describes only the opener's own options. Fix: treat a directory-changing wrapper option as moving the shell and add these forms to the test at `:473`, or name the gap in the spec and the threat model.
- [x] Independent classifier reproduction was unavailable because this sandbox lacks `bashwalker`; no additional finding was confirmed. The frozen gate logs provide the available runtime evidence.
- [x] Brief lines 30–32 treat submission to `at` or `batch` as proof that the eventual `sudo` inherits the submitter’s feed. Line 52 describes a queued job. Policy §5 requires a feed at the receiving invocation (`docs/design/specs/policy-gate/v1.md:695–699`), and `notes.json` refers to proposal rejections in #205 without supplying those cases. Separate classification of the job text from the decision to reject both origins for “forbidden stdin feed”. Document the evidence or the conservative policy choice for queued jobs.
- [x] The “data” surface in brief line 16 understates the fix. An argv row with no command only applies a default verdict (`src/nl_shell/gate/rules.py:1078–1084,1307–1310`). Literal stdin assessment requires a Bash shell row and the clean launcher path (:253–258, 1247–1257). Include gate logic in scope and specify how the new rows trigger nested assessment while retaining the floor.
- [x] The tests in brief lines 28–44 can pass while missing the file-only `script` case promised on line 52. Its existing text row already marks any positional argument opaque and handles `-c` separately (`targets/ubuntu-26.04/commands.toml:605–611`, `src/nl_shell/gate/rules.py:1327–1328`). Require `script logfile <<<'sudo ls'` to show elevation and feed refusal, and check that an explicit `-c` command keeps its baseline verdict with the same input.
- [x] Brief line 46 permits dropping the only proposal rejection for `sudo unshare -r ls`. That changes acceptance for an explicit command with no stdin script. The rejection comes from the unclassified elevated option check (`src/nl_shell/gate/rules.py:954–962`). Preserve it with a regression test or split the relaxation into a separate policy decision. A build-note entry alone leaves the outcome optional.
- [x] Brief line 26 assigns M0, but `notes.json` records `"milestone": null` and the triage comment says “The milestone is left to the maintainer.” The target expects an issue on the open milestone (`AGENTS.md:19–21`). Mark M0 as proposed pending maintainer assignment.
- [x] size backstop — this slice is behaving oversized: 3 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C1 Spec — Confirm the prior-art search still covers the reviewed base — `brief.md:23` records merged and closed work by path for both rules and target data, but the single local snapshot at `64f0207` cannot establish what changed since the plan at `2ea4d5e` (`brief.md:3`).
- [x] C1 Spec — Confirm the prior-art search covers the affected paths — `brief.md:23` records merged and closed work for `rules.py` and `commands.toml`, but the single-commit snapshot cannot establish whether earlier decisions also constrain `parse.py` and `__init__.py`.
- [x] `src/nl_shell/gate/rules.py:1081`, `docs/design/specs/policy-gate/v1.md:396`: typed commands that clearly have their own non-shell command are now refused if their input mentions `sudo`.
- [x] `src/nl_shell/gate/rules.py:1128` — A cloned repository controls the `job` path and its symlink target; attacker text can steer a proposal containing `at -f job now <<<'sudo -i'`. If `job` links to `/dev/stdin`, `at` reads the here-string as its job, but the new lexical `names_a_file` check treats `job` as a separate file and skips assessing the literal script. The resulting destructive, non-rejected verdict would miss the privileged step and forbidden stdin feed. `tests/test_gate_opened_shell_stdin.py:168` covers an ordinary `job`, not this symlink. Concrete test: create `job -> /dev/stdin`, then classify that command for both origins and require `privileged` plus feed rejection. Toolchain unavailable (`bashwalker` is absent here); finding unconfirmed.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up issue: Gate: a literal `@` inside a quoted `"$(…)"` or `"${…}"` before a visible command causes a false refusal (`_one_argument` in `rules.py`).
- Follow-up issue: Gate: a directory change by a wrapper in front of an opener (`env -C`, `find -execdir`) is not seen; fix it or name it in the open gaps.
- PR description must include the merging order: draft PR #346 (issue 198) changes the same gate files and conflicts with this patch in `src/nl_shell/gate/rules.py`. Neither PR depends on the other, but whichever merges second needs a rebase and a new test run.
