Issue #212 aims to keep piped or inline input to elevating commands blocked across redirects while preserving confirmation for unrelated commands, for both typed input and proposals.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | Decide whether extending the inherited-feed rule to commands and groups on the line belongs in v1 — v1 explicitly permits class raises but leaves new outright refusals unspecified (`docs/design/specs/policy-gate/v1.md:699`, `docs/design/specs/policy-gate/v1.md:838`, `docs/design/adr/0013-policy-gate-v2.md:115`). |
| C2 Reproduction (red pre-fix) | PASS | With production stashed, both origins classified the piped `</dev/stdin` example as privileged but left it confirmable with no feed reason. Bash passed the pipe contents to a stand-in reader (`tests/test_policy_gate.py:563`, `gate-logs/C4-verify.log:125`, `gate-logs/C4-verify.log:228`). |
| C3 Change | NEEDS-HUMAN | Confirm prior art for `src/nl_shell/gate/__init__.py:265` — `brief.md:22` records merged history and closed unmerged work by path for `parse.py` and `rules.py` only. The disposable repository has one base commit and no remote to check earlier decisions about scheduling the second walk. |
| C4 Verification (red→green) | PASS | With the pinned parser and walker (`pyproject.toml:20-22`), I reproduced the same 139 failures out of 436 and then 436 passes after restoring the patch. The assertions require both feed and elevation reasons (`tests/test_policy_gate.py:650-652`, `gate-logs/C4-verify.log:18`, `gate-logs/C4-verify.log:14251-14252`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Keep a valid lone `exec -a` confirmable when `$@` is escaped or inside a quoted command substitution — both origins falsely report a feed even though Bash passes one name and the next command reads from `/dev/null` (`src/nl_shell/gate/parse.py:388`, `src/nl_shell/gate/parse.py:402`, `brief.md:107`). |
| T1 Structure | PASS | All 82 no-change results matched the base, including reason order. Recipients share one cached second walk charged to the existing budget (`src/nl_shell/gate/__init__.py:265-283`, `src/nl_shell/gate/parse.py:505-522`, `tests/test_policy_gate.py:694-699`). |
| T2 Shape | PASS | The changed paths match the threat-model check. The spec, architecture and threat model cover the refusal, and the threat model names residual gaps (`gate-logs/T2-threat-model.log:10`, `docs/design/specs/policy-gate/v1.md:699`, `docs/design/architecture/08-crosscutting-concepts.md:74`, `.oss-scanner/threat_model.md:295`). |
| T3 Runtime | PASS | The frozen suite passed 8,035 tests with two skips (`gate-logs/T3-suite.log:133-134`). My rerun had 7,982 passes, three skips and 52 failures. The same 52 reader and teacher tests failed on the base because the sandbox denied sockets (`tests/test_reader.py:291`, `tests/test_teacher_client.py:158-161`, `tests/test_teacher_endpoint.py:185`). |
| T4 Contribution | N/A | The PR description is drafted after Check, so publish must rerun the substantive contribution audit (`gate-logs/T4-contribution.log:10`). The separate docs rerun passed six tests and checked immutability, 94 links and 30 ADRs (`gate-logs/host-docs.log:18-23`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether the stricter refusals are worth the loss of confirmation — in both origins I saw `<&2` on piped `sudo ls` gain the feed refusal and the 800 appended `ls` commands trigger budget exhaustion. Both were confirmable on the base (`brief.md:111`, `docs/design/specs/policy-gate/v1.md:656-658`, `tests/test_policy_gate.py:766-769`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the protection is sufficient for #212 given the documented cases that remain confirmable, including a group fed by a here-document alone and a feed retained on another descriptor (`.oss-scanner/threat_model.md:295-310`). |

### C5 reproduction

I passed these strings to `classify` for `ubuntu-26.04` with each origin. No privileged command was executed.

```text
echo hi | { exec -a "${USER:-\$@}" </dev/null; sudo ls; }
echo hi | { exec -a "$(printf %s "$@")" </dev/null; sudo ls; }
```

Both were `privileged` and confirmable on the base. Both gained `forbidden stdin feed` and were rejected on the patch. With `USER` unset and either zero or two positional parameters, Bash passed exactly one name in each case. With `wc -c` standing in for the recipient, `exec` succeeded and the reader reported zero bytes.

The regular expression searches the whole quoted part. In the first case the dollar sign is escaped. In the second, only the inner `printf` sees the positional parameters. Add both inputs to the no-change controls at `tests/test_policy_gate.py:724-725` while keeping the direct `"$@"` and array cases refused (`tests/test_policy_gate.py:599-602`).

<!-- pdca:leaf-complete -->
