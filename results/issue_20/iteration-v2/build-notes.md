# Build notes

## Change and rationale

- The patch targets `getwyrd/nl-shell@main` (`da545f6`). The harness worktree is at
  the integration tip `dd83ebc`. Both have the same REPL seam and fixture lines.
  The threat-model hunks use the main version, not the integration tip's unrelated
  changes. An alternate index populated from `origin/main` accepted the patch.
- The baseline derives state in `src/nl_shell/repl.py:324–328`, checks labels,
  renders state and retains the actual messages in `src/nl_shell/repl.py:330–345`.
  Apply `scrub_state` to the producer's return here, before either render or retention.
  Recreate each retained item with its original label. Replay already renders the
  retained messages (`src/nl_shell/repl.py:363–369`). The clean-room retry already
  selects a subset of the same item tuple (`src/nl_shell/repl.py:357–360`), so it
  consumes the filtered copy without a second policy or a reread of the producer.
  The policy import and label-set move replace the local split at
  `src/nl_shell/repl.py:12–17,32–33`.
- New `src/nl_shell/secret_filter.py:39–46,65–121` implements separate environment
  admission and state disclosure. The environment function takes a supplied
  mapping and is not wired to live capture. ADR-0016's environment row points
  readers to the new rule without changing how provenance is decided
  (`docs/design/adr/0016-taint-model-v2.md:37–49`).
- New Proposed ADR-0030 specifies syntax, bounds, residual risks and producer/writer
  contracts. Its index row follows `docs/design/adr/README.md:91`, under the
  Proposed implementation and index requirements at `:23–26,55–57`. ADR-0025 still
  excludes the sensitive source itself (`docs/design/adr/0025-sensitive-paths.md:36–41`).
  The existing scrubbed-and-truncated context, no forwarded-keystrokes requirement
  and `0700`/`0600` modes remain the writer's contract
  (`docs/design/specs/session-log/v1.md:57–62`,
  `docs/design/adr/0020-configuration-and-file-locations.md:20–26`). The live
  environment and PTY producers, log/training writers and terminal display are
  unchanged. The threat-model prompt seam and Medium finding distinguish the
  backstop from source exclusion and future enforcement
  (`.oss-scanner/threat_model.md:183–188,380–383`).
- The carry-forward's two defect families now fail closed. For recognized fields
  the entire candidate token must satisfy the grammar, so the separator-like
  tokens in `=>`, `|`, `>-`, doubled equals and doubled colons cannot be redacted
  as though they were complete values. A header starting inside a quoted value
  is skipped only if its end is inside that same redacted span. In
  `PASSWORD="TOKEN" = synthetic-overlap` the second header extends past the
  closing quote, so the whole item is omitted. Adjacent valid fields and a header
  wholly inside a quoted value are positive controls
  (`src/nl_shell/secret_filter.py:65–114`, `tests/test_secret_filter.py:108–155`).
- Ruled out producer-only enforcement because the brief's synthetic producer
  replaces `_state_items()` and that placement would let it bypass the filter
  (`src/nl_shell/repl.py:324–342`, `tests/test_turn_pipeline.py:122–133`). Also
  ruled out redacting the model and replay outputs independently because it
  would preserve an unfiltered `_last_input` and break the point of sharing
  the exact sent messages (`src/nl_shell/repl.py:342–345,363–369`). Environment
  denylisting would admit unexpected names, and output patterns alone cannot
  enforce ADR-0025 source exclusion.

## Red/green and test refutation

- **(a) Genuine red — yes.** The configured `engine/scripts/run-verify.sh`
  passed with 49 tests on the patch, then actually reverted the production
  hunks and ran again. All three live-boundary cases failed at the disclosure
  assertion, listing the original captured token and ambiguous value at both
  sinks. There were no setup or collection errors. The 46 new-policy vectors
  skipped on the old tree and are not the red oracle
  (`tests/test_secret_filter.py:16–71`).
- **(b) Production path — yes.** `Repl.run()` handles both the proposal and
  `:context`. The real REPL builds the backend messages; the recording backend
  only captures those messages and provides an inert response. Only the producer
  method is replaced, following `tests/test_turn_pipeline.py:122–133`.
  The test checks the actual sent JSON, requires its retained item to remain
  `untrusted`, and checks that replay contains the rendering of those exact
  messages. It also checks that the explicitly typed credential-shaped text
  stays in the user request (`tests/test_secret_filter.py:24–61`,
  `src/nl_shell/repl.py:330–345,363–369`). The clean-room retry's reuse of the
  filtered tuple follows from its placement before the retry loop, not from
  a separate retry fixture in this bundle.
- **(c) Fault present — yes.** The fixture passes the real recognized
  `TOKEN=synthetic-captured-value` next to the retained diagnostic, a
  secret-labelled screen-only item, an unknown label and a recognized ambiguous
  item through the unmodified REPL loop. The raw fixture reaches the disclosure
  boundary. With the fix, the benign diagnostic and its label survive, the
  token is replaced, and the secret-labelled and ambiguous items are absent
  (`tests/test_secret_filter.py:30–61`). Separately, environment and output
  conformance use only synthetic mappings and strings
  (`tests/test_secret_filter.py:74–169`). They do not prove anything about
  live environment capture.

## Commit readiness and suite limit

The target's actual pre-commit hook ran with all seven patch files staged in an
alternate index. Both configured gitleaks scans passed. The machine-local file
guard had no matching inputs. No formatter is configured in the target's
pre-commit config. The ADR index check found 30 ADRs and no problems, and staged
diff whitespace and main-index apply checks passed
(`.pre-commit-config.yaml:14–37`, `docs/design/adr/README.md:55–57`).
The first hook run flagged literal private-key delimiters in the synthetic tests.
The fixture now constructs markers around synthetic text at runtime and still
exercises the same production recognizer (`tests/test_secret_filter.py:102–134`).
The hook policy and its allow rules were not changed.

The patched T3 suite stopped on its first failure after 930 passes and one skip.
The existing reader HTTP-server test fails on socket creation with
`PermissionError: [Errno 1] Operation not permitted`
(`tests/test_reader.py:291` on main). Reverting the entire bundle and selecting
that same test through the T3 wrapper reproduced the identical error. No live
network is needed for C4 and the brief's criterion is verified; the whole-suite
green result remains unverified in this runner.

NEEDS-HUMAN external dependency: ipv4-loopback-bind — the builder sandbox denies the existing T3 reader test's IPv4 loopback server on both baseline and patched trees; run the full suite in a runner that can bind loopback to obtain a whole-suite verdict.
```toml
[[doctor.checks]]
id    = "ipv4-loopback-bind"
cmd   = "python3 -c 'import socket; s = socket.socket(); s.bind((\"127.0.0.1\", 0)); s.close()'"
hint  = "Run T3 in a target test environment that allows local IPv4 loopback sockets."
level = "MISSING"
```
