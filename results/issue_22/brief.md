# Design proposal — issue 22 / reproducible-ubuntu-reference-vm

- **Slug:** reproducible-ubuntu-reference-vm
- **Kind:** enhancement (design proposal)
- **Goal:** Rebuild a fresh Ubuntu 26.04 reference guest from a repository package manifest and restore a verifiably clean snapshot before a sandbox run.
- **Success criterion:** The shipped provisioning command builds a fresh Ubuntu 26.04 guest using the repository package manifest; on that guest #23 produces a repeatable baseline hash, a controlled change to harvested state makes it differ, and restoring the clean snapshot with the shipped command returns the original #23 hash.
- **Falsifiability:** `tests/test_reference_vm.py` runs unmarked under host C4/T3 and drives the real script as a subprocess with local virt-install, virsh and SSH stand-ins. Assert entry-point existence inside the test so the C4 revert causes an executed failure, not a collection error. Run with two different fixture manifests and require the fake SSH boundary to receive the corresponding package-install arguments, not just a filename. Assert install success precedes snapshot creation, install failure skips it, and restore binds the requested guest and snapshot and propagates errors. C7 separately requires dated `manual-validation.md` with the exact real #23 command, fresh scripted guest, matching repeated baseline, changed hash after a safe harvested-input mutation, a missing-snapshot refusal with the mutated hash still present, and successful restore to the original hash. Neither host C4 nor a snapshot listing proves this result; never set `NL_SHELL_TEST_VM` on the host as a substitute.
- **Invariant to restore:** The 2026-10-14 design-review note in #22 (`notes.json`, issue body) defines "known state" as #23's post-restore harvest hash and requires the provisioner to read a package manifest. `docs/design/architecture/07-deployment-view.md:49` corroborates the reference VM and snapshot topology only.
- **Repo + branch target:** getwyrd/nl-shell @ main
- **Depends on:** 23
- **Ordering note:** The bootstrap guest breaks the apparent cycle by giving #23 a development target without #22. #23 is open, has no bundle in this selection and the harvester is absent on main. Hold #22 until #23 is accepted and folded or merged onto the actual build/C4 base. No other revised bundle touches these paths.
- **Scope:** Target-local package manifest, provision and restore commands, subprocess-level regression, and a short operator runbook at `docs/design/reference-vm.md` for setup, reset and C7 evidence. Out of scope: implementing #23, host-wide libvirt configuration, changing the bootstrap guest, render/doctor changes in the target PR, a new architecture design record, and implementing #13/#75.
- **Difficulty:** medium
- **External dependencies:** `reference VM (C7 slices: sudo, VM tests)`, `libvirt-qemu`, `virt-install`, `openssh-client`. C7 topology: trusted local Ubuntu 26.04 media, a disposable guest with a snapshot-capable disk and approved libvirt lifecycle access, guest SSH credentials and an Ubuntu package source. #23 is a code prerequisite, not a stand-in tool. Render registrations listed below must be in place before Do.
- **Test file:** tests/test_reference_vm.py
- **Citations expected:** `docs/plan.md:185`–187 separates the reference guest from the harvest script, `docs/design/architecture/07-deployment-view.md:49` identifies the snapshot-backed execution sandbox, and `docs/design/adr/0016-taint-model-v2.md:43` ties harvesting in the reference VM to #23. Mirror subprocess-level fixture isolation at `tests/test_isolation.py:24`–39, and distinguish host pytest from VM-only checks per `tests/conftest.py:12`–17 and 29–48. Cite the real #23 command and digest source from the prerequisite base once present.
- **Prior-art check (triage cycles):** Exact paths checked on `origin/main` (`da545f6`): new `scripts/reference_vm.py`, `targets/ubuntu-26.04/reference-vm-packages.txt`, `tests/test_reference_vm.py`, and `docs/design/reference-vm.md`; no merged implementation or open/closed-unmerged PR path overlap. Architecture documents the VM, not the tooling. The original Plan's read-only inspection reported a powered-off `nl-shell-26.04` with snapshot `clean`; it is bootstrap context only, not evidence that the C7 host can provision, mutate or restore a disposable guest.
- **Disposition hint:** new-feature

## Motivation

The snapshot exists, but manually creating it does not guarantee another developer can rebuild it, or that a sandbox run leaves no measured changes behind. The acceptance oracle is #23's hash, not the mere existence of a snapshot name.

## Design

- Put the typical packages in one checked-in target manifest. The host command takes explicitly supplied Ubuntu 26.04 media, builds a fresh disposable guest and disk with virt-install/libvirt, and bootstraps guest SSH via the installer. After boot, the command reads the package names and applies them through the guest SSH package-install boundary, then creates the clean snapshot only after successful installation. The runbook records the media and package-source inputs for repeat runs. C4 checks selection and ordered delivery of package arguments; C7 checks the built guest, not a hand-prepared fixture.
- Provide a restore operation scoped to the explicit validation domain and its clean snapshot. Fail on missing domain/snapshot or unsuccessful restore instead of creating a misleading replacement. The new provisioner must not silently overwrite the existing bootstrap domain or snapshot. The runbook gives a sample safe mutation chosen from inputs #23 actually hashes.
- C4 verifies changes in the real script, not a copied implementation, with local stand-ins only at external boundaries. For C7 use a separate disposable guest built by the production script, not a hand-prepared fixture, and retain all three hash observations and the repeat-baseline check. The existing `nl-shell-26.04/clean` is available as bootstrap context but is not the acceptance guest.

## Alternatives considered

Do not treat a libvirt snapshot listing or a synthetic digest as acceptance evidence. An existing bootstrap guest resolves the environment sequencing issue, while the actual #23 digest still defines whether the reset achieved its purpose.

## Impact & compatibility

This is developer/test infrastructure only. It adds no runtime dependency to nl-shell. VM writes and guest changes occur only during an authorized validation or explicit run of the production tool.

## Open questions and readiness

**Hold before Do.** The maintainer scheduling #22 must first confirm #23 on its gate base and name the C7 host operator. That operator supplies the media and guest access and confirms lifecycle access for a disposable domain, including create/start/snapshot/restore. A read-only probe or the pre-existing bootstrap domain does not establish any of these permissions. Keep the hash-based acceptance intact; no provision-only split in this revision.

The PDCA render maintainer owns these separate readiness edits, not the target PR. Register the three missing doctor ids with the following detect commands and install hints, and make the existing reference-VM presence probe read-only on the selected connection (for this host, `virsh --readonly -c qemu:///system dominfo nl-shell-26.04`). The host operator must still confirm write lifecycle access separately.

| Doctor id | Detect command | Install hint |
|---|---|---|
| `libvirt-qemu` | `virsh --readonly -c qemu:///system domcapabilities --virttype qemu` | Install the host libvirt client, QEMU driver/daemon and QEMU system emulator; use the approved system connection. |
| `virt-install` | `command -v virt-install` | Install the host `virt-install` package. |
| `openssh-client` | `command -v ssh` | Install the host `openssh-client` package. |

## STOP discipline

Draft only until human Check sign-off.
