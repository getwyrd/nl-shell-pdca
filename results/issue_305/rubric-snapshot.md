## Review rubric & protocol

This section binds both sides of a review: authors self-review against it before
requesting review, and reviewers judge against it. The repo's written conventions are the
arbiter, not reviewer taste. Each defect class below recurred in review findings on this
repository; when a class gets a deterministic gate, it leaves review scope. nl-shell-pdca
feeds this section to its builder, reviewer and adversary through `rubric_file` /
`rubric_section`, so keep the heading.

### Hard conventions (MUST)

- **Bash is the only executor** (ADR-0002): nl-shell proposes commands and runs them in
  the persistent bash session; it never executes anything itself.
- **The human confirms anything that is not read-only** (ADR-0004): no auto-execute path,
  and model output is never piped straight into the shell.
- **The policy gate decides, deterministically** (ADR-0013, spec `policy-gate/v1`): the
  model's risk label is a secondary signal only. Anything the gate cannot place (a parser
  `ERROR` or `MISSING` node, a non-literal command word, an unresolved path) counts as at
  least `mutating`. A gate, a guard or a session check fails closed.
- **The password reaches only sudo** (ADR-0015): passthrough starts only for a command the
  gate classed `privileged` and the session's own sudo prompt; nl-shell never captures,
  logs or stores what the user types there, and the gate rejects anything that replaces
  that prompt.
- **Taint follows provenance** (ADR-0016, ADR-0017): text a command, file or model wrote
  is untrusted until a rule says otherwise, and the quarantined reader returns fixed
  choices and validated names only, never free text.
- **Locally complete** (ADR-0003): the shipped product works with the network unplugged;
  no API keys, telemetry or cloud endpoints by default.
- **Docs currency**: a change to the gate's classes, the PTY protocol, a spec, a target
  file under `targets/<id>/` or a config key updates the matching spec and the
  architecture docs (`docs/design/architecture/`) in the same PR. A workflow change keeps
  `AGENTS.md`, `CONTRIBUTING.md` and the ADRs that describe it in step with what the check
  enforces.
- **Workflows** follow the rules under Workflows above.

### Recurring defect classes (MUST check when the diff touches the surface)

- **Hostile shell state**: the user's `~/.bashrc` and earlier commands can redefine or
  disable anything. Do not trust a builtin (`readonly`, `eval`, `compgen`, `enable`) to
  behave as documented: call it qualified and verify its effect. Account for functions
  and aliases that shadow commands, `command_not_found_handle`, the command hash table and
  traps (`DEBUG`, `RETURN`). Judge a command by the state before it ran, not after.
- **Parser versus bash**: tree-sitter-bash and bash can disagree (a `>` inside `[ … ]`,
  quoted assignment operands, here-doc bodies, comments, single-quoted words). Classify
  by what bash will do, and test the disputed form against real bash.
- **Path resolution**: resolve every path operand, redirect target and hooks path against
  the working directory the command will actually have (after a `cd`, in a nested shell)
  and through every symlink in the chain, not only the final target.
- **Bounded waits and buffers**: every read, network call and worker has a deadline and a
  byte cap that also holds on the error path. Re-check the deadline before accepting a
  late result, reject a body shorter than its `Content-Length`, and do not let abandoned
  threads or deferred buffers grow without limit.
- **Check before exposure**: run a safety check before the session, hook or file it
  protects becomes reachable, not after (an unsafe terminal setting is refused before
  bash starts).
- **Tests that depend on the host**: a test that reads live system state (a host
  database, the real sudo, the user's shell) runs only behind the VM marker, and a test
  must be able to fail.

### Reviewer protocol

- **DCO**: the `dco` status check is the sole authority. Do not report `Signed-off-by`
  findings from your own commit inspection; the commits a review sees are often GitHub's
  synthesized merge previews, and every such finding on this repository was a false
  positive.
- **Commit and PR metadata**: the linked issue (`require-linked-issue`) and the sign-off
  are enforced by required checks. Do not raise them as code findings.
- **Severity**: P1 and P2 findings are fixed in the PR. A P3 is answered with a follow-up
  issue number; that settles it.
- **Deferrals are settled**: a finding answered with "Deferred — tracked in #N" is
  resolved for review purposes; do not raise it again in later rounds. Raise the tracking
  issue instead if the deferral itself seems wrong.
- **Out of scope**: a real finding outside the PR's stated scope gets an issue reference,
  not an in-PR fix.
- **Definition of done**: required checks green plus **one** deep, multi-pass review whose
  findings are each fixed or rejected with a recorded reason. Do not iterate review rounds
  chasing silence.
- **Verify before reporting**: cite only commits, lines and rules that exist on the
  reviewed head, and quote this file as it stands on that head.
