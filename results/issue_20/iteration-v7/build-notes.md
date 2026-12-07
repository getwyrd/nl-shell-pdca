# Build notes — issue 20

## Scope and citations

The patch is against the local `origin/main` reference (`da545f6f1f1407992a08887ce240090a94996dcc`). The index is identical on the prepared folded base (`dd83ebca2de3aff6bcce61bb1e07260e7693dc92`), and the new path is absent on both. The only changes are the next numbered Proposed ADR, in the template's Context / Decision / Consequences format, and the index row after 0029. Target anchors are `docs/design/templates/adr.md:13–34`, `docs/design/adr/0025-sensitive-paths.md:1–10,26–41` and `docs/design/adr/README.md:35–46,87,91`. Candidate line ranges below refer to the new ADR in the patch; it has no preimage lines.

The target describes filtered environment and output tails but leaves the filter open (`docs/design/architecture/08-crosscutting-concepts.md:14–26`). The current state producer supplies only exit status, so the absence of a reproduced REPL leak does not establish a policy. The existing last-input view has no reason to become a separate capture path. The reader's response validator is downstream of its request, so response validation is not a confidentiality control (`src/nl_shell/repl.py:316–345,363–369`; `src/nl_shell/reader.py:233–253`).

## Policy review against the base and candidate

| Brief row | Clean `origin/main` — outcome of applying the case | Candidate — outcome |
| --- | --- | --- |
| Environment capture | `docs/design/architecture/08-crosscutting-concepts.md:18–26` names a filter but cannot settle unknown names or malicious values in a known name. `docs/design/adr/0016-taint-model-v2.md:37–49` settles provenance only. | ADR lines 36–58, 152–154 fix both names and values. `EXAMPLE_MODE` is absent, both unsafe `TERM` values are absent, and `TERM=xterm-256color` survives. |
| Environment rule ownership | `docs/design/adr/0025-sensitive-paths.md:26–41` owns the target's separate path and dumper rules, not the environment context allowlist. `docs/design/adr/0020-configuration-and-file-locations.md:30–44` defines the settings registry without defining a context rule. | ADR lines 48–58 choose a fixed reviewed package table with no user extension or override. The target's dumper list stays separate. |
| Ordinary captured output | `docs/design/architecture/08-crosscutting-concepts.md:18–22` calls for a tail and `docs/design/specs/session-log/v1.md:57–62` calls for scrubbing, but neither settles matches, placeholders or cuts. | ADR lines 60–103, 155–158 give a match-before-truncation rule. Detected lines and copied values are replaced, benign diagnostic text survives, and incomplete capture is omitted. |
| ADR-0025 and model views | `docs/design/adr/0025-sensitive-paths.md:19–21,36–41` already excludes secret output. It does not say which ordinary output is safe for the model or reader, and reader input is constructed before the response check (`src/nl_shell/reader.py:233–253`). | ADR lines 26–34, 105–114, 159 retain the unconditional exclusion and use only already-filtered ordinary data. `:context` renders the actual command-model input. Neither matching nor redaction changes a provenance label. |
| Whole JSONL record | `docs/design/specs/session-log/v1.md:25–29,40–62` requires scrubbing and private modes but does not state what to do with a proposal containing a covered secret or a bare duplicate. | ADR lines 116–143, 163 limit env/output-derived text to filtered context and enforce admission across all text keys and values before encoding. A duplicated detected value elsewhere rejects the line. Modes stay `0700` and `0600` and ADR-0010 use stays unchanged (`docs/design/adr/0020-configuration-and-file-locations.md:20–26,48–50`; `docs/design/adr/0010-generic-training-data-local-personalization.md:16–25`). |
| Exact typed and executed fields | `docs/design/specs/session-log/v1.md:25–29,40–46,57–62` pairs exact fields with mandatory scrubbing but gives no stored outcome for either synthetic credential. | ADR lines 123–138, 160–163 define no written line for either case or a known duplicate, and exact decoded strings for the benign case. #18 reconciles the one-record-per-turn rule before implementing the writer. |

The denylist alternative leaves both unknown names and unusual values exposed. Target-owned data is appropriate where OS paths differ but gives this shared vocabulary an unnecessary source of variation. Those alternatives were ruled out for their effect on the admission rule, not implementation cost (`docs/design/architecture/08-crosscutting-concepts.md:18–26`; `docs/design/adr/0025-sensitive-paths.md:23–30`; `docs/design/adr/0016-taint-model-v2.md:37–49`). Truncation-first was ruled out because it can retain the payload and discard the introducer. Changing a command field to a placeholder or `null` was ruled out because a present value would stop meaning exact text, or `null` would incorrectly imply nothing ran. Dropping the whole record instead trades log continuity for confidentiality while preserving text fidelity for admitted records. Residual detection limits are explicit, not claims of deployed protection (`docs/design/specs/session-log/v1.md:25–29,40–62`; `.oss-scanner/threat_model.md:130–134,376–377,380–383`; candidate lines 165–189).

