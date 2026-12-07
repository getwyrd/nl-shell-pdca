# Issue 76 — build notes

Target is `getwyrd/nl-shell@main` (`origin/main`, `da545f6`). The supplied lane was at
`f8bfcca`, with unrelated integration changes. The patch excludes those changes and
applies cleanly to the main tree, checked using a separate index under the worktree.
References below describe main unless marked as patched.

## Why this change

- **Dispatch and admission.** `src/nl_shell/input_modes.py:30–64,100,128–165`
  already gives `@@` priority. Patched `src/nl_shell/repl.py:227–240,404–427`
  routes a nonempty goal and leaves bare usage non-executing. Missing composition or
  a mismatched cleanup binding returns before touching session liveness. This matters
  for the old recorder with no `pid` (`tests/test_turn_pipeline.py:52–63,145–152`).
  The shipped CLI guard remains untouched (`src/nl_shell/cli.py:99–120`).
- **Review and authority.** Proposed ADR-0004
  (`docs/design/adr/0004-human-confirms-anything-mutating.md:16–23`) and
  `docs/design/architecture/06-runtime-view.md:57–61` require gate and consent
  on every step. Reused the complete 81-line main review path
  (`src/nl_shell/repl.py:242–322`) rather than copying its rendering, edit, and
  submit logic into an agent variant. The additions to that path are an agent
  currentness check, a witnessed-run callback and a warning parameter
  (patched `src/nl_shell/repl.py:266–364`). An edit is reassessed and can never
  inherit approval when reclassified as read-only
  (`src/nl_shell/confirm.py:136–158`). Authority identity is checked again after
  approval even if the snapshot did not change.
- **Model response and status.** `docs/design/specs/proposal/v1.md:24–28`
  explicitly excludes this route. Patched `src/nl_shell/agent.py:9–42` extends the
  decoding schema's kind enum and uses the existing strict proposal parser for
  ordinary answers (`src/nl_shell/proposal.py:20–45,96–148`). No
  `oneOf`, `not`, `const` or `maxProperties` are needed. A separate exact
  object check recognizes stop, preserving duplicates so they cannot disappear
  before validation. An act-and-stop reply was ruled out because a stop must grant
  no authority. The loop selects the schema per call
  (`src/nl_shell/backend.py:27–40`) and starts with empty state rather than
  calling `_state_items` (`src/nl_shell/repl.py:324–328`). It advances only on a
  witnessed status-zero result, observing just that result's exit status
  (patched `src/nl_shell/repl.py:472–523`).
- **Credentials and termination.** Proposed ADR-0015
  (`docs/design/adr/0015-sudo-handling-v2.md:62–69`) and the default in
  `docs/design/adr/0020-configuration-and-file-locations.md:37–44` inform the
  bound cleanup capability (patched `src/nl_shell/repl.py:99–108,404–455,511–517`).
  The loop requests cleanup before its first model call, after a witnessed
  privileged step and once on exit. With trusted opt-out it starts potentially warm,
  using the existing warning in `src/nl_shell/confirm.py:130–131` from the first
  qualifying review. Keeping only exit cleanup was ruled out because it leaves a
  previously warm cache available to step one and lets a privileged step leave it
  available to subsequent steps. Generic submission was ruled out because it would
  give housekeeping a command-text path instead of the original session's fixed
  capability. A remembered cleanup failure does not replace the loop outcome inside
  `finally`. The user sees the outcome and a cleanup diagnostic, and the REPL stops
  without submitting another turn (patched `src/nl_shell/repl.py:203–222,429–456`).
- **Design documentation and existing tests.** The spec follows
  `docs/design/templates/spec.md:1–59` and
  `docs/design/adr/0027-proposal-and-spec-process.md:48–53`. It is listed by the
  command proposal in `docs/design/specs/README.md:11–17`. The note at
  `.oss-scanner/threat_model.md:126–129` distinguishes the recorder-verified
  admission, step and exit requests from actual cache handling. The input-mode
  expectations follow `tests/test_input_modes.py:106–148`. The existing
  turn-pipeline test also pins unavailability for the recorder with no `pid`
  (patched `tests/test_turn_pipeline.py:145–181`).

## Refuting the test

- **(a) Genuine red — yes.** The configured
  `engine/scripts/run-verify.sh` (harness `docs/INTEGRATION.md:57–61`) ran
  98 tests with the patch and all passed. It then reverted production for the
  same 98 tests. 64 failed and 34 passed, with zero setup or collection errors.
  The unmodified CLI returns the old reserved message and admitted cases lack
  the required submission and cleanup trace
  (patched `tests/test_agent_loop.py:169–196,427–449`).
  Separate selected runs through `engine/scripts/run-suite.sh` in a copy of the
  target tree inside the lane removed only the guard after approval, only admission
  invalidation and initial warm state, or only per-privileged-step invalidation.
  The mutating authority-replacement case failed on an actual unexpected
  `submitted(FIRST)`, both admission cases failed on order or warning, and the
  default privileged-step case failed on cleanup order. With those mutations
  restored, all 12 selected cases passed
  (patched `tests/test_agent_loop.py:260–284,325–364`).
- **(b) Production path — yes.** The fixture calls the already-existing
  `Repl.run()` and `cli.main()`, replacing the terminal input, backend, and
  externally supplied authority and session boundaries, not dispatch, gate/review
  orchestration, parsing, confirmation or lifecycle code
  (`tests/test_turn_pipeline.py:52–119,396–457`, patched
  `tests/test_agent_loop.py:43–166,427–449`). Prompts and unexpected scripted
  reads are recorded and asserted after `run()`, so a fail-closed catch cannot
  hide a wrong prompt (patched `tests/test_agent_loop.py:122–158,240–257`).
- **(c) Fixture includes the fault — yes.** The recorder starts with a warm
  cache for the admission case. The privileged submission warms it for the
  next-step case, so it remains warm unless invalidation is requested. The
  assertions check cleanup order and the actual mutating confirmation text,
  including the first confirmation with opt-out. Replacing the authority during
  a scripted affirmative answer keeps the snapshot and approval text unchanged,
  and swapping the session in a separate case verifies exit still targets
  the original cleanup capability. Failure injections cover the original callback
  at admission, after a privileged run and at exit (patched
  `tests/test_agent_loop.py:56–112,260–284,325–397`). This proves the request,
  not a real sudo cache transition.

## Commit and suite checks

The cached main-index application and whitespace checks passed. The installed
`git hook run pre-commit` ran against staged copies of every changed file using
an alternate index. The hook's two gitleaks checks passed using the already
cached version pinned by `.pre-commit-config.yaml:23–36`; the machine-local
file check had no matching paths (`.pre-commit-config.yaml:15–22`). The target
config has no formatter hook. No commit, push or PR was made.

The full T3 runner did not complete within 120 seconds in this sandbox. A bounded rerun with
`-x` confirmed an AF_INET socket permission error in
`tests/test_reader.py:291` after 991 passes and one skip. Running the same
reader test through the configured runner on the unchanged lane base reproduced
the identical error. The C4 runner, including the previous turn-pipeline
regression, did not require a socket.

NEEDS-HUMAN external dependency: loopback-tcp — sandbox denies AF_INET sockets before the existing reader integration test can start its HTTP server; a green whole-suite T3 run remains unverified

```toml
[[doctor.checks]]
id    = "loopback-tcp"
cmd   = "python3 -c 'import socket; s = socket.socket(); s.bind((\"127.0.0.1\", 0)); s.listen()'"
hint  = "Run T3 in a target checkout where the test process can create and listen on loopback TCP sockets."
level = "MISSING"
```
