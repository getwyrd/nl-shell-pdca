# Issue #20 · Do handoff

The patch targets `getwyrd/nl-shell@main` at `da545f6`. The harness
worktree also contains integration changes. I checked the seven-file patch
against an index seeded from `origin/main`, including the threat model hunks,
to keep those unrelated changes out of this bundle. The unpatched and
patched citations below distinguish existing lines from new ones.

## Why this boundary

- On the target, the label whitelist admitted content unchanged from
  `_state_items()`, and the same messages were sent to the backend and
  retained for replay (`src/nl_shell/repl.py:324–345,363–369`). The patch
  filters at that point before JSON or `_last_input`, not in a producer or
  renderer. The retry selects a subset of the already filtered state
  (target `src/nl_shell/repl.py:352–360`, patched
  `src/nl_shell/repl.py:335–357`). The source exclusions and provenance
  labels are still independent of content filtering (target
  `docs/design/adr/0016-taint-model-v2.md:37–49` and
  `docs/design/adr/0025-sensitive-paths.md:36–41`).
- The reusable stdlib policy applies the canonical label whitelist before
  scanning and preserves the original label on retained text (patched
  `src/nl_shell/secret_filter.py:13–20,122–162`, replacing target
  `src/nl_shell/repl.py:32–33,336–338`). Its distinct environment API
  admits only structured `LANG` and `TERM` identifiers (patched
  `src/nl_shell/secret_filter.py:17–20,42–49`). No environment, cwd, or
  foreground byte producer is added (target `src/nl_shell/repl.py:324–328`,
  patched `docs/design/adr/0030-secret-filtering.md:18–31`).
- ADR-0030 remains Proposed (target `docs/design/adr/README.md:23–26,38–41,54–57,91`,
  patched `docs/design/adr/0030-secret-filtering.md:1–85` and
  `docs/design/adr/README.md:92`). ADR-0016 adds only an admission
  cross-reference in its environment row (target and patched
  `docs/design/adr/0016-taint-model-v2.md:46`). The threat model distinguishes
  source exclusion, today's state boundary, residual risk, and future writers
  (target `.oss-scanner/threat_model.md:183–188,380–384`). No claim is made
  that file modes, raw environment admission, or logging are enforced by a
  live producer or writer. The downstream contract carries forward the existing
  no-keystrokes, scrub-before-write and `0700`/`0600` requirements
  (target `docs/design/specs/session-log/v1.md:57–62` and
  `docs/design/adr/0020-configuration-and-file-locations.md:20–26`,
  patched `docs/design/adr/0030-secret-filtering.md:64–75`).

## Carry-forward and alternatives

- Round 1. Headers are inspected against the original text. A header starting
  in an earlier replacement but extending beyond it causes omission, including
  the shared closing quote in `PASSWORD="TOKEN" = fixture`. Separator-like
  or punctuation-only bare values also cause omission instead of masking the
  separator and retaining a potential value (patched
  `src/nl_shell/secret_filter.py:59–95,122–153` and
  `tests/test_secret_filter.py:95–106`).
- Round 2. A quoted key is recognized even immediately after other characters.
  An opening quote around an assignment with an unquoted key causes omission.
  A one- or two-hyphen option prefix at a whitespace/start boundary is
  recognized without admitting dotted or hyphenated key suffixes. The bare
  lexer stops only at ASCII whitespace or documented closing punctuation.
  Non-ASCII value characters and punctuation followed immediately by more
  nonseparator text cause omission (patched
  `src/nl_shell/secret_filter.py:22–39,52–95,143–145` and
  `tests/test_secret_filter.py:79–113`).
- I ruled out filtering only the current state producer because the boundary
  can receive other producers' prelabelled state. I also ruled out independently
  filtering `:context`, which would leave the backend request unaffected.
  Applying the policy once preserves the single-payload invariant and handles
  the retry (target `src/nl_shell/repl.py:324–345,352–369`). I did not use an
  environment denylist or model-assisted redaction. A denylist would admit
  unknown variable names and model-assisted redaction would disclose raw input
  before the filter (patched `docs/design/adr/0030-secret-filtering.md:18–26,77–85`).

## Refuted the regression

The configured `engine/scripts/run-verify.sh` ran in the supplied worktree.
My first green run exposed a fixture error: the scripted reader exhausted its
iterator without raising the REPL's EOF signal. I changed it to raise
`EOFError` on exhaustion (target `src/nl_shell/repl.py:185–200`, patched
`tests/test_secret_filter.py:26–32`), then reran the configured wrapper.

- **(a) Genuine red? Yes.** The wrapper reverted the production hunks with
  the test retained. Both cases failed at the raw credential assertion with
  `fixture-only-credential` present in the backend input and in the rendered
  `:context` respectively. The 38 new-API vectors skipped on red, with no
  import or collection errors. With production restored the wrapper reported
  40 passed (patched `tests/test_secret_filter.py:19–73`; configured command
  `../nl-shell-pdca/docs/INTEGRATION.md:51–62`).
- **(b) Production path? Yes.** Following target
  `tests/test_turn_pipeline.py:122–133`, the test supplies a scripted reader
  and `RecordingStub`, monkeypatches only the state producer and drives
  `Repl.run()`. The stub records the actual messages passed to `complete()`
  (target `src/nl_shell/backend.py:51–72` and
  `src/nl_shell/repl.py:185–216,330–369`, patched
  `tests/test_secret_filter.py:26–62`).
- **(c) Fixture includes the fault? Yes.** The eligible item contains the raw
  `TOKEN` value next to the diagnostic. A separate item is marked `secret`
  and a trusted item contains a truncated private key. The green assertions
  exclude the raw values, keep the diagnostic attached to `untrusted` in
  the captured request, and check that `:context` replays that same payload
  (patched `tests/test_secret_filter.py:20–62`). Environment cases are
  synthetic policy vectors only (patched `tests/test_secret_filter.py:152–173`).

## Commit readiness

The patch applies cleanly to the target index, `git diff --cached --check`
was clean, and the standalone test is byte-identical to the test in the patch.
I ran the activated target pre-commit hook against the staged contribution
using an alternate index and object directory inside the worktree. Both
gitleaks checks passed and no machine-local filenames matched (target
`.pre-commit-config.yaml:14–38`). The staged-tree ADR index and Markdown link
checks passed (target `docs/design/adr/README.md:54–57`).

The project suite runner passed all 48 selected secret-filter and turn-pipeline
cases. The whole-suite attempt timed out after starting the runtime tests.
A fail-fast rerun located a sandbox failure after 930 passes and one skip:
creating the existing reader test's loopback HTTP socket raised
`PermissionError: [Errno 1] Operation not permitted` at target
`tests/test_reader.py:287–291`. The same test failed the same way through the
project runner with the production patch reverted. This does not block the
two-sink regression, but the full suite needs a runner that can bind loopback.

NEEDS-HUMAN external dependency: ipv4-loopback-listen — the sandbox denied creation of the reader suite's loopback HTTP socket with and without the patch, so full-suite green evidence is unavailable here

```toml
[[doctor.checks]]
id    = "ipv4-loopback-listen"
cmd   = """python3 -c 'from http.server import HTTPServer; s = HTTPServer(("127.0.0.1", 0), lambda *_: None); s.server_close()'"""
hint  = "Run the suite in an environment that permits binding an ephemeral IPv4 loopback port."
level = "MISSING"
```
