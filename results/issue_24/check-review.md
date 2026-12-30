Review #24’s Ubuntu 26.04 privilege-prompt corpus and offline tests as replay input for #13’s password-prompt detector.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The 13 required cases distinguish prompt bytes, helper routing and silence. The latest instructions limit cache evidence to observed behavior and leave detector integration to #13 (`brief.md:32-44`, `brief.md:78-85`, `docs/design/adr/0015-sudo-handling-v2.md:80-83`). |
| C2 Reproduction (red pre-fix) | PASS | With the production changes stashed and the test retained, all 18 tests collected and failed inside the loader on the missing corpus (`tests/test_sudo_pty_vectors.py:58-63`, `gate-logs/C4-verify.log:72-74`). |
| C3 Change | NEEDS-HUMAN | Confirm merged and closed-unmerged prior work for the additional architecture path — the brief records both searches for the three new paths only, and the disposable copy has one base commit and no remote (`brief.md:19`, `docs/design/architecture/05-building-block-view.md:68-70`). |
| C4 Verification (red→green) | PASS | After stash pop the same 18 tests passed, including rejection of malformed hex and incompatible outcomes. I also confirmed that deleting any one of the 13 required IDs fails validation (`tests/test_sudo_pty_vectors.py:89-120`, `tests/test_sudo_pty_vectors.py:155-182`, `gate-logs/C4-verify.log:10-18`). |
| C5 Causal adequacy | PASS | The missing replay data explains the red result. Decoding now distinguishes the wrapped session prompt, option precedence, correction erases and a silent warm cache without adding a runtime guard (`targets/ubuntu-26.04/sudo-pty-vectors.toml:35-54`, `targets/ubuntu-26.04/sudo-pty-vectors.toml:68-94`). |
| T1 Structure | PASS | The test reads the target file inside the test run and uses an independent ID list. It needs no live privilege command or VM exemption (`tests/test_sudo_pty_vectors.py:21-63`, `tests/conftest.py:67-74`). |
| T2 Shape | NEEDS-HUMAN | Confirm at sign-off that the threat model can stand unchanged — the path check flagged the TOML, but only the test reads it and the existing password and cache rules still apply (`gate-logs/T2-threat-model.log:10`, `src/nl_shell/targets.py:4-6`, `.oss-scanner/threat_model.md:138-146`). |
| T3 Runtime | PASS | The frozen run reports 8,481 passed, 2 skipped and 5 warnings. My full-suite rerun stopped at collection because this environment lacks the pinned bashwalker dependency (`gate-logs/T3-suite.log:129-140`, `pyproject.toml:20`). |
| T4 Contribution | N/A | The PR description is drafted after Check and the contribution audit runs at publish. I separately reproduced the six passing docs tests, immutability check, 95 valid links and 30 clean ADR entries (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18-23`). |
| T5 Judgment | NEEDS-HUMAN | Reconcile the original hexdumps and witness the two stock cases before relying on guest provenance — the captures were absent here and libvirt was inaccessible. Resolve the echoed identity choice against the no-echo requirement (`brief.md:15-16`, `brief.md:50`, `docs/research/sudo-rs-ubuntu-26.04.md:120-121`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the observed prompts and single-PTY cache sequence suffice for #13 given unmeasured expiry and scope. Keep #24 open until detector tests consume the vectors (`brief.md:11`, `brief.md:83`, `docs/research/sudo-rs-ubuntu-26.04.md:68-71`). |

### Evidence for sign-off

All 13 outcomes, digest references and replay lengths agree across the TOML and the findings (`docs/research/sudo-rs-ubuntu-26.04.md:27-39`, `docs/research/sudo-rs-ubuntu-26.04.md:80-92`). The following checks establish internal consistency only.

- SHA-256 matched directly for the five whole replays (default, environment, option, conflicting overrides and corrected feedback) and both documented empty outputs (configured askpass and absent doas).
- Reconstructing the documented diagnostic lines and cache markers with CRLF reproduced the digests for unconfigured askpass, su and the three shared cache entries. The 219-byte cache sequence placed both 77-byte prompts at the reported offsets, 0x09 and 0x86.
- The pkexec replay decodes to `Password: ` followed by CRLF. Its 674-byte source and the 12-byte slice at 0x127 remain unverified. The replay excludes the echoed `2`, which the findings identify as an account selection (`docs/research/sudo-rs-ubuntu-26.04.md:91-100`).

### Guest checks still owed

The supplied workspace contained neither the capture directories nor `manual-validation.md`. The system libvirt socket refused access and the session connection could not acquire its lock. The prior comparison in `brief.md:84` is the only supplied account of the repeat.

1. In the evidence bundle, decode each offset hexdump, hash the full output and compare the selected ranges and statuses with the findings. Use the feedback retake and the single shared cache file. Check the helper invocation signal and doas package result separately from their empty output.
2. On the disposable `nl-shell-26.04` clean guest as `sudotest`, use an output-only PTY with the 11-character disposable password. Run `sudo -k` before each separate capture. Run `env -u SUDO_PROMPT sudo true` and then, after resetting, `SUDO_PROMPT='ENV: ' sudo -p 'OPT: ' true`. Expect exit 0 and respectively 77 and 70 bytes, with the second prompt showing only the wrapped option. Compare every byte with `targets/ubuntu-26.04/sudo-pty-vectors.toml:29-33` and `targets/ubuntu-26.04/sudo-pty-vectors.toml:49-54`. Discard and repeat any capture that echoes input.
<!-- pdca:leaf-complete -->
