Bash was unavailable in this run (sandbox failed to start: `apply-seccomp: write /proc/self/setgroups ... Permission denied`); review done with Read/Grep/Glob only.

# Plan review — issue 119 / model-unavailable-recovery

- NEEDS-HUMAN — **Both declared prerequisites are missing, so this bundle cannot reach green as briefed.** Brief: `Depends on: 78, 48`, and the Ordering note says "Neither prereq is in this batch". `dependency-state.json` confirms it: `"78": {"exists": false, "state": null}` and `"48": {"exists": false, ...}`. The success criterion needs a typed command to run "through the real gate and session" and be kept out of the PTY when rejected. On main that path is still a stub: `src/nl_shell/repl.py:148-149` and `:151-155` return `COMMAND_NOT_YET`. The CPU-restart clause needs #48's installed service, and no code for it exists anywhere in the target (no `health`, `cpu_fallback`, `systemctl` or `nl-shell-model.service` in `src/`). The brief's Open questions section admits that "The full acceptance criterion waits on #78 and #48". Do will either stall or be pushed into the "fake 'typed command ran' line" the brief itself forbids. The human has to choose: park the bundle until #78 and #48 land, or approve the smaller slice the brief mentions.

- NEEDS-HUMAN — **The red baseline cannot be built.** Falsifiability says the red state is "the reverted production tree after #78 and #48". That tree does not exist (see above), so Check cannot run the red→green demonstration. Only a red check against `262c116`/main is possible today, and that check cannot exercise the typed-command or service-control clauses.

- NEEDS-HUMAN — **Hidden second change: opt-in CPU fallback and service restart.** The tracker's "Done when" covers only these: prompt returns within the timeout, typed commands run through the gate, `:status` shows unavailable, and the REPL says when the model is back. It does not mention `cpu_fallback` (notes.json body, "**Done when:**" line). The brief adds "one opt-in CPU restart request and notice for the managed local service" to the criterion. That is a separate feature:
  - It needs a new config key. `src/nl_shell/config.py` parses only `[model] timeout_s` and the teacher keys (config.py:76-81), with no `cpu_fallback`.
  - It needs a service-control boundary.
  - It needs ADR-0019 backend selection.
  - It depends on #48's installer.

  Splitting it into its own bundle stacked on #48 would separate the availability-state work (mostly doable on main now) from the restart work.

- NEEDS-HUMAN — **Smaller scope add-ons widen the review surface.** Besides the fallback, the scope also covers:
  - threat-model additions ("Add the threat-model coverage for endpoint ownership and gated operation during an outage"; the cited `.oss-scanner/threat_model.md:200-202` today only states the 0600-socket fact);
  - rewriting the interim outage texts and their pinned tests (`repl.py:40-44`, `tests/test_teacher_client.py:773+`);
  - shared-file conflicts with #18, #13 and #191.

  Each one is justified, but together they are not one logical fix.

- NEEDS-HUMAN — **Recovery detection is undefined for the only endpoint that works on main.** The issue and ADR define unavailability via "a failed health check (`llama-server`'s `/health`)" (ADR-0018:52-53). The brief says "Do not require a dev teacher to implement llama-server's local health endpoint", and the criterion requires that recovery is announced "without requiring a second model request". Without #48, the only reachable backend is the dev teacher over TCP or a socket double (`cli.py:83-106`). The brief does not say how background recovery is detected when there is no `/health`: a probe completion, a TCP connect, or "never announce recovery". That leaves Do to decide something the brief should have decided, and lets a reviewer accept any of those choices.

- NEEDS-HUMAN — **Parts of the criterion are not falsifiable as written.**
  - "Configured request deadline plus small bounded test overhead" gives no number. Name the overhead bound, e.g. `timeout_s + 1.0 s` measured with `time.monotonic()`, so the deadline clause can actually fail.
  - "A faithful local service double" does not say which endpoints the double must implement: `/health` status codes, and the mid-body stall and disconnect. Spell those out, or Check cannot tell a faithful double from a convenient one.

- NEEDS-HUMAN — (confirming, not a fault) The documentation half of the issue is already on main: ADR-0018 point 7 is at `docs/design/adr/0018-model-serving-and-wire-format.md:51-58`, and Q9 is at `docs/design/architecture/10-quality-risks-glossary.md:30`. The brief's exclusion of ADR/Q9 edits is therefore correct. Any doc diff to those files in the patch should be read as scope creep.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
