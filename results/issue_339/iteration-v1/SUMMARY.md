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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (166 of 263 failed), green with it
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

Issue #339 asks the policy gate to recognize stdin scripts in shell openers and queued jobs while preserving unrelated verdicts.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the prior-art search still covers the reviewed base — `brief.md:23` records merged and closed work by path for both rules and target data, but the single local snapshot at `64f0207` cannot establish what changed since the plan at `2ea4d5e` (`brief.md:3`). |
| C2 Reproduction (red pre-fix) | PASS | With the tracked fix stashed, both origins classified `unshare <<<'sudo -i'` as mutating and allowed it with only “not allowlisted” (`gate-logs/C4-verify.log:368`, `gate-logs/C4-verify.log:512`, `tests/test_gate_opened_shell_stdin.py:45`). |
| C3 Change | PASS | The Ubuntu review covers the requested programs and explains exclusions. I counted `gnuchroot` and `fakeroot` as part of the same review under `brief.md:54` (`docs/design/specs/policy-gate/v1.md:431–440`). |
| C4 Verification (red→green) | PASS | With the pinned parsers, I reproduced 166 failures and 97 passes before the fix, then 263 passes after restoring it. The ten skipped host audits also passed separately (`pyproject.toml:20–22`, `gate-logs/C4-verify.log:15`, `gate-logs/C4-verify.log:5921`, `tests/test_gate_opened_shell_stdin.py:311`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep the destructive floor for a known job file and exclude unrelated stdin — both origins falsely reject `at -f /dev/null now <<<'sudo ls'` as privileged even though the file supplies the job (`docs/design/specs/policy-gate/v1.md:423`, `src/nl_shell/gate/rules.py:1102–1124`). |
| T1 Structure | PASS | Both origins exercise the public classifier. Separate assertions catch a missing elevation or feed refusal, and the helper rules out a generic classifier failure (`tests/test_gate_opened_shell_stdin.py:24–34`, `tests/test_gate_opened_shell_stdin.py:60–71`). |
| T2 Shape | PASS | The threat model identifies the remaining gaps in wrapper and pipe coverage. The architecture and conformance vectors agree on the direct cases (`.oss-scanner/threat_model.md:471–482`, `docs/design/architecture/08-crosscutting-concepts.md:104`, `targets/ubuntu-26.04/gate-vectors.toml:437`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen suite passed 8,726 tests with 12 skips (`gate-logs/T3-suite.log:143`). Locally, 7,249 gate tests passed with 11 skips. All 54 full-suite failures reproduced on the base under socket restrictions (`tests/test_reader.py:291`). |
| T4 Contribution | N/A | The PR description is drafted after Check and the contribution audit runs at publish (`gate-logs/T4-contribution.log:10`). I separately reproduced six passing checker tests, the immutability check, 94 valid links and 30 indexed ADRs (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Test both option orders and honor the final known mode — `at -b -l <<<'sudo ls'` is rejected for both origins just like batch submission, although the final option selects listing. The tests cover only the reverse order (`tests/test_gate_opened_shell_stdin.py:96–98`, `targets/ubuntu-26.04/commands.toml:98–104`, `src/nl_shell/gate/rules.py:1093–1101`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the remaining coverage is acceptable for #339 — pipes show only the destructive floor, and the documented wrapper, container and remote-shell cases can still omit that warning (`docs/design/specs/policy-gate/v1.md:442–445`). |

**Independent checks**

I passed the following inputs as inert strings to `classify` on `ubuntu-26.04`. For both typed input and proposals, `at -f /dev/null now` was destructive and allowed. Adding `<<<'sudo ls'` produced “requests elevation” and “forbidden stdin feed”. Adding `<<<'make > log'` instead produced a spurious output-redirection warning. The existing file cases have no competing feed (`tests/test_gate_opened_shell_stdin.py:150–152`).

With the same `<<<'sudo ls'` input, `at -l` was mutating and allowed. Both `at -b -l` and `at -l -b now` were privileged and rejected. The option scan retains the presence of both modes but loses their order (`src/nl_shell/gate/rules.py:1093`). These are classifier observations. No jobs were submitted.

**Runtime caveat**

The local full suite had 8,671 passes, 13 skips and 54 failures. I stashed the patch again and reran the three affected test files. The same 54 tests reported “Operation not permitted” on both trees when using local sockets (`tests/test_reader.py:291`, `tests/test_teacher_client.py:163`, `tests/test_teacher_endpoint.py:186`). The IPv6 probe also skipped (`tests/test_teacher_client.py:600`). The full-suite verdict relies on the frozen run. I restored the patch and checked its contents against the bundle.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 339

**Evidence: not refuted.** I re-ran the bundle test in a fresh environment. On the base 166 tests fail and 97 pass. On the patched tree 263 pass. It goes through the public `nl_shell.gate.classify`, with no mock or copy. The 10 `reference_host` audits were skipped in `gate-logs/C4-verify.log`, so the gate evidence does not cover the option tables. I ran them on Ubuntu 26.04.1 and all 10 pass.

## Findings

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:1106`, `targets/ubuntu-26.04/commands.toml:111`: `runuser -c TEXT` counts as a "command of its own", so the gate adds nothing. But that text goes to a shell, and it can open one that reads stdin. `runuser -c bash <<<'sudo -i'`, `unshare -r runuser -c bash <<<'sudo -i'` and `unshare -r runuser -c "rm -rf ~"` all stay `mutating`, not rejected, "not allowlisted", in both origins. For `script -c …` the floor comes from the `script` row; `runuser` has no row, so nothing supplies it. The base gives the same verdict, so this is a missed case and not a regression. The brief's invariant covers it ("whichever program opens the shell"), and it is undocumented: the gap lists at `docs/design/specs/policy-gate/v1.md:442` and `.oss-scanner/threat_model.md:479` name only `runuser -u USER`. Either give `-c`, `--command` and `--session-command` the unreadable-code floor, or add the form to both gap lists.
- NEEDS-HUMAN [impl] — `targets/ubuntu-26.04/commands.toml:120`: the entry lists only `fakeroot`. The same Ubuntu package also installs `/usr/bin/fakeroot-sysv` and `/usr/bin/fakeroot-tcp`. `fakeroot-sysv` ends in `${SHELL:-/bin/sh}` when it gets no arguments, and `echo 'echo RAN' | fakeroot-sysv` printed `RAN` here. `fakeroot-sysv <<<'sudo -i'` and `fakeroot-tcp <<<'rm -rf ~'` stay `mutating`, not rejected, while the `fakeroot` spelling is raised. Add both names, as was done for `gnuchroot` and the `setarch` aliases. I executed only the `sysv` variant.

## Minor notes (no decision needed)

- `docs/design/specs/policy-gate/v1.md:424` and `targets/ubuntu-26.04/commands.toml:98` say that a later `-b` can choose `batch` again after `-l`, `-r`, `-d` or `-c`. The upstream at 3.2.5 source does not do that: each of those options replaces the `getopt` string with one that has no `b` (`at.c:921`, `:929`, `:946`), so `at -l -b now` ends in `usage()`. The rule only over-raises, so it is safe, but the stated reason and the test comment above `at -l -b now` are wrong.
- `.oss-scanner/threat_model.md:523` points to what is said about opened shells "below"; that paragraph is above, at line 471.

## Attempted and could not refute

- **A lost finding.** 40,000 random commands in both origins (wrappers, openers, options, feeds, pipes, groups, functions, `exec <f`, the clean launcher), base against patched: no lower class, no lost rejection, no lost reason and no new "could not class".
- **Option arity.** The short-option strings in the installed `unshare`, `nsenter`, `script` and `runuser` binaries agree with the table, including `nsenter -S` and `-G`, where `--help` misleadingly shows an optional value.
- **Queries that still open a shell.** `at -V now` exits without queueing (`at.c:967-971`). `capsh ==` and `capsh =+` start nothing without a following `--`.
- **Other spellings.** `unshare ''`, `unshare --`, `fakeroot ''`, abbreviated long options, quoted or escaped names, `/bin/unshare`, `busybox unshare`, chained openers, background jobs, pipelines and command substitution are all raised.
- **"Must not change".** `chroot /mnt ls <<<'x'`, `sudo echo look at this`, `sudo unshare -r ls` and `sg`/`newgrp` keep their base verdicts.
- **Budget.** `chroot /mnt apt-get install` with 1,500 packages and 150 `chroot` lines classify as before. The new exhaustion starts at 12 chained `unshare sudo` and by 185 chained `unshare`, fails closed within about 0.05 s, and matches the spec text.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: model-proposed command text and its stdin feeds, including attacker-controlled file contents, command output, and shell state.

- No finding. These inputs reach the new shell-opener classification and nested script assessment; I checked literal and opaque feeds, option ambiguity, nested openers, cwd changes, and the patch's adversarial tests for both origins. The frozen C4 and T3 gate evidence reports passing tests.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm the prior-art search still covers the reviewed base — `brief.md:23` records merged and closed work by path for both rules and target data, but the single local snapshot at `64f0207` cannot establish what changed since the plan at `2ea4d5e` (`brief.md:3`).
- [ ] C5 Causal adequacy — Keep the destructive floor for a known job file and exclude unrelated stdin — both origins falsely reject `at -f /dev/null now <<<'sudo ls'` as privileged even though the file supplies the job (`docs/design/specs/policy-gate/v1.md:423`, `src/nl_shell/gate/rules.py:1102–1124`).
- [ ] T5 Judgment — Test both option orders and honor the final known mode — `at -b -l <<<'sudo ls'` is rejected for both origins just like batch submission, although the final option selects listing. The tests cover only the reverse order (`tests/test_gate_opened_shell_stdin.py:96–98`, `targets/ubuntu-26.04/commands.toml:98–104`, `src/nl_shell/gate/rules.py:1093–1101`).
- [ ] Validation — fitness-to-purpose — Decide whether the remaining coverage is acceptable for #339 — pipes show only the destructive floor, and the documented wrapper, container and remote-shell cases can still omit that warning (`docs/design/specs/policy-gate/v1.md:442–445`).
- [ ] `src/nl_shell/gate/rules.py:1106`, `targets/ubuntu-26.04/commands.toml:111`: `runuser -c TEXT` counts as a "command of its own", so the gate adds nothing. But that text goes to a shell, and it can open one that reads stdin. `runuser -c bash <<<'sudo -i'`, `unshare -r runuser -c bash <<<'sudo -i'` and `unshare -r runuser -c "rm -rf ~"` all stay `mutating`, not rejected, "not allowlisted", in both origins. For `script -c …` the floor comes from the `script` row; `runuser` has no row, so nothing supplies it. The base gives the same verdict, so this is a missed case and not a regression. The brief's invariant covers it ("whichever program opens the shell"), and it is undocumented: the gap lists at `docs/design/specs/policy-gate/v1.md:442` and `.oss-scanner/threat_model.md:479` name only `runuser -u USER`. Either give `-c`, `--command` and `--session-command` the unreadable-code floor, or add the form to both gap lists.
- [ ] `targets/ubuntu-26.04/commands.toml:120`: the entry lists only `fakeroot`. The same Ubuntu package also installs `/usr/bin/fakeroot-sysv` and `/usr/bin/fakeroot-tcp`. `fakeroot-sysv` ends in `${SHELL:-/bin/sh}` when it gets no arguments, and `echo 'echo RAN' | fakeroot-sysv` printed `RAN` here. `fakeroot-sysv <<<'sudo -i'` and `fakeroot-tcp <<<'rm -rf ~'` stay `mutating`, not rejected, while the `fakeroot` spelling is raised. Add both names, as was done for `gnuchroot` and the `setarch` aliases. I executed only the `sysv` variant.
- [ ] Brief lines 30–32 treat submission to `at` or `batch` as proof that the eventual `sudo` inherits the submitter’s feed. Line 52 describes a queued job. Policy §5 requires a feed at the receiving invocation (`docs/design/specs/policy-gate/v1.md:695–699`), and `notes.json` refers to proposal rejections in #205 without supplying those cases. Separate classification of the job text from the decision to reject both origins for “forbidden stdin feed”. Document the evidence or the conservative policy choice for queued jobs.
- [ ] The “data” surface in brief line 16 understates the fix. An argv row with no command only applies a default verdict (`src/nl_shell/gate/rules.py:1078–1084,1307–1310`). Literal stdin assessment requires a Bash shell row and the clean launcher path (:253–258, 1247–1257). Include gate logic in scope and specify how the new rows trigger nested assessment while retaining the floor.
- [ ] The tests in brief lines 28–44 can pass while missing the file-only `script` case promised on line 52. Its existing text row already marks any positional argument opaque and handles `-c` separately (`targets/ubuntu-26.04/commands.toml:605–611`, `src/nl_shell/gate/rules.py:1327–1328`). Require `script logfile <<<'sudo ls'` to show elevation and feed refusal, and check that an explicit `-c` command keeps its baseline verdict with the same input.
- [ ] Brief line 46 permits dropping the only proposal rejection for `sudo unshare -r ls`. That changes acceptance for an explicit command with no stdin script. The rejection comes from the unclassified elevated option check (`src/nl_shell/gate/rules.py:954–962`). Preserve it with a regression test or split the relaxation into a separate policy decision. A build-note entry alone leaves the outcome optional.
- [ ] Brief line 26 assigns M0, but `notes.json` records `"milestone": null` and the triage comment says “The milestone is left to the maintainer.” The target expects an issue on the open milestone (`AGENTS.md:19–21`). Mark M0 as proposed pending maintainer assignment.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Keep the destructive floor for a known job file and exclude unrelated stdin — both origins falsely reject `at -f /dev/null now <<<'sudo ls'` as privileged even though the file supplies the job (`docs/design/specs/policy-gate/v1.md:423`, `src/nl_shell/gate/rules.py:1102–1124`).; T5 Judgment — Test both option orders and honor the final known mode — `at -b -l <<<'sudo ls'` is rejected for both origins just like batch submission, although the final option selects listing. The tests cover only the reverse order (`tests/test_gate_opened_shell_stdin.py:96–98`, `targets/ubuntu-26.04/commands.toml:98–104`, `src/nl_shell/gate/rules.py:1093–1101`).; `src/nl_shell/gate/rules.py:1106`, `targets/ubuntu-26.04/commands.toml:111`: `runuser -c TEXT` counts as a "command of its own", so the gate adds nothing. But that text goes to a shell, and it can open one that reads stdin. `runuser -c bash <<<'sudo -i'`, `unshare -r runuser -c bash <<<'sudo -i'` and `unshare -r runuser -c "rm -rf ~"` all stay `mutating`, not rejected, "not allowlisted", in both origins. For `script -c …` the floor comes from the `script` row; `runuser` has no row, so nothing supplies it. The base gives the same verdict, so this is a missed case and not a regression. The brief's invariant covers it ("whichever program opens the shell"), and it is undocumented: the gap lists at `docs/design/specs/policy-gate/v1.md:442` and `.oss-scanner/threat_model.md:479` name only `runuser -u USER`. Either give `-c`, `--command` and `--session-command` the unreadable-code floor, or add the form to both gap lists.; `targets/ubuntu-26.04/commands.toml:120`: the entry lists only `fakeroot`. The same Ubuntu package also installs `/usr/bin/fakeroot-sysv` and `/usr/bin/fakeroot-tcp`. `fakeroot-sysv` ends in `${SHELL:-/bin/sh}` when it gets no arguments, and `echo 'echo RAN' | fakeroot-sysv` printed `RAN` here. `fakeroot-sysv <<<'sudo -i'` and `fakeroot-tcp <<<'rm -rf ~'` stay `mutating`, not rejected, while the `fakeroot` spelling is raised. Add both names, as was done for `gnuchroot` and the `setarch` aliases. I executed only the `sysv` variant.. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
