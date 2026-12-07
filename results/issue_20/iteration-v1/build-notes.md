# Issue #20 builder handoff

The patch is against getwyrd/nl-shell main at da545f6. The harness-provided
worktree also contains integration commits. The unified diff includes only
this issue's seven paths, applies cleanly to the main index, and reverses
cleanly in the supplied worktree. No commit, push or PR was made. Existing-file
references below use target-main lines. New-file ranges refer to the patch.

## Why this change

- The target already whitelists provenance but serializes the admitted text
  unchanged. It retains exactly the messages sent to the backend for
  replay, so the disclosure decision belongs at the return from
  _state_items() inside _propose, before enumeration and JSON rendering
  (src/nl_shell/repl.py:324–345,363–369). This also ensures the
  clean-room retry selects from already scrubbed items
  (src/nl_shell/repl.py:351–360). Replacing a scrubbed item's text keeps its
  original label and dropping it before enumeration keeps the remaining
  positions aligned with what was sent.
- Added the pure environment and output policy in
  src/nl_shell/secret_filter.py:6–47,50–100. The environment function admits
  well-formed LANG and TERM from a supplied mapping only. Output filtering
  supports whole private-key blocks, named fields and bearer authorization.
  Clear delimiters allow redaction without dropping a neighboring diagnostic.
  When a recognized value or block is ambiguous or incomplete, or the item
  exceeds the scan bound, omission is safer than retaining a prefix. This
  supplements source exclusion (docs/design/adr/0025-sensitive-paths.md:36–41).
- Proposed ADR-0030 specifies those forms and the capture and persistence
  contracts (docs/design/adr/0030-secret-filtering.md:19–75). It supplements
  provenance without changing labels (docs/design/adr/0016-taint-model-v2.md:37–49).
  The index adds one Proposed row after the last entry
  (docs/design/adr/README.md:23–26,54–57,91). The threat model distinguishes the
  current prompt/replay backstop from source exclusion, future environment
  capture and log enforcement, and documents residual arbitrary or encoded
  secret risk (.oss-scanner/threat_model.md:183–188,380–383).
- The writer contract keeps only scrubbed, truncated context actually sent to
  the model and carries forward directory mode 0700 and file mode 0600
  (docs/design/specs/session-log/v1.md:57–62 and
  docs/design/adr/0020-configuration-and-file-locations.md:20–26). This change
  adds neither a live environment/cwd or PTY producer nor a log or training writer
  (src/nl_shell/repl.py:324–342 and docs/design/adr/0030-secret-filtering.md:21–32,69–75).

## What was ruled out

- Filtering only in _state_items() or a future producer leaves _propose able
  to serialize raw prelabelled text. Filtering only in the replay renderer
  leaves the backend request raw. Filtering only in the transport leaves
  _last_input raw. None restores the shared-boundary invariant
  (src/nl_shell/repl.py:324–345,363–369).
- Dropping every untrusted item would avoid this particular leak but would
  also lose the diagnostic and would leave credentials in other eligible
  labels. Provenance is not permission (docs/design/adr/0016-taint-model-v2.md:37–49
  and tests/test_secret_filter.py:17–46). Denylisting environment names would
  not define what may leave the capture boundary. The mapping holds only two
  explicit admissions (src/nl_shell/secret_filter.py:8–14,40–47).
  Content matching alone cannot replace path-based exclusion
  (docs/design/adr/0025-sensitive-paths.md:36–41 and
  docs/design/adr/0030-secret-filtering.md:77–83).
- The first hook run flagged the literal PEM delimiters in the synthetic tests.
  The test now builds those delimiters from marker components and uses invalid
  synthetic bodies throughout (tests/test_secret_filter.py:13–25,95–123). The
  production filter, staged-blob guard and its configured rules were unchanged.

## Refutation and verification

- **(a) Genuine red.** The configured run-verify.sh reverted the production
  hunks and kept the test in place. Both backend and :context cases failed at
  the assertion that the synthetic ACCESS_TOKEN value was absent. The
  diagnostic, untrusted label and pre-existing secret-label omission passed
  up to that assertion. The failure showed the real request and replay also
  contained the truncated PEM body. With the patch, all 32 tests passed.
  New-API conformance cases import inside the test and skip on the reverted
  leg, so they cannot manufacture the red signal
  (tests/test_secret_filter.py:17–46,49–130).
- **(b) Production path.** The test calls real Repl.run() and replaces only
  _state_items(). It inspects message contents actually received by
  RecordingStub and the real output of a subsequent :context command.
  It does not patch rendering, replay, or the sanitizer
  (tests/test_turn_pipeline.py:122–133, src/nl_shell/repl.py:330–345,363–369,
  and tests/test_secret_filter.py:27–46).
- **(c) Fixture includes the fault.** The raw credential is on the same
  untrusted item as the benign diagnostic, alongside a secret-labelled
  item and a truncated key in an otherwise admissible local-reference
  item. The fixed path retains the diagnostic and untrusted provenance,
  masks the credential, and omits the other items
  (tests/test_secret_filter.py:19–46). Conformance exercises only synthetic
  mappings and strings, not a live environment producer
  (tests/test_secret_filter.py:49–130).
- The target's configured pre-commit hook ran against all seven staged
  paths in an alternate index. Both secret guard scans passed, the
  machine-local guard had no matching paths, and no formatter is
  configured in .pre-commit-config.yaml:12–34. The ADR index and link
  checks passed (docs/design/adr/README.md:54–57).

## Full suite limitation

The T3 wrapper reached 930 passing tests and one skip before stopping at the
first failure. The pre-existing reader test constructs a loopback HTTP server
(tests/test_reader.py:291). The sandbox rejects socket creation with
PermissionError. Running that same test through the T3 wrapper with the entire
issue patch reverted reproduced the same error. A full non-fail-fast attempt
reached the same failure region and then hit its 85-second timeout. The
disclosure criterion itself is verified by C4 without sockets.

NEEDS-HUMAN external dependency: ipv4-loopback-listener — this sandbox denies the local socket used at tests/test_reader.py:291, so no green full-suite T3 result could be produced

```toml
[[doctor.checks]]
id = "ipv4-loopback-listener"
cmd = "python3 -c 'import socket; s = socket.socket(); s.bind((\"127.0.0.1\", 0)); s.listen()'"
hint = "Run T3 in an environment that permits IPv4 loopback listener sockets."
level = "MISSING"
```
