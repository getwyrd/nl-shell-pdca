## Summary

**User impact:** nothing changes yet for people using nl-shell. The work to make it recognise a password prompt had no record of what Ubuntu 26.04 actually shows, and a detector built from the expected text would miss the real `sudo` prompt.

This PR records those prompts, captured on the reference VM, as replayable data with written findings and an offline test.

Reported in [#24](https://github.com/getwyrd/nl-shell/issues/24). This is only part of that issue: it stays open until prompt detection (#13) is tested against this data.

## What to look at

- `docs/research/sudo-rs-ubuntu-26.04.md`: start with "Main findings". The most important one is that a custom prompt comes out wrapped, as `[sudo: <your prompt>] Password: `.
- `targets/ubuntu-26.04/sudo-pty-vectors.toml`: the prompt bytes, one entry per situation.
- To try the check: `python3 -m pytest -q tests/test_sudo_pty_vectors.py`. It needs no VM and runs no privileged command.

Things worth knowing before relying on the data:

- The test shows that the file is complete and well formed, not that its bytes came from a real system. That rests on the captures, which are in the nl-shell-pdca repository under `results/issue_24/`.
- The length of the credential timeout and the scope of the timestamp were not measured.
- `pkexec` was only seen over SSH, not in a desktop session.
- The `pkexec` capture echoes the `2` typed to choose an account. It is not a credential and is not in the replay bytes.
- The quoted `pkexec` text in the findings leaves out the colour codes around its first line.
- The findings differ from ADR-0015 and the runtime view on the prompt text and on removing the prompt line. Those documents are not edited here.

## Root cause

This is a gap in recorded knowledge rather than a code defect. ADR-0015 leaves the exact prompt strings to #24, and the target had no captured privilege-prompt data.

## Fix

- Adds `targets/ubuntu-26.04/sudo-pty-vectors.toml`: 13 cases covering `sudo` (default, custom prompts, askpass, password feedback, credential cache), `su`, `pkexec` and `doas`. Cases without a prompt carry an explicit outcome and no bytes.
- Adds `docs/research/sudo-rs-ubuntu-26.04.md`: guest details, outcomes, replay ranges, capture digests, limits and a comparison with the existing documents.
- Adds `tests/test_sudo_pty_vectors.py`.
- Lists the new file in `docs/design/architecture/05-building-block-view.md`.

Only the test reads the new data. No runtime code or policy changes, and the threat model is unchanged.

## Verification

- **Claim:** every required case is present once, with a valid outcome, digest and byte encoding.
  **Checked:** `tests/test_sudo_pty_vectors.py:25-39` lists the required IDs independently of the data, and `:76-121` applies the rules.
- **Claim:** the test depends on the new data and rejects broken copies of it.
  **Checked:** all 18 tests fail with the data file removed and pass with it. 17 of them break the data in one way each (`tests/test_sudo_pty_vectors.py:155-182`).
- **Claim:** custom prompts are wrapped, and `-p` wins over `SUDO_PROMPT`.
  **Checked:** `targets/ubuntu-26.04/sudo-pty-vectors.toml:35-54`; findings at `docs/research/sudo-rs-ubuntu-26.04.md:11-16`.
- **Claim:** the replay data matches the captures.
  **Checked:** digests, sizes and replay ranges at `docs/research/sudo-rs-ubuntu-26.04.md:78-92` were compared with the capture hexdumps. A second full run gave the same bytes except for a process number and a time in the `pkexec` diagnostics, which are not replayed.
- **Claim:** nothing else breaks.
  **Checked:** the full test suite passed (8481 passed, 2 skipped), as did the documentation link and ADR index checks.

Refs #24
