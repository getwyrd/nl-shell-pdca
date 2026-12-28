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
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/pty-protocol/v1.md src/nl_shell/session.
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Issue #172 requires nl-shell to refuse Bash before startup or restart when it cannot confirm that TIOCSTI is off, while preserving recovery and close behavior.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Zero launches on refusal is observable even if Bash would immediately exit. The brief also distinguishes an open refusal from a closed session (`brief.md:7`, `docs/design/specs/pty-protocol/v1.md:419–424`). |
| C2 Reproduction (red pre-fix) | PASS | With only production code stashed, I observed one unwanted launch for both enabled and missing settings and a second launch on restart (`tests/test_session.py:1384`, `tests/test_session.py:1408`, `gate-logs/C4-verify.log:115–119`). |
| C3 Change | PASS | The five changed files match the agreed lifecycle, tests and documentation scope, including the carried-forward threat model correction (`brief.md:15`, `brief.md:45`, `.oss-scanner/threat_model.md:35–38`). |
| C4 Verification (red→green) | PASS | Restoring the fix turned 3 failures and 2 passes into 5 passes locally. The frozen run shows those same three failures before the fix and 188 passes after it (`gate-logs/C4-verify.log:24–26`, `gate-logs/C4-verify.log:115–120`). |
| C5 Causal adequacy | PASS | No waiting Bash can receive input on refusal. I confirmed the old PID was gone when restart read the setting. Both paths stop before PTY creation on failure (`src/nl_shell/session.py:682`, `src/nl_shell/session.py:692–695`, `src/nl_shell/session.py:728–747`). |
| T1 Structure | PASS | A refused session retains its reason without granting execution authority. Even after two closes, callers get the ordinary closed-session errors for both calls (`src/nl_shell/repl.py:246–250`, `src/nl_shell/session.py:996–1005`, `tests/test_session.py:1365–1371`). |
| T2 Shape | PASS | The threat model now covers failure before launch and the limit on detecting later changes, consistent with the protocol and glossary (`.oss-scanner/threat_model.md:173–178`, `docs/design/specs/pty-protocol/v1.md:443–449`, `docs/design/architecture/10-quality-risks-glossary.md:71`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | All 188 session tests passed locally. Local full-suite collection lacked `bashwalker` (`pyproject.toml:20`). The frozen full run reports 7,800 passed, 2 skipped and 5 warnings (`gate-logs/T3-suite.log:120–131`). |
| T4 Contribution | N/A | The PR description is drafted after Check, so the mandatory contribution audit runs at publish (`gate-logs/T4-contribution.log:10`). The separate docs checks passed on rerun (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the recorded prior-art disposition still applies upstream — the plan cites #141 and the #154 deferral for `src/nl_shell/session.py`, but path history here contains only a synthetic base with no PR refs to corroborate merged or rejected work (`brief.md:20`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether refusing all commands until a safe restart meets the intended experience on hosts with a missing or unreadable setting — the REPL explanation and restart offer are scoped to #121 (`brief.md:15`, `docs/design/specs/pty-protocol/v1.md:440–445`). |

**Runtime evidence**

I used real Bash and ptyprocess 0.7.0. The host reported `legacy_tiocsti=0` and `ptrace_scope=1`, and the child’s `/proc/<pid>/syscall` was readable. Temporary settings exercised the unsafe and missing cases without changing the kernel. These tests reached the unwanted spawn on the old code (`tests/test_session.py:1324–1328`). I also observed refusal for empty, malformed and unreadable inputs followed by successful command execution after restoring the safe path (`src/nl_shell/session.py:1410–1426`).

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 172, check-tiocsti-before-bash

**Result: attempted to refute the evidence, the fix and the verdict; could not.** There is no NEEDS-HUMAN finding. One non-blocking wording note is at the end.

## Evidence

- **The red→green proof holds.** I re-ran the five `tiocsti` tests on scratch copies: 5 pass with the fix, and on the pre-fix source the same 3 fail as in `gate-logs/C4-verify.log`. They fail on the spawn count (`tests/test_session.py:1384`, `:1408`), which is the reported defect, not an import or fixture error. The spy wraps the real `ptyprocess.PtyProcess.spawn`, so the tests run the production path.
- **The tests can fail for the new state too.** Three mutations of `src/nl_shell/session.py` each made the new tests fail: not clearing `_refused` in `close()` (`:705`), dropping `_refused` from the closed test (`:997`), and replacing `_refused` there with `_tracker.degraded`.
- **Not re-run:** the full suite and the rest of `tests/test_session.py`. Reading the live `/proc/sys/dev/tty/legacy_tiocsti` was denied here, so I ran only tests that use a fake file. For the rest I rely on `gate-logs/C4-verify.log` (188 passed) and `gate-logs/T3-suite.log` (7800 passed, 2 skipped).

## Fix

- **Setting values** (`src/nl_shell/session.py:1407`): `1`, an empty file, a non-ASCII byte, `0 1` and `00` all give a degraded session with code `tiocsti` and no pid or baseline. `0\n` starts bash.
- **State changes** (`src/nl_shell/session.py:688`, `:725`): I tried refused → restart refused → restart healthy → close → restart refused → close twice. Each step gave the expected answer: `SessionDegraded` while refused, plain `SessionError` once closed, and a working command after the healthy restart. No reader thread was left.
- **Calls on a session without a process:** `run()` stops at `_raise_if_degraded` before it touches `_proc` (`src/nl_shell/session.py:950`). `interrupt()` returns False because the phase is not RUNNING (`:930`). `take_background_output()` returns `b""`.
- **Callers:** a refused session has no snapshot, so the REPL gives it no execution authority (`src/nl_shell/repl.py:248`) and the agent loop's `live()` is false (`src/nl_shell/repl.py:424`). `src/nl_shell/cli.py:105` closes the session in a `finally`, which is safe here.

## Verdict

- **The round 1 finding is addressed.** `.oss-scanner/threat_model.md:35` and `:173` now describe the refusal before bash starts, a session without a process, and the limit that a later change by root is not seen until a restart. The T2 gate checks only that the file was touched, so I compared the text with the code; they agree.
- **Note, wording only (P3, no rebuild needed):** `docs/design/specs/pty-protocol/v1.md:444` says that after a failed check "nothing below applies until a later restart passes it". Read literally, this also switches off item 5 (`:450`), the `session_restart` log record, for a refused restart. The intent seems to be only the cwd restore and the "not restored" line in item 4. No code is affected today, because that record lands with #121; the wording can be settled there.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs touched: model-proposed command text (steerable by untrusted content) and prior shell state from `~/.bashrc` or earlier commands.

No findings. These inputs reach `Session.run()` and the restart path. Checked the pre-spawn TIOCSTI refusal, the degraded and closed guards before PTY writes, and restart after a refused start (`src/nl_shell/session.py:688`, `src/nl_shell/session.py:725`, `src/nl_shell/session.py:948`, `src/nl_shell/session.py:996`). The new tests cover an allowed or missing setting, no bash spawn, command refusal, close, and restart recovery; C4 reports red before the fix and green after it.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Confirm the recorded prior-art disposition still applies upstream — the plan cites #141 and the #154 deferral for `src/nl_shell/session.py`, but path history here contains only a synthetic base with no PR refs to corroborate merged or rejected work (`brief.md:20`).
- [x] Validation — fitness-to-purpose — Decide whether refusing all commands until a safe restart meets the intended experience on hosts with a missing or unreadable setting — the REPL explanation and restart offer are scoped to #121 (`brief.md:15`, `docs/design/specs/pty-protocol/v1.md:440–445`).
- [x] The restart test in `brief.md:7` can pass with the old bash still alive. Checking “first” and returning before `close()` and tracker replacement (`src/nl_shell/session.py:682-685`) could degrade the old tracker without spawning anything. Require teardown before the check for a replacement shell. At refusal, verify the old child has exited, `pid`, `baseline` and `snapshot` are all `None`, and `run()` refuses with `tiocsti` before testing recovery.
- [x] `brief.md:27` preserves the closed-session error, but line 7 stops at calling `close()` twice. Closing retains the degraded tracker (`src/nl_shell/session.py:690-706`), so moving the degraded check ahead of the closed check at lines 934–936 could pass while breaking that promise. Test `run()` after explicit close for the exact closed error. `SessionDegraded` itself subclasses `SessionError` (line 414).
- [x] The new processless state also changes `interrupt()`, omitted from the caller contract in `brief.md:15,27`. A degraded session with a process returns `False` when idle, but a missing process raises “the session is closed” (`src/nl_shell/session.py:908-917`). Specify and test the idle result on an open refused session separately from explicit close.
- [x] The edits listed in `brief.md:15,30` leave conflicting startup and recovery requirements. `docs/design/specs/pty-protocol/v1.md:33,42-43,431-435` defines a session as one bash, mandates starting it and promises a fresh baseline on restart. Qualify those statements and the same promise in `src/nl_shell/session.py:679-681` on passing the TIOCSTI check.
- [x] `brief.md:15` omits the architecture update required alongside a PTY spec change by `AGENTS.md:69-71`. Include `docs/design/architecture/10-quality-risks-glossary.md:71`, whose degraded-mode entry covers channel and hook failures but misses refusal before either exists.
- [x] C1 Spec — Confirm that #172 resolves the deferral in #154 without duplicating rejected work. `brief.md:20` records the path check for `src/nl_shell/session.py`, including #141 and no closed unmerged PRs. The single synthetic commit cannot independently establish that history.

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
- By / date: Eduard Ralph / 2026-12-28

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- #121 (show the refusal reason, offer a restart) should land before command execution is enabled in the shipped CLI.
