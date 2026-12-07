# Build notes — issue #78

Target was `origin/main` at `262c116ada819eeb171711d10e5190e31cc34308`. The
worktree HEAD and the target ref matched. All citations in the implementation
map below are against that base. Added files have no base line, so their
insertion or the production entry points they cover are cited instead.

## Implementation and rationale

- The typed and model paths previously returned a placeholder or preview
  (`src/nl_shell/repl.py:127–175`). They now share one submission path. A
  complete execution collaborator receives the immutable session snapshot,
  source, origin and proposal label. The resulting candidate is only eligible
  with the same current, non-degraded snapshot, a valid non-rejected class
  and, if privileged, a protected terminal. Snapshot identity is checked again
  after confirmation. The write boundary is the existing `Session.run`,
  which pastes its argument exactly
  (`src/nl_shell/session.py:834–839,920–930,961–973`;
  `docs/design/adr/0013-policy-gate-v2.md:61–85`;
  `docs/design/specs/pty-protocol/v1.md:440–447`).
- The CLI still selects the same target, prompts and backend, but starts and
  closes one session around the REPL. Without complete authority it obtains the
  actual gate assessment and cannot submit. Gate rule stubs and live resolution
  are unchanged. The gate's valid-but-provisional `mutating` class is not a
  capability, and a model label cannot substitute for evidence
  (`src/nl_shell/cli.py:55–64,82–100`;
  `src/nl_shell/session.py:668–677,690–712`;
  `src/nl_shell/gate/__init__.py:82–91,147–156,194–210`;
  `src/nl_shell/gate/rules.py:26–28`;
  `src/nl_shell/gate/live.py:12–19`).
- Reuse the confirmation UI, including its exact-text return, explicit operands,
  Edit transition to typed origin and class-specific consent. The REPL opts
  into consent for staged or edited read-only candidates. Each edit gets a new
  assessment and approval. Interactive review maps F2 to the existing Edit
  action, and a capability-free preview identifies its risk as the model's label,
  not a gate verdict (`src/nl_shell/confirm.py:65–108,136–158`;
  `src/nl_shell/repl.py:58–71,112–125,144–175`;
  `docs/design/adr/0015-sudo-handling-v2.md:72–73`).
- Filter secret items before rendering the volatile state slot. Derive taint
  from that same request's items, treating unknown or empty labels as tainted.
  An optional source name on a labelled item is escaped for disclosure, with
  the item's state position as a fallback. Withhold tainted candidates when
  their privileged status is unavailable. For an assessed privileged proposal,
  discard the original and request at most one clean-room candidate with
  trusted and local-reference items only. That candidate has no inherited
  consent. Production state consists only of the trusted control exit status
  from an actually-run completion bound to the submitted snapshot. No output
  bytes are read into state and the confirmation uses only the pending
  background flag (`src/nl_shell/prompts.py:198–213`;
  `src/nl_shell/reader.py:139–144`; `src/nl_shell/repl.py:160–175`;
  `src/nl_shell/session.py:436–458,843–857`;
  `docs/design/adr/0016-taint-model-v2.md:37–69`).
- Updated old preview and command-placeholder assertions without dropping their
  cases. The header spoof fixture now places the spoof on its own line inside a
  valid multiline shell string so it reaches the renderer after the gate. The
  old backend CLI fixture forwards composition arguments and uses a headless
  session lifecycle. The new regression drives existing REPL and CLI entry points
  and mirrors the cited forwarding callsite
  (`tests/test_repl.py:9–18`; `tests/test_input_modes.py:9–12`;
  `tests/test_charsafety.py:24–33,85–92`;
  `tests/test_backend.py:36–50,222–247,473–502`;
  `tests/conftest.py:51–70`; `tests/test_teacher_endpoint.py:212–227`;
  `src/nl_shell/backend.py:51–72`).
- Updated the exact-consent, background and model boundary in the threat model.
  The new 0002 proposal is a draft with an index insertion, not a change to
  frozen records (`.oss-scanner/threat_model.md:135–150,156–175`;
  `docs/design/proposals/README.md:9–19`).

## Alternatives ruled out

- A guard that only blocks a particular provisional verdict would still treat
  another incomplete verdict as evidence. In this base the rule layer
  deliberately defaults to mutating and live resolution downgrades unsupported
  reads to mutating. Neither class nor reason string proves completeness.
  Separating assessment from authority restores the invariant without granting
  live execution (`src/nl_shell/gate/rules.py:26–28`;
  `src/nl_shell/gate/live.py:12–19`).
