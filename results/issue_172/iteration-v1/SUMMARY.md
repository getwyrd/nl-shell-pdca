# Result — issue 172 / check-tiocsti-before-bash

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: `Session._spawn` starts bash, waits for its baseline and its prompt, and only then reads `/proc/sys/dev/tty/legacy_tiocsti` (`src/nl_shell/session.py:730` spawns, `:762` checks). On a kernel that allows TIOCSTI, another process can push input into the waiting shell and have it run before the session is marked degraded. [Issue #172](https://github.com/getwyrd/nl-shell/issues/172).
- Success criterion: In `tests/test_session.py`, with `tiocsti_path` pointing at a file holding `1`, and again at a missing file: `Session.start()` returns a degraded session with code `tiocsti` and a reason naming the path; `ptyprocess.PtyProcess.spawn` was never called; `session.pid` is None; `run("echo hello")` raises `SessionDegraded` with code `tiocsti` and writes nothing to a PTY; `interrupt()` returns False, as on any idle session. `restart()` first ends the old bash and then makes the same check before starting a new one: from a healthy session, after the file changes to `1`, the old bash process has exited, nothing is spawned, `pid`, `baseline` and `snapshot` are all None, and `run()` raises `SessionDegraded` with code `tiocsti`; after the file changes back to `0`, the next `restart()` gives a healthy session that runs a command. `close()` on the refused session, called twice, raises nothing, and no pipe or temporary rcfile folder is left behind. After that close, `run()` and `interrupt()` raise plain `SessionError` with "the session is closed", not its subclass `SessionDegraded`.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: The order of session start and restart, and what a session refused this way answers to its callers. In the same patch, state in pty-protocol v1 §4.2 (and `:257-258`) that this check comes before bash is started and that such a session has no process, baseline or snapshot. Make starting bash, "one bash process" and the fresh baseline on restart depend on passing this check where v1 states them without condition (`:33`, `:42-43`, `:431-435`). Add refusal before bash starts to "Degraded mode" in the glossary (`docs/design/architecture/10-quality-risks-glossary.md:71`), which `AGENTS.md` "Docs currency" requires. Update the docstrings that say otherwise (`Session.start` at `src/nl_shell/session.py:667`, `restart` at `:679-681`, `tiocsti_path` in `__init__`). / out of scope: the other start checks, which need a running bash; a setting that root changes after start; `ptrace_scope` (#137); showing the reason or offering a restart in the REPL (#121).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: likely-fix
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (3 of 188 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: unverifiable — security-relevant paths changed without a threat-model update: docs/design/specs/pty-protocol/v1.md src/nl_shell/session
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Issue #172 requires nl-shell to refuse unsafe or unverifiable TIOCSTI settings before Bash starts, including on restart, while preserving recovery and close behavior.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Confirm that #172 resolves the deferral in #154 without duplicating rejected work. `brief.md:20` records the path check for `src/nl_shell/session.py`, including #141 and no closed unmerged PRs. The single synthetic commit cannot independently establish that history. |
| C2 Reproduction (red pre-fix) | PASS | With production stashed, both `1` and a missing file still launched Bash, and restart raised the spawn count from one to two. The same three assertions failed in the full base run (`tests/test_session.py:1384`, `tests/test_session.py:1408`, `gate-logs/C4-verify.log:115–119`). |
| C3 Change | PASS | The PTY contract and glossary now cover refusal without a process, baseline or snapshot. The four changed paths match the lifecycle, tests and docs in scope (`brief.md:15`, `docs/design/specs/pty-protocol/v1.md:419–424`, `docs/design/architecture/10-quality-risks-glossary.md:71`). |
| C4 Verification (red→green) | PASS | Restoring the patch took the five TIOCSTI cases from three failures to five passes. The full session file went from 185/188 on the base to 188/188 in the patched suite (`gate-logs/C4-verify.log:24–26`, `gate-logs/C4-verify.log:118–120`). |
| C5 Causal adequacy | PASS | Refusal precedes rcfile, pipe and PTY creation, eliminating the opportunity for Bash to read input. I observed the old PID gone at the restart setting read (`src/nl_shell/session.py:692–695`, `src/nl_shell/session.py:728–747`). |
| T1 Structure | PASS | A refused session reports the cause and stays idle. After close, both operations report a plain closed-session error. A fresh tracker prevents stale authority on restart (`src/nl_shell/session.py:693`, `src/nl_shell/session.py:705`, `src/nl_shell/session.py:996–1005`, `src/nl_shell/repl.py:248–249`). |
| T2 Shape | NEEDS-HUMAN | Require the threat model to describe refusal before Bash starts. Its “one persistent bash” description omits sessions refused without a process, and the repository requires a same-PR security update (`.oss-scanner/threat_model.md:31`, `docs/design/architecture/02-constraints.md:36`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen run passed 7,800 tests with two skips (`gate-logs/T3-suite.log:130`). Local socket restrictions produced 52 failures and one extra skip locally. The same 52 reader and client tests failed on the base (`tests/test_reader.py:291`, `tests/test_teacher_client.py:161`, `tests/test_teacher_endpoint.py:193`). |
| T4 Contribution | N/A | The PR description is drafted after Check and the required contribution audit runs at publish (`gate-logs/T4-contribution.log:10`). The separate docs rerun passed all six tests, immutability, 94 links and 30 ADRs (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | PASS | The spy delegates to real PTY creation. The tests distinguish refusal from closure, check cleanup and prove recovery by executing a command (`tests/test_session.py:1324–1328`, `tests/test_session.py:1354–1371`, `tests/test_session.py:1406–1428`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether session-level refusal and recovery meet the M0 need while user-facing explanation and restart prompts remain with #121. Users cannot run commands until a later restart passes the check (`brief.md:15`, `docs/design/specs/pty-protocol/v1.md:440–449`). |

### Independent checks

- I stashed only `src/nl_shell/session.py`, kept the new tests and ran `python3 -m pytest -q tests/test_session.py -k tiocsti` before and after restoring the stash. The restored diff matched `patch.diff` byte for byte. I also ran all session tests against the target's archived base with the patched test file.
- The host had ptyprocess 0.7.0, readable `/proc/<pid>/syscall`, `legacy_tiocsti=0` and `ptrace_scope=1` (`brief.md:17`). A real Bash session ran `echo ok`. With a temporary settings file, six consecutive refusals left the original descriptor set intact. Returning the value to `0` let the next restart run `echo back` (`src/nl_shell/session.py:1407–1426`).
- The local suite had 7,747 passes, 52 failures and three skips. The sandbox denied socket operations, including the IPv6 probe (`tests/test_teacher_client.py:595–598`). Rerunning the reader case and both teacher test files produced identical failed test names on both versions. The full-suite PASS relies on the frozen gate for that coverage.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 172

**Result: attempted to refute the evidence, the fix and the verdict; could not.** No NEEDS-HUMAN findings.

**Limit of this review:** I did not re-run any test. My one attempt, `pytest tests/test_session.py -k tiocsti`, was denied by this session's permission rules, and I did not work around that. The statements about red and green below rest on the frozen gate logs; the rest comes from reading the source.

## Evidence

- `tests/test_session.py:1384` and `:1408`: tried to show that the red is accidental. `gate-logs/C4-verify.log` shows exactly the 3 new test cases failing without the fix, at `assert spawns == []` and `assert len(spawns) == 1`. That is the reported defect (bash was started), not an import or setup error. With the fix, 188 of 188 pass. The spy wraps the real `ptyprocess.PtyProcess.spawn`, which production calls at `src/nl_shell/session.py:747`, so this is the production path.
- `tests/test_session.py:1384`: the red leg stops at the first failing assertion, so the log does not show the later ones (`SessionDegraded` rather than `SessionError`, `interrupt()` returning False, the plain "closed" error, the leak checks) going red. By reading, they are not vacuous: without `_refused`, `run()` would raise plain `SessionError` and fail `_refused_with_code`; if `close()` did not reset it, the exact type check in `_assert_closed` would fail. No change needed.

## Fix

- `src/nl_shell/session.py:728`: looked for a way to reach the spawn without the check. `start()` and `restart()` both go through `_spawn`, and the check is its first statement, before the rcfile folder, the pipe and the spawn. `restart()` installs a new tracker first, so an old degrade reason cannot mask the result. A missing or non-ASCII file and an empty value all refuse.
- `src/nl_shell/session.py:997`: looked for a `_refused` flag left stale. `close()` resets it, and `restart()` calls `close()` first. If a refused session is restarted, passes the check and the spawn then raises, it ends closed, not refused.
- `src/nl_shell/session.py:929`: looked for a use of `_proc` while it is None on a refused session. `interrupt()` returns before the write because the phase is DEGRADED, not RUNNING. `run()` raises before it touches the PTY or restarts the reader thread.
- `src/nl_shell/repl.py:249` and `:424`: looked for callers that break on `pid`, `baseline` or `snapshot` being None. Both guard against it, and `src/nl_shell/cli.py:105` only starts and closes the session.

## Verdict and docs

- `docs/design/specs/pty-protocol/v1.md:419`: looked for a contradiction with §3 (the first snapshot is the baseline) or §4.4 (recovery). The new text says a refused session sends no records and has no baseline, and makes recovery depend on the check passing. It matches the code.
- `.oss-scanner/threat_model.md`: T2 is `unverifiable` because this file was not changed. It does not mention TIOCSTI, so the patch leaves no false statement there. The patch adds no input and narrows exposure. I see no required edit; T2 already leaves that decision to sign-off.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: model-proposed command passed to `Session.run`; file contents read through `tiocsti_path` (the production path is a kernel setting).

No finding. Checked that a failed or missing TIOCSTI setting returns before PTY creation (`src/nl_shell/session.py:728-732`), that a proposed command cannot reach a PTY on a refused session (`src/nl_shell/session.py:948-950`), and that restart repeats the check after ending the old process (`src/nl_shell/session.py:692-695`). The patch's tests cover allowed and missing settings, refusal to spawn or write, and restart in both directions.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — Confirm that #172 resolves the deferral in #154 without duplicating rejected work. `brief.md:20` records the path check for `src/nl_shell/session.py`, including #141 and no closed unmerged PRs. The single synthetic commit cannot independently establish that history.
- [ ] T2 Shape — Require the threat model to describe refusal before Bash starts. Its “one persistent bash” description omits sessions refused without a process, and the repository requires a same-PR security update (`.oss-scanner/threat_model.md:31`, `docs/design/architecture/02-constraints.md:36`, `gate-logs/T2-threat-model.log:10`).
- [ ] Validation — fitness-to-purpose — Decide whether session-level refusal and recovery meet the M0 need while user-facing explanation and restart prompts remain with #121. Users cannot run commands until a later restart passes the check (`brief.md:15`, `docs/design/specs/pty-protocol/v1.md:440–449`).
- [ ] T2 security-relevant change also updates the threat model unverifiable — security-relevant paths changed without a threat-model update: docs/design/specs/pty-protocol/v1.md src/nl_shell/session
- [ ] The restart test in `brief.md:7` can pass with the old bash still alive. Checking “first” and returning before `close()` and tracker replacement (`src/nl_shell/session.py:682-685`) could degrade the old tracker without spawning anything. Require teardown before the check for a replacement shell. At refusal, verify the old child has exited, `pid`, `baseline` and `snapshot` are all `None`, and `run()` refuses with `tiocsti` before testing recovery.
- [ ] `brief.md:27` preserves the closed-session error, but line 7 stops at calling `close()` twice. Closing retains the degraded tracker (`src/nl_shell/session.py:690-706`), so moving the degraded check ahead of the closed check at lines 934–936 could pass while breaking that promise. Test `run()` after explicit close for the exact closed error. `SessionDegraded` itself subclasses `SessionError` (line 414).
- [ ] The new processless state also changes `interrupt()`, omitted from the caller contract in `brief.md:15,27`. A degraded session with a process returns `False` when idle, but a missing process raises “the session is closed” (`src/nl_shell/session.py:908-917`). Specify and test the idle result on an open refused session separately from explicit close.
- [ ] The edits listed in `brief.md:15,30` leave conflicting startup and recovery requirements. `docs/design/specs/pty-protocol/v1.md:33,42-43,431-435` defines a session as one bash, mandates starting it and promises a fresh baseline on restart. Qualify those statements and the same promise in `src/nl_shell/session.py:679-681` on passing the TIOCSTI check.
- [ ] `brief.md:15` omits the architecture update required alongside a PTY spec change by `AGENTS.md:69-71`. Include `docs/design/architecture/10-quality-risks-glossary.md:71`, whose degraded-mode entry covers channel and hook failures but misses refusal before either exists.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — T2 Shape — Require the threat model to describe refusal before Bash starts. Its “one persistent bash” description omits sessions refused without a process, and the repository requires a same-PR security update (`.oss-scanner/threat_model.md:31`, `docs/design/architecture/02-constraints.md:36`, `gate-logs/T2-threat-model.log:10`).. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
