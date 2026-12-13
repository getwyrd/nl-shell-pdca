Task under review (issue 204, `gate-command-table-engine`): replace the policy gate's command-layer stub — every command `mutating`, "not allowlisted" — with a reviewed, data-driven command table for the Ubuntu 26.04 target that classes destructive, elevating and code-running commands and applies the §5 sudo rejections, backed by a mandatory reference-host grammar audit.

**Outcome: not ready.** The whole suite is red because of this patch (T3), and the table has a §5 hole on the reference host that the "live" audit cannot see (C5). Both are builder-fixable.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief states a falsifiable criterion, binding verdict tables and scope limits tight enough to judge the patch against; the one reading it leaves open (whether stored code such as `trap` owes the decision-B floor) is raised under Validation, not a spec defect. |
| C2 Reproduction (red pre-fix) | PASS | Re-derived: with the production change stashed, `rm -r build`, `sudo true` (typed) and `sudo -S true` (proposal) all return `mutating`, "not allowlisted", `rejected=False`, and the bundle files fail on executed assertions (138 failed, 339 passed, 0 errors), including the live audit's in-body inventory assertion (`tests/test_gate_commands.py:533`). |
| C3 Change | PASS | The diff stays inside the deliverable boundary (rules, table loader, gate composition at `src/nl_shell/gate/__init__.py:204-207`, target data, harvest script, tests, spec, threat model); the cli/repl `target_id` plumbing is the carry-forward's sanctioned exception; `parse.py` and the dependency pins are untouched; production code is about 35 KB against the 150 KB split threshold. |
| C4 Verification (red→green) | PASS | Re-ran both legs in the disposable target and matched the gate log exactly (red 138 of 477, green 477 passed) — but this green does not establish the criterion's "no unexplained option mismatches": the sudo-family leg of the audit reads a recorded extract, not the host (see C5). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | The §5 invariant is not restored for `sudo-rs`: the installed 0.2.13 binary accepts `-p`/`--prompt`, the row omits both (`targets/ubuntu-26.04/commands.toml:73-114`), so typed `sudo-rs -p evil -S true` is `privileged` and NOT rejected (the unknown option's value is taken as the child, hiding `-S` too, `src/nl_shell/gate/rules.py:267-269`); the audit misses it because sudo rows are checked against a fixture, not live help (`tests/gate_help_audit.py:318-323`). |
| T1 Structure | PASS | No gate configured; judged by reading: files land where the brief's deliverable list puts them, audit helpers stay test-only, no OS name appears under `src/` (ADR-0023 carry-forward item 1), and the loader refuses ids and paths outside the trusted root (`src/nl_shell/gate/command_table.py:168-183`). |
| T2 Shape | PASS | Advisory gate green and the hunks read true to scope (`.oss-scanner/threat_model.md:134-137`, `:233-242`); note the guarantee "rejects `sudo -S`, `-p`, `-A`" for the reviewed sudo family overstates what ships until the C5 gap is closed. |
| T3 Runtime | FAIL | Reproduced (1 failed, 1643 passed, 1 skipped) and attributed to the patch: `tests/test_teacher_endpoint.py:637` passes with the change stashed (101 passed) and fails with it, because the CLI now hands the gate the synthetic target `testos-1` (`src/nl_shell/cli.py:106`), which has no command table, so `df -h` gets decision C and "Command rejected." |
| T4 Contribution | N/A | The contribution-artifact audit is deferred by design — `pr-description.md` is drafted after Check and the gate re-runs at publish (`gate-logs/T4-contribution.log`); the host-docs half is green (immutability OK, 91 links, 30 ADRs, 0 problems), and my own prior-art query by affected path found only merged PRs (#203, #255, #263, #267, #268, #281), none shipping a command table. |
| T5 Judgment | NEEDS-HUMAN [impl] | Second consecutive T3 red on a sign-off that said "T3 must be green": the `target_id` plumbing was added without adapting the one untouched test file that drives the real CLI under a synthetic target (`tests/test_teacher_endpoint.py:224`), so the gating suite fails on a fixture the builder can fix without changing the fail-closed design. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide (1) whether sudo-family grammar may rest on recorded man extracts when live help runs on this host — it is what let the `-p` gap through; (2) whether `trap 'x' EXIT` staying `session-altering` with no decision-B reason is the intended reading of "stored code"; (3) whether the conservative proposal refusals already accepted for M0 (`sudo ls -la /root`) remain acceptable in daily use. |

## How this was checked

- All re-runs were in the disposable target copy, with the instance virtualenv's interpreter used only as the toolchain (the system Python lacks the pinned parser packages: bashwalker 0.2.0, tree-sitter 0.27.0, tree-sitter-bash 0.25.1). Scratch output stayed inside this directory; the target tree was restored after the stash (17 changed paths, empty stash list).
- This host is the reference host: Ubuntu 26.04.1 LTS, with both `/usr/bin/sudo.ws` and `/usr/bin/sudo-rs` present, so the live audit was mandatory and executed in my green leg (no skip in the bundle files; the suite's one skip is `tests/test_command_provider.py:301`, an unrelated VM test).
- Gate rows adjudicated from logs where I could not re-run the wrapper itself: `C4-verify`, `T3-suite`, `T2-threat-model`, `host-docs` all have logs and I reproduced the first two independently. `T4-contribution` is `deferred`, recorded N/A.

## Finding 1 — T3 red is caused by the patch (builder-fixable)

- `tests/test_teacher_endpoint.py::test_default_path_opens_no_tcp_connection` builds a synthetic target `testos-1` under a temporary targets root (`tests/test_teacher_endpoint.py:37-50`, `:224`) and expects the proposal `df -h` to be shown.
- With the patch, `cli.main` passes `selection.target.id` to the REPL (`src/nl_shell/cli.py:106`, `:116`), and the gate loads `commands.toml` by id from the fixed shipped root (`src/nl_shell/gate/command_table.py:169-176`). There is no `testos-1` there.
- Direct call confirms it: `classify('df -h', origin='proposal', label='read-only', target_id='testos-1')` returns `privileged`, rejected, ("could not class", "cannot read command table"); the same call with `ubuntu-26.04` returns `mutating`, not rejected.
- The fail-closed behaviour is what the brief requires for an absent table, so the test fixture is what needs adapting, not the loader. `tests/test_backend.py` and `tests/test_turn_pipeline.py` were adapted for the new argument; this file was missed.

## Finding 2 — `sudo-rs -p` is not rejected, and the audit cannot see why (builder-fixable)

Observed on this host:

| Input (typed) | Result |
|---|---|
| `sudo-rs -p evil true` | `privileged`, not rejected ("option the gate does not know") |
| `sudo-rs -p evil -S true` | `privileged`, not rejected — the forbidden `-S` is missed as well |
| `sudo-rs -p evil -A true` | `privileged`, not rejected |
| `sudoedit -p evil f`, `sudoedit-rs -p evil f` | `privileged`, not rejected |
| `sudo -p evil true`, `sudo.ws -p evil true` | `privileged`, rejected ("forbidden sudo prompt option") — correct |

- Proposals are still rejected in these forms (unknown option under elevation), so the exposure is the typed origin. Spec §5 forbids `-p`/`--prompt` for sudo and reviewed aliases without an origin exception (`docs/design/specs/policy-gate/v1.md:194`).
- Cause in the table: the `sudo-rs`, `sudoedit` and `sudoedit-rs` rows declare no `-p` or `--prompt`; only the `sudo.ws` and `sudo` rows do (`targets/ubuntu-26.04/commands.toml:32`, `:65`, `:140`, `:173`).
- Cause in the evidence: all five sudo-family audit records take the recorded-source path with the reason "The restricted host cannot run set-id sudo help" (`tests/fixtures/gate_help/usage.toml:3-64`). That path checks the man page's digest and then parses the checked-in fixture; nothing ties the fixture's contents to the binary.
- The fixture `tests/fixtures/gate_help/sudo-rs.txt` has no prompt entry. The installed man page does document it, but with an upstream typo — the entry reads `p, --prompt=prompt` with no leading dash (`/usr/share/man/man8/sudo-rs.8.gz`, source line 131) — which is the likely reason an extract keyed on leading dashes dropped it.
- The stated reason did not hold in my environment: `/usr/bin/sudo.ws --help` and `/usr/bin/sudo-rs --help` both exit 0 with stdin closed (`NoNewPrivs: 0`). Feeding that live output to the patch's own `compare` reports `sudo-rs [command] --prompt: advertised but undeclared (value)` and `-p: advertised but undeclared (value)`.
- The same live comparison for `sudo.ws` reports three differences that look like help-format artefacts rather than table errors (`--preserve-env` parsed as optional-separate; `-N`/`--no-update` absent from `--help` but present in the man page). A live probe for this family would need those recorded as reviewed exceptions.
- I did not determine whether sudo help is blocked in the builder's or the driver's sandbox; the gate log does not show it either way.

## Smaller observations (not verdict-changing)

- **Stored code and decision B.** `trap 'rm -rf ~' EXIT` returns `session-altering` with no "runs code the gate cannot read" reason, although the row declares `operand = "text"` (`targets/ubuntu-26.04/commands.toml:1183-1186`). On a plain-grammar row that declaration never fires, because the check requires a non-empty tail (`src/nl_shell/gate/rules.py:497-503`). The brief's decision B lists stored code at the `destructive` floor while its Scope puts stored-code analysis out of scope, so this is the human's call (Validation item 2). `bind -x` and `complete -C` do get the floor.
- **`kill` spellings.** Only the exact argv `-9 -1` is matched (`src/nl_shell/gate/rules.py:543`): `kill -s KILL -1` and `kill -9 -- -1` return `mutating`. The spec enumerates only `kill -9 -1`, so this is within the letter of scope.
- **Parse-recovery raise.** `PATH=x >/dev/null; cat` moved from `session-altering` to `privileged` (`tests/test_policy_gate.py:217`) because the walker reports `;` as a non-literal command word. This follows the brief's decision D ("do not special-case incomplete parse recovery") and is not rejected for typed input.
- **Test-side signature probes.** `tests/test_policy_gate.py:58-60` and `tests/test_gate_commands.py:39-43` check for `target_id` in the classifier's signature so the red leg fails on assertions rather than `TypeError`. These are reversal accommodations in tests, not guards in production code, so the C5 symptom-guard rule does not fire.
- **Carry-forward items spot-checked and holding:** typed unreadable command words are `privileged` and not rejected; `cat /etc/passwd` is not matched by basename; unreadable option words raise to the row's highest class and `--` proves an operand; the unknown-wrapper path keeps the §5 checks (`setsid sudo -S true`, `nice -5 sudo -S true`); spec row 16 and gate-vector row 16 agree; §4's enumerated list and the truncating-redirect gap are present in the spec.

<!-- pdca:leaf-complete -->
