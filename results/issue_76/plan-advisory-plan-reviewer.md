Bash was unavailable in this run (sandbox failed to start: `apply-seccomp: write /proc/self/setgroups ... Permission denied`); review done with Read/Grep/Glob only.

# Plan review — issue #76 / bounded-confirmed-agent-loop

Citations checked against the target and all of them resolve: `repl.py:205–216`, `242–322`, `261–274`, `330–361`; `input_modes.py:30–64`, `:100`, `:137–165`; `backend.py:27–40`; `proposal.py:96–148`; `cli.py:100–120`; `tests/test_turn_pipeline.py:52–119`. The root-cause framing also checks out: `@@` returns `AGENT_RESERVED` through `input_modes.reply` (`input_modes.py:100,137–140`), and `repl.py:216` falls through to that path. The faults below are about the cleanup contract, the criterion and the scope.

- NEEDS-HUMAN — **The "protected, session-owned" invalidation boundary does not exist in the target, so the brief has to invent a new security interface without describing it.** Design says to "request the fixed `sudo -k` housekeeping operation once through the protected, session-owned boundary". The target has no such capability:
  - Grep for `sudo -k|invalidat|keep_credentials` over `src/nl_shell/` returns nothing.
  - `Session` exposes only `run`/`interrupt`/`close` (`session.py:690,908,920`).
  - `Authority`/`Authorization` carry only `assessment` and `terminal` (`repl.py:80–95`).
  - The `Recorder` fake (`tests/test_turn_pipeline.py:52–81`) has no invalidation hook either.

  Do therefore has to choose the shape on its own: a new `Session` method, a new `Repl` kwarg (the Falsifiability line hints at "arguments absent on main"), or an `Authorization` field. It also has to decide whether that path skips the gate and confirm. That is the security-relevant second change in this bundle, and nobody reviews it at plan time. The brief should name the interface (owner, signature, whether it uses `session.run` with a fixed literal, and how it is logged) before Do starts.

- NEEDS-HUMAN — **The success criterion contradicts ADR-0015 point 6 on `keep_credentials`.** The criterion says "each started loop requests one fixed credential invalidation bound to that session on every exit". ADR-0015 says nl-shell runs `sudo -k` "when an `@@` loop ends. The user MAY keep the cache open with `sudo.keep_credentials = true`" (`sources/design/adr/0015-sudo-handling-v2.md:62–66`; also `06-runtime-view.md:47–50`). The brief cites exactly these lines as its invariant and then defers the policy ("Keep `sudo.keep_credentials` policy … with the sudo implementation"). As written, the test will require an unconditional invalidation, and the sudo work will later have to break that. Either the criterion says "unless keep_credentials" (and the stub covers that case), or the brief states openly that it departs from the ADR.

- NEEDS-HUMAN — **The brief uses three different conditions for when invalidation fires, so the trace assertion has no fixed target.**
  - Criterion: "each started loop".
  - Design: "for an active loop on an authorized session".
  - Falsifiability: an invalidation is expected after "unavailable or stale authority".

  It is unclear whether a loop that hits stale or missing authority on step 1 has "started" and must invalidate. It is also unclear whether an `@@` goal with no session (the shipped CLI path, `cli.py:101–104`) must request nothing. ADR-0015 also calls `sudo -k` a "visible, logged housekeeping command" (`0015:63–64`), but the brief asserts no visible or logged output. One rule (started = first candidate assessed against a current authorized session?) and one expected trace per exit kind would make the test falsifiable.

- NEEDS-HUMAN — **The brief makes read-only steps require consent, which goes beyond ADR-0004 and the issue. A human should accept this explicitly.** The brief says "even staged read-only steps require affirmative consent". ADR-0004 says "We will run only read-only commands without asking" (`0004:18`). The issue's done-when only requires that "no step runs unconfirmed when the class requires a confirm", and `08-crosscutting-concepts.md:87` says "each step uses the level of its own class". The stricter rule is defensible: it mirrors the staged `@` path at `repl.py:261–274`. But it is a policy decision the brief makes without saying so, and the criterion ("every submitted step is … explicitly approved") locks it in.

- NEEDS-HUMAN — **"Observe" is cut down to the exit status, and the issue's taint concern goes unaddressed.** The issue says "Run → observe → propose the next step … The model's 'goal reached' verdict is made under taint". The brief limits the observation to the control-channel exit status and puts raw output out of scope. That makes the model nearly blind to what each step produced. The issue's done-when is still met, but a human should confirm this is the intended M0.6b behavior and not a stub of it. Two related points:
  - `repl.py:324–328` already feeds the previous status as a `trusted` state item. The brief's "never reuse a stale previous-turn status" therefore needs a concrete assertion: step 1's model input contains no prior-turn status, or it does. Right now it is only prose.
  - The brief also asks to "mirror … taint and clean-room re-derivation" (`repl.py:352–360`). With only trusted exit-status items, that branch can never fire, so the citation adds review surface with no testable behavior.

- NEEDS-HUMAN — **The scope covers four deliverables, which is wide for one bundle rated difficulty "high".**
  1. A new loop module (`src/nl_shell/agent.py`) plus REPL dispatch.
  2. A new spec `docs/design/specs/agent-loop/v1.md` with its own stop-only response schema and an index link. Under ADR-0027 this needs `../templates/spec.md` frontmatter and an instability marker (`0027:50–53`), and the `docs` CI check applies.
  3. The new invalidation boundary from finding 1.
  4. A threat-model edit.

  The spec and its new `ResponseSchema` are reasonable, since `proposal/v1.md:28` assigns the `@@` step protocol to #76. The invalidation interface is the part that should be split out or fully specified.

- NEEDS-HUMAN — **The feature cannot be reached in production on this base, so the only shipped-visible change is the reply text.** `_execution_authority` always returns `None` (`cli.py:118–120`), so the shipped `@@` gets the new "unavailable" reply and nothing else. The brief admits this. The criterion has no assertion pinning that CLI-path reply text, and it does not say that `tests/test_input_modes.py`'s `AGENT_RESERVED`/`USAGE[Mode.AGENT]` expectations change (`input_modes.py:100,133–134`). Add both, so the one behavior that ships is gated.

- NEEDS-HUMAN — **The dependencies cannot be verified.** The `Conflicts with: 20, 139` and "#12/#13 supply complete execution" claims cannot be checked: no `dependency-state.json` is present and the thread does not mention them. The issue body points to #66 for `sudo -k`. The brief says #66 "is the merged ADR, not a live sudo executor", which agrees with `0015:81–83` (#13 implements points 1–4). Also, ADR-0004 and ADR-0015, which the invariant cites, both have `status: Proposed`, not Accepted (`0004:4`, `0015:4`). A human should confirm they are binding enough to encode in tests.

> **pdca:** Bash was unavailable to this reviewer. The vendor sandbox could not start on this host, so every Bash call it made failed before running (`apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`) and it ran no commands; this review was delivered without Bash.

<!-- pdca:leaf-complete -->
