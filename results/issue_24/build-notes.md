# Build notes: issue 24, ubuntu-26-04-sudo-pty-vectors (round 4)

## Status

The corpus and the findings now exist, built from the guest captures in this bundle. The bundle
test is red without the corpus and green with it. My full-suite run had 5 failures, all from
sockets my sandbox blocks (see Results), so Check's T3 run has to confirm the suite is green.

## What you need to decide

1. **Is the second run enough as the independent repeat?** The brief asks for `sudo-default` and
   `sudo-option-over-env` to be repeated or witnessed. `captures-repeat/` has both, byte for byte
   the same. It was made two minutes after the first run, and the records don't say whether the
   guest was reverted in between. The findings say so.
2. **Is the echoed `2` in the pkexec capture acceptable?** The brief says to discard captures with
   echoed input. This one echoes the identity number typed at pkexec's visible question, not a
   credential. I kept the capture, left the `2` out of the replay bytes and disclosed it.
3. **Threat model: no change, in my view.** The advisory T2 check will flag the new TOML by its
   path. Only a test reads it, so no input or trust boundary changes.
4. **Follow-ups for #13.** The captures contradict two descriptions in ADR-0015 and the runtime
   view. The brief says to flag these, not edit them:
   - sudo-rs wraps `SUDO_PROMPT`: `[sudo: [nl-shell sudo <nonce>] password: ] Password: `. A
     detector that expects the bare value, or expects it at the start of a line, misses the prompt.
   - sudo-rs also writes erase sequences on the prompt line, so removing only the asterisks
     leaves bytes behind.

The PR must say `Refs #24`, not close it.

## What changed

| File | Change |
|---|---|
| `targets/ubuntu-26.04/sudo-pty-vectors.toml:1-114` (new) | 13 cases. A script copied the digests and bytes out of the capture files; I typed none of them |
| `docs/research/sudo-rs-ubuntu-26.04.md:1-159` (new) | Outcomes, replay ranges, digests, guest details, limits, comparison with existing documents |
| `tests/test_sudo_pty_vectors.py:1-182` (new) | Identical to round 3, as you asked |
| `docs/design/architecture/05-building-block-view.md:69-70` | Names the new file in the target folder's list |

The last one is outside the brief's three files. `AGENTS.md` ("Docs currency") requires the
architecture docs to follow a new target file in the same PR. That list already omitted
`allowlist.toml`, `commands.toml` and `inventory.toml`, and `:90` (`:91` after the patch) still says `allowlist.toml`
does not exist. I left both alone as out of scope.

## Choices to check

- **`pkexec` replay bytes** are 12 bytes from `0x127`: `Password: ` and its line end. The text
  before it names guest accounts and contains the echoed `2`. Cutting only the `2` would have
  joined bytes that never appeared together. The findings quote that text for #13.
- **`sudo-askpass-unconfigured`** is `no-pty-prompt`, not `unavailable`: sudo ran and refused, and
  the brief keeps `unavailable` for a missing frontend or agent.
- **The line end after each prompt is included**, because sudo, `su` and `pkexec` were all
  captured writing it there and #13 has to know where the prompt line stops.
- **No timeout or timestamp scope is stated**, only that the saved `Defaults` lines don't set one.
- **Line numbers.** The brief's `threat_model.md:121-128` is now about target-folder trust. The
  password and warm-cache rules are at `:138-146`, and the findings cite those. Likewise
  `08-crosscutting-concepts.md:148-150` is now `:206-207`.

## Results

- **C4** (`run-verify.sh`): PASS. 18 of 18 fail without the corpus, all pass with it.
- **T3** (`run-suite.sh`): 5 failed, 8476 passed, 2 skipped. The 5 are in
  `test_teacher_client.py` and `test_teacher_endpoint.py`, and each error is
  `PermissionError: Operation not permitted` on opening a socket. Round 3's Check run, outside my
  sandbox, passed them: its only 18 failures were the missing corpus.
- **host-docs**, same steps as the gate: pass, 95 links, 0 broken.
- **T2 threat model:** exit 77, as expected (decision 3).
- **gitleaks** on all four files: no leaks. I did not run `pre-commit` itself, which would have to
  fetch its hook from GitHub.
- **Corpus against evidence:** a throwaway script read the hexdumps in the three
  `manual-validation.md` logs. For all 13 cases the digest, size, exit status and replay range in
  the findings match the log, and the digests and bytes match the corpus. The replay bytes taken
  from `captures/` are the same in `captures-repeat/`. The logs leave the outcome blank, so the
  13 outcomes are my reading of the captures; please check them.

## Refuting my own test

- **(a) Genuine red? Yes.** The C4 run reverted the corpus and all 18 tests failed in their bodies.
- **(b) Production path? Yes, for what this slice ships.** The test reads the tracked corpus, not a
  copy. No runtime code reads it yet; that is #13.
- **(c) Fixture includes the fault? Yes.** The corpus holds real captured bytes and keeps the cases
  that did not prompt or that failed.

One limit remains by design: the test cannot tell captured bytes from invented ones. The
comparison above, or your own at Check, is what covers that.

I read more than `brief.md`: the captures, as its carry-forward says, plus the archived rounds and
the gate scripts.
