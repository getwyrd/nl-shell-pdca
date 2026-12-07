# Issue #20 · Do handoff

The PR target is `getwyrd/nl-shell@main`. The diff is against the harness's folded
base `dd83ebc` (`origin/pdca-integration/main-ref900f934704`), not either peer's
PR branch. I verified that both `ffae93e` and `96f0493` are ancestors of that
base. The patch changes only the source-exclusion and content-filter entries
on their shared threat-model surface and leaves both severity levels intact
(base `.oss-scanner/threat_model.md:386–393`, patched `:386–394`).

## Rationale and citations

- Place the disclosure decision before the shared message boundary. The default
  producer still emits only the last exit status (base `src/nl_shell/repl.py:324–328`).
  The previous code selected labels but serialized their text unchanged, retained
  those messages for replay, and passed them to the backend (base `:330–345`).
  The new selection constructs only disclosed copies, preserving each label.
  The retry selects the clean-room subset from those copies and replay still
  renders the latest backend messages, including the retry (base `:351–369`,
  patched `:333–350,357–374`). The typed-input and meta-command dispatcher is
  unchanged (base `:205–216`).
- Keep recognition separate from replacement. The recognizers catch indicators
  even in malformed forms. A stricter value grammar or matched private-key
  fences establishes the full removal boundary, otherwise the whole item goes
  away (`src/nl_shell/secret_filter.py:12–101,120–155`). The code-point limit
  precedes normalization, and recognized items with other ambiguous controls
  are not copied (`:104–110,146–155`). A token-prefix substitution was ruled
  out on correctness, as the suffix in the multiword and overlapping fixtures
  would survive (`tests/test_secret_filter.py:142–207`). Scrubbing only the
  replay, or only when calling the backend, would leave one of the two consumers
  at base `src/nl_shell/repl.py:342–345,363–369` holding the raw item.
- The ADR records environment admission and the limits of path and user-authored
  text handling without wiring new producers (new
  `docs/design/adr/0030-secret-filtering.md:19–31,65–97`). It is Proposed and
  indexed (`docs/design/adr/README.md:92`, process at base `:23–43`).
  ADR-0016's revised environment row keeps admitted values untrusted and leaves
  the cwd rule alone (`docs/design/adr/0016-taint-model-v2.md:37–49`).
  ADR-0025 still excludes sensitive-location reads and listed environment
  dumpers at the source (`docs/design/adr/0025-sensitive-paths.md:36–41`).
  The separate reader model call at `src/nl_shell/reader.py:233–253` is deferred
  to #11, and #18's captured context, raw input/final fields, forwarded-keystroke
  exclusion and file modes are grounded in
  `docs/design/specs/session-log/v1.md:25–29,37–46,57–62` and
  `docs/design/adr/0020-configuration-and-file-locations.md:20–26`.

## Forced test refutation

- **(a) Genuine red.** The project's C4 runner (`pdca.toml:1292`) physically
  reversed the production hunks while retaining the same test. All 52 cases
  ran and failed with zero setup or collection errors. The exact, prefixed
  and ambiguous fixtures reported canaries in both backend and replay. The
  retry assertion reported `canary_retry_secret` in the first backend call,
  the clean-room backend call and the replay. On the patched leg all 52
  passed, and the runner restored the production hunks. The regression
  and bundled copy are byte-for-byte identical (`tests/test_secret_filter.py:62–71,134–139,207–271`).
- **(b) Production path.** The test mirrors the peer `RecordingStub` turn
  fixture and privileged assessment at base `tests/test_turn_pipeline.py:112–133,217–273`.
  It calls public `Repl.run()`, reads the stub's recorded input, and sends an
  actual `:context` command. It substitutes only the state producer and
  external collaborators, without importing the new module. The first green
  run found that the retry stub needed `degraded=False` for the real
  `Decision.current` check (`src/nl_shell/repl.py:111–118`). The final retry
  fixture supplies it but cannot execute any command
  (`tests/test_secret_filter.py:34–71,230–271`).
- **(c) Fixture includes the fault.** The eligible items carry the full
  synthetic credential data, including separate prefix and suffix canaries
  in ambiguous values. Every omitted form has an otherwise-benign canary,
  so substring redaction alone cannot pass. An ordinary home path is retained
  with its original label, while a distinct path used as a credential value
  is scrubbed. The size/label case sends exactly 64 Ki code points plus an
  oversized control and ineligible labels. The retry fixture feeds the
  original trusted credential and an untrusted diagnostic through the first
  request and checks both requests plus exact latest replay. The untrusted
  diagnostic remains out of the retry (`tests/test_secret_filter.py:15–17,73–271`).

## Commit and suite checks

The actual target pre-commit hook ran against all seven changed files using an
isolated index and object directory. Both Gitleaks scans passed
(`.pre-commit-config.yaml:17–38`). An initial scan flagged the literal dummy
key fence as a possible private key. The fixture now builds matching fence
text from direction and kind and uses only synthetic canary bodies, without
suppressions or policy changes (`tests/test_secret_filter.py:19–31,116–132,163–184`).
The ADR index check passed with 30 entries and no problems
(`docs/design/adr/README.md:55–57`). The staged whitespace check and reverse
patch applicability check passed as well.

The T3 wrapper (`pdca.toml:1293`) stopped at the existing reader integration
test, which gets `PermissionError: [Errno 1] Operation not permitted` creating
an IPv4 socket (`tests/test_reader.py:291`). The same test fails at the same
line under that wrapper with the production hunks reverted. The C4 boundary
matrix does not need a socket. No network test was replaced or treated as green.

NEEDS-HUMAN external dependency: ipv4-loopback — the sandbox denies socket creation, blocking an end-to-end T3 suite result; rerun the configured T3 wrapper in a runner that can bind an IPv4 loopback listener.

```toml
[[doctor.checks]]
id    = "ipv4-loopback"
cmd   = ".venv/bin/python3 -c 'import socket; socket.create_server((\"127.0.0.1\", 0)).close()'"
hint  = "Run the suite in an environment whose sandbox allows IPv4 TCP socket creation and binding on loopback."
level = "MISSING"
```
