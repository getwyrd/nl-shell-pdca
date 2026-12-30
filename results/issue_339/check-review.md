Issue #339 asks the Ubuntu 26.04 policy gate to recognize scripts read by implicitly opened shells and queued jobs while preserving ordinary command input and existing refusals.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | Both origins have testable outcomes for literal scripts, unreadable sources, visible commands and listing modes, including the accepted quoted-option tradeoff (`brief.md:30–48`, `brief.md:98–106`). |
| C2 Reproduction (red pre-fix) | PASS | With the fix stashed, `unshare <<<'sudo -i'` returned `mutating`, accepted, with only “not allowlisted” for both origins (`tests/test_gate_opened_shell_stdin.py:45`, `gate-logs/C4-verify.log:209–222`). |
| C3 Change | PASS | The change stays within the approved classifier scope. The requested examples have vectors and the Ubuntu review list gives a disposition for each program (`targets/ubuntu-26.04/gate-vectors.toml:439–489`, `docs/design/specs/policy-gate/v1.md:498–511`, `brief.md:108`). |
| C4 Verification (red→green) | PASS | I reproduced 594 failures and 263 passes before the fix, then 857 passes with it, with 10 skips in each run. Enabling the Ubuntu reference checks gave 867 passes with the pinned parser and walker (`gate-logs/C4-verify.log:24`, `gate-logs/C4-verify.log:26406`, `pyproject.toml:20–22`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Distinguish literal `@` inside quoted substitutions from expansions that can yield several arguments — both origins still reject ordinary `cat` input and a proven `at -l` listing as scripts (`src/nl_shell/gate/rules.py:650`, `src/nl_shell/gate/rules.py:1256`, `src/nl_shell/gate/rules.py:1266`). |
| T1 Structure | PASS | Nested scripts share the outer verdict and both work budgets, so a new script cannot reset the assessment limits or discard an earlier refusal (`src/nl_shell/gate/__init__.py:298–318`). |
| T2 Shape | PASS | The threat model and spec both disclose the accepted job-file symlink limitation, and the architecture describes the visible-command case (`.oss-scanner/threat_model.md:492–497`, `docs/design/specs/policy-gate/v1.md:519–523`, `docs/design/architecture/08-crosscutting-concepts.md:104–114`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen run passed 9,320 tests with 12 skips (`gate-logs/T3-suite.log:151`). My run passed 9,265 with 13 skips and 54 socket-related failures. The same 54 tests failed on the base under sandbox socket restrictions (`tests/test_reader.py:291`, `tests/test_teacher_client.py:163`). |
| T4 Contribution | N/A | The PR description is drafted after Check and the required contribution audit runs at publish (`gate-logs/T4-contribution.log:10`). I separately reproduced all six documentation tests, immutability, 94 valid links and 30 indexed ADRs (`gate-logs/host-docs.log:18–23`). |
| T5 Judgment | NEEDS-HUMAN | Confirm the recorded prior-art review still covers the target base — `brief.md:23` records merged history by both affected paths and closed work including #227, but the single-commit copy contains none of the three cited commits or PR history to verify overlap independently. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether retaining the destructive floor without reporting elevation is acceptable when a quoted operand is itself an option — a user can still confirm a command whose feed reaches a shell (`docs/design/specs/policy-gate/v1.md:469–471`). |

### C5 evidence · P2

Bash `--noprofile --norc` with `set --` and `printf` confirmed that the quoted substitutions below each supply one argument. Only the classifier received the sample commands. On the base, both inputs were `mutating` and accepted for both origins.

- `chroot "$(printf /srv/root@v1)" cat <<<'foo > bar'` supplies the single root path `/srv/root@v1`. The patch rejects `> bar` as a relative redirect. Replacing `@` with `-` gives the expected `destructive` floor without rejection (`docs/design/specs/policy-gate/v1.md:453–462`).
- `at -q "$(printf %.1s a@b)" -l <<<'sudo ls'` supplies queue `a`. The patch returns `privileged` and “forbidden stdin feed”. Moving `-l` before `-q` restores the expected `mutating` result. With `</dev/null` in the original order the patch still raises the listing to `destructive` (`docs/design/specs/policy-gate/v1.md:488–496`).

Cover these single-argument cases alongside the existing multi-argument controls for `"$@"` and `"${p[@]}"` in `tests/test_gate_opened_shell_stdin.py:169`, `tests/test_gate_opened_shell_stdin.py:209–210` and `tests/test_gate_opened_shell_stdin.py:291–311`.

<!-- pdca:leaf-complete -->