## Evidence and refutation

- **(a) Genuine red?** Yes for the manual design criterion. I compared the actual unpatched `origin/main` blobs with the candidate. `git ls-tree origin/main` for the proposed path was empty and `git show origin/main:docs/design/adr/README.md` ended at 0029. Removing the new ADR and row therefore returns to the actual base examined in the left column, where the cases cannot be decided. All rows have concrete outcomes in the candidate. No runtime red→green is claimed.
- **(b) Production path?** The manual check reads the real target docs and the actual new indexed ADR, not a stand-in. No production code is changed or exercised for this criterion. The production paths that future regressions must exercise are the REPL/model and reader boundaries (`src/nl_shell/repl.py:324–345,363–369`; `src/nl_shell/reader.py:233–253`) and the real session-log writer required by `docs/design/specs/session-log/v1.md:25–62`. Candidate lines 178–189 specify those regressions.
- **(c) Fixture includes the fault?** Yes for the manual design criterion. The cases include an unknown key, an admitted key with raw credential or path content, detected ordinary output before bounding, a bare cross-stream copy, harmless screen-only output, and separate original typed and executed credential texts. The log examples also include the original bare duplicate and a benign exact record (candidate lines 145–163). These are decision inputs, not runtime fixtures or already-scrubbed data.
- The configured C4 runner returned `PDCA-UNVERIFIABLE` (77, no test shipped). No pytest file is expected. Check still needs a human to apply each brief row to the base and candidate and reject any ambiguous or contradictory outcome. Neither C4 nor a green mechanical check is policy proof.
- All six docs checker unit tests passed, as did target-base immutability, link and index checks (84 relative links, 30 indexed ADRs). These ran using the target workflow commands and an isolated index/object store. The patch also passed `git apply --cached --check` and the target's installed pre-commit hook on the two staged Markdown files. Both gitleaks checks passed. The hook config specifies no Markdown formatter (`.github/workflows/docs-checks.yml:27–78`; `.pre-commit-config.yaml:14–38`).
- The separate T3 baseline is not green here. I reran the configured wrapper with fail-fast reporting on the patched tree and on a clean archive of the folded base. Both got 930 passed and 1 skipped before the identical `PermissionError: [Errno 1] Operation not permitted` opening the IPv4 loopback server in `tests/test_reader.py:287–296`. The unfiltered candidate run finished with 1391 passed, 2 skipped and 52 failures. The output also showed sandbox denials in Unix-domain socket setup (`tests/test_teacher_client.py:158–161`; `tests/test_teacher_endpoint.py:178–182`). Rerun unfiltered T3 where both kinds of local sockets work. These are gate environment limitations, not evidence against or for the proposed policy.

NEEDS-HUMAN external dependency: ipv4-loopback-listener — sandbox denies the local socket used by T3 on both the clean folded base and candidate, so a green T3 baseline could not be produced

```toml
[[doctor.checks]]
id    = "ipv4-loopback-listener"
cmd   = "python3 -c 'import socket; s = socket.socket(socket.AF_INET, socket.SOCK_STREAM); s.bind((\"127.0.0.1\", 0)); s.listen()'"
hint  = "Run T3 in a test environment that allows binding an IPv4 loopback socket."
level = "MISSING"
```

NEEDS-HUMAN external dependency: unix-domain-listener — sandbox denies Unix socket setup used by the unfiltered T3 run

```toml
[[doctor.checks]]
id    = "unix-domain-listener"
cmd   = "python3 -c 'import os, socket, tempfile; d = tempfile.TemporaryDirectory(); s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(os.path.join(d.name, \"s\")); s.listen()'"
hint  = "Run T3 in a test environment that allows binding Unix-domain listeners and configuring their socket options."
level = "MISSING"
```

## Sign-off and Publish handoff

The Proposed ADR is partial work. Verify the commit body and draft PR body with the human before Publish. Use a standalone bare `Refs #20` in both and put the clickable [issue #20](https://github.com/getwyrd/nl-shell/issues/20) link separately in the PR Summary. Use no closing keyword or closing issue link for #20. Do not mark ready, merge, approve, or perform tracker-closing cleanup. Keep #20 open until the maintainer confirms completion evidence, including #11's M0.3 tests. #18 supplies later writer evidence, not the tracker's M0.3 sign-off (`docs/design/adr/README.md:38–46`; `.github/workflows/require-linked-issue.yml:7–16`; brief STOP discipline).
