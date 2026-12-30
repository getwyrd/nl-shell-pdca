# Result — issue 198 / ast-policy-gate-allowlist

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: Assess read-only candidacy against the active target's reviewed allowlist using the command engine's argv grammar, while leaving authorization fail-closed.
- Success criterion: `tests/test_gate_allowlist.py` shows that a full selected-target `ls -la` fixture match gives `mutating` with `live-session resolution not implemented` and without `not allowlisted`, while each named shape denial identifies its argument or count. Bare and explicit-stdin `cat` at the terminal get `reads the terminal`, unlike the file, downstream-pipe and redirected controls. Mixed file/explicit-stdin at the terminal is not a candidate and reports the stdin reason. Matching `cat` with a literal here-doc or here-string does not get `here-input to non-allowlisted command`; `foo <<<x` does and is at least `mutating`. Missing, malformed, other-target, cwd and environment policy cannot create candidacy. No `read-only` result, masked higher verdict, or lost rejection is accepted.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Explicit selected `Target` input for assessment, §6 file loading and candidacy, §2 terminal reads and both the here-input rule and its exception, tests/vectors 19–20 and assessment-only threat-model exercise text / out of scope: CLI/REPL/confirm wiring, new authority or installed-policy ownership verification, widening reviewed data, versioned target-conformance reconciliation (#12), §2 file types or §8 (#190), §7 eligibility (#192), and NFS/autofs (#271).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (182 of 2913 failed), green with it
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

Issue #198 assesses each command against the selected target’s allowlist and explains terminal and here-input decisions while keeping confirmation mandatory.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief distinguishes an argv match from permission to execute and specifies observable reasons for both accepted and denied shapes (`brief.md:6`, `brief.md:31`, `docs/design/specs/policy-gate/v1.md:70`). |
| C2 Reproduction (red pre-fix) | PASS | With production changes stashed and the target ID supplied, `ls -la`, `cat` and `foo <<<x` each returned `mutating` with only `not allowlisted` (`gate-logs/C4-verify.log:189`, `gate-logs/C4-verify.log:2718`, `gate-logs/C4-verify.log:3731`). |
| C3 Change | NEEDS-HUMAN | Confirm no later merged or rejected work on these paths supersedes #198, especially the #205/#206 overlap — the path review covers `ebac952`, while the supplied history contains only a snapshot of `2ea4d5e` (`brief.md:12`, `brief.md:20`). |
| C4 Verification (red→green) | PASS | I reproduced 182 failures among 2,913 tests before the fix and all 2,913 passes after restoring it, including the three specific reasons (`gate-logs/C4-verify.log:52`, `gate-logs/C4-verify.log:6817`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Require a full match for the §2 exemption — `env -0 <<<x` loses the here-input reason despite its denied option because any command-policy row suffices (`src/nl_shell/gate/allowlist.py:164`, `brief.md:31`). |
| T1 Structure | PASS | Broader shapes stay in test fixtures, and vectors 19–20 exercise the shipped target with reason checks (`tests/fixtures/gate-allowlist/ubuntu-26.04/allowlist.toml:4`, `targets/ubuntu-26.04/gate-vectors.toml:114`, `tests/test_policy_gate.py:1406`). |
| T2 Shape | PASS | The threat model identifies the tested assessment boundary and explicitly leaves ownership and file types unverified (`.oss-scanner/threat_model.md:466`, `.oss-scanner/threat_model.md:477`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen run shows 8,610 passes, two skips and five warnings. All 54 local socket-related failures also occurred on the unmodified base (`gate-logs/T3-suite.log:141`, `tests/test_reader.py:291`). |
| T4 Contribution | N/A | The PR description is drafted after Check, so the contribution audit is due at publish (`gate-logs/T4-contribution.log:10`). The separate host docs checks passed on rerun (`gate-logs/host-docs.log:18`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Preserve each command’s assessment independently — in `ls -a; ls -a >out` the second redirect incorrectly disqualifies the first invocation too. Add a per-command regression independent of the live stub (`src/nl_shell/gate/__init__.py:284`, `src/nl_shell/gate/__init__.py:321`, `tests/test_gate_allowlist.py:264`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether assessment alone meets the milestone and whether #12 owns installed-policy trust, vector reconciliation and the mixed file/stdin wording before live use (`brief.md:45`, `src/nl_shell/gate/live.py:17`). |

### Reproduced behavior

I classified text with the shipped and fixture targets for both typed and proposed input. Both findings affect explanations or candidacy. The final class stayed `mutating` in each case.

- **C5** — `env -0 <<<x` and its quoted here-document equivalent returned only `not allowlisted` and `env: option -0 in -0 is not listed`. The control `cat -A <<<x` also reported `here-input to non-allowlisted command`. The new exception at `docs/design/specs/policy-gate/v1.md:849` extends beyond launchers that interpret stdin as code. Narrow it and cover a denied shape with a command row alongside the existing partial-match test (`tests/test_gate_allowlist.py:230`).
- **T5** — I observed the arguments to `live.resolve` at `src/nl_shell/gate/__init__.py:351`. A standalone `ls -a` reached it as a candidate. With `ls -a; ls -a >out`, both arrived as `mutating` and the only final reason was `output redirection: >out`. Keep that reason and the overall floor while evaluating the first command independently, as §1 requires (`docs/design/specs/policy-gate/v1.md:70`). The current candidate helper ties the controls to the temporary §7 message (`tests/test_gate_allowlist.py:46`, `brief.md:33`).

### Evidence limits

- **Parser versions** — The target pins bashwalker 0.3.0, tree-sitter 0.27.0 and tree-sitter-bash 0.25.1 (`pyproject.toml:20–22`). I used those versions for both C4 legs. With bashwalker 0.2.1 from `brief.md:17`, all 147 allowlist tests passed, but the same 112 other tests failed on the base and the patch. The brief’s version is stale.
- **Runtime** — My suite run had 8,555 passes, three skips and 54 failures. Socket creation returned `PermissionError` in reader and teacher tests, including `tests/test_teacher_client.py:163` and `tests/test_teacher_endpoint.py:194`. I reran all three affected test files on the base and compared failing test IDs. The sets were identical.
- **Prior work** — The brief records a path check covering merged #203, #255 and #267 and closed-unmerged #227 (`brief.md:20`). A history query over all 15 changed paths returned only `6eac947`, the local base snapshot. There is no remote or later closed-PR history in this bundle.
- **Documentation** — I reran all six checker tests, immutability, 94 relative links and the index of 30 ADRs with no failures (`gate-logs/host-docs.log:18–23`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 198

**Result:** no lowered class, lost rejection or `read-only` result found. One rule is implemented more narrowly than §2 and the brief, and one form of it is missed.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/allowlist.py:159-166` (applied at `:209`): the here-input reason is dropped for **every** command that has a row in `commands.toml`, not only for those whose stdin is code. With the shipped target, `rm f <<<x`, `git apply <<<x`, `chmod 644 f <<<x`, `find . <<<x`, `tar x <<<x`, `ssh h <<<x` and `xargs foo <<<x` return `mutating` with only `not allowlisted`; `dd of=f <<<x` returns only `destructive filesystem command`. None gets `here-input to non-allowlisted command`, while `mysql <<<x` does. §2 covers "any here-document or here-string feeding a command not on the allowlist", and the brief exempts only a full match. The stated reason, that the row "already says what its stdin means" (`docs/design/specs/policy-gate/v1.md:848-852`), does not hold here: the output says nothing about stdin. Suggested fix: exempt only stdin that is established as code (the clean launcher, `bash <<<x`), correct the spec text, and add a test for a command with a row, such as `git apply <<<x`. The class is unaffected; the reason is what is missing.
- NEEDS-HUMAN [impl] — `src/nl_shell/gate/allowlist.py:166`: only the command's own redirects are examined, so here-input on a compound command is missed. `while read l; do foo; done <<<x`, and the same loop with a here-doc, return only `not allowlisted`, although `read` and `foo` are both unlisted and take that input. There is no test or documented limit for this form. Either report the reason for it, or state the limit in the spec note and pin it with a test. The class stays `mutating`.

## Attempted and not refuted

- **Red→green (re-run here with the pinned `bashwalker` 0.3.0 and tree-sitter versions).** On the base source, `tests/test_gate_allowlist.py` gives 130 failed, 17 passed. With the patch, that file and `tests/test_policy_gate.py` give 840 passed. Some of the red results are only `TypeError` for the new `target` keyword, which the brief does not count as evidence. The named anchors (`ls -la`, bare `cat`, `foo <<<x`) go through the adapter or `target_id` alone, get a real verdict, and fail on the missing reason. They call the production `gate.classify`. I did not re-run the full suite; `gate-logs/T3-suite.log` records 8610 passed, 2 skipped.
- **Lowering a verdict.** I compared base and patch on 21,678 results: strings from the gate tests plus generated combinations, both origins, with no target, the fixture and the shipped target. No class or rejection changed, no reason other than `not allowlisted` was lost, and nothing was `read-only`.
- **Name and argument tricks.** `PATH` changes before or after the command, `hash -p`, `alias`, function definitions, `printf -v PATH`, `eval`, and hidden or expanded arguments did not produce a candidate for the affected command.
- **Terminal reads.** Some forms are still candidates: `cat /dev/tty`, `cat /dev/fd/00`, `cat /proc/thread-self/fd/0`, and `cat ../dev/stdin` (from a directory directly under `/`). The threat model discloses reads through another path and leaves the regular-file check to #190. This is harmless while §7 is a stub, but #192 must not return `read-only` before #190 lands.
- **Unlisted option with a separate value.** With the fixture, `head -c 5` is denied for `-c` but does not also say `reads the terminal`, because `5` may be a file. The code documents this choice (`src/nl_shell/gate/allowlist.py:141-150`), and the command is no candidate either way.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: model-proposed command text and argv; shell aliases, functions and PATH state; file contents and paths used as selected-target allowlist policy.

No finding. These inputs reach `gate.classify` and `allowlist.load`/`allowlist.assess`; checked malformed and escaping policy, hidden or nonliteral arguments, changed command resolution, terminal stdin aliases, here-input, and preservation of higher classes and rejections. An allowlist match still becomes `mutating` at the live-resolution stub, and the patch's tests cover the attacker-reachable cases.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C3 Change — Confirm no later merged or rejected work on these paths supersedes #198, especially the #205/#206 overlap — the path review covers `ebac952`, while the supplied history contains only a snapshot of `2ea4d5e` (`brief.md:12`, `brief.md:20`).
- [ ] C5 Causal adequacy — Require a full match for the §2 exemption — `env -0 <<<x` loses the here-input reason despite its denied option because any command-policy row suffices (`src/nl_shell/gate/allowlist.py:164`, `brief.md:31`).
- [ ] T5 Judgment — Preserve each command’s assessment independently — in `ls -a; ls -a >out` the second redirect incorrectly disqualifies the first invocation too. Add a per-command regression independent of the live stub (`src/nl_shell/gate/__init__.py:284`, `src/nl_shell/gate/__init__.py:321`, `tests/test_gate_allowlist.py:264`).
- [ ] Validation — fitness-to-purpose — Decide whether assessment alone meets the milestone and whether #12 owns installed-policy trust, vector reconciliation and the mixed file/stdin wording before live use (`brief.md:45`, `src/nl_shell/gate/live.py:17`).
- [ ] `src/nl_shell/gate/allowlist.py:159-166` (applied at `:209`): the here-input reason is dropped for **every** command that has a row in `commands.toml`, not only for those whose stdin is code. With the shipped target, `rm f <<<x`, `git apply <<<x`, `chmod 644 f <<<x`, `find . <<<x`, `tar x <<<x`, `ssh h <<<x` and `xargs foo <<<x` return `mutating` with only `not allowlisted`; `dd of=f <<<x` returns only `destructive filesystem command`. None gets `here-input to non-allowlisted command`, while `mysql <<<x` does. §2 covers "any here-document or here-string feeding a command not on the allowlist", and the brief exempts only a full match. The stated reason, that the row "already says what its stdin means" (`docs/design/specs/policy-gate/v1.md:848-852`), does not hold here: the output says nothing about stdin. Suggested fix: exempt only stdin that is established as code (the clean launcher, `bash <<<x`), correct the spec text, and add a test for a command with a row, such as `git apply <<<x`. The class is unaffected; the reason is what is missing.
- [ ] `src/nl_shell/gate/allowlist.py:166`: only the command's own redirects are examined, so here-input on a compound command is missed. `while read l; do foo; done <<<x`, and the same loop with a here-doc, return only `not allowlisted`, although `read` and `foo` are both unlisted and take that input. There is no test or documented limit for this form. Either report the reason for it, or state the limit in the spec note and pin it with a test. The class stays `mutating`.
- [ ] **The prerequisite is not available, so this bundle will stall partway through.** The brief has `Depends on: 204`, and `dependency-state.json` shows `"204": {"exists": true, "state": "PLANNED"}`. The brief itself says "#204 is still open and outside this four-issue run", but it still targets `getwyrd/nl-shell @ main`. It also requires "C4 pytest in the folded … worktree after #204" and "Cite the real #204 argv entry point on the folded base". On `main` there is no argv grammar: `src/nl_shell/gate/rules.py:26-28` is still the stub that returns "not allowlisted" for every command, and nothing under `src/` handles clusters, long `=` options or end-of-options. Do has two bad options. It can wait for a base that does not exist in this run, or it can write its own scanner, which the brief forbids ("not a second scanner"). Either #204 joins the run as a `Stacks on`, or this bundle is parked until #204 merges.
- [ ] **The brief does not say how the gate receives the selected target. That piece is either missing work or an unscoped API change.** `gate.classify(command, *, origin, label)` (`src/nl_shell/gate/__init__.py:147`) takes no target. Production calls it with no target at `src/nl_shell/repl.py:263` and `src/nl_shell/confirm.py:46`. The `Selection` is built only in `src/nl_shell/cli.py:64`. The brief says to "use the existing selection result (`targets.py:260–277`)" and to match "from the selected target". It also says "use the pre-existing public classifier for the red assertions". The brief needs to say which of these it means:
- [ ] **The brief adds a second change: verifying the installed-policy trust boundary.** The Design asks for an installed-policy check that must "cover the selected directory, all consumed files and their ancestors and reject user-writable or escaping paths", and says to "Test the denial cases with controlled filesystem/ownership facts". That is an ownership, ancestor and symlink verifier, which is a separate piece of security code. The issue's success criterion only asks that the file be read "from the package's own `targets/<id>/` folder" and that cwd and environment files be ignored. The brief's own success criterion does not mention the verifier, and Scope lists "deriving execution authority from a checkout" as out of scope. The threat model does give #198 this job (`.oss-scanner/threat_model.md:116-117`: "#12/#198 must verify this boundary … and deny live read-only eligibility if verification fails"), so it may belong here. If it does, it needs its own success-criterion line and red→green cases. If it doesn't, it should be split out or deferred. Right now Do may either skip it or build it without any check.
- [ ] **The brief ignores a requirement in the reviewed data: the conformance debt must be reconciled through a spec/vector amendment.** `targets/ubuntu-26.04/allowlist.toml:225-240` lists vectors 1, 2, 3, 5, 6, 28, 41 and 52, plus the `cd` open question, as deliberate narrowings. It says "#12/#198 must reconcile each difference in a versioned spec/vector amendment before the target's gate-vectors can pass." The brief adds only rows 12, 19 and 20 and never mentions this obligation. For example, spec row 1 (`docs/design/specs/policy-gate/v1.md:265`) still expects `ls -la` to be `read-only`. The brief should either take on the amendment or defer it explicitly to a named issue. As written, the bundle closes #198 and leaves that requirement unaddressed.
- [ ] **The terminal-read rule in the Design goes beyond spec v1 §2 and no amendment is named.** Spec §2 (`policy-gate/v1.md:97-99`) defines a terminal read as "no file operand and no input redirection". The Design adds a "mixed real-file/explicit-stdin case when input is still the terminal" (e.g. `cat f -`), which does have a file operand. That rule comes from the comment at `allowlist.toml:27-32`, not from the spec. It changes the meaning of a §2 rule, while the brief's Impact section claims nothing normative changes. A human should decide whether this belongs in #198 and whether the spec text needs a versioned amendment, given ADR-0027 and spec Versioning.
- [ ] **The here-input part of the success criterion cannot be checked as worded, and the base rule it depends on may not exist yet.** The criterion says "terminal and here-input follow §2 without losing any prior raise or rejection". The issue had a concrete check instead: "`cat <<'E'` and `cat <<<x` do not get the §2 here-doc reason; `foo <<<x` (not allowlisted) still does." On `main` there is no §2 here-doc/here-string rule and no reason string for it. The only here-doc handling is the untrusted-text carve-out at `gate/__init__.py:222-226`. So #198 has to add the base rule ("here-doc feeding a non-allowlisted command ⇒ mutating") as well as the exception, unless #204 adds it, and the brief doesn't say which. The success criterion should name the reason string and the `foo <<<x` positive control.
- [ ] **Vector row 12 adds no falsifiability.** Vectors always run against the shipped allowlist (`tests/test_policy_gate.py:20,239`). `sort` is not shipped; it is deliberately deferred at `allowlist.toml:190-191`. So `sort --compress-program=sh f` is already `mutating` / "not allowlisted" through the stub at `rules.py:28`, and the row passes on the red leg too. The `--compress-program` rejection can only be shown with the fixture in pytest. The brief should say that, so a reviewer doesn't count row 12 as evidence.
- [ ] **The repo target differs from the issue body.** The brief says `getwyrd/nl-shell @ main`. The issue body says "**Repo + branch target:** eduralph/nl-shell @ main", but the issue URL and comments are on `getwyrd/nl-shell`. This is probably a repo transfer and the brief is probably right, but the human should confirm that the branch and remote the brief targets are the ones Do will fork from.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Require a full match for the §2 exemption — `env -0 <<<x` loses the here-input reason despite its denied option because any command-policy row suffices (`src/nl_shell/gate/allowlist.py:164`, `brief.md:31`).; T5 Judgment — Preserve each command’s assessment independently — in `ls -a; ls -a >out` the second redirect incorrectly disqualifies the first invocation too. Add a per-command regression independent of the live stub (`src/nl_shell/gate/__init__.py:284`, `src/nl_shell/gate/__init__.py:321`, `tests/test_gate_allowlist.py:264`).; `src/nl_shell/gate/allowlist.py:159-166` (applied at `:209`): the here-input reason is dropped for **every** command that has a row in `commands.toml`, not only for those whose stdin is code. With the shipped target, `rm f <<<x`, `git apply <<<x`, `chmod 644 f <<<x`, `find . <<<x`, `tar x <<<x`, `ssh h <<<x` and `xargs foo <<<x` return `mutating` with only `not allowlisted`; `dd of=f <<<x` returns only `destructive filesystem command`. None gets `here-input to non-allowlisted command`, while `mysql <<<x` does. §2 covers "any here-document or here-string feeding a command not on the allowlist", and the brief exempts only a full match. The stated reason, that the row "already says what its stdin means" (`docs/design/specs/policy-gate/v1.md:848-852`), does not hold here: the output says nothing about stdin. Suggested fix: exempt only stdin that is established as code (the clean launcher, `bash <<<x`), correct the spec text, and add a test for a command with a row, such as `git apply <<<x`. The class is unaffected; the reason is what is missing.; `src/nl_shell/gate/allowlist.py:166`: only the command's own redirects are examined, so here-input on a compound command is missed. `while read l; do foo; done <<<x`, and the same loop with a here-doc, return only `not allowlisted`, although `read` and `foo` are both unlisted and take that input. There is no test or documented limit for this form. Either report the reason for it, or state the limit in the spec note and pin it with a test. The class stays `mutating`.. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
