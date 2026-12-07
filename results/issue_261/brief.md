# Select and expose the active local model backend

- **Slug:** gpu-aware-installer-runtime-status
- **Kind:** enhancement (design proposal)
- **Milestone:** M5 — Packaged release, M5.2 child of #48
- **Goal:** Compose #260's verified weights with ADR-0019's backend policy and ADR-0018's user service, and show the result of the installer's last activation in `:status`.
- **Success criterion:** The installer configures CUDA by default on supported NVIDIA with Vulkan as a supported option, Vulkan by default on supported AMD, ROCm only on explicit opt-in with usable installed support, and CPU when no eligible acceleration is available. Installer-managed start, restart and benchmark consume only candidates verified by #260, including an offline integrity recheck of installed bytes before reuse. Record the backend that actually started and its short benchmark result, or that no backend started. The local REPL displays the recorded outcome, not configured preference or live health, without changing its existing endpoint, transport or development-teacher status.
- **Falsifiability:** C4 runs new, unmarked `tests/test_installer.py` using isolated XDG roots, #260's real Minisign verification with signed fixtures, and deterministic fakes only at inventory, service and timing boundaries. Assert the installer decision, start/benchmark requests and their absence for rejected weights. Exercise the existing `cli.main` scripted REPL path with an equivalent preseeded successful or failed activation record that does not import a new module at collection or setup. On the folded wave base with only #261 reverted, `:status` still runs but lacks the required `installer backend:` line. This assertion provides behavioral red independent of any missing new installer module. Green must also exercise genuine installer-produced activation records, not only preseeded ones.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Depends on:** 260
- **Ordering note:** #260 is a build prerequisite, not code presumed to be on main. Start #261 only once #260's accepted result is present on the driver-folded base. #261 consumes its install/revalidation API and inherits its CI setup. Both touch the threat model, so the existing dependency also orders that overlap.
- **Scope:** Implement one installer activation flow, including backend choice, verification before per-user service launch or restart, a short benchmark, a recorded activation result in `:status`, and corresponding threat-model and root-step documentation. Out of scope are live health polling, background retry, automatic runtime CPU failover or REPL unavailable-state behavior from ADR-0018 §7, changing teacher transport or reader behavior, release packaging and hosting (#50), training/quantization (#47), full performance evaluation (#51) and publishing or ratifying a separate in-repo proposal.
- **Difficulty:** high
- **Repro instruction:** Run `python3 -m pytest -q tests/test_installer.py` after authoring the regression. Exercise AMD with both capabilities, usable and unusable ROCm opt-in, NVIDIA CUDA and its supported Vulkan alternative, CPU-only, service start failure and benchmark failure after a successful start. Assert the actual REPL output for each recorded outcome, no extra installer line when there is no record or when using the development teacher, and no service or benchmark call for an unsigned or mismatched candidate. Restart offline with intact installed bytes, then with equal-length changed bytes, and assert only the intact candidate can start.
- **External dependencies:** `minisign` for both C4 and T3, provisioned in target CI by #260. The automated test needs no real hardware, network, running systemd session or llama-server. The separate release evidence below needs a three-configuration Ubuntu 26.04 topology (no-check: not detectable by a single-host probe).
- **Test file:** tests/test_installer.py
- **Citations expected:** Mirror the session composition of `src/nl_shell/cli.py:91-106` and the scripted REPL test in `tests/test_backend.py:547-577`; leave its exact endpoint and transport assertions unchanged. `src/nl_shell/input_modes.py:77-93` defines the status callable contract. Cite `docs/design/adr/0019-gpu-backend-order.md:27-47` for selection and benchmark, `docs/design/adr/0018-model-serving-and-wire-format.md:30-36` for the user service, `src/nl_shell/repl.py:40-44` for deferred §7 behavior, and `.oss-scanner/threat_model.md:43-45`, `:87-89` and `:215` for activation trust and privileges. Resolve #260's actual callable and cite its path and line on the folded base when it exists.
- **Prior-art check (triage cycles):** Rechecked main (`262c116`) path history and open/closed-unmerged PR file lists for `scripts/install.sh`, `src/nl_shell/{installer,model_install,cli,repl,config,backend,input_modes,teacher_client}.py`, `targets/ubuntu-26.04/`, `tests/test_installer.py`, `tests/test_backend.py` and `.oss-scanner/threat_model.md`. `03251e4` documented the service and backend policy and `5f97ee4` added transport status. Existing work does not implement installer backend activation or status, and no overlapping open or closed-unmerged PR was found.
- **Disposition hint:** new-feature

## Motivation

A correct backend preference is not enough if the chosen backend never starts. Report the verified activation outcome rather than the preference, and keep the installer usable offline with intact installed weights.

## Design

Keep selection and activation user-scoped and use ADR-0018's Unix-socket service boundary, without adding its deferred live availability behavior. Follow the proposed ADR-0019 ordering called for by [#48](https://github.com/getwyrd/nl-shell/issues/48). An unusable ROCm opt-in reverts to the regular AMD Vulkan choice when available. Do not install drivers or elevate automatically. Document any optional driver/package steps that require root.

Pass the selected target, local signed manifest and caller-supplied trusted package key to #260. Start or benchmark only the verified path and identity it returns. Reuse on any installer-managed service launch or restart requires #260's offline revalidation of the local candidate before it reaches the model server. Refusal permits no start or benchmark for that candidate. The service and benchmark can be faked in pytest, but the verification and installer routing cannot.

Append `installer backend: <cuda|vulkan|rocm|cpu>` and `installer benchmark: <recorded result>` to the local status after the existing transport line when the latest start succeeded. If only the benchmark failed, show `installer benchmark: unavailable` without changing the report of which backend started. If no backend started, show `installer backend: none started` without a benchmark rather than reusing a stale success. With no activation record, or when using the development teacher, leave the existing status output unchanged. This is the last installer-managed activation result, not a live health claim.

## Real-machine release acceptance

Check C4/T3 separately against the automated criterion above. Do not treat those results as M5 release evidence. Before signing off this child as delivered or #48 as shipped, the human records dated installer smoke evidence using the [#51 design-review matrix](https://github.com/getwyrd/nl-shell/issues/51): the NVIDIA development card (CUDA), the Framework AMD iGPU or a borrowed Radeon (default Vulkan per #48), and CPU-only. Use the actual signed package, pinned llama-server build and per-user systemd service. On each record package/build, device/driver, signature and verification outcome, selected and started backend, benchmark, and matching `:status`. On at least one demonstrate same-length altered weights are rejected without starting the altered candidate or replacing the previous verified install. Record commands, outputs and dates in `manual-validation.md` for human review, and do not substitute #51 throughput or eval results for installer evidence. Unavailable or unsuccessful optional ROCm does not block release on AMD Vulkan. Do not certify additional cards without evidence.

## Alternatives considered

Inferring the active backend from the selected preference would misreport a failed launch or fallback. Requiring ROCm for AMD contradicts the reviewed default and the non-blocking release treatment.

## Impact & compatibility

Preserve current target handling, separate developer-teacher transport status, normal user privileges and no runtime model download. Keep threat-model changes aligned with the actual installer activation boundary and privileged operations.

## Open questions

Real-machine sign-off still needs access to the release matrix, the pinned server and signed release package with its trusted public key. If unavailable, record release sign-off as pending even when automated Check can return a verdict. This design-form `brief.md` is the PDCA plan for implementation, not a tracked proposal under ADR-0027. Any separate proposal and its ratification belong to the maintainers, outside this implementation.

## STOP discipline

Draft only until human Check sign-off.

Plan-review response: Verified the [child issue](https://github.com/getwyrd/nl-shell/issues/261), its comments, the staged #48 review and #51's matrix. Kept choice, verified activation, benchmark and recorded status together because the criterion observes the chain from choice to actual start. Removed live availability and separate proposal publication from Do and kept manual release sign-off distinct from the gate verdict.
