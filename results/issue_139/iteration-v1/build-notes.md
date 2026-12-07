# Issue #139 — Do build notes

Target is `getwyrd/nl-shell@main` at `da545f6f1f1407992a08887ce240090a94996dcc`.
Citations to existing files use that base. Citations to the new files, and to
the new threat-model paragraph, use line numbers after applying the bundle.

## Why this change

- The target already exists, with Ubuntu's OS match and `["dpkg", "-S"]` package-owner
  query (`targets/ubuntu-26.04/target.toml:22–29`). The checkout selector reads only
  `target.toml`, uses a repository-relative root and does not establish a privileged
  ownership boundary (`src/nl_shell/targets.py:1–12,27–29,145–169`). The query is
  relevant to live verification under `docs/design/specs/policy-gate/v1.md:197–199`,
  not evidence that the checkout is trusted or that the query is called today.
- Add 45 reviewable data entries with only the §6.2 fields, selected using the
  §6.3 exclusions rather than taking the §6.4 summary as an exhaustive list of
  safe flags (`docs/design/specs/policy-gate/v1.md:140–185`,
  `targets/ubuntu-26.04/allowlist.toml:23–315`). Each retained form has its package
  manual or Bash reference adjacent to the data. In particular, Ubuntu can use
  both Rust and GNU implementations, so the positive list uses common spellings
  rather than allowing every option from one implementation. Human entry review
  remains required by `docs/design/specs/policy-gate/v1.md:239–244`.
- Trust covers the installed root, the selected directory, and all consumed
  inputs (metadata and owner query, policy, sensitivity data, prompts and any
  conformance input used for trust), including ancestor and symlink protection.
  Only the selected target is eligible, with no inheritance or fallback, and
  an unverifiable boundary or policy means no live read-only eligibility. This
  is a proposed requirement for #12/#198, not a feature of the current loader.
  It is recorded at `targets/ubuntu-26.04/allowlist.toml:7–21` and in the Trusted
  list (`.oss-scanner/threat_model.md:97–109` on main, new item at
  `.oss-scanner/threat_model.md:110–119`). The complete gate still applies
  (`docs/design/specs/policy-gate/v1.md:55–77,142–145,189–210`). An unchanged §7.5
  snapshot does not isolate `LD_AUDIT` or program-specific settings. The classifier
  and live-resolution floors remain unchanged (`src/nl_shell/gate/rules.py:26–28`,
  `src/nl_shell/gate/live.py:12–19`).
- T2 is Plan evidence only. The brief records that the advisory already covers
  `targets/*/*.toml` at `engine/scripts/check-threat-model-touch.sh:26`. No PDCA
  render, T2 gate, target consumer or live-resolution change is bundled.

## What I tried and ruled out

- I tried a positive, version-specific translation of the candidate rows. The
  simple operand caps protect the four bare environment/host/clock queries and
  the single-input file filters. `tr` takes up to two character-set operands,
  not file paths. `date +FORMAT` would need a way to distinguish a format from
  a setter operand (`targets/ubuntu-26.04/allowlist.toml:165–208,281–304`,
  `docs/design/specs/policy-gate/v1.md:146–155,164–170`).
- I reviewed whether the §6.4 APT and NVIDIA query forms could be retained. The
  APT manuals document configurable cache paths and program configuration. An
  empty option list does not disable environment/system configuration or prevent
  cache generation. NVIDIA documents that a query can involve device
  initialization and that the tool can modify device files when run as root.
  Neither default configuration, persistence nor caller privilege is a §6.2
  constraint. Likewise, a negative output flag list cannot prevent default
  `sort` spill, `strings` response-file argument expansion, or file reads hidden
  inside a jq filter (`targets/ubuntu-26.04/allowlist.toml:326–350`,
  `docs/design/specs/policy-gate/v1.md:146–155,164–166,177–180`).
