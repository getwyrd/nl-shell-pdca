# Adversarial review: issue 24

**Refuted as a delivery of the brief.** The patch adds only the validator test. The corpus it validates and the findings document do not exist. No defect was found in the validator itself.

- NEEDS-HUMAN [human] — **The deliverable is missing, so there is no green leg.** `tests/test_sudo_pty_vectors.py:22` points at `targets/ubuntu-26.04/sudo-pty-vectors.toml`, which is absent from both `patch.diff` and the target. `docs/research/sudo-rs-ubuntu-26.04.md`, cited as existing evidence at `tests/test_sudo_pty_vectors.py:5`, is absent too.
  - Re-run at `$PDCA_TARGET`: 18 of 18 tests fail with `FileNotFoundError`. `gate-logs/T3-suite.log` shows the same 18 failures and no others (8463 passed), so T3 is red because of this patch, not the environment.
  - None of the 13 required observations is delivered, and #13 gets no bytes to use. Merging as is would turn the suite red.
  - Tagged `[human]` because the bytes must come from a real Ubuntu 26.04 guest, and the brief says an operator must provide access. I cannot tell from my inputs whether access was attempted this round. Another build without a guest cannot fix this honestly: inventing a corpus to turn T3 green would be worse than the current red. Decision needed: provide the guest, or park the issue.

- **C4 is not evidence for the fix.** `check-gates.json` records C4 as `unverifiable` ("no behavioral production change to revert"), after 0.01 s, so neither leg ran. Only the absent-corpus red leg has been observed, via T3 and my re-run. After the corpus lands, confirm that C4 actually runs both legs; if it still classifies the patch as test-only or docs-only, the falsifiability step in the brief remains unproven.

- **A future green run will not show that the corpus is genuine.** I passed `problems()` (`tests/test_sudo_pty_vectors.py:73`) an invented corpus: `sudo-default` with `pty_hex = "00"` and digest `"a"*64`, and the other 12 cases `unavailable` with the empty-capture digest. It returned no problems. The brief and the module docstring both accept this limit, so it is not a test defect. It does mean the digest recomputation, byte comparison and the two witnessed cases (`sudo-default`, `sudo-option-over-env`) remain mandatory at Check.

## Attempted and could not refute

- **Validator rejections:** using an in-memory, contract-valid corpus, I ran all 17 `BREAKAGES` mutations. Each produced its expected problem, including upper-case, odd-length, separated and trailing-newline hex. The negative tests should therefore work once a valid corpus exists.
- **Crash on malformed input:** a list-valued `id` is reported as an unknown case, not raised as an exception.
- **Required and supplemental IDs:** both sets match the brief and are not derived from the corpus.
- **Red-leg shape:** the file collects without the corpus and fails inside the test bodies, as the brief requires.
- **Live privilege commands:** the test runs none.

<!-- pdca:leaf-complete -->
