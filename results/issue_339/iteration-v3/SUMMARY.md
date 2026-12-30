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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (460 of 613 failed), green with it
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

Review #339 for Ubuntu 26.04 — classify scripts supplied on stdin to programs that open a shell or queue a job, while preserving verdicts for commands that ignore the feed.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Both origins have falsifiable expectations for literal scripts, unreadable input and modes that read no job, including separate elevation and rejection checks (`brief.md:10–12`, `brief.md:30–41`). |
| C2 Reproduction (red pre-fix) | PASS | With the tracked patch stashed, 460 tests failed and 153 passed. Both origins accepted `unshare <<<'sudo -i'` as mutating with only “not allowlisted” (`gate-logs/C4-verify.log:33–46`, `gate-logs/C4-verify.log:201–214`). |
| C3 Change | NEEDS-HUMAN | Confirm no merged or rejected upstream work supersedes this fix — Plan checked merged history for both affected paths and closed work including #205 and PR #227, but the supplied history has only one snapshot and no remote (`brief.md:13–15`, `brief.md:23`). |
| C4 Verification (red→green) | PASS | Restoring the patch cleared all 460 failures. All 613 ordinary cases passed with the pinned parsers, and the 10 skipped option checks passed separately on Ubuntu 26.04.1 (`pyproject.toml:20–22`, `gate-logs/C4-verify.log:20–22`, `gate-logs/C4-verify.log:21612–21614`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve a proven listing mode — both origins now reject `at -l -q "$q" <<<'sudo ls'` as privileged even though listing reads no job. The full scan detects this, but its caller still treats stdin as code (`src/nl_shell/gate/rules.py:1197–1201`, `src/nl_shell/gate/rules.py:1170–1177`). |
| T1 Structure | PASS | The tests use the public classifier for both origins, rule out fallback verdicts and isolate installed-program checks behind the reference-host marker (`tests/test_gate_opened_shell_stdin.py:24–39`, `tests/test_gate_opened_shell_stdin.py:455–472`). |
| T2 Shape | PASS | All 22 added vectors passed independently. The spec, architecture and threat model cover the new treatment of feeds and identify remaining limits (`targets/ubuntu-26.04/gate-vectors.toml:437`, `docs/design/specs/policy-gate/v1.md:462–483`, `docs/design/architecture/08-crosscutting-concepts.md:104–111`, `.oss-scanner/threat_model.md:471–490`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The gate host recorded 9,076 passes, 12 skips and five warnings. The local rerun had 9,021 passes, 13 skips and 54 socket-related failures, all reproduced on the base (`gate-logs/T3-suite.log:138–149`, `tests/test_reader.py:291`, `tests/test_teacher_client.py:160–163`, `tests/test_teacher_endpoint.py:186`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution audit runs at publish. The separate host documentation checks passed again (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Test both orders of `-l` and `-q "$q"` with redirected stdin — the terminal-only case passes even when the gate misreads listing as submission (`tests/test_gate_opened_shell_stdin.py:325–331`, `tests/test_gate_opened_shell_stdin.py:364`, `docs/design/specs/policy-gate/v1.md:456–460`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the remaining limits are acceptable for M0 — pipes can show only the destructive floor, and wrappers without a rule can still leave a script at the ordinary mutation level (`brief.md:26`, `docs/design/specs/policy-gate/v1.md:477–483`). |

### P2 — Listing jobs can trigger a false rejection

I passed the following strings to `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`. Typed input and proposals gave identical results. No jobs were submitted.

| Input | Base | Patched |
|---|---|---|
| `at -l -q "$q" <<<'sudo ls'` | Mutating, no rejection | Privileged, rejected |
| `at -q "$q" -l <<<'sudo ls'` | Mutating, no rejection | Privileged, rejected |
| `at -q "$q" -l -f job` | Mutating, no rejection | Mutating, no rejection |
| `at -q "$q" -l -f job </dev/null` | Mutating, no rejection | Destructive, no rejection |
| `at -q b -l <<<'sudo ls'` | Mutating, no rejection | Mutating, no rejection |

Bash passed the quoted scalar as one argument even for empty and space-containing values. The target declares that `-q` takes one value and `-l` reads no script (`targets/ubuntu-26.04/commands.toml:101–107`). Tracing both orders showed the first scan stopping before `"$q"` and leaving `-q` incomplete (`src/nl_shell/gate/rules.py:1118`). The full scan returned at `src/nl_shell/gate/rules.py:1201` with `unknown=False` and `no-script`. The caller continued to `src/nl_shell/gate/rules.py:1176–1177` and attributed “requests elevation” and “forbidden stdin feed” to a listing. Carry a proven no-script result back to the caller. For both origins, assert the base result of `mutating`, no rejection and only “not allowlisted” with a file redirect and a literal feed.

### Verification notes

All 136 unchanged-verdict cases passed against both trees. The focused run of the new module, inherited-feed tests and policy tests passed all 2,305 cases with the reference-host checks enabled. The documentation rerun passed six checker tests, immutability, 94 relative links and 30 ADRs.

The local sandbox denied socket creation or binding. I reran the reader, teacher client and endpoint tests against both source trees and compared the failing test names. All 54 matched. The frozen T3 log supplies the full-suite verdict. The initial local run also lacked `prompt_toolkit`, which I supplied from the local package cache before rerunning the suite.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 339

All cases below were run through `gate.classify` on the patched `$PDCA_TARGET` and on its base commit. No sample was executed, except harmless `echo` probes of `capsh` and `setarch`.

## Findings

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:1272-1287` (`shell_behind`): the gate classes the inner command, finds that it elevates, and then drops that result. The trial's reasons are added only when `trial.shell_seen` is set. The only other case handled is an unreadable or indeterminate inner command. `shell_seen` is not set by `sudo -s` or `sudo -i`, although they open a shell.
  - Failing case: `setarch x86_64 env -S 'sudo -s' <<<'rm -rf /'` is `mutating`, not rejected, with only "not allowlisted", for both origins. A root shell reads that stdin as its script. `unshare env -S 'sudo -s' <<<'rm -rf /'` and `runuser -u bob -- env -S 'sudo -s' <<<'rm -rf /'` give the same result, and so does `unshare -r env -S 'sudo -i'` at the terminal.
  - Contrast: `env -S 'sudo -s' <<<'rm -rf /'`, `setarch x86_64 sudo -s <<<'rm -rf /'` and `env -S 'setarch x86_64 sudo -s' <<<'rm -rf /'` are all `privileged` and rejected with "forbidden stdin feed". The patch does raise the milder `unshare env -S 'bash -c ls'` to `destructive`.
  - The base gives the same low verdict, so this is a missed case and not a regression. It still breaks the brief's invariant ("whichever program opens the shell"), and neither gap list names it (`docs/design/specs/policy-gate/v1.md`, "Open gaps"; `.oss-scanner/threat_model.md`, "Residual gaps"). The spec sentence at `v1.md:419` ("Any other command of its own changes nothing") hides it.
  - Suggested fix: also merge the trial's verdict when it shows elevation or a rejection, and add these forms to the tests.

- NEEDS-HUMAN [impl] — `targets/ubuntu-26.04/commands.toml:130` and `src/nl_shell/gate/rules.py:508,1127,1191`: the `capsh` entry always assumes `/bin/bash`, but `capsh --help` lists `--shell=/xx/yy   use /xx/yy instead of /bin/bash for --`. I confirmed that it works: `capsh --shell=/bin/echo -- hi` prints `hi`.
  - Failing case: `capsh --shell=/usr/bin/sudo -- -i` is `mutating`, not rejected, for both origins, because it is judged as `bash -i`. It runs `sudo -i`, which is `privileged` and rejected as a proposal. The base verdict is the same.
  - The new review table states the wrong fact as well (`docs/design/specs/policy-gate/v1.md:470`, "it starts `/bin/bash` with the words after `--`").
  - The impact is narrow: with a feed, or with most other arguments, the `destructive` floor already applies. Suggested fix: use the literal `--shell=` value as the command word and apply the floor when it is not literal, or record the form as a gap.

## Attempted to refute; could not

- **Red→green evidence.** I re-ran the new test file: 460 failed and 153 passed on the base, 613 passed on the patch. This matches `gate-logs/C4-verify.log`. The tests call the public `gate.classify` with no mocks. The 153 that pass on the base are consistent with the "Must not change" group.
- **"Lowers nothing" (`rules.py:1110`, `open_shell`).** I compared base and patch on 15,000 random commands in both origins, mixing openers, wrappers, options, non-literal words and feeds. There was no lower class, lost rejection or lost reason.
- **Earlier rounds' findings.** `at -f /dev/null now <<<'sudo ls'`, both orders of `-b` and `-l`, `runuser -c`, the `fakeroot-*` names and a non-literal word before the shell text all behave as asked.
- **`at -V` as a query (`commands.toml:104`).** I suspected that `at -V now <<<'sudo …'` still queues the job. The at 3.2.5 source exits right after printing the version, so the entry is right. Its mode checks also match the spec's text on a second mode.
- **Option arity.** I compared the entries with `--help` of the installed `unshare`, `nsenter`, `setarch`, `script`, `chroot`, `runuser` and `fakeroot` and found no wrong arity. `setarch --show bash …` does exit without running the command.
- **stdin under another name for `at -f`.** `/proc/self/fd/0`, `./stdin`, `~/stdin`, `/dev/tty`, and `fd/0` after a `cd` all keep the rejection. A symlink to stdin gets only the floor.
- **Work limits.** Chains of 300 to 900 openers and 1,000 unknown words finish in under 0.1 s. When the allowance runs out, the command is rejected, as the spec says.

I did not re-run the full suite. For T3 I rely on the frozen log (9076 passed, 12 skipped).

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: model-proposed command text, literal stdin feeds, and file names used by `at -f` (including attacker-controlled symlinks).

- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:1157` — A text-only attacker controls a job-file symlink and can steer the model's proposed command. For `at -f ./job now <<<'sudo -i'` with `./job` pointing to `/dev/stdin`, `names_a_file()` treats the spelling as a separate file, so `open_shell()` returns before assessing the literal feed. `at` would read that feed as its job, but the gate would retain only the unreadable-code floor instead of identifying and rejecting the privileged proposal. The new tests cover a plain `job` and literal `/dev/stdin`, but no symlink to stdin. Toolchain unavailable here (`bashwalker` cannot be imported); finding unconfirmed.

Checked the opened-shell option handling, nested script assessment, and the frozen C4/T3 gate evidence; no other finding.
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Confirm no merged or rejected upstream work supersedes this fix — Plan checked merged history for both affected paths and closed work including #205 and PR #227, but the supplied history has only one snapshot and no remote (`brief.md:13–15`, `brief.md:23`).
- [ ] C5 Causal adequacy — Preserve a proven listing mode — both origins now reject `at -l -q "$q" <<<'sudo ls'` as privileged even though listing reads no job. The full scan detects this, but its caller still treats stdin as code (`src/nl_shell/gate/rules.py:1197–1201`, `src/nl_shell/gate/rules.py:1170–1177`).
- [ ] T5 Judgment — Test both orders of `-l` and `-q "$q"` with redirected stdin — the terminal-only case passes even when the gate misreads listing as submission (`tests/test_gate_opened_shell_stdin.py:325–331`, `tests/test_gate_opened_shell_stdin.py:364`, `docs/design/specs/policy-gate/v1.md:456–460`).
- [ ] Validation — fitness-to-purpose — Decide whether the remaining limits are acceptable for M0 — pipes can show only the destructive floor, and wrappers without a rule can still leave a script at the ordinary mutation level (`brief.md:26`, `docs/design/specs/policy-gate/v1.md:477–483`).
- [ ] `src/nl_shell/gate/rules.py:1272-1287` (`shell_behind`): the gate classes the inner command, finds that it elevates, and then drops that result. The trial's reasons are added only when `trial.shell_seen` is set. The only other case handled is an unreadable or indeterminate inner command. `shell_seen` is not set by `sudo -s` or `sudo -i`, although they open a shell.
- [ ] `targets/ubuntu-26.04/commands.toml:130` and `src/nl_shell/gate/rules.py:508,1127,1191`: the `capsh` entry always assumes `/bin/bash`, but `capsh --help` lists `--shell=/xx/yy   use /xx/yy instead of /bin/bash for --`. I confirmed that it works: `capsh --shell=/bin/echo -- hi` prints `hi`.
- [ ] `src/nl_shell/gate/rules.py:1157` — A text-only attacker controls a job-file symlink and can steer the model's proposed command. For `at -f ./job now <<<'sudo -i'` with `./job` pointing to `/dev/stdin`, `names_a_file()` treats the spelling as a separate file, so `open_shell()` returns before assessing the literal feed. `at` would read that feed as its job, but the gate would retain only the unreadable-code floor instead of identifying and rejecting the privileged proposal. The new tests cover a plain `job` and literal `/dev/stdin`, but no symlink to stdin. Toolchain unavailable here (`bashwalker` cannot be imported); finding unconfirmed.
- [ ] Brief lines 30–32 treat submission to `at` or `batch` as proof that the eventual `sudo` inherits the submitter’s feed. Line 52 describes a queued job. Policy §5 requires a feed at the receiving invocation (`docs/design/specs/policy-gate/v1.md:695–699`), and `notes.json` refers to proposal rejections in #205 without supplying those cases. Separate classification of the job text from the decision to reject both origins for “forbidden stdin feed”. Document the evidence or the conservative policy choice for queued jobs.
- [ ] The “data” surface in brief line 16 understates the fix. An argv row with no command only applies a default verdict (`src/nl_shell/gate/rules.py:1078–1084,1307–1310`). Literal stdin assessment requires a Bash shell row and the clean launcher path (:253–258, 1247–1257). Include gate logic in scope and specify how the new rows trigger nested assessment while retaining the floor.
- [ ] The tests in brief lines 28–44 can pass while missing the file-only `script` case promised on line 52. Its existing text row already marks any positional argument opaque and handles `-c` separately (`targets/ubuntu-26.04/commands.toml:605–611`, `src/nl_shell/gate/rules.py:1327–1328`). Require `script logfile <<<'sudo ls'` to show elevation and feed refusal, and check that an explicit `-c` command keeps its baseline verdict with the same input.
- [ ] Brief line 46 permits dropping the only proposal rejection for `sudo unshare -r ls`. That changes acceptance for an explicit command with no stdin script. The rejection comes from the unclassified elevated option check (`src/nl_shell/gate/rules.py:954–962`). Preserve it with a regression test or split the relaxation into a separate policy decision. A build-note entry alone leaves the outcome optional.
- [ ] Brief line 26 assigns M0, but `notes.json` records `"milestone": null` and the triage comment says “The milestone is left to the maintainer.” The target expects an issue on the open milestone (`AGENTS.md:19–21`). Mark M0 as proposed pending maintainer assignment.
- [ ] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [ ] C1 Spec — Confirm the prior-art search still covers the reviewed base — `brief.md:23` records merged and closed work by path for both rules and target data, but the single local snapshot at `64f0207` cannot establish what changed since the plan at `2ea4d5e` (`brief.md:3`).
- [ ] C1 Spec — Confirm the prior-art search covers the affected paths — `brief.md:23` records merged and closed work for `rules.py` and `commands.toml`, but the single-commit snapshot cannot establish whether earlier decisions also constrain `parse.py` and `__init__.py`.
- [ ] `src/nl_shell/gate/rules.py:1081`, `docs/design/specs/policy-gate/v1.md:396`: typed commands that clearly have their own non-shell command are now refused if their input mentions `sudo`.
- [ ] `src/nl_shell/gate/rules.py:1128` — A cloned repository controls the `job` path and its symlink target; attacker text can steer a proposal containing `at -f job now <<<'sudo -i'`. If `job` links to `/dev/stdin`, `at` reads the here-string as its job, but the new lexical `names_a_file` check treats `job` as a separate file and skips assessing the literal script. The resulting destructive, non-rejected verdict would miss the privileged step and forbidden stdin feed. `tests/test_gate_opened_shell_stdin.py:168` covers an ordinary `job`, not this symlink. Concrete test: create `job -> /dev/stdin`, then classify that command for both origins and require `privileged` plus feed rejection. Toolchain unavailable (`bashwalker` is absent here); finding unconfirmed.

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
- Iteration delta (if iterating): Keep the approach of iteration 3 (`opens_shell`, `possible_shell`, `command_starts`, `shell_behind`). One narrow round for the points below; do not widen it. "Must be raised" and "Must not change" of the brief still hold. All results below were reproduced at sign-off on the base and on the patch. 1. Ordinary commands are refused, also when typed. After a word that is not literal the gate reads the feed as a script, although a command that is not a shell is visible. All of these are `mutating` and not rejected on the base: - `nsenter -t "$pid" -n nft -f - <<'EOF'` with an nft table as text: now `privileged`, rejected for both origins. The text does not mention sudo. - `chroot "$MNT" cat > out.txt <<'EOF'` with the text `foo > bar`: now rejected for both origins. - `chroot "$MNT" tee /etc/motd <<'EOF'` with the text `Don't use this host (see wiki)`: now rejected as a proposal. - `nsenter -t "$pid" -n tee f <<<'sudo ls'` and `chroot "$dir" ls <<<'sudo x'`: now `privileged`, rejected for both origins. Wanted: when each word before the command that is not literal is surely one argument (quoted, as `"$pid"`), and the visible command is not a shell, not an opener and not a wrapper that hides its command, keep the `destructive` floor with OPAQUE but do not assess the text of the feed. So it adds no class, reason or rejection. Rejections of the base stay (`chroot "$dir" grep sudo <<<'run sudo ls'` is rejected there). `chroot "$dir" <<<'sudo -i'` and `chroot "$dir" bash <<<'sudo -i'` must not get a lower verdict than in iteration 3. Test these commands for both origins, and say in the spec what is given up (a quoted value that is itself an option). 2. A proven listing mode is lost. `at -l -q "$q" <<<'sudo ls'` and `at -q "$q" -l <<<'sudo ls'` are `privileged` and rejected, and `at -q "$q" -l -f job </dev/null` is `destructive`; the base gives `mutating`, not rejected, only "not allowlisted". `possible_shell` finds that no script is read, but `open_shell` then still adds the floor and reads the feed. Return that result to the caller. Test both orders of `-l` and `-q "$q"`, with a literal feed and with a file redirect, for both origins. 3. `shell_behind` drops an elevation that it found. `unshare env -S 'sudo -s' <<<'rm -rf /'`, `setarch x86_64 env -S 'sudo -s' <<<'rm -rf /'`, `runuser -u bob -- env -S 'sudo -s' <<<'rm -rf /'` and `unshare -r env -S 'sudo -i'` stay `mutating`, not rejected, because only `trial.shell_seen` lets the reasons of the trial through. Merge the verdict of the trial also when it shows elevation or a rejection, without a change to the "Must not change" list. Add these forms to the tests, and correct the spec sentence "Any other command of its own changes nothing". 4. `capsh --shell=PATH` replaces `/bin/bash`. `capsh --shell=/usr/bin/sudo -- -i` is judged as `bash -i` and stays `mutating`. Use a literal value as the command word, and the floor when it is not literal. Correct the `capsh` row of the review table in policy-gate v1. 5. Documentation only: `at -f job now <<<'sudo -i'`, where `job` is a symlink to `/dev/stdin`, keeps the floor but is not rejected, because the gate judges the path as text and does not look at the disk. That is accepted. Name it under "Open gaps" in policy-gate v1 and in the residual gaps of the threat model. The size backstop suggested `iterate-plan`. The human chose `iterate-do`: this is one outcome, and what remains is small.
- By / date: Eduard Ralph / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