- I ruled out a CLI-only fix for the pager, driver and tool-library cases
  because the omitted variables are not checked by §7.5 and §6.2 cannot require
  a no-pager option. I also ruled out representing `command -v` as an optional
  flag or treating the initial `ip` word as enough to deny a second-level verb
  (`targets/ubuntu-26.04/allowlist.toml:317–325`,
  `docs/design/specs/policy-gate/v1.md:146–155,171–175,200–205`).
- I ruled out an in-folder digest as a trust root because someone able to
  replace the folder can also replace the digest. I ruled out extending the
  grammar or modifying §7 because the brief is a data slice, and a §7 change
  requires v2. These are trust and scope decisions, not a comparison of diff
  sizes (`docs/design/specs/policy-gate/v1.md:142–155,239–244`,
  `.oss-scanner/threat_model.md:110–119` after the patch).

## Forced test refutation

- **(a) Genuine red — yes.** The project's initial focused host-pytest
  reproduction failed at the missing-file assertion before the data existed.
  Then the configured C4 runner ran the finished test with the patch applied,
  reverted the production changes while keeping the test, and ran it again.
  With the patch, pytest ran one test and passed. With it reverted, pytest ran
  one test and failed at `tests/test_target_allowlist.py:102` with
  `missing Ubuntu policy data`, with zero collection/setup errors. C4 restored
  the patch and reported PASS. Runner references are
  `CONTRIBUTING.md:29–31`, wrapper `docs/INTEGRATION.md:57–61` and
  `pdca.toml:1287–1293`.
- **(b) Production path — yes for this data slice.** The test opens and parses
  the shipped `targets/ubuntu-26.04/allowlist.toml` with standard-library
  `tomllib` in the test body (`tests/test_target_allowlist.py:7,101–104`).
  The expected dictionary and deny cases are independent literals, not an
  alternate parser or a runtime-consumer mock
  (`tests/test_target_allowlist.py:9–98,106–124`).
- **(c) Fixture includes the fault — yes.** Both legs point at the same actual
  selected OS folder and filename, not a curated copy. Reverting the patch
  leaves the existing target metadata in place but removes the missing policy
  member (`targets/ubuntu-26.04/target.toml:22–29`,
  `tests/test_target_allowlist.py:7,102–104`). With the data present, the test
  checks exact shapes and omissions, not merely file presence
  (`tests/test_target_allowlist.py:106–124`).

The target's configured pre-commit hook ran against all three staged patch paths
using an isolated index in the worktree. Both gitleaks modes passed and the
machine-local-file check had no matching paths (`.pre-commit-config.yaml:14–38`).
The target hook configuration contains no formatter. The staged diff passed
`git diff --check` and the bundle test matches the patched test byte-for-byte.

This evidence does not establish live eligibility or trust-boundary enforcement.
No runtime external dependency is needed for C4.

## Whole-suite environment

The configured T3 suite finished with 1,358 passed, 2 skipped and 52 failures
in the existing reader and teacher integration tests. The fail-fast run showed
the first failure at TCP socket creation for HTTPServer on `127.0.0.1`
(`tests/test_reader.py:291` on main). The full run also showed
`PermissionError: [Errno 1] Operation not permitted` for teacher test TCP and
Unix socket setup (`tests/test_teacher_client.py:158–161`,
`tests/test_teacher_endpoint.py:181` on main). These restrictions do not block
C4 or the data criterion, but no whole-suite green was established here.

NEEDS-HUMAN external dependency: local-test-sockets — sandbox denies the IPv4 and Unix-domain listener operations needed by the existing reader and teacher integration tests, so T3 cannot establish a full-suite pass here

```toml
[[doctor.checks]]
id    = "local-test-sockets"
cmd   = '''
python3 -c '
import socket
import tempfile
with socket.create_server(("127.0.0.1", 0)):
    pass
with tempfile.TemporaryDirectory() as work, socket.socket(socket.AF_UNIX) as sock:
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(work + "/s")
    sock.listen()
'
'''
hint  = "Run T3 in the intended environment with IPv4 loopback and Unix-domain test listeners allowed."
level = "MISSING"
```
