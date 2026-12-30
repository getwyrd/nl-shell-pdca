# Adversarial review — issue 24

**Verdict: could not refute the corpus.** One evidence check needs the captures, which I was not given. The other points are advisory and do not call for a rebuild.

## Needs a human

- NEEDS-HUMAN [human] — `targets/ubuntu-26.04/sudo-pty-vectors.toml:105-108`, `:58-60`, `:112-114`: three cases cannot be confirmed from the patch, and no gate checks them.
  - `pkexec-baseline`: the 674-byte capture is not reconstructable from the corpus and findings. Confirm that `captures/pkexec-baseline.out` has the stated digest and holds `50617373776f72643a200d0a` at offset `0x127`.
  - `sudo-askpass-configured` and `doas-baseline`: both carry the digest of zero bytes, which says nothing about the outcome. Confirm that the helper-run signal and the `dpkg-query` absence are in the bundle evidence.
  - The sign-off notes say the digests and hexdumps match their files, but that comparison predates this corpus and its chosen byte range.

## Advisory, no action required to accept

- `tests/test_sudo_pty_vectors.py:76-121`: C4 and T3 green say nothing about whether the bytes are right. I changed the parsed corpus in memory and `problems()` returned `[]` each time:
  - `sudo-default` bytes replaced with `[sudo] password for me: `
  - `sudo-env` bytes replaced with `X`
  - `su-baseline` bytes replaced with `id\r\n`
  - every case except `sudo-default` set to `unavailable`

  The brief says C4 proves usability, not origin, and sign-off said to keep the current test, so this is not a contract breach. A cheap later improvement: for the five nonempty whole-capture cases, assert that the SHA-256 of `pty_hex` equals `capture_sha256`.
- `gate-logs/C4-verify.log`: "18 of 18 failed" is one signal, not 18. Every red failure is the same missing-file message from `load_corpus()`. That is the red leg the brief asked for. The 17 breakage cases show their value only in the green leg.
- `docs/research/sudo-rs-ubuntu-26.04.md:51-61`: the quoted `pkexec` text appears to leave out control bytes without saying so. As printed, with CRLF line ends, the text before `Password: ` is 284 bytes, but the stated offset `0x127` is 295. The missing 11 bytes would fit a colour sequence and its reset (`ESC[1;31m` and `ESC[0m`); that is my inference, not something I saw in the capture. The replay bytes are unaffected. A note such as "colour codes omitted" would settle it if the capture confirms it.
- T2 is `unverifiable`: I found no threat-model change that this patch needs. The file is read only by its test and moves no trust boundary. The findings leave the wrapped-prompt mismatch with ADR-0015 as a follow-up, as the brief requires.

## Attempted and could not refute

- **Digests against bytes:** I recomputed 12 of the 13 case digests from the corpus and findings alone.
  - The five nonempty whole-capture cases and the two empty captures match directly.
  - `sudo-cache` (three cases, 219 bytes), `su-baseline` (40) and `sudo-askpass-unconfigured` (52) match once the documented marker, exit and diagnostic lines are added. This also confirms the cache offsets `0x09` and `0x86`, and that the warm run wrote nothing.
  - This rules out transcription errors in those cases. It does not prove guest origin.
- **Red to green:** I re-ran the new test file with the patch: 18 passed. I did not re-run the red leg; the frozen C4 log shows 18 body failures and no collection errors.
- **Password exposure:** the reconstructed captures contain only `*` and erase sequences where the password was typed. I could not check the `pkexec` capture for this.
- **Document comparisons:** the cited lines I checked in ADR-0015, `06-runtime-view.md`, `08-crosscutting-concepts.md`, `docs/plan.md`, `target.toml` and the threat model exist and say what the findings claim.
- **Docs currency:** `docs/design/architecture/05-building-block-view.md:68-70` is updated in the same patch, and the T3 suite, which includes the architecture tests, is green.

<!-- pdca:leaf-complete -->
