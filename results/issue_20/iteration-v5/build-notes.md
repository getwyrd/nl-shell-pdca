# Build notes — issue 20

## Base and boundary

- PR target remains `getwyrd/nl-shell:main`. The diff uses the brief's folded
  `origin/pdca-integration/main-ref900f934704` at `dd83ebc`. Both `ffae93e` and
  `96f0493` are ancestors. The only threat-model hunk changes the eligible-content
  severity row and retains the separate High severity for screen-only source exclusion
  (folded base `.oss-scanner/threat_model.md:386–393`). Both existing contributions
  are preserved. Recheck number availability and the shared threat-model lines at
  publish as the carry-forward asks. The recorded Plan availability is not a new
  live GitHub check.
- The base producer creates only a trusted exit-status item. The original boundary
  selected labels but serialized their text verbatim, storing the same message tuple
  used by the backend (base `src/nl_shell/repl.py:324–345`). The fix admits canonical
  labels and creates disclosed copies at that single boundary (patched
  `src/nl_shell/repl.py:336–349`). The same messages still feed the backend and replay.
  Clean-room selection subsets those copies, not the producer's originals
  (base `src/nl_shell/repl.py:351–369`, patched `src/nl_shell/repl.py:355–373`).
  The typed-input and meta-command routes are unchanged (base
  `src/nl_shell/repl.py:205–216`).
- The new ADR remains Proposed under base `docs/design/adr/README.md:23–43` and
  is indexed directly after 0029 (base `docs/design/adr/README.md:91`, patched
  `:92`). The environment correction is confined to the former exception row
  (base `docs/design/adr/0016-taint-model-v2.md:37–49`), retaining the cwd rule
  and provenance meanings. ADR-0030 records environment admission, path handling,
  user-authored text, and deferred sinks (`docs/design/adr/0030-secret-filtering.md:19–99`).
  ADR-0025 source exclusion remains distinct
  (`docs/design/adr/0025-sensitive-paths.md:36–41`). Reader request splicing is
  deferred to #11 (`src/nl_shell/reader.py:233–253`). #18 and #30 are policy
  consumers, not implemented here. The log has raw user-authored fields and its
  own forwarded-keystroke exclusion and modes
  (`docs/design/specs/session-log/v1.md:25–29,37–46,57–62`;
  `docs/design/adr/0020-configuration-and-file-locations.md:20–26`).

## Approach and carry-forward

- Separate loose recognition from the strict whole-value parser. A recognized
  field that cannot prove a whole value and its boundary omits the item instead of
  partially redacting it. A matching private-key block is replaced as a unit.
  This is why a first-token substitution and a parser that simply skips malformed
  fields were ruled out: both can disclose a suffix (base sink
  `src/nl_shell/repl.py:336–345`; patched recognition and emission
  `src/nl_shell/secret_filter.py:49–144,175–211`). A replay-only filter would
  leave the backend unprotected (base `src/nl_shell/repl.py:343–345,363–369`).
  Trust-based exemptions would leave the retry able to disclose the same trusted
  credential (base `src/nl_shell/repl.py:357–360`).
- Iteration 4: marker offsets are identified over the item, so `TOKEN` before a
  next-line separator and standalone `Bearer` before a next-line payload count
  even though the line parser cannot redact them. Bare or wrapped key fences
  count as ambiguous before any body can be retained. Unsupported controls enter
  a recognition-only branch before the no-change return. This examines both the
  SGR-normalized spelling and a projection that removes CSI spans for recognition
  and omits the whole item if either view identifies a marker or fence. No text
  from that projection is disclosed
  (`src/nl_shell/secret_filter.py:22–47,59–108,146–173,182–209`).
- Replaced overlapping option-prefix repeaters with a possessive maximal ASCII
  token scan and string classification. It does not retry each split of a
  hyphen run. The two cap-sized hyphen fixtures check bounded CPU time through the
  actual loop, including a Unicode-word tail that could otherwise provoke repeated
  regex starts (`src/nl_shell/secret_filter.py:26,59–85`;
  `tests/test_secret_filter.py:270–277`).

## Refutation and verification

- **(a) Genuine red — yes.** The configured C4 runner reversed the non-test
  patch hunks on `dd83ebc`, kept the exact bundled test, ran all 88 tests,
  and observed 86 assertion failures with no setup or collection errors. With
  the fix, all 88 passed in 0.62 seconds. The two red-leg passes are the benign
  large-hyphen timing controls. The label/cap case fails on the base because
  the oversized item is serialized, and the clean-room case fails because
  the trusted credential survives. See the configured runner in
  `pdca.toml:1292` and `docs/INTEGRATION.md:57–62,95–99` in the wrapper.
- **(b) Production path — yes.** The test mirrors the peer fixture's scripted
  read and recording backend, with a non-executing authority for retry (base
  `tests/test_turn_pipeline.py:112–133,217–273`). It calls `Repl.run()`,
  parses the actual messages passed to `RecordingStub`, and compares the
  captured text of a real `:context` request with the rendering of the latest
  backend call before checking disclosure expectations. The test imports no
  new production symbol (`tests/test_secret_filter.py:10–13,25–87,280–307`).
- **(c) Fixture includes the fault — yes.** Each field/body uses synthetic
  credential canaries. Each ambiguous item also begins with an unrelated
  whole-item canary. The red assertion sees the labelled content at the
  request boundary with the real reproduction input. The labelled controls
  include an ordinary home path, the same class of path as a credential value,
  secret and unknown labels, and over-cap output. Both retry calls are checked,
  including an eligible trusted credential, a trusted ambiguous item, and an
  untrusted diagnostic that must be absent in the retry and replay
  (`tests/test_secret_filter.py:90–307`). The fixture does not need a real
  backend, PTY or live credentials.
- The actual target pre-commit entry point passed using a worktree-local
  alternate index and object store, with the original pinned gitleaks hook and
  reviewed policy. Its first run flagged synthetic fence strings. The fixture
  now constructs the same delimiters and synthetic bodies separately, with no
  policy changes or suppression, and both the staged-diff and staged-blob
  checks passed (`.pre-commit-config.yaml:16–38`;
  `tests/test_secret_filter.py:20–22,116–145,199–231`). Whitespace, ADR
  immutability, link and index checks passed. No branch or PR was published.

## Full-suite environment

The folded base independently reproduces a failure in the existing reader client
test at `tests/test_reader.py:291` using the configured T3 runner
(`pdca.toml:1293`). Socket creation fails with `PermissionError: [Errno 1] Operation
not permitted` before the test's loopback HTTP server starts, on both patched
and baseline runs of the selected test. The unfiltered run displayed the same
failure at that test's position and did not finish within the 150-second limit.
The affected turn-pipeline suite passed separately (8 tests, selected through
the same runner), as did the issue-20 regression without sockets.

NEEDS-HUMAN external dependency: ipv4-loopback — the sandbox denies socket creation for the existing reader HTTP-server test, so a green unfiltered T3 run cannot be established here

```toml
[[doctor.checks]]
id    = "ipv4-loopback"
cmd   = """python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0))'"""
hint  = "Run Check with local IPv4 loopback available to the test process."
level = "MISSING"
```
