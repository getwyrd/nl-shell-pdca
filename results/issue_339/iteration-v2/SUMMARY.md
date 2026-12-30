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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (220 of 337 failed), green with it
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

Issue #339 asks the Ubuntu 26.04 policy gate to judge stdin as code when a program opens a shell or queues a job, while preserving unrelated verdicts.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the prior-art search covers the affected paths — `brief.md:23` records merged and closed work for `rules.py` and `commands.toml`, but the single-commit snapshot cannot establish whether earlier decisions also constrain `parse.py` and `__init__.py`. |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed, both origins allowed `unshare <<<'sudo -i'` as mutating with only “not allowlisted”. The run had 220 assertion failures and 117 passes (`tests/test_gate_opened_shell_stdin.py:45`, `gate-logs/C4-verify.log:10251`). |
| C3 Change | PASS | All 100 comparisons for commands expected to stay unchanged matched the base, including reason order and elevated option refusals. All 17 new vectors passed (`tests/test_gate_opened_shell_stdin.py:231`, `tests/test_gate_opened_shell_stdin.py:270`, `targets/ubuntu-26.04/gate-vectors.toml:437`). |
| C4 Verification (red→green) | PASS | Restoring the patch gave 337 passes with the pinned parser and walker. The ten skipped option audits passed separately on Ubuntu 26.04.1 (`gate-logs/C4-verify.log:16`, `tests/test_gate_opened_shell_stdin.py:352`, `pyproject.toml:20`). |
| C5 Causal adequacy | PASS | Both origins distinguish a known job file from stdin and retain the destructive floor for unreadable code. Literal feeds contribute independent elevation and rejection reasons within shared limits (`src/nl_shell/gate/rules.py:1114`, `src/nl_shell/gate/__init__.py:304`). |
| T1 Structure | PASS | Malformed policy entries fail closed, and installed-program checks run only under the repository’s reference-host marker (`tests/test_gate_opened_shell_stdin.py:328`, `tests/test_gate_opened_shell_stdin.py:352`, `tests/conftest.py:32`). |
| T2 Shape | PASS | The review list, architecture and threat model agree on scope and distinguish unreadable jobs from literal text (`docs/design/specs/policy-gate/v1.md:424`, `docs/design/architecture/08-crosscutting-concepts.md:104`, `.oss-scanner/threat_model.md:471`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen run reports 8,800 passes, 12 skips and five warnings (`gate-logs/T3-suite.log:144`). All 54 local failures also occurred on the base under socket restrictions (`tests/test_reader.py:291`, `tests/test_teacher_client.py:163`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution audit runs again at publish (`gate-logs/T4-contribution.log:10`). |
| T5 Judgment | PASS | Both option orders, job-file precedence, `runuser` command text and both `fakeroot` aliases now have passing regression cases for both origins (`tests/test_gate_opened_shell_stdin.py:96`, `tests/test_gate_opened_shell_stdin.py:127`, `tests/test_gate_opened_shell_stdin.py:167–180`, `tests/test_gate_opened_shell_stdin.py:242`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the conservative classifications and documented exclusions fit #339 — the gate treats a final `-b` as submission even where the spec says conflicting modes queue nothing, and remote shells and some containers remain outside coverage (`docs/design/specs/policy-gate/v1.md:434`, `docs/design/specs/policy-gate/v1.md:455`). |

**Independent checks**

- The target matched the patch byte for byte after restoring the stash. The path history returned one synthetic base commit and no remotes. None of the three merged commits cited in `brief.md:23` was present.
- The focused policy run passed 7,324 tests and skipped 11 host checks. I ran the ten new checks separately. The classifier tests use inert strings, as required by `brief.md:11`. No live `at` service was needed or exercised.
- The local full suite had 8,745 passes, 54 failures and 13 skips. I reran the affected reader and teacher tests against the unpatched base and compared the failing test IDs. They matched exactly. The sandbox denied socket creation, including the IPv6 probe that accounts for the extra skip (`tests/test_teacher_client.py:595`, `tests/test_teacher_endpoint.py:185`).
- For both origins, a single literal script containing 700 no-ops stayed destructive. Two such scripts together exhausted the walker allowance. Repeating the comparison with 128 environment wrappers per script exhausted the command allowance. Both exhausted cases were rejected under decision C (`docs/design/specs/policy-gate/v1.md:722`).
- The separate T4 documentation checks passed again. Six checker tests passed, immutability held, all 94 relative links resolved and the index covered 30 ADRs without errors (`gate-logs/host-docs.log:18`).
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 339 / gate-stdin-of-opened-shells

I ran the patched tree and the base commit side by side on about 150 commands, in both origins. This used a scratch environment with the pinned `bashwalker` and `tree-sitter` versions.

## Findings

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:1081` (`takewhile(lambda w: w.literal, args)`), with the early return at `:1141`: one non-literal word before the shell text removes the floor when stdin is the terminal.
  - These all stay `mutating`, not rejected, "not allowlisted", in both origins, exactly as on the base:
    - `runuser "$u" -c 'rm -rf ~'`, `runuser -l "$u" -c 'rm -rf ~'`, `runuser "$u" script.sh`, `unshare -r runuser "$u" -c 'rm -rf ~'`
    - `at -q "$q" -f job now`, `at "$when" -f job`
    - `chroot "$d" bash -c 'rm -rf ~'`, `nsenter -t "$pid" -m bash -c 'rm -rf ~'`, `unshare -w "$d" bash -c 'rm -rf ~'`, `setarch "$(uname -m)" -R bash -c 'rm -rf ~'`, `capsh --user="$u" -- -c 'rm -rf ~'`
  - The literal spellings I compared (`runuser bob -c …`, `chroot /mnt bash -c …`, `nsenter -t 1 -m bash -c …`, `unshare -w /d bash -c …`, `capsh --user=bob -- -c …`) are `destructive` with "runs code the gate cannot read". So making a word less readable lowers the verdict.
  - It contradicts the patch's own spec. `docs/design/specs/policy-gate/v1.md:421` and `:429` say the floor applies "whatever stdin is" for `-c TEXT` and `-f FILE`. `.oss-scanner/threat_model.md:479` says the same, and neither gap list names this form.
  - An unlisted spelling has the same effect: `runuser bob --comm='rm -rf ~'` stays `mutating`. The installed `runuser` 2.41.3 accepts the abbreviation `--comm`.
  - The tests miss it. In the `at -f "$job" now` case, `-f` comes before the non-literal word, so the option is still seen.
  - Possible fix: a non-literal word should still never prove a command. Words after it, or an unlisted option, should still be able to raise the result, for `-c`, `-f`, a shell as the command, and arguments for the login shell.

- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:1081`, `docs/design/specs/policy-gate/v1.md:396`: typed commands that clearly have their own non-shell command are now refused if their input mentions `sudo`.
  - `nsenter -t "$pid" -m cat <<<'why does sudo ask'` and `unshare -w "$PWD" tee notes <<<'run sudo apt update'` go from `mutating`, not rejected, to `privileged` and rejected, for typed input too.
  - Here the quoted variable is the value of an option that must take one, so it is always exactly one word. It cannot be an option or vanish, so `cat` and `tee` are certain to be the command.
  - `chroot "$dir" cat <<<'how to use sudo safely'` is refused as well. That case is more defensible, because `$dir` could hold an option.
  - The spec documents the rule and a test pins `chroot "$x" ls`, so this is a deliberate trade-off. The brief's "Must not change" list covers programs with a command of their own, but only with literal examples. Please decide whether refusing typed input is acceptable here, or whether a quoted option value should count as one known word.

## Tried and could not refute

- **Red→green evidence:** reproduced. The new test file gives 220 failed, 117 passed, 10 skipped on the base, and 337 passed, 10 skipped with the patch. This matches `gate-logs/C4-verify.log`. The tests call the public `gate.classify`, with no mocks or copied logic.
- **The 10 skipped tests:** the option-table audit (`tests/test_gate_opened_shell_stdin.py:352`) is skipped in the C4 run. I ran it on this Ubuntu 26.04.1 host with its marker enabled, and all 10 passed. It does not cover `at`, `batch`, `fakeroot*`, `capsh` or `gnuchroot`.
- **`at -V` with other arguments:** the at 3.2.5 source prints the version and exits before it reads a job (`at.c:967-971`), so treating it as a query is right.
- **Round 1 findings:** `at -f /dev/null now <<<'sudo ls'`, `at -b -l`, `runuser -c bash` with literal words, and `fakeroot-sysv` / `fakeroot-tcp` now behave as asked.
- **Ways around the literal-feed check:** two feeds (the last one counts), `0<<<`, here-documents, pipes on either side, `exec`, `command`, `nohup`, `nice`, `timeout`, `xargs -a`, quoted or escaped names, empty command words, `--`, abbreviated options and nested openers. None gave a verdict below the documented one.
- **Lost rejections:** in every command I compared, the patch kept the base's class or raised it, and kept all of its reasons and rejections.

I did not re-run the full suite; `gate-logs/T3-suite.log` shows it green. I also did not test the documented budget limits for long chains.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: model-proposed command text, command stdin, attacker-controlled file names and symlinks, and shell session state.

- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:1128` — A cloned repository controls the `job` path and its symlink target; attacker text can steer a proposal containing `at -f job now <<<'sudo -i'`. If `job` links to `/dev/stdin`, `at` reads the here-string as its job, but the new lexical `names_a_file` check treats `job` as a separate file and skips assessing the literal script. The resulting destructive, non-rejected verdict would miss the privileged step and forbidden stdin feed. `tests/test_gate_opened_shell_stdin.py:168` covers an ordinary `job`, not this symlink. Concrete test: create `job -> /dev/stdin`, then classify that command for both origins and require `privileged` plus feed rejection. Toolchain unavailable (`bashwalker` is absent here); finding unconfirmed.

Checked the new shell-opener stdin and option paths against the patch's typed/proposal tests and frozen C4 evidence; no other finding.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm the prior-art search covers the affected paths — `brief.md:23` records merged and closed work for `rules.py` and `commands.toml`, but the single-commit snapshot cannot establish whether earlier decisions also constrain `parse.py` and `__init__.py`.
- [ ] Validation — fitness-to-purpose — Decide whether the conservative classifications and documented exclusions fit #339 — the gate treats a final `-b` as submission even where the spec says conflicting modes queue nothing, and remote shells and some containers remain outside coverage (`docs/design/specs/policy-gate/v1.md:434`, `docs/design/specs/policy-gate/v1.md:455`).
- [ ] `src/nl_shell/gate/rules.py:1081` (`takewhile(lambda w: w.literal, args)`), with the early return at `:1141`: one non-literal word before the shell text removes the floor when stdin is the terminal.
- [ ] `src/nl_shell/gate/rules.py:1081`, `docs/design/specs/policy-gate/v1.md:396`: typed commands that clearly have their own non-shell command are now refused if their input mentions `sudo`.
- [ ] `src/nl_shell/gate/rules.py:1128` — A cloned repository controls the `job` path and its symlink target; attacker text can steer a proposal containing `at -f job now <<<'sudo -i'`. If `job` links to `/dev/stdin`, `at` reads the here-string as its job, but the new lexical `names_a_file` check treats `job` as a separate file and skips assessing the literal script. The resulting destructive, non-rejected verdict would miss the privileged step and forbidden stdin feed. `tests/test_gate_opened_shell_stdin.py:168` covers an ordinary `job`, not this symlink. Concrete test: create `job -> /dev/stdin`, then classify that command for both origins and require `privileged` plus feed rejection. Toolchain unavailable (`bashwalker` is absent here); finding unconfirmed.
- [ ] Brief lines 30–32 treat submission to `at` or `batch` as proof that the eventual `sudo` inherits the submitter’s feed. Line 52 describes a queued job. Policy §5 requires a feed at the receiving invocation (`docs/design/specs/policy-gate/v1.md:695–699`), and `notes.json` refers to proposal rejections in #205 without supplying those cases. Separate classification of the job text from the decision to reject both origins for “forbidden stdin feed”. Document the evidence or the conservative policy choice for queued jobs.
- [ ] The “data” surface in brief line 16 understates the fix. An argv row with no command only applies a default verdict (`src/nl_shell/gate/rules.py:1078–1084,1307–1310`). Literal stdin assessment requires a Bash shell row and the clean launcher path (:253–258, 1247–1257). Include gate logic in scope and specify how the new rows trigger nested assessment while retaining the floor.
- [ ] The tests in brief lines 28–44 can pass while missing the file-only `script` case promised on line 52. Its existing text row already marks any positional argument opaque and handles `-c` separately (`targets/ubuntu-26.04/commands.toml:605–611`, `src/nl_shell/gate/rules.py:1327–1328`). Require `script logfile <<<'sudo ls'` to show elevation and feed refusal, and check that an explicit `-c` command keeps its baseline verdict with the same input.
- [ ] Brief line 46 permits dropping the only proposal rejection for `sudo unshare -r ls`. That changes acceptance for an explicit command with no stdin script. The rejection comes from the unclassified elevated option check (`src/nl_shell/gate/rules.py:954–962`). Preserve it with a regression test or split the relaxation into a separate policy decision. A build-note entry alone leaves the outcome optional.
- [ ] Brief line 26 assigns M0, but `notes.json` records `"milestone": null` and the triage comment says “The milestone is left to the maintainer.” The target expects an issue on the open milestone (`AGENTS.md:19–21`). Mark M0 as proposed pending maintainer assignment.
- [ ] C1 Spec — Confirm the prior-art search still covers the reviewed base — `brief.md:23` records merged and closed work by path for both rules and target data, but the single local snapshot at `64f0207` cannot establish what changed since the plan at `2ea4d5e` (`brief.md:3`).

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — `src/nl_shell/gate/rules.py:1081` (`takewhile(lambda w: w.literal, args)`), with the early return at `:1141`: one non-literal word before the shell text removes the floor when stdin is the terminal.. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
