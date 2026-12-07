<!-- pdca:split-proposal v1 -->
# Split proposal — issue 48

## Why this slice is oversized

Authenticating and committing model files is a security boundary with a deterministic file-and-signature repro. Selecting and starting a backend, documenting privilege and reporting the active runtime is a separate deployment boundary. The release claim still needs hardware evidence against the integrated installer. The split does not replace that evidence with fixtures.

## Wave sketch

The authenticated weight install ships first. The integrated installer consumes that contract and updates the same threat model, so it belongs in the next wave. Do not duplicate the trust implementation in the second wave. #47 and #50 supply release assets, package/channel and the llama.cpp pin, not prerequisite diffs in this run.

<!-- pdca:child child-1 -->
# Install only authenticated target model weights

- **Slug:** authenticated-target-model-install
- **Kind:** enhancement (design proposal)
- **Milestone:** M5 — Packaged release, M5.2 child of #48
- **Goal:** Establish the target model download and publication boundary the GPU-aware installer can call without ever exposing unverified files to the runtime.
- **Success criterion:** With the real Minisign verifier and an explicitly trusted fixture key, the installer accepts a signed target manifest and places only byte-for-byte size- and SHA-256-matching artifacts in the target's XDG model location. Missing, invalid or wrong-key signatures, a modified manifest, a wrong target or invalid manifest, and wrong-size or wrong-checksum downloads are refused before publication or load; a previously verified installation remains unchanged on failure.
- **Falsifiability:** C4 on the ordinary host runs `tests/test_model_install.py` without GPU/VM markers, using isolated XDG dirs, signed test fixtures and deterministic local fixture bytes at the download boundary. Use real Minisign, not a mock verifier. With production reverted, the positive install must fail in the executed test body because no installer is present. Resolve the new install entry point during the test call (or invoke it through a subprocess), never import it during collection. A nonzero process exit alone does not pass negative cases: assert the rejection reason and untouched final state. Include equal-length corruption to isolate the SHA-256 check from the size check.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Scope:** Authenticated target manifest consumption, download and atomic promotion of verified weights, explicit installer-return contract and same-PR threat-model update. Out of scope: GPU detection, starting a service or parsing GGUF, credentials/release-key issuance, publishing release artifacts and selecting the distribution channel (#50). No runnable release install entry point with a test key or unsigned fallback.
- **Difficulty:** medium
- **Repro instruction:** From the target checkout, use `python3 -m pytest -q tests/test_model_install.py` once the regression is authored. In a temp XDG tree feed a signed manifest and bytes, then repeat with an equal-length alteration, altered or wrong-key manifest and an already verified artifact. On the base there is no verified install entry point or target model manifest.
- **External dependencies:** `minisign`
- **Test file:** tests/test_model_install.py
- **Citations expected:** Mirror the existing exact-target selection boundary in `src/nl_shell/cli.py:55-64`, rather than treating a near OS match as equivalent. Cite ADR-0023 at `docs/design/adr/0023-os-targets.md:37-54` and `:57-71` for target manifest schema and install-only download. Cite ADR-0020 at `docs/design/adr/0020-configuration-and-file-locations.md:18-29` for XDG data and `.oss-scanner/threat_model.md:43-45`, `:53-55`, `:87-89` and `:215` for supply-chain trust and privileges.
- **Prior-art check (triage cycles):** Searched `src/nl_shell/model_install.py`, `src/nl_shell/installer.py`, `targets/ubuntu-26.04/model.toml`, `tests/test_model_install.py`, `.oss-scanner/threat_model.md`, `src/nl_shell/targets.py` and prior install-script paths on main. The design and target-loader commits exist (e00863a and 4c755f2); no existing verifier or affected-path open or unmerged PR was found.
- **Disposition hint:** new-feature

## Motivation

A download can carry a correct checksum for the wrong bytes if the download service supplies both. The installed model must not cross into a parser on that basis.

## Design

Authenticate the manifest bytes before trusting URLs, sizes, digests or choosing an artifact. Verify using an explicit key from the package trust boundary and an Ed25519 detached Minisign signature compatible with the installed 0.12 verifier. Treat manifest and signature as untrusted network input, and keep unverified bytes separate from install-visible paths. Publish only verified artifacts and return the trusted identity needed for later activation/reuse. A fixture key is confined to tests. The production integration must provide the package key independently of the artifact channel and fail closed if it is missing. Do not introduce a custom cryptographic verifier. [Minisign verification format and CLI](https://jedisct1.github.io/minisign/)

## Alternatives considered

A checksum or a key fetched with the model does not provide an independent trust root. Sigstore was allowed by the issue; the explicit packaged Minisign key fits the current Ubuntu verifier and needs no online verification service.

## Impact & compatibility

Temporary or rejected downloads are never promoted to active paths; an existing verified install stays usable. The child introduces no background downloads, runtime dependency on live network or privileged install actions.

## Open questions

The release key and channel-specific metadata are integration inputs, not invented during this child. The final package shipping and hosting choice remains with #50.

## STOP discipline

Draft only until human Check sign-off.
<!-- pdca:end child-1 -->

<!-- pdca:child child-2 -->
# Select and expose the active local model backend

- **Slug:** gpu-aware-installer-runtime-status
- **Kind:** enhancement (design proposal)
- **Milestone:** M5 — Packaged release, M5.2 child of #48
- **Goal:** Make the installer compose verified weights with the ADR-0019 backend decision and ADR-0018 user runtime, and expose the measured active backend in `:status`.
- **Success criterion:** In unmarked integration tests the installer selects and configures CUDA on supported NVIDIA, Vulkan by default on supported AMD with no ROCm requirement, ROCm only on explicit opt-in when available, and CPU on unsupported or absent acceleration. It uses only authenticated weights, records the short successful-backend benchmark, and `:status` reports the backend that actually started (or unavailable, not the configured preference) while retaining the separate development-teacher status. No rejected weight reaches startup, restart or benchmark, including a previously installed file that no longer matches the manifest. The real-machine release acceptance below is also required before accepting this child as delivered.
- **Falsifiability:** The ordinary C4 pytest process runs `tests/test_installer.py` unmarked with isolated XDG roots, verified signed fixture bytes and deterministic inventory, service and benchmark responses at their external boundaries. Assert the real installer choice and command/status output, not the stubbed values in isolation. On the wave base (main plus the authenticated-install child), the existing `cli.main` has only the transport description and no installer-to-runtime backend path; `:status` and installation assertions fail in the test body with this child's production files reverted. Import new production symbols only at test execution, not collection. Matrix evidence requires real Ubuntu NVIDIA CUDA, AMD Vulkan and CPU configurations, not these fixtures.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Depends on:** child-1
- **Ordering note:** Builds on the first child's verified-model install contract and follows its edits to the shared threat model. The driver folds that child onto this wave's base. No additional inter-child file conflicts.
- **Scope:** Local installer entry point and ADR-0019 policy, verified-model activation through the per-user local service boundary, short backend smoke benchmark, active/unavailable backend status, threat model and root-step documentation. Out of scope: selecting package or hosting channel (#50), quantization or training (#47), full M4.2/performance evaluation (#51), reader behavior changes, or teacher transport changes. Do not certify untested cards. Publish the design as an nl-shell proposal per the project's design process.
- **Difficulty:** high
- **Repro instruction:** After shipping the regression, run `python3 -m pytest -q tests/test_installer.py`. Exercise default AMD with both capabilities, installed ROCm opt-in, unsupported ROCm opt-in falling back to Vulkan without blocking release, NVIDIA CUDA and its supported Vulkan alternative, CPU-only, and service activation failure. Exercise the actual REPL status path as in the cited peer test. Verify unsigned/mismatched weights cannot reach the recording runtime. Reopen with the network disabled and a previously installed weight changed to confirm it cannot start on restart.
- **External dependencies:** `minisign`; for off-gate release evidence only, actual Ubuntu 26.04 NVIDIA CUDA, AMD Mesa Vulkan and CPU-only systems with user systemd, project-pinned llama-server builds and the signed GGUF release package from #47/#50. This multi-machine topology is not detectable with the local single-host GPU doctor probe.
- **Test file:** tests/test_installer.py
- **Citations expected:** Mirror session status composition in `src/nl_shell/cli.py:91-106`, not a new global status path; `src/nl_shell/input_modes.py:77-93` documents the callable contract and `tests/test_backend.py:547-577` is the peer scripted REPL status test. Backend order and benchmark come from `docs/design/adr/0019-gpu-backend-order.md:27-47`; service and availability from `docs/design/adr/0018-model-serving-and-wire-format.md:30-36` and `:51-58`; package/weight trust and privilege from `.oss-scanner/threat_model.md:43-45`, `:87-89` and `:215`. Cite the first child's actual verified-install callsite on the folded wave base.
- **Prior-art check (triage cycles):** Main path history for `scripts/install.sh`, `src/nl_shell/{installer,cli,repl,config,backend,input_modes,teacher_client}.py`, `targets/ubuntu-26.04/`, `tests/{test_installer,test_cli,test_backend,test_targets,test_teacher_endpoint}.py`, `pyproject.toml`, `docs/design/proposals/` and `.oss-scanner/threat_model.md` shows ADRs and old transport status, no hardware-selection/activation status implementation. No affected-path open or unmerged PR was found. Adjacent open work: #47, #49, #50 and #51.
- **Disposition hint:** new-feature

## Motivation

A correct backend preference is not enough if the actual runtime fails or falls back. Report what runs and preserve safe model activation and offline use.

## Design

Keep selection and activation user-scoped. Follow the proposed order in ADR-0019 as selected by issue 48: NVIDIA CUDA where supported, AMD Vulkan by default, optional ROCm only on explicit request and a usable installed stack, CPU last. Do not auto-install or auto-elevate for vendor drivers. Document precisely which optional package steps need root. Keep the local Unix-socket service and CPU fallback policy consistent with ADR-0018. Run the short benchmark against verified weights only; expose recorded backend and benchmark without mistaking a stale preference or failed start for an active backend.

## Real-machine release acceptance

Keep this child open until the human has dated installer smoke evidence from the minimum M5 release matrix from #51's design review: the NVIDIA development card (CUDA), the Framework AMD iGPU or borrowed Radeon (default Vulkan, as required by #48), and CPU-only. On each, record the installed package, pinned server, device/driver, signature and verification outcome, selected and started backend, short benchmark and matching `:status` output. On at least one, demonstrate the installer refusing an altered file against the signed SHA-256, leaving the previous verified install intact and not launching the altered candidate. Record commands and outputs in the C7 `manual-validation.md` evidence; cite #51 where the same run is used, but do not substitute its eval targets for these installer checks. If ROCm is unavailable or fails its opt-in smoke, record that and use AMD Vulkan as the release path. Mark additional cards in architecture §7.2 as unverified unless independently tested. A green local C4 or T3 alone is not grounds to accept this child or close #48 as shipped.

## Alternatives considered

Inferring the active backend from the selected preference would misreport a failed launch or fallback. Requiring ROCm for AMD contradicts the reviewed default and the non-blocking release treatment.

## Impact & compatibility

Preserve current target handling, separate developer-teacher transport status, normal user privileges and no runtime model download. Keep threat-model changes aligned with the actual installer activation boundary and privileged operations.

## Open questions

#47/#50 must supply the pinned release build, signed distribution inputs and the package public key. If the machines or those inputs are unavailable at sign-off, report the matrix item as blocked and keep the child open.

## STOP discipline

Draft only until human Check sign-off.
<!-- pdca:end child-2 -->
