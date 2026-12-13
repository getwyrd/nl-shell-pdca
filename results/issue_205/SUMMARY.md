# Result — issue 205 / gate-read-command-text

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: [Issue #205](https://github.com/getwyrd/nl-shell/issues/205). The command-table engine from #204 applies its unreadable-code fallback to text it could classify. It also lacks a single budget for the outer walk and any nested analysis. On the saved base, `rules.py:374-380` applies the fallback, while `parse.py:212-217` calls bashwalker's `walk()` with its own limit per call.
- Success criterion: GitHub issues #284 and #285 are filed as children of #205, with planned bundles for both. The #284 brief depends on #204, and the #285 brief depends on #284. The children carry the production success criteria and their own C4 regressions.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Immediate text execution in the gate pipeline, text-effect rules, and the reviewed target rows. Cover literal Bash text, literal shell stdin where the row declares it, conservative treatment of unsupported grammars and opaque sources, severity increases from trustworthy partial evidence, the reviewed `env -S` and arithmetic/name grammars, runtime command words, and whole-classification work accounting. Update the policy-gate spec, threat model, vectors, and relevant tests for those behaviors. Out of scope are stored code and the additional protected-variable name handling assigned to #206, #204's table format and inventory work, walker coverage for constructs outside the reviewed command rules, and the upstream API and dependency pin changes themselves.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: split
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — N/A — close disposition (no patch to verify)
- C3 Change: none — patch.diff
- C4 Verification (red→green): none — N/A — close disposition (no patch to verify)
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — N/A — close disposition (no patch to verify)
- T2 Shape: none — N/A — close disposition (no patch to verify)
- T3 Runtime: none — N/A — close disposition (no patch to verify)
- T4 Contribution: none — N/A — close disposition (no patch to verify)
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

# Advisory review — SKIPPED (close disposition)

The reviewer leaf was skipped: this bundle's Plan concluded a close / no-fix disposition (split), so there is no patch to review.

- NEEDS-HUMAN — Confirm the close disposition 'split' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.


## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Confirm the close disposition 'split' (no patch was built). Override to a fix path (iterate-to-Do) if the close is wrong.
- [x] C3 Change — Decide whether to keep the `docs/design/specs/policy-gate/v1.md` sentence "The §7 live lookup and §8 path check run in their own steps". On this base both are stubs (`src/nl_shell/gate/live.py:15-19`, `src/nl_shell/gate/sensitive.py:12-13`), and the brief forbids claiming full gate readiness. The rest of the diff (`text.py`, `commands.toml` rows for `eval`/`let`/`fc`/`watch`/`bash -s`, appended vectors) is within the declared scope.
- [x] **Low.**
- [x] external dependency: privileged-ubuntu-26.04-reference — the sandbox sets NoNewPrivs and lacks the audit and setuid access required by the existing live command-usage audit, which fails identically on the base and patch. The full-suite gate cannot be verified green here.
- [x] external dependency: local-socket-listeners — network isolation rejects the local TCP and Unix sockets required by the existing reader and teacher integration tests, so the full-suite gate cannot verify those paths here.
- [x] **The brief treats the security bypass as a precision fix.** The maintainer's triage gives the defect as a bypass: "`sev:major`: without reading text, `bash -c 'sudo -i'` and run-time command words (`sh -c '$0 -i' sudo`) are not rejected, so a safety check can be bypassed" (notes.json, eduralph comment). The brief's Motivation is only that the fallback "cannot distinguish known harmless literal text from text that should inherit a stronger static verdict". Its Impact line makes "readable text versus the unknown-text floor" the "approved discriminator". Its Repro (brief:16) uses the benign `bash -c 'true'` instead of the thread's repro `bash -c "sudo -i"` / `sh -c "$0 -i" sudo` (expected: non-rejected). The thread expects the benign/floor case to possibly stay green on revert: "every group goes red except the decision-B-floor cases and the floor function, which may pass". So the brief's repro is the case least able to show red. Use the thread's rejection cases as the repro and the red anchor.
- [x] **The success criterion cannot be checked as written, and the thread's regression set is gone.** Brief:6 says "readable nested text preserves each applicable direct verdict … unreadable effects keep Decision B". It names no cases, classes or reasons. The thread gives a concrete list per group:
- [x] **The invariant cites a guarantee no gate checks.** Brief:8 cites `.oss-scanner/threat_model.md:123–135`. On main those lines say "Wrappers, aliases, functions and session hooks don't hide a privileged step" (:129–130) and "The gate rejects `sudo -S`, `-p`, `-A`, overrides of `SUDO_PROMPT` and `SUDO_ASKPASS`" (:134–135). No criterion line asserts `rejected=True` for a wrapped sudo or SUDO_PROMPT form. The brief also lets Do revise the threat-model text ("truthful spec/threat-model coverage", brief:13). That claim could change with nothing testing it.
- [x] **The budget design depends on a library version main doesn't use, and leaves a second change open.** Main pins `bashwalker==0.1.5` (`pyproject.toml:20`). `parse.shell_layer(source)` takes no budget (`src/nl_shell/gate/parse.py:212–229`), and nothing in `src/` mentions `max_work`/`MAX_WORK` (the only hit is the docstring at `__init__.py:18`). The brief's claim that "Bashwalker 0.2.0 exposes a per-call `Limits.max_work` but does not return the number of visits" (brief:33) cannot be checked against the target. The 0.2.0 pin comes only through #280. #280 is named in the Ordering note but not in `Depends on`, and dependency-state.json tracks only #204. The brief also says that if exact charging is needed, "a supported accounting seam is needed before implementing that variant". That is an unscoped upstream/library change with no owner. Either declare #280 (and the conditional seam) as a dependency, or commit to the reservation design and drop the conditional.
- [x] **The scope holds several fixes and leaves files unbounded.** brief:13 bundles:
- [x] **The repro and criterion rest on #204, which is not yet built.** dependency-state.json shows #204 `PLANNED`, not merged. On main, the policy-gate spec has no decision B at all: grep for `Decision B|cannot read|4.1` in `docs/design/specs/policy-gate/v1.md` matches only line 2. `rules.classify` is still the "not allowlisted" stub (`__init__.py:12–13`). So the "#204 unreadable-effect floor", the "real #204 command/effect entry point" (brief:19) and the B/B′ wording are not in the target source. The Depends-on is declared correctly, but no citation the brief asks for can be grounded until #204 lands. The bundle should not move past Plan until #204 (and #280) are merged.
- [x] **A tracker requirement is departed from without being flagged.** The issue says the nine-deep case "classifies in under one second". The thread marks dropping this as a "Departure from the tracker, for the human to accept at sign-off". The brief only half-mentions this in Open questions (brief:46). The thread also fixes the floor for that case: "never below `mutating`". The brief says only "the expected floor". Put the concrete floor class in the criterion.
- [x] (minor) The repo target `getwyrd/nl-shell @ main` (brief:9) matches the issue URL. The issue body still says `eduralph/nl-shell @ main`, so confirm the fork/upstream choice at sign-off.
- [x] T5 Judgment — Decide whether the nested-walk ceiling (`_TEXT_WORK = 256`, `src/nl_shell/gate/__init__.py:44`; allowance 2×4096, `:49`) is acceptable. A single ordinary ~910-byte readable `bash -c` pipeline script, or 17 sibling `bash -c` calls, are now *refused* (Decision C, even when typed). The base gave a confirmable Decision B. The alternative is to fall back to B when a single text exceeds its nested ceiling and keep C only for aggregate exhaustion. Fail-closed, but it changes what users can run.
- [x] **Scope of "same policy as direct input" for a child process.** The two findings above show where literal parity with direct input is the wrong standard. Trap handlers and startup-environment code are deferred in the session but run immediately in a child `bash -c`. The brief scopes stored code to #206. A human should decide whether this slice owns trap/startup-env effects of a child shell, or whether they should stay Decision B here until #206 lands. The base was conservative on all of them, so deferring would mean accepting a regression in this PR.
- [x] **Toolchain unavailable; the gate verdicts above are unconfirmed.** This sandbox has neither `bashwalker==0.2.0` nor `tree_sitter`, so I could not call `nl_shell.gate.classify` on the three example inputs. The bash and env behaviour is confirmed; the classifications come from reading `rules.py`/`text.py`/`__init__.py`. Run each example input through `gate.classify(…, "proposal")` on the patched tree to confirm before triage.
- [x] external dependency: ubuntu-live-option-audit — The sandbox denies the Ubuntu 26.04 live option inventory audit, so the unfiltered C4 and T3 gates cannot be green here. `tests/test_gate_commands.py:725–824` reports the same nine sudo, CIFS and audit-interface failures on the recorded base and the patched tree. Run the unfiltered gates on the real Ubuntu target with working audit and setuid support.
- [x] external dependency: local-socket-tests — Unfiltered T3 recorded 2,144 passed, 2 skipped and 53 failed. Apart from the live option audit, failures were in the reader and teacher tests that need loopback TCP or Unix sockets (`tests/test_reader.py:287–292`, `tests/test_teacher_client.py:219–250`, `tests/test_teacher_endpoint.py:526,605`). The representative TCP creation and Unix socket option tests failed with the same `PermissionError` on the recorded base. The full suite needs a runner that can use those local sockets.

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
- By / date: Eduard Ralph / 2026-12-11

## 10. Act candidates (hints for the next Act review)
- (empty is the common case)
- issue_205 → #206: `trap` handlers and `BASH_ENV`/startup-env code are deferred in the session but run immediately in a child `bash -c`; neither #284 nor #285 covers this — #206 (stored code) should own the child-shell case too.