- Confirming and submitting separately inside each route would split the
  invariant at the typed/forced/model branch points. The existing confirmation
  already owns editing and exact consent; the shared submission path keeps the
  snapshot check and single `Session.run` boundary in one place. A separate
  REPL-only confirmation implementation would duplicate the operand and
  cancellation rules (`src/nl_shell/repl.py:144–175`;
  `src/nl_shell/confirm.py:96–108,136–158`;
  `src/nl_shell/session.py:920–930`).

## Forced test refutation

- **(a) Genuine red — yes.** The configured C4 runner ran 311 tests green with
  the patch, then actually reversed its non-test hunks and reran the same
  modules. It reported 129 assertion failures, including all ten new regression
  cases, with zero setup or collection errors. The new cases fail on missing
  ordered assessments, reviews and submissions at the existing turn/CLI
  entry points, not on importing the new authority type. Legacy UI assertions
  account for the remaining reds (`src/nl_shell/repl.py:127–175`;
  `src/nl_shell/cli.py:98–100`).
- **(b) Production path — yes.** Both legs invoke the unmodified public entry
  points `Repl.run` and `cli.main`. On green they go through real proposal
  parsing and confirmed text handling, and recorded backend messages result
  from the real renderer. The CLI test preserves the real assessment and
  changes only the authority collaborator between the negative and positive
  legs. Only session lifecycle/submission, model responses and labelled state
  inputs are provided by fixtures (`src/nl_shell/repl.py:127–175`;
  `src/nl_shell/cli.py:82–100`; `src/nl_shell/confirm.py:65–108,136–158`;
  `src/nl_shell/prompts.py:198–213`; `src/nl_shell/backend.py:51–72`).
- **(c) Fixture includes the fault — yes.** The recorder contains permitted
  controls for every withholding case, and the same CLI recorder observes the
  real non-rejected mutating assessment before the no-write leg ends. Default,
  `no` and `y` do not approve the destructive stub. The fixture injects the
  first request's tainted and unlabelled items, distinct original/replacement
  privileged sources, a missing snapshot/path, a snapshot change during
  consent, a real `CommandResult` with `ran=False`, a submission error and three
  independent secret/foreground/background sentinels. The tests inspect
  outbound payloads rather than a parallel implementation
  (`src/nl_shell/reader.py:139–144`; `src/nl_shell/session.py:436–458,834–857,920–930`;
  `src/nl_shell/gate/__init__.py:147–156`; `src/nl_shell/backend.py:51–72`).

## Commit readiness and full-suite limit

The configured target pre-commit hook ran against all staged patch paths using
a worktree-local alternate Git index and the installed pinned Gitleaks cache.
Both Gitleaks checks passed, and the machine-local-files check found no matching
path. No separate formatter is configured. The staged diff whitespace check
and the host docs link checker passed (85 links, none broken)
(`.pre-commit-config.yaml:14–38`; `pyproject.toml:33–49`).

The standalone regression needs no socket listener. The existing full suite
does. A fail-fast run through the configured T3 runner stopped at the untouched
loopback HTTP server fixture (`tests/test_reader.py:291`), and the earlier wider C4 trial exposed
the listener restrictions in existing teacher endpoint tests
(`tests/test_teacher_endpoint.py:180–188`). The sandbox returned
`PermissionError: [Errno 1] Operation not permitted` for socket creation/bind.
A full T3 attempt also recorded a failure and hit the 160-second time bound
before reporting final totals. Do not infer a green full suite from the fixture
regression.

NEEDS-HUMAN external dependency: local-sockets — run the full T3 suite in an environment that permits loopback TCP and local Unix listener sockets; the sandbox denied existing listener tests
```toml
[[doctor.checks]]
id    = "local-sockets"
cmd   = """python3 -c 'import socket,tempfile; tcp=socket.socket(); tcp.bind(("127.0.0.1",0)); tcp.listen(); unix=socket.socket(socket.AF_UNIX); d=tempfile.TemporaryDirectory(dir="."); unix.bind(d.name+"/s"); unix.listen(); unix.close(); d.cleanup(); tcp.close()'"""
hint  = "Run the suite in an environment that permits loopback TCP and local Unix listener sockets"
level = "MISSING"
```
