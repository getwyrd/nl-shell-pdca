# Design proposal — issue 48 / GPU-aware installer with signed weights

- **Slug:** gpu-aware-installer-signed-weights
- **Kind:** enhancement (design proposal, split parent)
- **Milestone:** M5 — Packaged release, M5.2
- **Goal:** An Ubuntu 26.04 user can install the correct local model backend and only authenticated, digest-matching GGUF weights, and see the active backend in `:status`.
- **Success criterion:** This bundle is decomposed into the two ordered briefs in `split-proposal.md`; no patch ships from the parent. Issue 48's product criterion remains an installer that selects the ADR-0019 backend on real M5 matrix machines, refuses weights with the wrong SHA-256 or an unauthenticated manifest before any load, and reports what actually runs in `:status`.
- **Falsifiability:** Check decomposition against the two materialised child briefs and lineage. Each child has its own runnable C4 red. The real installer acceptance is separately tested on the NVIDIA, AMD Vulkan and CPU-only release matrix documented in the second child. No host fixture counts as matrix evidence.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Scope:** Decomposition only. Authenticated weight installation first, then installer/backend integration, privilege documentation and real matrix evidence. Out of scope for the parent bundle: any implementation or test patch. Out of scope across both children: training, quantization (#47), package and hosting channel selection (#50), reference harvest (#49), full quality and latency evaluation (#51), and a new serving protocol.
- **Difficulty:** high
- **External dependencies:** none
- **Test file:** No parent patch. The children ship `tests/test_model_install.py` and `tests/test_installer.py` respectively.
- **Citations expected:** Target and XDG resolution in `src/nl_shell/cli.py:55-64` and `src/nl_shell/config.py:43-52`; session-local status composition in `src/nl_shell/cli.py:91-106` and `src/nl_shell/input_modes.py:77-93`; design and trust anchors as listed in the child briefs.
- **Prior-art check (triage cycles):** On `origin/main` at `262c116`, the affected paths show the existing target selection (4c755f2), transport/status wiring (5f97ee4), serving and backend ADRs (03251e4) and threat-model revision (e00863a). No installer, signed model manifest, runtime activation unit or installer regression was found on the expected paths. The open PR list was empty and the only closed, unmerged PR (#227) changed an unrelated workflow. See the child briefs for searched paths.
- **Disposition hint:** split

## Motivation

Issue 48's design review treats unverified weights as a Critical risk. Digest checking alone is not trust if the digest comes from the same untrusted download source. Also, current `:status` describes Unix-socket versus teacher transport, not CUDA, Vulkan, ROCm or CPU activity.

## Design

Use the [split proposal](split-proposal.md) for the two implementation briefs. ADR-0023 and ADR-0020 define target and storage conventions. ADR-0008, ADR-0018 and ADR-0019 establish GGUF, the user-scoped local server and the backend order. Issue 48's review and the amended threat model provide the separate signature requirement. Package a maintainer-provided public key and use Minisign for authentication. Keep the final real-machine smoke evidence in the second child before accepting it as done so the split does not silently drop it.

## Alternatives considered

One bundle would entangle a security-sensitive publication path with runtime selection, service status and hardware validation that the current gate cannot itself perform. Trusting a remotely supplied checksum alone or treating a mocked inventory as hardware validation fails the tracker criterion.

## Impact & compatibility

No product changes in this parent bundle. Preserve explicit development-teacher behavior, XDG user ownership and offline startup after install in the children.

## Open questions

Release GGUF export and the llama.cpp pin are tracked in #47. Package and asset channel are tracked in #50. The final child needs the release public key, signed assets and access to the matrix before its product acceptance. #51's amended matrix supplies the minimum release configurations, and other listed cards remain community-verified rather than certified without evidence.

## STOP discipline

Draft only until human Check sign-off. The split parent builds and publishes no patch.
