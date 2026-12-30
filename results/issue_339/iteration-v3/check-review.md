Review #339 for Ubuntu 26.04 — classify scripts supplied on stdin to programs that open a shell or queue a job, while preserving verdicts for commands that ignore the feed.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Both origins have falsifiable expectations for literal scripts, unreadable input and modes that read no job, including separate elevation and rejection checks (`brief.md:10–12`, `brief.md:30–41`). |
| C2 Reproduction (red pre-fix) | PASS | With the tracked patch stashed, 460 tests failed and 153 passed. Both origins accepted `unshare <<<'sudo -i'` as mutating with only “not allowlisted” (`gate-logs/C4-verify.log:33–46`, `gate-logs/C4-verify.log:201–214`). |
| C3 Change | NEEDS-HUMAN | Confirm no merged or rejected upstream work supersedes this fix — Plan checked merged history for both affected paths and closed work including #205 and PR #227, but the supplied history has only one snapshot and no remote (`brief.md:13–15`, `brief.md:23`). |
| C4 Verification (red→green) | PASS | Restoring the patch cleared all 460 failures. All 613 ordinary cases passed with the pinned parsers, and the 10 skipped option checks passed separately on Ubuntu 26.04.1 (`pyproject.toml:20–22`, `gate-logs/C4-verify.log:20–22`, `gate-logs/C4-verify.log:21612–21614`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve a proven listing mode — both origins now reject `at -l -q "$q" <<<'sudo ls'` as privileged even though listing reads no job. The full scan detects this, but its caller still treats stdin as code (`src/nl_shell/gate/rules.py:1197–1201`, `src/nl_shell/gate/rules.py:1170–1177`). |
| T1 Structure | PASS | The tests use the public classifier for both origins, rule out fallback verdicts and isolate installed-program checks behind the reference-host marker (`tests/test_gate_opened_shell_stdin.py:24–39`, `tests/test_gate_opened_shell_stdin.py:455–472`). |
| T2 Shape | PASS | All 22 added vectors passed independently. The spec, architecture and threat model cover the new treatment of feeds and identify remaining limits (`targets/ubuntu-26.04/gate-vectors.toml:437`, `docs/design/specs/policy-gate/v1.md:462–483`, `docs/design/architecture/08-crosscutting-concepts.md:104–111`, `.oss-scanner/threat_model.md:471–490`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The gate host recorded 9,076 passes, 12 skips and five warnings. The local rerun had 9,021 passes, 13 skips and 54 socket-related failures, all reproduced on the base (`gate-logs/T3-suite.log:138–149`, `tests/test_reader.py:291`, `tests/test_teacher_client.py:160–163`, `tests/test_teacher_endpoint.py:186`). |
| T4 Contribution | N/A | The PR description is drafted after Check. The contribution audit runs at publish. The separate host documentation checks passed again (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN [impl] | Test both orders of `-l` and `-q "$q"` with redirected stdin — the terminal-only case passes even when the gate misreads listing as submission (`tests/test_gate_opened_shell_stdin.py:325–331`, `tests/test_gate_opened_shell_stdin.py:364`, `docs/design/specs/policy-gate/v1.md:456–460`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the remaining limits are acceptable for M0 — pipes can show only the destructive floor, and wrappers without a rule can still leave a script at the ordinary mutation level (`brief.md:26`, `docs/design/specs/policy-gate/v1.md:477–483`). |

### P2 — Listing jobs can trigger a false rejection

I passed the following strings to `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`. Typed input and proposals gave identical results. No jobs were submitted.

| Input | Base | Patched |
|---|---|---|
| `at -l -q "$q" <<<'sudo ls'` | Mutating, no rejection | Privileged, rejected |
| `at -q "$q" -l <<<'sudo ls'` | Mutating, no rejection | Privileged, rejected |
| `at -q "$q" -l -f job` | Mutating, no rejection | Mutating, no rejection |
| `at -q "$q" -l -f job </dev/null` | Mutating, no rejection | Destructive, no rejection |
| `at -q b -l <<<'sudo ls'` | Mutating, no rejection | Mutating, no rejection |

Bash passed the quoted scalar as one argument even for empty and space-containing values. The target declares that `-q` takes one value and `-l` reads no script (`targets/ubuntu-26.04/commands.toml:101–107`). Tracing both orders showed the first scan stopping before `"$q"` and leaving `-q` incomplete (`src/nl_shell/gate/rules.py:1118`). The full scan returned at `src/nl_shell/gate/rules.py:1201` with `unknown=False` and `no-script`. The caller continued to `src/nl_shell/gate/rules.py:1176–1177` and attributed “requests elevation” and “forbidden stdin feed” to a listing. Carry a proven no-script result back to the caller. For both origins, assert the base result of `mutating`, no rejection and only “not allowlisted” with a file redirect and a literal feed.

### Verification notes

All 136 unchanged-verdict cases passed against both trees. The focused run of the new module, inherited-feed tests and policy tests passed all 2,305 cases with the reference-host checks enabled. The documentation rerun passed six checker tests, immutability, 94 relative links and 30 ADRs.

The local sandbox denied socket creation or binding. I reran the reader, teacher client and endpoint tests against both source trees and compared the failing test names. All 54 matched. The frozen T3 log supplies the full-suite verdict. The initial local run also lacked `prompt_toolkit`, which I supplied from the local package cache before rerunning the suite.

<!-- pdca:leaf-complete -->
