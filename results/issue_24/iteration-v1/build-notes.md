# Build notes: issue 24, ubuntu-26-04-sudo-pty-vectors

## Status: NOT DONE, blocked on the reference guest

The success criterion is **not met**. This bundle ships only the offline validator,
`tests/test_sudo_pty_vectors.py`. It does not ship:

- `targets/ubuntu-26.04/sudo-pty-vectors.toml` (the corpus)
- `docs/research/sudo-rs-ubuntu-26.04.md` (the findings)
- `manual-validation.md` (the guest evidence)

All three need bytes observed on a guest I could not reach. No byte, digest, outcome or
finding was invented, and none was copied from documentation. Do not accept or merge as is.

NEEDS-HUMAN external dependency: reference VM (C7 slices: sudo, VM tests) — no guest was reachable from the Do sandbox, so none of the 13 required cases was captured; the corpus, the findings and manual-validation.md do not exist and the success criterion is unmet

What the preflight showed on 2026-12-29:

- `virsh -c qemu:///session list --all`: "Unable to create lock
  '/run/user/1000/libvirt/libvirtd.lock': Read-only file system"
- `virsh -c qemu:///system list --all`: "Failed to create socket: Operation not permitted"

Both are refusals by the Do leaf's sandbox. They do **not** show whether the domain
`nl-shell-26.04` exists; that is unknown from here.

The dependency was registered: the brief names it and `pdca.toml` has the doctor row
"reference VM (C7 slices: sudo, VM tests)", so no new row is proposed. That row can pass on
the host while the sandboxed Do leaf still cannot connect. Re-running Do unchanged will hit
the same wall. Either an operator does the capture, or the leaf is given access to the guest.

The developer host is itself Ubuntu 26.04.1, but the brief and INTEGRATION.md forbid live
privilege commands there, so I ran none.

## Change

- `tests/test_sudo_pty_vectors.py:1-179` (new). It lists the 13 required and 5 supplemental
  IDs itself and checks the brief's replay contract.
- It reads the corpus in each test body, so a missing file fails instead of breaking
  collection. Root-relative path as in `tests/test_policy_gate.py:19-20`.
- One test checks the real corpus. 17 parametrized tests each break a copy of the real corpus
  and require the matching complaint.
- Two checks go slightly beyond the brief's text: unknown keys are rejected (a mistyped key
  would otherwise pass), and `pty-prompt` with the digest of empty output is rejected (it
  contradicts itself).

## Ruled out

- **A placeholder corpus or findings file.** It would turn C4 and T3 green with no evidence.
- **Skipping the test while the corpus is absent.** T3 would go green and hide the gap.
- **Editing `target.toml`, ADR-0015 or the threat model.** Out of scope per the brief.
  Whether the findings confirm or conflict with `.oss-scanner/threat_model.md:121-128` is
  unanswered. Those line numbers, on this base, cover the target-folder trust text and the
  start of "What must hold", not the password and warm-cache text the brief describes.
  Re-check that citation when the findings are written.

## Results

- **C4** (`engine/scripts/run-verify.sh`): exit 77, `PDCA-UNVERIFIABLE`, because the patch has
  no production file to revert.
- **New test file:** 18 failed, all `FileNotFoundError` on the missing corpus.
- **T3** (`engine/scripts/run-suite.sh`): FAIL, 23 failed, 8458 passed, 2 skipped.
  - 18 are the new tests. T3 stays red until the corpus exists; that is intended.
  - 5 are in `test_teacher_client.py` and `test_teacher_endpoint.py`. Rerun alone, they fail
    with `PermissionError: Operation not permitted` on socket creation. I read this as my
    sandbox's restriction, not a regression, but did not run them outside it to confirm.
- **gitleaks:** no leaks in the test file. I did not run the full pre-commit hook set.

## Refuting my own test

- **(a) Genuine red? Half shown.** All 18 tests fail in their bodies without the corpus. The
  green half was never seen on a real corpus.
- **(b) Production path? NO, not yet.** The test targets the shipped TOML, which does not
  exist. I exercised the validator once on an in-memory corpus of made-up bytes labelled
  `SYNTHETIC`: it accepted the valid form and rejected all 17 breakages. That shows the
  checking logic works and says nothing about Ubuntu's behaviour. It was not saved.
- **(c) Fixture includes the fault? NO.** It needs the real guest capture.

By the role's rule, two "no" answers mean the item is not done.

## To finish: operator steps on the disposable guest

1. Revert to the clean snapshot. Record its ID, the date, the locale and
   `dpkg-query -W sudo-rs libpam-runtime libpam-modules util-linux login polkitd pkexec doas`
   (drop names that are not installed, and record that). Record the effective sudoers
   defaults and the PAM files for sudo and su.
2. Use a password-required test account with a disposable fixed-length dummy password.
   Record its length only.
3. For each case, run the command on a fresh real PTY and record **output only**, for example
   `script --quiet --log-out case.out`. Never use `--log-in` or `--log-io`. `script` writes
   its own header and trailer lines to the log: capture with a tool that adds none, or
   document exactly what was removed before hashing. Run `sudo -k` before each cold case.
   - `sudo-default`: `sudo true`, with `SUDO_PROMPT` and `SUDO_ASKPASS` unset
   - `sudo-env`: `SUDO_PROMPT='[nl-shell sudo 0123456789abcdef] password: ' sudo true`
   - `sudo-option`: `sudo -p 'OPT: ' true`
   - `sudo-option-over-env`: `SUDO_PROMPT='ENV: ' sudo -p 'OPT: ' true`
   - `sudo-askpass-configured`: `SUDO_ASKPASS=<helper> sudo -A true`; the helper leaves a
     marker file that holds no credential
   - `sudo-askpass-unconfigured`: `sudo -A true` with `SUDO_ASKPASS` unset
   - `sudo-pwfeedback`: type some characters, erase some, then finish the password
   - `sudo-cache-cold`, `-warm`, `-after-invalidation`: on one PTY, `sudo true` twice, then
     `sudo -k`, then `sudo true`
   - `su-baseline`, `pkexec-baseline`, `doas-baseline`: `su -c true`, `pkexec true`,
     `command -v doas`
4. Check that no capture contains the dummy password. Discard and repeat any that does.
5. For each case put the `xxd` dump with offsets, the replay byte range, the exit status and
   the outcome in `manual-validation.md`; put the `sha256sum` of the capture in the corpus
   and the findings.
6. Write the corpus with the replay contract as its header comment, and the dated findings.
   Then run `python3 -m pytest -q tests/test_sudo_pty_vectors.py`; it must pass.
7. Regenerate `patch.diff` with all three target files. C4 can then show red→green.
8. At Check, independently repeat `sudo-default` and `sudo-option-over-env`.

#24 stays open in any case (brief, Tracker disposition).
