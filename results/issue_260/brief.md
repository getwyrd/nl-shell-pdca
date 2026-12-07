# Install only authenticated target model weights

- **Slug:** authenticated-target-model-install
- **Kind:** enhancement (design proposal)
- **Milestone:** M5 — Packaged release, M5.2 child of #48
- **Goal:** Give the GPU-aware installer a target-scoped boundary that publishes or vouches for only authenticated model weights.
- **Success criterion:** With real Minisign and an explicit trusted fixture key, install a candidate from the selected target's signed package manifest only when its byte count and SHA-256 match. Reject a missing trusted key, a missing, invalid or wrong-key signature, a changed or invalid manifest, a signed `target_id` unequal to the selected `Target.id`, and a wrong-size or wrong-hash candidate without publishing it or changing a previously verified installation. Offline reuse of an installed candidate returns the verified identity only when the local bytes still match the same authenticated metadata, and never downloads anything.
- **Falsifiability:** C4 runs new, unmarked `tests/test_model_install.py` on a host with real Minisign, isolated XDG roots, checked-in test public keys and pre-signed fixture manifests, and a deterministic local download boundary. Do not commit any signing private key or generate keys interactively. Missing Minisign fails setup clearly, never skips and never counts as evidence of rejection. With this child's production reverted, the positive install test must execute and fail to obtain a published file and matching identity. Resolve the new callable in the test body, not at collection or fixture setup. Assert specific rejection reasons, no fetch on invalid trust/manifest input or offline reuse, and that staged bytes are not visible at the published path during download or after refusal. Use wrong-target and schema-invalid fixtures signed by the trusted fixture key, plus equal-length corrupt bytes, to distinguish target, schema and SHA-256 failures from signature and size failures.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Ordering note:** First wave. #48 is the parent tracker, not a build prerequisite. #261 consumes this boundary in the next wave.
- **Scope:** Consume a signed target manifest, download and atomically publish verified weights, and expose an offline revalidation contract for #261. Amend Proposed ADR-0023 and the threat model to describe the actual signed package-manifest boundary. Provision Minisign in both target CI jobs that run pytest. Out of scope are GPU detection, service activation and load-time integration, release key loading or issuance, production artifact publication and choosing a distribution channel (#50). No production fixture key or unsigned fallback.
- **Difficulty:** medium
- **Repro instruction:** Once the regression is authored, run `python3 -m pytest -q tests/test_model_install.py` from the target checkout. Install from signed fixture metadata into a temporary XDG tree, then repeat with the rejection cases above and verify the old install remains intact. Revalidate offline, first with matching bytes and then with same-length corruption. Main has no model installer or target model manifest.
- **External dependencies:** `minisign`
- **Test file:** tests/test_model_install.py
- **Citations expected:** Take the expected id from `selection.target.id`, as `src/nl_shell/cli.py:55-64` and `:77-80` do, with `Target.id` defined in `src/nl_shell/targets.py:80-92`. Cite Proposed ADR-0023 at `docs/design/adr/0023-os-targets.md:37-44` and `:57-69` for packaged metadata and install-only download, ADR-0020 at `docs/design/adr/0020-configuration-and-file-locations.md:18-29` for XDG data, and `.oss-scanner/threat_model.md:43-45`, `:55`, `:87-89` and `:215` for the trust boundary. Both pytest invocations are in `.github/workflows/tests.yml:12-25` and `:30-58`.
- **Prior-art check (triage cycles):** Rechecked main (`262c116`) path history and open/closed-unmerged PR file lists for `src/nl_shell/{model_install,installer,targets}.py`, `targets/ubuntu-26.04/`, `tests/test_model_install.py`, `scripts/install.sh`, `.github/workflows/tests.yml`, ADR-0023 and `.oss-scanner/threat_model.md`. `e00863a` revised the threat model and `4c755f2` implemented target selection. No existing installer verifier or overlapping open or closed-unmerged PR was found.
- **Disposition hint:** new-feature

## Motivation

ADR-0023 already separates the target manifest from the weight host. A checksum from that packaged manifest is not a checksum supplied by the weight host. This slice keeps that separation and adds the explicit signature verification required by the [#48 design review](https://github.com/getwyrd/nl-shell/issues/48), so the installer authenticates the exact metadata it will use before fetching weights.

## Design

Keep `targets/<id>/model.toml` on the package side with its detached `.minisig` sidecar and an independently trusted package public key. Do not discover or fetch the manifest, signature or key from the weight URL. Verify the raw manifest bytes before trusting its fields and require its signed `target_id` to equal the selected `Target.id` exactly. Document the sidecar, required target binding and key provenance in Proposed ADR-0023 without changing its status. Stage candidate bytes away from published paths and promote only verified artifacts.

The contract for #261 takes the selected target, local manifest and signature, and an explicit trusted public key supplied by the caller. Missing or unusable key material is a refusal at this boundary. A successful install or offline revalidation returns the verified local path plus authenticated target/artifact identity, size and digest. A refusal returns no activatable path. Offline revalidation authenticates the local manifest and checks the installed candidate, with no network fallback. The caller owns loading the release package key and starting a service. Use Minisign rather than a custom verifier.

## Alternatives considered

Package-pinned hashes alone would protect against substitution by the weight host, but would omit the signed-manifest requirement in #48. A key fetched with the weights would defeat that requirement. The same review allows Sigstore. Minisign is sufficient for local verification without an online verification service.

## Impact & compatibility

Temporary or rejected downloads are never promoted to active paths; an existing verified install stays usable. The child introduces no background downloads, runtime dependency on live network or privileged install actions.

## Open questions

The release public key, signed production manifest and actual hosting choice are packaging inputs, not invented during this child. #50 owns distribution.

## STOP discipline

Draft only until human Check sign-off.

Plan-review response: Verified the [child issue](https://github.com/getwyrd/nl-shell/issues/260) and comments, the staged #48 design-review record, and local split lineage. Kept the signed-manifest requirement and made the ADR amendment, key/verifier boundary and first-wave contract explicit.
