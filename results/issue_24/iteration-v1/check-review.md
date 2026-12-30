Issue #24 calls for replayable Ubuntu 26.04 privilege prompts, feedback and no-prompt outcomes backed by guest captures so #13 can test password detection offline.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The 13 required cases distinguish usable replay bytes from guest provenance and give each a falsifiable check (`brief.md:7`, `brief.md:32-44`, `brief.md:50`). |
| C2 Reproduction (red pre-fix) | PASS | With the test retained on the base, all 18 cases collected and failed inside the test on the absent TOML, as required (`tests/test_sudo_pty_vectors.py:59`, `tests/test_sudo_pty_vectors.py:122`, `tests/test_sudo_pty_vectors.py:175`). |
| C3 Change | FAIL | The only new file is the validator. Neither the corpus nor the dated findings ship, leaving #13 without any observed bytes to replay (`patch.diff:1-6`, `brief.md:6`, `docs/design/adr/0015-sudo-handling-v2.md:81-83`). |
| C4 Verification (red→green) | FAIL | Restoring the patch left all 18 tests red at the same file open (`tests/test_sudo_pty_vectors.py:22`, `tests/test_sudo_pty_vectors.py:59`). The independent rerun establishes this failure. The wrapper exited 77 without running a comparison (`gate-logs/C4-verify.log:7-10`). |
| C5 Causal adequacy | NEEDS-HUMAN | Provide access to the pinned disposable guest for capture and independent checks — both libvirt connections were denied, so the default prompt and conflicting override remain unobserved by Check (`brief.md:16`, `brief.md:50-52`). |
| T1 Structure | PASS | The offline test reads the repository path inside the test body and needs no live privilege command, keeping it safe to run outside the VM (`tests/test_sudo_pty_vectors.py:21-22`, `tests/test_sudo_pty_vectors.py:58-60`, `tests/conftest.py:63-70`). |
| T2 Shape | PASS | The independent lists match all 13 required and five optional IDs. The test-only patch changes no runtime trust boundary (`tests/test_sudo_pty_vectors.py:25-46`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | FAIL | Both frozen suite runs reported 18 failures, all in the new module on the missing corpus, with 8,463 passes and two skips each (`gate-logs/T3-suite.log:162`, `gate-logs/T3-suite.log:720-738`, `gate-logs/T3-suite.log:892`, `gate-logs/T3-suite.log:1450-1468`). |
| T4 Contribution | N/A | The PR description is drafted later and the contribution audit reruns at publish (`gate-logs/T4-contribution.log:10`). The separate host documentation checks passed independently and in `gate-logs/host-docs.log:18-23`. |
| T5 Judgment | NEEDS-HUMAN | Confirm the prior-art search covers the reviewed base — `brief.md:19` records path checks against merged history and closed-unmerged PRs, but the one-commit copy has no remote or PR records to verify earlier work independently. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the observed bytes and non-prompt outcomes faithfully represent the stock guest for #13 — no capture ledger was supplied to check digests, replay ranges or credential exclusion. Keep #24 open until #13 consumes the vectors (`brief.md:11`, `brief.md:50`). |

### Evidence and follow-up

**Missing data.** The patch matched the disposable target. Stashing with the new test retained and popping the stash produced identical failures under `python3 -m pytest -q tests/test_sudo_pty_vectors.py`. Supply `targets/ubuntu-26.04/sudo-pty-vectors.toml` and `docs/research/sudo-rs-ubuntu-26.04.md` together with the bundle's `manual-validation.md`. Rerun the same command with the corpus present. All 17 mutation diagnostics worked on isolated in-memory inputs, but the shipped tests stop before any mutation at `tests/test_sudo_pty_vectors.py:175`.

**Local limits.** The full local suite stopped during collection because `bashwalker` was missing. The two frozen runs reached the tests. The local import error is separate from the reproducible missing-file failure. Path-filtered Git history and the base tree contained none of the three deliverables.

**Guest checks.** Both `virsh -c qemu:///session list --all` and `virsh -c qemu:///system list --all` returned “Operation not permitted” on their sockets. No host privilege commands ran. On a clean disposable Ubuntu 26.04 guest, check the installed sudo-rs version against `targets/ubuntu-26.04/target.toml:27-33`. Use a password-required test account and a real PTY with output-only recording per `brief.md:15`.

1. In the guest, run `sudo -k` before each independent trial. Run `env -u SUDO_PROMPT sudo -v` for the default and `SUDO_PROMPT='env trial: ' sudo -p 'option trial: ' -v` for the conflict, using the capture ledger's exact distinct strings for comparison. Check which prompt appears and preserve trailing spaces and feedback. Discard any capture with echoed input.
2. Compare both observations with the ledger. For each shipped ID, recompute SHA-256 over the full output hexdump, compare the selected ranges with decoded replay bytes and verify the outcome against exit and helper or agent evidence (`brief.md:24-26`, `brief.md:50`). The relevant password and warm-cache rules are at `.oss-scanner/threat_model.md:138-146`.
<!-- pdca:leaf-complete -->
