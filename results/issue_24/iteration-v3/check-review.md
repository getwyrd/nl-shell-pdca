Issue #24 needs replayable Ubuntu 26.04 privilege-prompt and feedback bytes, documented guest observations, and an offline test so #13 can exercise prompt detection.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The 13 required cases distinguish a genuine stock prompt from non-PTY outcomes and separate offline usability from guest provenance (`brief.md:7`, `brief.md:32–44`, `docs/design/adr/0015-sudo-handling-v2.md:80–83`). |
| C2 Reproduction (red pre-fix) | PASS | With the new test retained on the stashed base, all 18 cases collected and failed in the test body on the absent TOML, reproducing the data gap (`tests/test_sudo_pty_vectors.py:58–63`). |
| C3 Change | FAIL | #13 still has zero replay cases and no dated findings to consult. The sole patch entry is the test (`patch.diff:1–6`, `brief.md:6`). |
| C4 Verification (red→green) | FAIL | After stash pop the focused run still exited 1 with 18 missing-corpus failures at `tests/test_sudo_pty_vectors.py:59–61`. The wrapper itself returned 77 without running either leg (`gate-logs/C4-verify.log:7–10`). |
| C5 Causal adequacy | NEEDS-HUMAN | Arrange access to the pinned disposable guest for capture and independent observation — both libvirt connections were denied, and no guest evidence was supplied to establish what sudo-rs actually emitted (`brief.md:16`, `brief.md:50–52`, `targets/ubuntu-26.04/target.toml:31–33`). |
| T1 Structure | PASS | The offline test collects without a corpus or VM and reads the repository-relative file inside each test, keeping real privilege commands outside the host run (`tests/test_sudo_pty_vectors.py:21–22`, `tests/test_sudo_pty_vectors.py:124–125`, `tests/conftest.py:67–74`). |
| T2 Shape | PASS | The test-only diff leaves runtime trust boundaries unchanged. The path scanner found no security-relevant change (`patch.diff:1–6`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | FAIL | Both full runs had 18 failures, all in the new module on the missing TOML, with 8,463 passed and 2 skipped each (`gate-logs/T3-suite.log:136–171`, `gate-logs/T3-suite.log:201–202`, `gate-logs/T3-suite.log:329–364`, `gate-logs/T3-suite.log:394–395`). |
| T4 Contribution | N/A | The PR description is drafted later and the contribution audit reruns at publish (`gate-logs/T4-contribution.log:8–10`). The separate host docs checks passed on rerun (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the recorded prior-art result against upstream history and closed, unmerged PRs — the brief reports checking all three paths, but the single-commit snapshot cannot independently rule out earlier rejected work (`brief.md:19`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether #13 can rely on the captures only after matching every digest, replay range and outcome and witnessing both cold prompt cases — 0 of 13 required cases could be compared and neither spot check was witnessed (`brief.md:7`, `brief.md:50`). |

## Evidence and limits

- **Missing deliverables.** Neither the base nor the patch contains `targets/ubuntu-26.04/sudo-pty-vectors.toml` or `docs/research/sudo-rs-ubuntu-26.04.md`. The review bundle has no `manual-validation.md`. The restored test blob matches `413465b` in `patch.diff:3`. Both runs used `python3 -m pytest -q tests/test_sudo_pty_vectors.py`. Skipping on absence would defeat the required red leg.
- **Validator.** The independent lists match all 13 required and five supplemental IDs. In memory, the validator accepted a structural sample containing control bytes and trailing whitespace and rejected each individual required-ID omission and all 17 listed mutations (`tests/test_sudo_pty_vectors.py:25–46`, `tests/test_sudo_pty_vectors.py:66–73`, `tests/test_sudo_pty_vectors.py:155–172`). The shipped tests stop before mutation at line 178. This exercise establishes no guest bytes or green corpus run.
- **Host checks.** Local whole-suite collection stopped with 15 import errors, including missing `bashwalker` (`pyproject.toml:20`). T3 uses the two completed frozen runs and the independently reproduced focused failures. The docs rerun passed six tests, immutability, 94 relative links and 30 ADRs. Those checks do not establish that the required findings exist.
- **Prior art.** Path-filtered `git log --all` and `git ls-tree HEAD` returned no entries for the three deliverables. The target has one base commit and no remote. The only evidence for the upstream and closed-PR searches is the path-specific account in `brief.md:19`.

## Guest checks still owed

Read-only system and session libvirt queries both returned “Operation not permitted”. No host privilege command was run. On the clean Ubuntu 26.04 snapshot, use a password-required disposable account and a real PTY. Record the snapshot, date, locale, effective defaults, package versions and dummy password length only. Observe output only, discard any capture with echoed input, and keep the status separate from the byte stream (`brief.md:15`).

1. In the guest, run `sudo -k`, then `env -u SUDO_PROMPT sudo -v`. Witness a real stock PTY prompt and compare the exact prompt and feedback bytes with `sudo-default`.
2. Run `sudo -k` again, then `SUDO_PROMPT='[nl-shell sudo 0123456789abcdef] password: ' sudo -p '[option] password: ' -v`. Use the same distinct override strings as the capture when comparing bytes. Record which prompt appeared and compare with `sudo-option-over-env` and the precedence claim in `docs/design/adr/0015-sudo-handling-v2.md:29–34`.
3. For each shipped ID, decode the complete output hexdump by offset, recompute SHA-256, compare both recorded digests, and match the selected ranges in order to the replay bytes. Check non-prompt outcomes against status and routing evidence. Assess password and warm-cache observations against `.oss-scanner/threat_model.md:138–146`. Keep #24 open until #13 demonstrates use of the vectors (`brief.md:11`).

<!-- pdca:leaf-complete -->
