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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (317 of 3019 failed), green with it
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

Issue #198 asks the gate to identify read-only candidates from the selected target’s argument and stdin rules while keeping confirmation mandatory.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm that the current base supersedes the parser version in the brief — both legs exercised the base’s pinned bashwalker 0.3.0 and tree-sitter-bash 0.25.1, leaving 0.2.1 untested (`brief.md:17`, `pyproject.toml:20`, `tests/test_bashwalker_pin.py:34`). |
| C2 Reproduction (red pre-fix) | PASS | With production changes stashed and the target ID supplied, `ls -la`, `cat` and `foo <<<x` each returned unrejected `mutating` with only `not allowlisted` (`gate-logs/C4-verify.log:1469`, `gate-logs/C4-verify.log:3981`, `gate-logs/C4-verify.log:5109`). |
| C3 Change | NEEDS-HUMAN | Confirm no later merged or rejected work supersedes this assessment — the path review covers merged work and closed #227 at `ebac952`, but the supplied history contains only the snapshot of `2ea4d5e` (`brief.md:20`, `brief.md:12`). |
| C4 Verification (red→green) | PASS | I reproduced 317 failures among 3,019 tests with the fix stashed and 3,019 passes afterward. The three anchors gained their specific reasons and still required confirmation (`gate-logs/C4-verify.log:53`, `gate-logs/C4-verify.log:11959`, `tests/test_gate_allowlist.py:122`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve the explicit stdin warning alongside a later option denial — `cat README.md - -A` loses it for both origins even though the scanner still reports both operands (`src/nl_shell/gate/allowlist.py:148`, `src/nl_shell/gate/allowlist.py:209`, `brief.md:6`). |
| T1 Structure | PASS | The matcher uses the command layer’s option scanner, and tests observe each candidate before the live stub can obscure a wrong decision (`src/nl_shell/gate/rules.py:1806`, `tests/test_gate_allowlist.py:55`). |
| T2 Shape | PASS | The threat model and architecture distinguish assessment from permission to run, and vectors 19–20 exercise the shipped policy (`.oss-scanner/threat_model.md:466`, `docs/design/architecture/05-building-block-view.md:81`, `targets/ubuntu-26.04/gate-vectors.toml:115`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen suite recorded 8,716 passes and 2 skips. All 54 local failures showed socket permission errors in reader or teacher tests (`gate-logs/T3-suite.log:143`, `tests/test_reader.py:291`, `tests/test_teacher_client.py:163`). |
| T4 Contribution | N/A | The PR description is drafted after Check, so publish must rerun the contribution audit. The separate host documentation checks passed independently (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:21`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Bound the selected target metadata read — every assessment rereads all of `target.toml` without a byte cap or deadline before the allowlist limit applies (`src/nl_shell/gate/allowlist.py:97`, `src/nl_shell/targets.py:158`, `AGENTS.md:89`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether assessment alone meets #198 and confirm #12 owns installed-policy trust, vector reconciliation and any change to §2’s mixed-stdin wording before live use (`brief.md:45`, `src/nl_shell/gate/live.py:17`). |

### Evidence for iteration

- **Mixed stdin (P2)** — With the shipped target, `cat README.md -` reports `explicit stdin operand at the terminal: -`. Appending `-A` leaves only `not allowlisted` and the option denial. The trailing option cannot consume either earlier operand. The same loss occurs with `/dev/stdin`. Both versions stay `mutating`. Cover the combination alongside the separate cases at `tests/test_gate_allowlist.py:264` and `tests/test_gate_allowlist.py:278`, retaining a redirected control.
- **Metadata read (P2)** — I traced the additional read to the selected fixture folder. After loading the 396-byte target I appended a TOML comment, bringing it to 262,543 bytes. The match survived. A malformed final byte then changed the result to `not allowlisted`, confirming the loader processed the tail. The 256 KiB cap at `src/nl_shell/gate/allowlist.py:104` covers only the subsequent allowlist read. Bound revalidation or avoid the extra read while preserving target containment.

### Other checks

- The earlier regressions passed in the rerun. Only the first invocation in `ls -a; ls -a >out` qualified. Both `env -0 <<<x` and `git apply <<<x` reported here-input, as did the loop with either a here-document or a here-string (`tests/test_gate_allowlist.py:196`, `tests/test_gate_allowlist.py:316`, `tests/test_gate_allowlist.py:366`).
- All six documentation checker tests passed, immutability held, and the checks found zero broken links among 94 links and zero index problems across 30 ADRs (`gate-logs/host-docs.log:18`).
- The independent suite run had 8,661 passes, 3 skips and 54 failures. The sandbox denied socket operations in one reader test, 51 teacher client tests and two endpoint tests. I reproduced the reader failure separately at socket creation. The frozen run reported five PTY warnings (`gate-logs/T3-suite.log:139`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 198, iteration 2

I ran the code in scratch copies of `$PDCA_TARGET` with the pinned bashwalker 0.3.0. The fix stands on class, rejection and candidacy. I found one missing-reason defect and two test gaps. None of them lowers a class.

## Findings

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/allowlist.py:172-178`: the here-input reason is lost for a plain command when another redirect comes before `<<<`.
  - `foo 2>&1 <<<x`, `foo 2>/dev/null <<<x`, `foo >o <<<x`, `foo <f <<<x` and `[ x ] <<<y` return no `here-input to non-allowlisted command`. They return only parse and redirect reasons plus `not allowlisted`. With the redirects swapped, `foo <<<x 2>&1` does get the reason. `<<E foo` with a body also lacks it.
  - Real bash accepts this order: `cat 2>&1 <<<x` prints `x`.
  - Cause: the grammar leaves the `<<<` loose, so it reaches `fed_groups` and not `invocation.redirects`. The fallback then requires stdin `unknown`, but these commands have `terminal` stdin or a file redirect.
  - This contradicts "Only a full match is exempt" at `docs/design/specs/policy-gate/v1.md:857`, and no limit is documented. The only unreadable form pinned is the group `{ foo; } <<<x` (`tests/test_gate_allowlist.py:376`).
  - Impact is the explanation only. The `<<<` forms are still `mutating` and rejected, and `<<E foo` is still `mutating`.
  - Suggested fix: when a here-input redirect stands in text the grammar could not read, count it for every command that is not a full match. Otherwise, state the limit and pin it with a test.
- NEEDS-HUMAN [impl] — `tests/test_gate_allowlist.py:531-533`: the mismatched-target test passes for the wrong reason.
  - `replace(FIXTURE, id="other")` is not a loadable target, so `allowlist.load` returns `EMPTY` whatever the guard at `src/nl_shell/gate/__init__.py:193-194` does.
  - I replaced `if same` with `if target`. `tests/test_gate_allowlist.py` and `tests/test_policy_gate.py` still passed (946 tests, with the `fed` mutation below also applied).
  - With that mutant, a valid second target `debian-13` passed with `target_id="ubuntu-26.04"` makes `ls -la` a candidate (`live-session resolution not implemented`). The unmodified code correctly returns `not allowlisted`.
  - The brief names other-target policy as a success criterion. Suggested fix: build a real second target folder with its own `id` and a good allowlist.
- NEEDS-HUMAN [impl] — `src/nl_shell/gate/__init__.py:362`: nothing tests that `fed` is passed to the allowlist step.
  - Passing `fed=False` also survives those 946 tests, but it changes the output. For the clean launcher with `<<<'cat'`, the reason becomes `reads the terminal`, although that `cat` inherits the script feed. The current code correctly says `stdin is not proven to be other than the terminal`.
  - Suggested fix: assert that reason, and the absence of `reads the terminal`, for this input.

## Attempted and not refuted

- **Red→green evidence:** `tests/test_gate_allowlist.py` gives 221 failed and 32 passed without the fix, and 253 passed with it. The brief's anchors fail on the missing reasons, with real `mutating` verdicts. Some other red failures are `TypeError` for the new `target` keyword, so they are not behavior evidence. The tests call the production `gate.classify`. I did not re-run the full suite and rely on `gate-logs/T3-suite.log` for it.
- **Round 1 findings:** `env -0 <<<x`, `git apply <<<x`, the loop form `while read l; do foo; done <<<x`, and `ls -a; ls -a >out` now behave as asked.
- **Raising candidacy:** I tried `PATH` and `LD_PRELOAD` changes through `read`, `printf -v`, `mapfile`, `getopts`, `for`, `select`, `declare` and `${x:=}`, as well as aliases, functions, `hash -p`, `enable -n`, `trap` and `eval`. All of them deny the match.
- **Terminal reads:** `cat <f <&1`, `cat <<<x <&2`, `exec <f; cat`, `cat &` and `/dev/../dev/stdin` are all denied. `cat /dev/tty` and `cat ../../dev/stdin` are candidates. The threat model already leaves terminal reads through other paths to #190, so I do not raise it.
- **Reason text:** control characters, newlines and bidi characters in an offending option are escaped.
- **Policy loading:** removing the size cap, the folder-name check or the containment check makes a test fail.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: model-proposed command text, file names and paths in commands, hostile session state and environment, and selected-target policy contents.

- No finding — Checked allowlist shape matching, terminal and here-input handling, per-command raises and rejections, and missing or malformed policy. The tests cover hostile arguments, redirects, wrappers, and higher classes; the live resolver still returns `mutating` for every candidate.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm that the current base supersedes the parser version in the brief — both legs exercised the base’s pinned bashwalker 0.3.0 and tree-sitter-bash 0.25.1, leaving 0.2.1 untested (`brief.md:17`, `pyproject.toml:20`, `tests/test_bashwalker_pin.py:34`).
- [ ] C3 Change — Confirm no later merged or rejected work supersedes this assessment — the path review covers merged work and closed #227 at `ebac952`, but the supplied history contains only the snapshot of `2ea4d5e` (`brief.md:20`, `brief.md:12`).
- [ ] C5 Causal adequacy — Preserve the explicit stdin warning alongside a later option denial — `cat README.md - -A` loses it for both origins even though the scanner still reports both operands (`src/nl_shell/gate/allowlist.py:148`, `src/nl_shell/gate/allowlist.py:209`, `brief.md:6`).
- [ ] T5 Judgment — Bound the selected target metadata read — every assessment rereads all of `target.toml` without a byte cap or deadline before the allowlist limit applies (`src/nl_shell/gate/allowlist.py:97`, `src/nl_shell/targets.py:158`, `AGENTS.md:89`).
- [ ] Validation — fitness-to-purpose — Decide whether assessment alone meets #198 and confirm #12 owns installed-policy trust, vector reconciliation and any change to §2’s mixed-stdin wording before live use (`brief.md:45`, `src/nl_shell/gate/live.py:17`).
- [ ] `src/nl_shell/gate/allowlist.py:172-178`: the here-input reason is lost for a plain command when another redirect comes before `<<<`.
- [ ] `tests/test_gate_allowlist.py:531-533`: the mismatched-target test passes for the wrong reason.
- [ ] `src/nl_shell/gate/__init__.py:362`: nothing tests that `fed` is passed to the allowlist step.
- [ ] **The prerequisite is not available, so this bundle will stall partway through.** The brief has `Depends on: 204`, and `dependency-state.json` shows `"204": {"exists": true, "state": "PLANNED"}`. The brief itself says "#204 is still open and outside this four-issue run", but it still targets `getwyrd/nl-shell @ main`. It also requires "C4 pytest in the folded … worktree after #204" and "Cite the real #204 argv entry point on the folded base". On `main` there is no argv grammar: `src/nl_shell/gate/rules.py:26-28` is still the stub that returns "not allowlisted" for every command, and nothing under `src/` handles clusters, long `=` options or end-of-options. Do has two bad options. It can wait for a base that does not exist in this run, or it can write its own scanner, which the brief forbids ("not a second scanner"). Either #204 joins the run as a `Stacks on`, or this bundle is parked until #204 merges.
- [ ] **The brief does not say how the gate receives the selected target. That piece is either missing work or an unscoped API change.** `gate.classify(command, *, origin, label)` (`src/nl_shell/gate/__init__.py:147`) takes no target. Production calls it with no target at `src/nl_shell/repl.py:263` and `src/nl_shell/confirm.py:46`. The `Selection` is built only in `src/nl_shell/cli.py:64`. The brief says to "use the existing selection result (`targets.py:260–277`)" and to match "from the selected target". It also says "use the pre-existing public classifier for the red assertions". The brief needs to say which of these it means:
- [ ] **The brief adds a second change: verifying the installed-policy trust boundary.** The Design asks for an installed-policy check that must "cover the selected directory, all consumed files and their ancestors and reject user-writable or escaping paths", and says to "Test the denial cases with controlled filesystem/ownership facts". That is an ownership, ancestor and symlink verifier, which is a separate piece of security code. The issue's success criterion only asks that the file be read "from the package's own `targets/<id>/` folder" and that cwd and environment files be ignored. The brief's own success criterion does not mention the verifier, and Scope lists "deriving execution authority from a checkout" as out of scope. The threat model does give #198 this job (`.oss-scanner/threat_model.md:116-117`: "#12/#198 must verify this boundary … and deny live read-only eligibility if verification fails"), so it may belong here. If it does, it needs its own success-criterion line and red→green cases. If it doesn't, it should be split out or deferred. Right now Do may either skip it or build it without any check.
- [ ] **The brief ignores a requirement in the reviewed data: the conformance debt must be reconciled through a spec/vector amendment.** `targets/ubuntu-26.04/allowlist.toml:225-240` lists vectors 1, 2, 3, 5, 6, 28, 41 and 52, plus the `cd` open question, as deliberate narrowings. It says "#12/#198 must reconcile each difference in a versioned spec/vector amendment before the target's gate-vectors can pass." The brief adds only rows 12, 19 and 20 and never mentions this obligation. For example, spec row 1 (`docs/design/specs/policy-gate/v1.md:265`) still expects `ls -la` to be `read-only`. The brief should either take on the amendment or defer it explicitly to a named issue. As written, the bundle closes #198 and leaves that requirement unaddressed.
- [ ] **The terminal-read rule in the Design goes beyond spec v1 §2 and no amendment is named.** Spec §2 (`policy-gate/v1.md:97-99`) defines a terminal read as "no file operand and no input redirection". The Design adds a "mixed real-file/explicit-stdin case when input is still the terminal" (e.g. `cat f -`), which does have a file operand. That rule comes from the comment at `allowlist.toml:27-32`, not from the spec. It changes the meaning of a §2 rule, while the brief's Impact section claims nothing normative changes. A human should decide whether this belongs in #198 and whether the spec text needs a versioned amendment, given ADR-0027 and spec Versioning.
- [ ] **The here-input part of the success criterion cannot be checked as worded, and the base rule it depends on may not exist yet.** The criterion says "terminal and here-input follow §2 without losing any prior raise or rejection". The issue had a concrete check instead: "`cat <<'E'` and `cat <<<x` do not get the §2 here-doc reason; `foo <<<x` (not allowlisted) still does." On `main` there is no §2 here-doc/here-string rule and no reason string for it. The only here-doc handling is the untrusted-text carve-out at `gate/__init__.py:222-226`. So #198 has to add the base rule ("here-doc feeding a non-allowlisted command ⇒ mutating") as well as the exception, unless #204 adds it, and the brief doesn't say which. The success criterion should name the reason string and the `foo <<<x` positive control.
- [ ] **Vector row 12 adds no falsifiability.** Vectors always run against the shipped allowlist (`tests/test_policy_gate.py:20,239`). `sort` is not shipped; it is deliberately deferred at `allowlist.toml:190-191`. So `sort --compress-program=sh f` is already `mutating` / "not allowlisted" through the stub at `rules.py:28`, and the row passes on the red leg too. The `--compress-program` rejection can only be shown with the fixture in pytest. The brief should say that, so a reviewer doesn't count row 12 as evidence.
- [ ] **The repo target differs from the issue body.** The brief says `getwyrd/nl-shell @ main`. The issue body says "**Repo + branch target:** eduralph/nl-shell @ main", but the issue URL and comments are on `getwyrd/nl-shell`. This is probably a repo transfer and the brief is probably right, but the human should confirm that the branch and remote the brief targets are the ones Do will fork from.
- [ ] C3 Change — Confirm no later merged or rejected work on these paths supersedes #198, especially the #205/#206 overlap — the path review covers `ebac952`, while the supplied history contains only a snapshot of `2ea4d5e` (`brief.md:12`, `brief.md:20`).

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
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve the explicit stdin warning alongside a later option denial — `cat README.md - -A` loses it for both origins even though the scanner still reports both operands (`src/nl_shell/gate/allowlist.py:148`, `src/nl_shell/gate/allowlist.py:209`, `brief.md:6`).; T5 Judgment — Bound the selected target metadata read — every assessment rereads all of `target.toml` without a byte cap or deadline before the allowlist limit applies (`src/nl_shell/gate/allowlist.py:97`, `src/nl_shell/targets.py:158`, `AGENTS.md:89`).; `src/nl_shell/gate/allowlist.py:172-178`: the here-input reason is lost for a plain command when another redirect comes before `<<<`.; `tests/test_gate_allowlist.py:531-533`: the mismatched-target test passes for the wrong reason.; `src/nl_shell/gate/__init__.py:362`: nothing tests that `fed` is passed to the allowlist step.. Deferred, not addressed here: 10 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-29

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
