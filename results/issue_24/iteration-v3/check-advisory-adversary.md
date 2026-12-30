# Adversarial review: issue 24, sudo PTY vectors

**Refuted: the patch does not meet the brief's success criterion.** It adds only the test file. The corpus, the findings document and the capture evidence are absent, and the red→green proof has no green leg.

## Findings

- NEEDS-HUMAN [human] — **The deliverable is missing, and another build round cannot supply it without the guest.** `tests/test_sudo_pty_vectors.py:22` points at `targets/ubuntu-26.04/sudo-pty-vectors.toml`. Neither that file nor `docs/research/sudo-rs-ubuntu-26.04.md` is in `patch.diff` or the target. #13 therefore gets no prompt bytes, and none of the 13 required observations is available. The test's own failure message (`tests/test_sudo_pty_vectors.py:60`) says the bytes must come from the reference guest. The brief says Plan could not reach a guest and that an operator must provide access. Decide whether to provide the disposable 26.04 snapshot or park the bundle. The builder must not fill the gap with invented bytes.
- NEEDS-HUMAN [human] — **The patch cannot be merged as it stands, and its red suite is not an environment fault.** `gate-logs/T3-suite.log` shows `18 failed, 8463 passed, 2 skipped` on the final attempt, and the same 18 failures on the attempt before. Every failure is in the new file, which calls `pytest.fail` when the corpus is absent (`tests/test_sudo_pty_vectors.py:60`). I reproduced 18 failures out of 18 without a corpus. The brief requires that failure, so the test-only patch and a green T3 are incompatible. Skipping or xfailing on a missing corpus would turn T3 green by removing the red leg, and should not be accepted as a fix.
- NEEDS-HUMAN [human] — **C4 is not evidence for this patch.** `gate-logs/C4-verify.log` exits 77 after 0.02 s with "no behavioral production change to revert (test-only or docs-only patch)", so neither leg ran. This contradicts the brief's statement that offline C4 can exercise its red leg without the VM. Once a corpus exists, confirm that C4 treats the TOML as the change to revert. I cannot see the gate script, so I do not know whether it will.

## Limits of the test, for sign-off once a corpus exists

- **A green result will say nothing about whether the observations are real.** I ran the test in my scratch directory against a fabricated corpus: all 13 required cases set to `pty-prompt`, each with `pty_hex = "41"` and an all-zero digest. All 18 tests passed. `problems()` (`tests/test_sudo_pty_vectors.py:76`) also accepts every case except `sudo-default` marked `unavailable`. This matches the brief, which says C4 proves usability and not guest origin, so it is not a builder defect. The digest recomputation, the byte comparison and the two repeated spot checks still have to be done by hand at Check.

## Attempted and not refuted

- **Validator logic:** with a synthetic, well-formed corpus, all 17 breakage cases (`tests/test_sudo_pty_vectors.py:177`) and the completeness test passed. The breakages are therefore detected, not failing only because the file is missing.
- **Malformed input:** a list-valued `id`, a missing `id` and a missing `capture_sha256` were each reported as problems without an exception.
- **Hex and digest checks:** these use `re.fullmatch` (`tests/test_sudo_pty_vectors.py:69`, `:107`), so the usual trailing-newline bypass does not apply.
- **Red leg:** the file collects without a corpus and fails in the test bodies, as the brief asks.

Not checked: any claim about real sudo-rs, `su`, `pkexec` or `doas` behaviour. The bundle contains no captures to check against.

<!-- pdca:leaf-complete -->
