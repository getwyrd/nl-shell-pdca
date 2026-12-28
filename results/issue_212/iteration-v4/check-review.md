Issue #212 aims to keep blocking pipes, here-documents and here-strings that reach elevating commands through redirects while preserving confirmation when a lone `exec` redirects the shell’s input.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether the new outright refusals belong in v1 — the compatibility clause explicitly covers class raises and allowlist additions, and ADR-0013 reserves rule changes for human review (`docs/design/specs/policy-gate/v1.md:837-840`, `docs/design/adr/0013-policy-gate-v2.md:115-116`). |
| C2 Reproduction (red pre-fix) | PASS | With production stashed, the piped `sudo tee /etc/y </dev/stdin` remained confirmable for both origins despite the elevation reason (`tests/test_policy_gate.py:563`, `gate-logs/C4-verify.log:116-126`). |
| C3 Change | NEEDS-HUMAN | Confirm prior work and ordering with #213 before landing — the brief records merged and closed work by path for `parse.py` and `rules.py` only. The disposable repository has one base commit and no remote to verify the remaining paths or upstream state (`brief.md:14`, `brief.md:22`, `patch.diff:111`). |
| C4 Verification (red→green) | PASS | I reproduced 129 failures and 287 passes before restoring production, then 416 passes using the pinned parser and walker. The failures were 128 feed assertions and one budget test (`pyproject.toml:20-22`, `gate-logs/C4-verify.log:17-19`, `gate-logs/C4-verify.log:12440-12445`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve confirmation for a lone `exec -a "job-$!"` — Bash supplies one name, yet the check for any `!` makes the gate attribute an unrelated pipe to the next command in both origins (`brief.md:94`, `src/nl_shell/gate/parse.py:393`, `src/nl_shell/gate/parse.py:411-412`). |
| T1 Structure | PASS | Both origins reach the public Ubuntu classifier with reason checks, and separate walker assertions distinguish an unknown stdin fact from the policy verdict (`tests/test_policy_gate.py:56-59`, `tests/test_policy_gate.py:546-556`). |
| T2 Shape | PASS | The threat model and architecture accompany the §5 change, including the cost of the second walk and limits on what it proves (`gate-logs/T2-threat-model.log:10`, `.oss-scanner/threat_model.md:283-307`, `docs/design/architecture/08-crosscutting-concepts.md:74-77`). |
| T3 Runtime | PASS | The frozen suite recorded 8,015 passes and two skips. My rerun had 7,962 passes, three skips and 52 socket-related failures. All 52 also failed with production stashed under the same sandbox restrictions (`gate-logs/T3-suite.log:133-134`, `tests/test_reader.py:291`, `tests/test_teacher_endpoint.py:193`). |
| T4 Contribution | N/A | The PR description is drafted after Check and publish must rerun the contribution audit. I separately reproduced six documentation test passes, immutability success, 94 valid links and 30 indexed ADRs (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18-23`). |
| T5 Judgment | PASS | The requested controls distinguish option-only `exec` from launching a command, require both reasons for rejected feeds and preserve the full reason set for controls (`tests/test_policy_gate.py:586-599`, `tests/test_policy_gate.py:642-653`, `tests/test_policy_gate.py:699-718`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the broader §5 refusal is worth the cost to users — mismatched walks can refuse unrelated commands and a second walk can halve the usable input budget, while some group feeds remain outside coverage (`brief.md:11`, `.oss-scanner/threat_model.md:291-307`). |

### C5 evidence

For `echo hi | { exec -a "job-$!" </dev/null; sudo ls; }`, the base returned `privileged` with `rejected=False` for both origins. The patch kept the class, rejected the command and added `forbidden stdin feed`. Replacing `$!` with `$$` preserved confirmation. The same false refusal occurred with `-a "${USER:-name@example}"`.

I ran Bash 5.3.9 with `cat` in place of `sudo ls`. With either quoted name, `cat` read zero bytes from `/dev/null` and matched `README.md` byte for byte when redirected there. With `-a "$@"` and no positional parameters, Bash reported a missing argument and `cat` read `hi` from the pipe. Keep that refusal and add both quoted single-name controls for both origins alongside `tests/test_policy_gate.py:707`.

<!-- pdca:leaf-complete -->
