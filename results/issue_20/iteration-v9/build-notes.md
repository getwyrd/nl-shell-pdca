# Build notes — #20, iteration 9

## Scope and rationale

The patch is against `getwyrd/nl-shell@main` at `da545f6f1f1407992a08887ce240090a94996dcc`.
Neither planned path differs on the driver's folded worktree base
`dd83ebca2de3aff6bcce61bb1e07260e7693dc92`. The two hunks add only ADR-0030 and a
single index row after `docs/design/adr/README.md:91`. The new file follows
`docs/design/templates/adr.md:13–34` and the Proposed status and indexing pattern at
`docs/design/adr/0025-sensitive-paths.md:1–10,26–41` and
`docs/design/adr/README.md:35–46,87,91` on main. Candidate citations below refer to
the new ADR (`docs/design/adr/0030-env-and-output-secret-filtering.md)) unless otherwise
specified. No runtime enforcement, settings, spec or existing ADR changes ship here.

I chose default-deny for environment capture because the set of useful names here is
small and denying known names cannot prevent an unknown credential variable from
being exposed. I compared a shared reviewed package policy with reviewed target data
and chose the package so the narrow cross-target projection cannot drift or be extended
by local settings. Target data still owns the different ADR-0025 gate and dumper rules.
See candidate :31–61 and main `docs/design/adr/0025-sensitive-paths.md:23–41` and
`docs/design/adr/0020-configuration-and-file-locations.md:30–44`.

For persistence I compared rewriting only the offending text, dropping the entire
turn, and retaining a minimal turn marker. Rewriting `input.text` or `final` would leave
non-executed text in fields with exact meanings. Dropping the entire turn would lose
the explicit taint and secret-output evidence. The marker preserves that evidence
without retaining replayable text. It requires a draft schema revision and a fail-closed
retrieval rule, not a purported v1-compatible field addition (candidate :161–195;
main `docs/design/specs/session-log/v1.md:33–55,64–67`). I did not rank these
alternatives by diff size.

## Binding decision comparison

I read the cited clean `origin/main` blobs and compared each Decision review row with
the proposed ADR in the worktree. The main index ends at 0029
(`docs/design/adr/README.md:91`). The left side below is the red document baseline
and the right side is the candidate outcome. This is the builder's read-through,
not the maintainer's sign-off or runtime red→green evidence.

| Decision | Clean main — red | Candidate — outcomes to confirm at sign-off |
| --- | --- | --- |
| Environment capture | `docs/design/architecture/08-crosscutting-concepts.md:14–26` leaves the filter open. `docs/design/adr/0016-taint-model-v2.md:37–49` assigns provenance, not capture admission. | :31–52,204–205 keep safe locale and terminal names, drop unknown and locale overrides, and drop malformed, credential-copy or private-path values. A prose `TERM` cannot enter trusted state. |
| Ownership | `docs/design/adr/0025-sensitive-paths.md:28–41` owns the target's path/dumper list, not the environment projection. `docs/design/adr/0020-configuration-and-file-locations.md:30–44` has no such setting. | :54–61 keeps shared package ownership and rejects any user override or extension, without adding a setting. |
| Ordinary capture | `docs/design/architecture/08-crosscutting-concepts.md:18–22` names the output cap but not the matcher or boundary handling. | :70–141,206–212 define compound keys, INI spacing, auth/cookie headers, path or operand cues, byte-exact copies of dropped credential env values, planned pauses, masking before clipping and bounded failure. The counted/boolean options remain exact (:215). |
| Absolute exclusion and views | `docs/design/adr/0025-sensitive-paths.md:36–41` gives the absolute label but delegates content detection. `src/nl_shell/repl.py:316–345,363–369` shows exit-status-only state and the actual last model input. `src/nl_shell/reader.py:233–253` validates the answer after sending input. | :65–69,142–149,213 preserve screen-only even for benign-looking output. The reader receives only its filtered view and `:context` shows the last command-model request without a raw capture alternative. |
| Whole JSONL record | `docs/design/specs/session-log/v1.md:40–62` delegates the scrub and establishes the fields and modes. `docs/design/adr/0020-configuration-and-file-locations.md:20–26,48–50` and `docs/design/adr/0010-generic-training-data-local-personalization.md:16–25` set modes and reuse limits, not the scrub. | :151–195,206,214–220 check all data-bearing keys and strings. Only filtered model-bound context can carry capture-derived text. Benign cwd, `cd ~/src` and ordinary prose survive, while a captured home path is masked. Checking generated markers does not rerun credential syntax against the mask itself or exempt lookalikes. |
| Exact input and final | `docs/design/specs/session-log/v1.md:40–46,57–67` promises exact semantics but does not choose safe handling for a covered credential. | :177–195,217–221 omit both fields, the proposal and duplicates on a hit and preserve both fields exactly otherwise. `api_key=curl` keeps taint without matching `curl x` as a bare copy. Omitted, missing and tainted turns are excluded from #79 retrieval. |

Candidate :223–253 records the remaining log-completeness cost, uncovered shapes and
follow-on regressions. The distinction between absolute exclusion and residual
content leakage comes from main `.oss-scanner/threat_model.md:130–134,376–383`. All
iteration-7 and iteration-8 corrections were read from the brief only.

## Refute the evidence

- **(a) Genuine red?** Yes for the manual document comparison. With the new ADR and
  row absent in the clean main blobs, none of the six rows has all its required
  decisions. In particular there is nowhere to deduce either stored exact-field
  outcome from `docs/design/specs/session-log/v1.md:40–62`. With the patch, read the
  row outcomes above against the candidate and reject any ambiguity or contradiction.
  No executable red or green was manufactured.
- **(b) Production path?** Not applicable to this docs-only change. The manual check
  reads the actual proposed policy, not a stand-in. The production paths to verify
  later are the real #11 REPL model/reader requests and #18's real writer and #79 reader
  (candidate :242–253).
- **(c) Fixture includes the fault?** Yes for the manual comparison. It contains
  actual invented originals, not pre-masked inputs, including typed and executed
  credentials, a known bare env token, a duplicate, a short payload and proposed
  command, and benign content that would fail under the rejected rules (candidate
  :204–221). These examples do not exercise runtime code.

## Verification and handoff

The configured C4 runner (`pdca.toml:1292`) returned exit 77 with
`PDCA-UNVERIFIABLE: patch ships no test` and listed exactly the two ADR paths.
The brief names no new test file. Keep policy verification with the human reviewer
per the harness's `docs/INTEGRATION.md:123–129`. No test file is shipped.

The target's configured immutability, link and ADR-index checks passed, as did six
checker tests (`.github/workflows/docs-checks.yml:27–78` on main). The patch applies
against a clean main index with `--whitespace=error-all` and reverses against the
candidate. The installed target pre-commit hook ran on both paths using an isolated
staged index, and both gitleaks checks passed. The machine-local filename hook had
no matching paths. The target's `.pre-commit-config.yaml:14–38` has no Markdown
formatter hook.

The configured T3 suite (`pdca.toml:1293`) hit the local 60-second bound.
A fail-fast rerun and a second fail-fast run with the two docs hunks actually
reverted each reported 930 passed, one skipped, and the same first failure:
origin/main `tests/test_reader.py:291` could not create its localhost TCP socket
(`PermissionError: [Errno 1] Operation not permitted`). The docs patch was
reapplied after the baseline run. This environment cannot certify T3. It does not
block comparing the policy documents or change the C4 result.

NEEDS-HUMAN external dependency: loopback-tcp — the configured T3 suite cannot open its localhost HTTP listener here, so no passing baseline-suite result was obtained

```toml
[[doctor.checks]]
id    = "loopback-tcp"
cmd   = "python3 -c \"import socket; s = socket.socket(); s.bind(('127.0.0.1', 0)); s.listen()\""
hint  = "Run T3 in a target worktree environment that permits IPv4 loopback TCP listeners."
level = "MISSING"
```

Do not publish from Do. At Check/sign-off, carry bare `Refs #20` into both the
signed-off commit and draft PR body, with a separate [issue link](https://github.com/getwyrd/nl-shell/issues/20)
in its Summary. Verify both artifacts with the human before Publish because the
default Publish prompt uses a closing trailer. Do not mark ready, merge or close #20
on the strength of the ADR alone. Keep #20 open until the maintainer confirms the
tracker completion evidence including #11's M0.3 tests. #18 supplies later writer
evidence. Main sources: `docs/design/adr/README.md:35–46` and
`.github/workflows/require-linked-issue.yml:7–16`.
