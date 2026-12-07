# Design proposal — issue 119 / model-unavailable-recovery

- **Slug:** model-unavailable-recovery
- **Kind:** enhancement (design proposal)
- **Goal:** Keep the gated shell usable when the model service stalls or goes down, tell the user why, and report asynchronous recovery.
- **Success criterion:** In `tests/test_model_availability.py`, a scripted REPL using a private local model socket returns to its next input read within `timeout_s + 1.0 s` of submitting a stalled, disconnected, or unhealthy request, measured with `time.monotonic()`. It reports `model unavailable` with a safely rendered reason and reports unavailable in `:status`. While health still fails, a benign typed command reaches real Bash through the real gate and session, and a gate-rejected one never reaches the PTY. After local health first returns 200, the REPL announces recovery once without a second completion request, reports available and accepts a subsequent proposal. In separate cases the same outage requests no restart by default and exactly one CPU restart and notice for an opted-in managed local service. A dev teacher is never restarted or probed using the local health contract.
- **Falsifiability:** Run unmarked in the C4 venv on the #78 and #48 base, using real Bash on an isolated PTY and a disposable Unix-socket HTTP peer with the normal chat-completions route. The peer sends partial response bytes and stalls behind an event, closes an incomplete response in a separate case, and serves `GET /health` with 503 while unavailable and 200 with `{"status":"ok"}` when released. Hold the unhealthy state until after the typed turn and check the completion-request count before the next proposal. Record the CPU operation at the managed service boundary, not by running a real service. Use the existing REPL read/output seam and assert missing status/notices on C4 RED rather than importing a new API at collection. Current main can exercise the transport deadline but cannot establish full red→green: it has neither the typed execution route nor the managed service boundary.
- **Invariant to restore:** Model availability must not control whether a typed command reaches normal gate/confirm/session handling. Requests and health work are bounded; recovery never blocks prompt input or bypasses a gate and never manages an endpoint the process does not own. Sources: `docs/design/adr/0018-model-serving-and-wire-format.md:32-36,45-58`, `docs/design/adr/0020-configuration-and-file-locations.md:32-44` and architecture Q9.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Milestone / ADRs:** M0 — REPL prototype. ADR-0018 decision 7, ADR-0019, ADR-0020.
- **Depends on:** 78, 48
- **Conflicts with:** 18, 13, 191
- **Ordering note:** #77 shipped the transport and request timeout. #78 is open and owns real typed gate-to-PTY execution. #48 is open and is the installer prerequisite named by ADR-0018 for the managed local service. Neither is in this batch or on the target base. #18 overlaps on REPL integration. #18, #13 and #191 overlap on the threat model.
- **Repro instruction:** At `262c116`, drive a scripted REPL against the existing stalled-server peer and then ask `:status`. The client times out, but the reply is one-off and status only advertises static backend information. Main's typed branch still returns the placeholder, independently of outage.
- **Scope:** Model availability during and after a local outage, reporting and recovery, and ADR-0018's opt-in CPU fallback for an already provisioned local service. Preserve typed execution and confirmation and the local/development endpoint distinction. Include only wording and assertion updates needed to replace interim outage messages, and threat-model coverage limited to the changed outage and service-control boundary. Out of scope: the turn pipeline, installer, backend selection algorithm, model assets, GPU detection, a remote health protocol, and redundant ADR-0018 or architecture Q9 edits.
- **Difficulty:** high
- **External dependencies:** `ptyprocess`, `proc-syscall`, `tiocsti-off`, `ptrace-scope` for the real Bash proof. Tests need localhost/Unix-socket capability and a private in-process fixture. Production opt-in fallback uses #48's provisioned user service with a CPU backend, not a live system dependency of C4.
- **Test file:** tests/test_model_availability.py
- **Citations expected:** Mirror the status provider seam in `src/nl_shell/repl.py:90-108,144-173` and `src/nl_shell/cli.py:83-106,114-115`; reuse the single transport deadline in `src/nl_shell/teacher_client.py:359-375,479-490,498-553` and the socket fixture pattern in `tests/test_teacher_client.py:148-177,436-440`. Verify and cite the typed route on the #78 base and service lifecycle boundary on the #48 base before dispatch. Preserve the safe-rendering assertion near `tests/test_teacher_client.py:785-793` and the endpoint boundary at `.oss-scanner/threat_model.md:200-202`.
- **Prior-art check (triage cycles):** Merged path history through `262c116`: `63b7954` defines ADR-0018 point 7 and Q9, `b82d016`/`e523109` implement bounded I/O, and `5f97ee4` connects the client and selects the endpoint. No stateful recovery or installed managed CPU service on this base. Rechecked the GitHub all-state PR file list: the only unmerged PR, closed #227, changes only `.github/workflows/require-linked-issue.yml`.
- **Disposition hint:** new-feature

## Motivation

A deadline already prevents a stuck transport from waiting indefinitely. A per-request error alone cannot tell the user when it is worth retrying or guarantee that the rest of the shell remains usable.

## Design

Retain the existing ten-second default and one total request deadline. Timeouts, connection failures and failed local health checks produce a model-unavailable state with a safe reason. A malformed proposal from a reachable server is not evidence of a transport outage. Show live availability in `:status`. Background recovery is bounded by the REPL lifecycle, with one notice per outage and no work left accessing a closed REPL. The local service must pass its [llama-server health check](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md#api-endpoints) before announcing recovery. A dev teacher uses the existing completion protocol only: transport failure is reported, and a later successful completion is evidence of recovery. TCP connectability alone is not model readiness.

When `model.cpu_fallback` is enabled, only the managed local service can be restarted with the CPU backend. Report the fallback separately from health recovery, and keep typed commands usable even if service control fails. The acceptance test records the action at the actual service-control boundary; do not make a test-only notifier or stub out the gate to obtain green.

## Alternatives considered

Retrying synchronously delays input for every retry. A background retry without state leaves `:status` misleading. Restarting a development teacher would cross an endpoint ownership boundary and is not part of this design.

## Impact & compatibility

Default model timeout, endpoint opt-in and typed-command safety are unchanged. The new status and bounded notices replace interim outage wording; update affected assertions without removing their safe-rendering checks. Add the threat-model coverage for endpoint ownership and gated operation during an outage.

## Open questions

**Plan block — do not dispatch.** The full proof awaits #78 and #48 on the real build and C4 base. The issue's quoted ADR includes CPU fallback, although its shorter Done-when test does not. Keep that requirement visible unless the human approves separating it. A narrower local outage slice without fallback would still need #78. A transport-only test or a fabricated successful typed turn cannot satisfy the current criterion.

## STOP discipline

Draft only until human Check sign-off.

Plan-review response: Kept the tracked outcome, specified the timing, service double and dev-teacher boundary, and marked the missing producers as a Plan block.
