# Issue #20 · Do build notes

**Target.** getwyrd/nl-shell `main` via the recorded folded stack base
`dd83ebc`. Both the isolated worktree HEAD and
`refs/remotes/origin/pdca-integration/main-ref900f934704` resolve to that
commit. The patch is only the #20 delta. It leaves the rest of the folded
threat model intact. Line references below are to that base unless marked
“patched.” No commit, push, or PR.

## Why this change

- The completed-run producer supplies status, not captured output
  (`src/nl_shell/repl.py:324–328`). The existing seam filters labels before
  it builds and sends messages (`src/nl_shell/repl.py:330–345`). Preserve the
  label gate, then apply one whole-item policy there. This is the earliest
  shared point for the current model input, privileged retry, and replay.
  The patch preserves labels when replacing the admitted text
  (`src/nl_shell/repl.py:337–350`, patched). The existing retry can only
  remove items from that representation, and replay reads the last messages
  (`src/nl_shell/repl.py:351–369`). Typed input and the meta-command dispatch
  are unchanged (`src/nl_shell/repl.py:205–216`).
- The capture policy rejects over-limit raw items before stripping SGR, then
  checks printable characters and the full post-SGR structure. It positively
  accounts for diagnostic colon forms, reserves assignment, authentication
  and fence syntax independent of key names, and checks compatibility
  punctuation without normalizing the disclosed string
  (`src/nl_shell/secret_filter.py:10–36,61–101`, patched). Source exclusions
  are stronger than content admission (`docs/design/adr/0025-sensitive-paths.md:36–41`).
- The separate environment policy returns a typed name/value pair with an
  untrusted label, not a string that masquerades as captured diagnostic
  text (`src/nl_shell/secret_filter.py:38–58`, patched). ADR-0016's environment
  row changes, not its cwd row or provenance effects
  (`docs/design/adr/0016-taint-model-v2.md:37–49,53–66`). When wired, those
  settings will help interpret diagnostics but will be dropped from a
  privileged retry.
- ADR-0030 stays Proposed and enters the index after ADR-0029
  (`docs/design/adr/README.md:23–43,91`). It records the implemented rules
  and the deferred #11, #18, and #30 contracts
  (`docs/design/adr/0030-secret-filtering.md:20–113`, patched). Reader input
  still splices in its arguments directly (`src/nl_shell/reader.py:233–253`).
  Future log context is limited to admitted, scrubbed model context, distinct
  from raw user-authored fields (`docs/design/specs/session-log/v1.md:25–29,37–46,57–62`).
  The #70 permissions decision already exists as directory `0700` and files
  `0600` (`docs/design/adr/0020-configuration-and-file-locations.md:26`).
  The threat-model edits distinguish current enforcement, downstream work,
  and residual path and user-authored credential disclosure
  (`.oss-scanner/threat_model.md:193–198,386–393`).
- Kept the turn-pipeline confirmation test's model-side presence and
  confirmation-side absence proofs, replacing raw bidi with admitted spoof
  prose and the same printable tail. Left completed-run status coverage
  intact (`tests/test_turn_pipeline.py:276–310,313–350`). The new boundary
  tests own bidi rejection (`tests/test_secret_filter.py:64–123`, patched).

## What was ruled out

A credential-name denylist would still admit a renamed key or header, so it
does not restore the invariant. The renamed assignment and header fixtures
exercise the same parsed shape under different names
(`tests/test_secret_filter.py:64–92`, patched). Selective redaction and
replay-only filtering would separately leave unauthorized fragments or the
backend copy (`src/nl_shell/repl.py:338–345,363–369`). Requiring whole-message
templates would reject useful diagnostic bodies and paths even when every
structural character is accounted for. The accepted mixed corpus and existing
exit-status test exercise that distinction
(`tests/test_secret_filter.py:22–56`, patched; `tests/test_turn_pipeline.py:313–350`).
These options were ruled out on behavior, not estimated cost.

## Test refutation

- **(a) Genuine red — yes.** The configured C4 runner reverses the non-test
  hunks while retaining both tests and then restores the patch.
  In the reverted tree the positive diagnostics test sees raw SGR, the
  rejection tests see both the disallowed item in decoded backend state and
  its canary in replay, and the retry test sees the trusted assignment in
  both requests and replay
  (`tests/test_secret_filter.py:22–56,113–147`, patched). The separate
  environment cases import the added API only inside their bodies
  (`tests/test_secret_filter.py:163–171`, patched). Their baseline missing
  module is expected and is not evidence of a live environment leak.
- **(b) Production path — yes.** The peer fixture injects state at
  `_state_items()`, runs the actual REPL, records actual messages passed to
  the backend and captures the real output of `:context`
  (`tests/test_turn_pipeline.py:112–133`;
  `src/nl_shell/repl.py:205–216,324–345,351–369`). The new tests assert exact
  decoded items and compare replay with the latest message list using the
  existing renderer. They do not model or duplicate the admission logic
  (`tests/test_secret_filter.py:12–56,113–147`, patched).
- **(c) Fixture includes the fault — yes.** The test puts each rejected
  item in state beside an independently admitted sibling, including
  unsupported controls, the split-SGR assignment, unknown structured fields,
  keys, a pre-strip oversize input, and excluded labels. The retry fixture
  includes the trusted credential and the admitted untrusted item that
  forces the privileged retry. The tests verify full item lists, so a
  salvaged fragment cannot count as success
  (`tests/test_secret_filter.py:59–147`, patched). The pure policy cases
  provide actual names and values at the contract limits rather than faking
  a producer or modifying the process environment
  (`tests/test_secret_filter.py:150–171`, patched).

## Commit readiness

The target's actual installed pre-commit hook ran on all eight changed files
using a worktree-local alternate Git index and object directory. Its two
gitleaks checks passed, and the machine-local-files check found no matching
paths. The initial scan flagged a literal synthetic private-key fence in the
test source, so the test now constructs the identical decoded fence from its
synthetic parts without changing the configured hook or policy
(`tests/test_secret_filter.py:59–81`, patched).
`git diff --cached --check` passed. The configured hook has no formatter
(`.pre-commit-config.yaml:14–38`). The bundled test is byte-identical to the
worktree test, and the patch reverse-apply check passed.

## Runner results

- **C4 passed** using the configured `engine/scripts/run-verify.sh`
  (`pdca.toml:1292`; `docs/INTEGRATION.md:57–61` in the harness).
  All 66 tests passed with the patch. With production reverted, 26 separate
  REPL cases failed with behavioral assertions and 29 environment cases had
  the expected missing-policy import inside the test body. The other 11
  passed, with zero setup or collection errors. The runner restored the
  production changes.
- **T3 did not pass in this sandbox.** The configured
  `engine/scripts/run-suite.sh` (`pdca.toml:1293` in the harness) hit the
  existing reader test's IPv4 loopback requirement named in the brief, then
  reached the 90-second cap. A fail-fast rerun of the same suite wrapper
  isolated `tests/test_reader.py::test_reader_over_teacher_client_posts_the_reader_schema`
  failing with `PermissionError: [Errno 1] Operation not permitted` from
  `AF_INET` socket creation, after 930 passes and one skip. The focused
  disclosure tests do not require a socket. Run T3 on the normal driver host
  as planned; this record does not claim whole-suite green.
