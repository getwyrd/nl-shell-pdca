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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (408 of 3114 failed), green with it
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

Review #198 for selected-target allowlist matching and stdin diagnostics while every command still requires confirmation.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm the base’s bashwalker 0.3.0 pin for sign-off — the brief names 0.2.1, which failed the same 112 cases on the pristine base and patched tree (`brief.md:17`, `pyproject.toml:20`). |
| C2 Reproduction (red pre-fix) | PASS | With production changes stashed, `ls -la`, `cat` and `foo <<<x` all returned unrejected `mutating` with only `not allowlisted`, reproducing the missing distinctions (`gate-logs/C4-verify.log:1473`, `gate-logs/C4-verify.log:3985`, `gate-logs/C4-verify.log:5545`). |
| C3 Change | NEEDS-HUMAN | Confirm no intervening merged or rejected work overlaps these paths — the recorded review covers both at `ebac952`, and the path-specific Git log here contains just the snapshot of `2ea4d5e` (`brief.md:20`, `brief.md:12`). |
| C4 Verification (red→green) | PASS | On the unchanged base pins I reproduced 408 failures among 3,114 tests with the fix stashed and all 3,114 passing after restoration, including the three reason checks (`gate-logs/C4-verify.log:55`, `gate-logs/C4-verify.log:15278`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Finish bounding policy reads — each of two shipped-target assessments reread all of `target.toml`, and the new allowlist byte cap leaves the wait unbounded (`src/nl_shell/gate/rules.py:358`, `src/nl_shell/targets.py:158`, `src/nl_shell/gate/allowlist.py:105`, `AGENTS.md:89`). |
| T1 Structure | PASS | The tests distinguish each command’s candidacy from the final confirmation requirement, so a blanket `mutating` result cannot satisfy both checks (`tests/test_gate_allowlist.py:57`, `tests/test_gate_allowlist.py:122`). |
| T2 Shape | PASS | The threat model covers the exercised policy and stdin cases and leaves ownership and file types open. I confirmed the changed paths and both terminal vectors (`.oss-scanner/threat_model.md:466`, `targets/ubuntu-26.04/gate-vectors.toml:114`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen run shows 8,811 passed, two skipped and five warnings. My rerun had 8,756 passes, three skips and 54 failures from denied socket creation (`gate-logs/T3-suite.log:144`, `tests/test_reader.py:291`, `tests/test_teacher_client.py:163`, `tests/test_teacher_endpoint.py:185`). |
| T4 Contribution | N/A | The PR description is drafted after Check and the contribution audit must rerun at publish. I separately reproduced all six docs tests, immutability, link and ADR checks (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Test the selected target and command policy under the same root — filtering opens to the fixture hides the metadata reread and gives false confidence in the new §6 guarantee (`tests/test_gate_allowlist.py:635`, `docs/design/specs/policy-gate/v1.md:828`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether assessment alone meets #198 and #12 owns installed-policy trust, vector reconciliation and mixed file/stdin wording — a fixture match still requires confirmation and shipped `ls -la` remains denied (`brief.md:45`, `tests/test_gate_allowlist.py:522`, `src/nl_shell/gate/live.py:17`). |

**Metadata read evidence.** I traced `Path.open` after loading Ubuntu once. Each `classify("ls -a", target=selected)` opened `target.toml`, `commands.toml` and `allowlist.toml`. The existing command-policy lookup still calls `targets.load` before the new matcher runs (`src/nl_shell/gate/__init__.py:192`). With both policies in one temporary copy of the Ubuntu target, making only the metadata invalid after selection changed the result from the live stub to rejected `privileged` with `could not class`. The test at `tests/test_gate_allowlist.py:621` changes metadata in a different directory from the one the command policy uses. Keep the command-policy checks fail-closed when addressing this.

**Regression checks.** I confirmed the mixed-input warning survives the denied option in `cat README.md - -A`, only the first invocation in `ls -a; ls -a >out` reaches §7 as a candidate, and `env -0 <<<x` and `foo 2>&1 <<<x` retain the here-input reason (`tests/test_gate_allowlist.py:270`, `tests/test_gate_allowlist.py:198`, `tests/test_gate_allowlist.py:341`, `tests/test_gate_allowlist.py:370`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 198

**Result:** the red→green proof holds, and I found no way to get a false match with the shipped allowlist. One finding concerns entries the spec plans to add. One is a minor missing reason.

## Findings

- NEEDS-HUMAN [human] — `src/nl_shell/gate/allowlist.py:162-165`: a keyboard reader becomes a full candidate when its first operand is not a file.
  - **Cause:** `_stdin_fault` counts every operand as a file operand. The entry format (§6.2, `docs/design/specs/policy-gate/v1.md:814-820`) has no way to say that the first operand is a pattern, a filter or a character set.
  - **Failing case:** with the PR's own fixture entry `[grep] stdin = true`, `grep x` alone at the terminal reaches §7 as `read-only`, without `reads the terminal`. `grep -e x` does get that reason. With minimal `stdin = true` entries, `tr a-z A-Z` and `jq .` are candidates too. All three wait for the keyboard, which §2 forbids (`v1.md:98-100`).
  - **Reach:** nothing shipped is affected, because no shipped `stdin` entry takes a leading non-file operand, and §7 is still a stub. But §6.4 lists `grep`, `tr` and `jq` as initial `stdin` entries (`v1.md:883-886`), so adding them as specified would open the hole. The added spec text does not state this limit, and the tests only cover `grep -e pattern f`.
  - **Decision:** extend the entry format now, or record on #12 that such commands must not get a `stdin` entry until it can express this.

- P3, no rebuild suggested — `src/nl_shell/gate/allowlist.py:164-165`: the terminal reason is lost when the only operand is the value of an unlisted option.
  - **Failing case:** `sort -o out` (fixture) and `cut --output-delimiter : -f1` (shipped) both read the keyboard but report only the unlisted option. `sort -o -` does report `reads the terminal`.
  - **Related:** `cat $x`, which reads the terminal when `x` is empty, reports only the non-literal argument.
  - **Why it matters:** the new spec text says the stdin reasons stand beside any other denial. The class stays `mutating` and no candidate results, so a follow-up issue or one sentence in the spec is enough.

## Refutation attempts that failed

- **Evidence.** I re-ran `tests/test_gate_allowlist.py` with the pinned bashwalker 0.3.0: 348 pass with the fix; on the base 312 fail and 36 pass.
  - The brief's three anchors (`ls -la`, bare `cat`, `foo <<<x`) fail on the base by assertion, on real verdicts.
  - 21 failures are `TypeError` for the missing `target` keyword and one is an `AttributeError`. The brief does not count a missing keyword as behavior evidence, so the "408 failed" in `check-gates.json` slightly overstates the proof. The anchors do not depend on them.
- **Tests that cannot fail.** I broke the fix in 17 places, one at a time, including the `fed` argument, target identity, folder containment, size cap, hidden arguments, name changes, and per-command and whole-line redirects. The new test file caught all 17. This covers the round 2 finding about `fed`.
- **Earlier findings.** `cat f - -A`, `foo 2>&1 <<<x`, `env -0 <<<x`, `git apply <<<x`, here-input on loops, and `ls -a; ls -a >out` now behave as asked.
- **False candidates.** About 260 commands against the shipped and fixture policies gave none beyond the first finding and the file-type limit below. They covered terminal redirects inside pipes and groups, `exec` redirects, changes to `PATH` and the loader variables, aliases, functions, wrappers, command paths, and quoted or clustered options.
- **Known limit, not a finding.** `cat /dev/tty` and `cat /dev/fd/1` are candidates. The spec leaves operand file types to #190.
- **Changed tests.** The edits to the three existing gate test files add the new here-input reason or regroup cases. I saw no weakened class or rejection.
- **Not re-run.** The full suite; I relied on `gate-logs/T3-suite.log` (8811 passed, 2 skipped).

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: model-proposed command text (including commands steered by file contents, names, output, environment and session state); selected target allowlist bytes and path in an unverified checkout.

No finding. Checked option and operand matching, stdin and here-input handling, target-file containment and size limits, and preservation of higher classes and rejection for hostile proposals. An allowlist match still reaches the fail-closed live step as `mutating`; the patch does not authorize execution. The patch's tests exercise hostile shapes and higher-class outcomes, and the recorded C4 and T3 gates pass.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] C1 Spec — Confirm the base’s bashwalker 0.3.0 pin for sign-off — the brief names 0.2.1, which failed the same 112 cases on the pristine base and patched tree (`brief.md:17`, `pyproject.toml:20`).
- [x] C3 Change — Confirm no intervening merged or rejected work overlaps these paths — the recorded review covers both at `ebac952`, and the path-specific Git log here contains just the snapshot of `2ea4d5e` (`brief.md:20`, `brief.md:12`).
- [x] C5 Causal adequacy — Finish bounding policy reads — each of two shipped-target assessments reread all of `target.toml`, and the new allowlist byte cap leaves the wait unbounded (`src/nl_shell/gate/rules.py:358`, `src/nl_shell/targets.py:158`, `src/nl_shell/gate/allowlist.py:105`, `AGENTS.md:89`).
- [x] T5 Judgment — Test the selected target and command policy under the same root — filtering opens to the fixture hides the metadata reread and gives false confidence in the new §6 guarantee (`tests/test_gate_allowlist.py:635`, `docs/design/specs/policy-gate/v1.md:828`).
- [x] Validation — fitness-to-purpose — Decide whether assessment alone meets #198 and #12 owns installed-policy trust, vector reconciliation and mixed file/stdin wording — a fixture match still requires confirmation and shipped `ls -la` remains denied (`brief.md:45`, `tests/test_gate_allowlist.py:522`, `src/nl_shell/gate/live.py:17`).
- [x] `src/nl_shell/gate/allowlist.py:162-165`: a keyboard reader becomes a full candidate when its first operand is not a file.
- [x] **The prerequisite is not available, so this bundle will stall partway through.** The brief has `Depends on: 204`, and `dependency-state.json` shows `"204": {"exists": true, "state": "PLANNED"}`. The brief itself says "#204 is still open and outside this four-issue run", but it still targets `getwyrd/nl-shell @ main`. It also requires "C4 pytest in the folded … worktree after #204" and "Cite the real #204 argv entry point on the folded base". On `main` there is no argv grammar: `src/nl_shell/gate/rules.py:26-28` is still the stub that returns "not allowlisted" for every command, and nothing under `src/` handles clusters, long `=` options or end-of-options. Do has two bad options. It can wait for a base that does not exist in this run, or it can write its own scanner, which the brief forbids ("not a second scanner"). Either #204 joins the run as a `Stacks on`, or this bundle is parked until #204 merges.
- [x] **The brief does not say how the gate receives the selected target. That piece is either missing work or an unscoped API change.** `gate.classify(command, *, origin, label)` (`src/nl_shell/gate/__init__.py:147`) takes no target. Production calls it with no target at `src/nl_shell/repl.py:263` and `src/nl_shell/confirm.py:46`. The `Selection` is built only in `src/nl_shell/cli.py:64`. The brief says to "use the existing selection result (`targets.py:260–277`)" and to match "from the selected target". It also says "use the pre-existing public classifier for the red assertions". The brief needs to say which of these it means:
- [x] **The brief adds a second change: verifying the installed-policy trust boundary.** The Design asks for an installed-policy check that must "cover the selected directory, all consumed files and their ancestors and reject user-writable or escaping paths", and says to "Test the denial cases with controlled filesystem/ownership facts". That is an ownership, ancestor and symlink verifier, which is a separate piece of security code. The issue's success criterion only asks that the file be read "from the package's own `targets/<id>/` folder" and that cwd and environment files be ignored. The brief's own success criterion does not mention the verifier, and Scope lists "deriving execution authority from a checkout" as out of scope. The threat model does give #198 this job (`.oss-scanner/threat_model.md:116-117`: "#12/#198 must verify this boundary … and deny live read-only eligibility if verification fails"), so it may belong here. If it does, it needs its own success-criterion line and red→green cases. If it doesn't, it should be split out or deferred. Right now Do may either skip it or build it without any check.
- [x] **The brief ignores a requirement in the reviewed data: the conformance debt must be reconciled through a spec/vector amendment.** `targets/ubuntu-26.04/allowlist.toml:225-240` lists vectors 1, 2, 3, 5, 6, 28, 41 and 52, plus the `cd` open question, as deliberate narrowings. It says "#12/#198 must reconcile each difference in a versioned spec/vector amendment before the target's gate-vectors can pass." The brief adds only rows 12, 19 and 20 and never mentions this obligation. For example, spec row 1 (`docs/design/specs/policy-gate/v1.md:265`) still expects `ls -la` to be `read-only`. The brief should either take on the amendment or defer it explicitly to a named issue. As written, the bundle closes #198 and leaves that requirement unaddressed.
- [x] **The terminal-read rule in the Design goes beyond spec v1 §2 and no amendment is named.** Spec §2 (`policy-gate/v1.md:97-99`) defines a terminal read as "no file operand and no input redirection". The Design adds a "mixed real-file/explicit-stdin case when input is still the terminal" (e.g. `cat f -`), which does have a file operand. That rule comes from the comment at `allowlist.toml:27-32`, not from the spec. It changes the meaning of a §2 rule, while the brief's Impact section claims nothing normative changes. A human should decide whether this belongs in #198 and whether the spec text needs a versioned amendment, given ADR-0027 and spec Versioning.
- [x] **The here-input part of the success criterion cannot be checked as worded, and the base rule it depends on may not exist yet.** The criterion says "terminal and here-input follow §2 without losing any prior raise or rejection". The issue had a concrete check instead: "`cat <<'E'` and `cat <<<x` do not get the §2 here-doc reason; `foo <<<x` (not allowlisted) still does." On `main` there is no §2 here-doc/here-string rule and no reason string for it. The only here-doc handling is the untrusted-text carve-out at `gate/__init__.py:222-226`. So #198 has to add the base rule ("here-doc feeding a non-allowlisted command ⇒ mutating") as well as the exception, unless #204 adds it, and the brief doesn't say which. The success criterion should name the reason string and the `foo <<<x` positive control.
- [x] **Vector row 12 adds no falsifiability.** Vectors always run against the shipped allowlist (`tests/test_policy_gate.py:20,239`). `sort` is not shipped; it is deliberately deferred at `allowlist.toml:190-191`. So `sort --compress-program=sh f` is already `mutating` / "not allowlisted" through the stub at `rules.py:28`, and the row passes on the red leg too. The `--compress-program` rejection can only be shown with the fixture in pytest. The brief should say that, so a reviewer doesn't count row 12 as evidence.
- [x] **The repo target differs from the issue body.** The brief says `getwyrd/nl-shell @ main`. The issue body says "**Repo + branch target:** eduralph/nl-shell @ main", but the issue URL and comments are on `getwyrd/nl-shell`. This is probably a repo transfer and the brief is probably right, but the human should confirm that the branch and remote the brief targets are the ones Do will fork from.
- [x] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] C3 Change — Confirm no later merged or rejected work on these paths supersedes #198, especially the #205/#206 overlap — the path review covers `ebac952`, while the supplied history contains only a snapshot of `2ea4d5e` (`brief.md:12`, `brief.md:20`).
- [x] C1 Spec — Confirm that the current base supersedes the parser version in the brief — both legs exercised the base’s pinned bashwalker 0.3.0 and tree-sitter-bash 0.25.1, leaving 0.2.1 untested (`brief.md:17`, `pyproject.toml:20`, `tests/test_bashwalker_pin.py:34`).
- [x] C3 Change — Confirm no later merged or rejected work supersedes this assessment — the path review covers merged work and closed #227 at `ebac952`, but the supplied history contains only the snapshot of `2ea4d5e` (`brief.md:20`, `brief.md:12`).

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
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Before the draft PR is marked ready: correct the policy-gate v1 §6 sentence "The gate does not read `target.toml` again" and the matching comment in `tests/test_gate_allowlist.py`. Only the allowlist step skips it; `rules.load` still reads it on every call.
- File an issue: limit the size of the `target.toml` and `commands.toml` reads that `rules.load` makes on every `classify` call (already on `main`).
- Record on #12: installed-policy ownership checks, reconciling the narrower shipped shapes with the spec vectors, and the §2 wording for `cat f -`; also that `grep`, `tr` and `jq` must not get a `stdin` entry until the format can mark a first operand that is not a file.
