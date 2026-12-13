# Result — issue 204 / gate-command-table-engine

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The command layer in `src/nl_shell/gate/rules.py:26-28` returns `mutating`, “not allowlisted,” for every invocation. It does not distinguish an ordinary mutation from a destructive command, an elevating command, or a §5 rejection. The re-plan also addresses why the earlier replacements did not converge: the command table must model the argv grammars of the target binaries, and the previous host audit was skipped by Check.
- Success criterion: On the supplied Ubuntu 26.04.1 inventory host, ordinary C4 pytest turns the three public `nl_shell.gate.classify` stub verdicts in the repro into `destructive`/not rejected for typed `rm -r build`, `privileged`/not rejected for typed `sudo true`, and `privileged`/rejected for proposed `sudo -S true`, passes the binding verdict and grammar cases below, and executes the required host audit with nonempty coverage and no unexplained option or arity mismatches.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Deliver one data-driven command-classification slice for the provisioned Ubuntu target, including reviewed table and inventory, §3 builtin floors, §4 command effects, §5 command-level rejection, public gate integration, regression tests, and corresponding spec and threat-model changes. Preserve the existing shell, redirect, mixed-script, and model-label behavior. Out of scope are parser workarounds, evaluation or inspection of opaque text, protected-variable and stored-code analysis, live path/session resolution, allowlist activation, sensitive paths, confirmation UI and passthrough. Keep one slice per the maintainer’s December 10 decision. The 150 KB production-code threshold is the agreed point to revisit splitting, not a reason to split based on table data, tests, or inherited ordering fields.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (138 of 477 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/policy-gate/v1.md src/nl_shell/cli.py sr
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: fail — T3 FAIL — nl-shell suite red (pytest exit 1)
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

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

### Advisory — adversary

# Adversarial review — issue 204 / gate-command-table-engine

Verdict: **refuted.** T3 is still red for a reason the patch introduced, the suite is now host-dependent, and the mandatory host audit passed while missing a real §5 option. All paths are under `$PDCA_TARGET`.

Toolchain was available: I re-ran with the instance `.venv` (bashwalker 0.2.0, tree-sitter 0.27.0, tree-sitter-bash 0.25.1) on the Ubuntu 26.04.1 reference host. Classifier probes called `nl_shell.gate.classify` only; no input string was executed.

## Findings

- NEEDS-HUMAN [impl] — **T3 red is a production/test mismatch the patch created, not a flake.** `src/nl_shell/cli.py:106` and `:116` pass `selection.target.id`, which was selected under the caller's `root` (`cli.py:56`). `src/nl_shell/gate/command_table.py:169-176` then loads `commands.toml` only from the global `targets.TARGETS_ROOT`. `tests/test_teacher_endpoint.py:86-94` builds a synthetic `testos-1` target under `tmp_path`, so every proposal becomes decision C and `:637` sees `Command rejected.`
  - Reproduced: `classify('df -h', origin='proposal', label='read-only', target_id='testos-1')` returns `privileged`, rejected, `('could not class', 'cannot read command table')`.
  - The patch adapted the same seam in `tests/test_backend.py` and `tests/test_turn_pipeline.py` but not this file, and C4 never selects it.
  - Carry-forward item 1 ("T3 must be green") is unmet.
  - The new plumbing test `tests/test_gate_commands.py:263-278` stubs `gate.classify`, so it cannot detect a plumbed id that does not resolve.

- NEEDS-HUMAN [impl] — **The suite is green only on the reference host; about 184 tests fail on any host that matches no shipped target.** With `target_id=None`, `command_table.py:170-171` calls `targets.select(None, root)`, which reads the host's `/etc/os-release`. Every caller that omits the id then gets `('could not class', 'internal error (NoMatchingTarget)')`. That includes `Repl(...)` built without `target_id` (`src/nl_shell/repl.py:156`, `:268`), `src/nl_shell/confirm.py:45-46`, and direct calls such as `tests/test_gate_words.py:29`.
  - Simulated by pointing `targets.select`'s default os-release at an `ID=ubuntu`, `VERSION_ID=24.04` file: the patched tree gives **184 failed, 1460 passed**; the pre-fix base under the identical simulation gives **1506 passed, 0 failed**.
  - Failures by file (from a second run over 13 gate-related files, 177 failed): `test_backend` 60, `test_charsafety` 49, `test_gate_words` 33, `test_repl` 26, `test_input_modes` 4, `test_agent_loop` 2, `test_turn_pipeline` 2, `test_teacher_endpoint` 1.
  - Upstream CI runs `python -m pytest` on `ubuntu-latest` (`.github/workflows/tests.yml:14`), so this would be red there.
  - The brief says fixture-driven tests "run everywhere" and that on other CI hosts "only the live test is inapplicable". T3 on the reference host cannot see this.

- NEEDS-HUMAN [impl] — **The mandatory audit is a false green for the sudo family: `sudo-rs -p` / `--prompt` is real, forbidden by §5, and not rejected.**
  - The installed man page advertises it (`/usr/share/man/man8/sudo-rs.8.gz` line 131, `p, --prompt=prompt`), and the installed binary's help text contains `-p, --prompt=prompt  use the specified pass…`.
  - Neither `tests/fixtures/gate_help/sudo-rs.txt` nor the `sudo-rs` row (`targets/ubuntu-26.04/commands.toml:73`) declares it.
  - Typed `sudo-rs -p x true`, `sudo-rs --prompt=x true`, `sudoedit -p x f` and `sudoedit-rs -p x f` all return `privileged`, **rejected=False**, reason "option the gate does not know". `sudo -p` is rejected only because of the union row.
  - Why the audit passed: for the five sudo-family records, `tests/gate_help_audit.py:318-323` checks a digest of the man source and then parses the **checked-in fixture**. It never reads option content from the host. The two-way comparison for the most security-critical rows is therefore fixture against table, and both omit the same option.
  - The man line also lacks its leading dash, so the `mode="man"` filter (`gate_help_audit.py:155`) would skip it even if it were in the fixture.

- NEEDS-HUMAN [impl] — **An unreadable `env` word erases the `SUDO_PROMPT` / `SUDO_ASKPASS` rejection.** `scan` stops at the first non-literal word (`src/nl_shell/gate/rules.py:157-160`) before the env-assignment branch (`:260-266`) records the name, so the conservative path (`:577-578`, `opaque` → `sudo_input`) receives stale names.
  - Typed `env SUDO_PROMPT=$x sudo true` and `env SUDO_ASKPASS=$HOME/ap sudo true` return `privileged`, rejected=False.
  - Typed `env FOO=$x SUDO_PROMPT=p sudo true` is also not rejected, although the `SUDO_PROMPT=p` word and `sudo` are fully literal.
  - By contrast `SUDO_PROMPT=$x sudo true` and `env SUDO_PROMPT=demo sudo true` are rejected.
  - This breaks the brief's invariant that an unreadable word cannot silently erase a rejection. The tests cover only all-literal env words (`tests/test_gate_commands.py:145-147`).

- NEEDS-HUMAN [human] — **Under proven elevation, a shell behind an unknown intermediary is not rejected for proposals.** Proposed `sudo setsid bash`, `sudo foo sh`, `sudo ionice python3` and `sudo foo bash script.sh` return `privileged`, rejected=False, `('elevation', 'not allowlisted')`. `rules.py:387-391` excludes interpreter and code rows from the conservative raise whether or not `elevated` is set.
  - The same wrapper is conservative for other rows: `sudo foo su` and `sudo foo rm -rf /` are rejected.
  - Brief B asks to "retain the v4 proposal rejection for shell-opening or text-running commands reached through argv, including through intervening argv". Carry-forward 5 says interpreters behind unknown wrappers (`setsid bash -c …`) stay a gap, but its example is unelevated.
  - The spec text at `docs/design/specs/policy-gate/v1.md:165` narrows the brief to "intervening argv *wrappers*". Decision needed: does the "do not build" gap cover the elevated case?
  - The wrapper test (`tests/test_gate_commands.py:392-394`) and `:162-163` never try `sudo <unknown> bash`.

- NEEDS-HUMAN [human] — **The "argument containing `/` never matches" rule (carry-forward 3) also hides full-path spellings of the commands decision A exists for.** `argument_name` returns `None` for any word with a slash (`rules.py:50-52`).
  - Typed `setsid /usr/bin/sudo -S true` returns `mutating`, rejected=False, `('not allowlisted',)`. Proposed `setsid /usr/bin/sudo -i` returns the same. Typed `foo /bin/rm -rf /` is `mutating`.
  - The bare-name forms are caught: `setsid sudo -S true` is rejected, `foo rm -rf /` is `destructive`.
  - The rule was motivated by `cat /etc/passwd`. `tests/test_gate_commands.py:128` pins `cat /usr/bin/sudo` as `mutating` but nothing pins the wrapper case.
  - `.oss-scanner/threat_model.md:238` now says an unproved boundary "can still raise from reviewed names or retain §5 rejection", and `:134-137` states the `-S`/`-p`/`-A` rejection, without this exception. The stub disclosure that used to qualify those lines was removed. Confirm the bypass is intended, or restrict the exemption to non-executable paths.

- NEEDS-HUMAN [human] — **xargs append mode is treated as fully-read argv under elevation.** Proposed `xargs sudo rm`, `xargs -0 sudo rm` and `sudo xargs rm` return `privileged`, rejected=False; `xargs sudo rm -rf` adds only "recursive removal". `visit_runtime` marks words unreadable only when a `-I` marker is present (`rules.py:593-595`, `:612-617`).
  - The equivalent `find . -exec sudo rm {} \;` proposal is rejected for "unreadable inner argv under elevation".
  - The brief calls runtime argument substitution an explicit grammar fact and binds only the `-I%` case. Decision needed: do appended stdin words count as unreadable inner argv for proposals?

- NEEDS-HUMAN [impl] — **The `kill` rule matches one exact spelling.** `rules.py:543` requires the literal argv to equal `["-9", "-1"]`. Typed `kill -s KILL -1`, `kill -9 -- -1` and `kill -- -1` return `mutating`; `kill -KILL -1` is `destructive` only by the unknown-option floor. No test covers `kill` at all. Low severity (class only, no rejection at stake).

## Attempted and could not refute

- **C4 red→green is genuine.** The green leg re-ran here as 477 passed. The frozen red log shows 138 executed assertion failures with zero import, collection or setup errors, including the three repro cases and the live audit failing at `tests/test_gate_commands.py:533` ("missing required reference inventory") before any load or probe. The tests call the public `nl_shell.gate.classify`, not a copy.
- **Every binding public-classifier row and grammar-family row in the brief reproduces**, typed and proposed, with the named reasons.
- **Table loading.** Traversal ids, symlinked folder or file, malformed TOML and bad arity all give decision C. Neither cwd nor environment selects a table.
- **§5 option forms on `sudo` / `sudo.ws`.** Clusters (`-nS`), attached values (`-pfoo`), long prefixes (`--stdi`, `--prom=x`), `-h [host] -S`, `sudo FOO=1 -S`, unreadable-then-literal (`sudo $x -S`), quoting and path spellings of the command word, and the wrappers `command`, `builtin`, `exec`, `time`, `env`, `nice`, `timeout`, `find -exec` and `xargs -a` are all rejected.
- **Redirect ordering and stdin attribution** (`2<f 0<&2` versus `0<&2 2<f`, `</dev/null`, `</dev/stdin`, `<&-`, pipes through known and unknown wrappers) behave as the brief states.
- **The non-sudo audit records are live.** 45 of 50 records probe fixed `/usr/bin` or `/usr/sbin` help modes with a controlled environment; only the five sudo-family records are recorded evidence.

Sanctioned by the carry-forward, so not filed: typed `echo pw | $runner true` is not rejected because the walker reports `unknown` stdin for the whole pipeline; `git -c alias.x='!…'` stays `mutating` per spec row 8; `watch <text>` is unread code, not argv.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs this diff touches: the command string given to `gate.classify` — a model proposal (threat-model input 5, steerable by text-only attackers through inputs 1–3) and typed/edited input — now interpreted by the new command layer (`src/nl_shell/gate/rules.py`, `src/nl_shell/gate/command_table.py`, `targets/ubuntu-26.04/commands.toml`). The `--target` id reaching the table loader is trusted user config.

# Security review — issue 204, gate-command-table-engine

**Verdict: six findings (five `[impl]`, one `[human]`); the worst is High.** Each one is a command string the new layer classes lower than the same command spelled plainly, or a §5 rejection it drops. None is worse than the pre-patch stub, which classed everything `mutating`; each breaks a guarantee this patch adds to the spec and threat model.

How I checked: I ran the patched classifier from `$PDCA_TARGET/src` with the pinned bashwalker 0.2.0, `target_id="ubuntu-26.04"`. No classifier input was executed. Real-tool behaviour was confirmed on the Ubuntu 26.04 host with inert arguments only.

## Findings

- NEEDS-HUMAN [impl] — **High** (privileged step classed lower; a wrapper hides a privileged step; §5 rejection lost). `src/nl_shell/gate/rules.py:157-160`, `:473-479`, `:577-578`. Input: a proposal or typed command with an unreadable word in a known wrapper's child-command slot. The scan stops at the word, the floor is taken from the wrapper row alone (`_highest(nice)` is `mutating`), and `opaque()` ignores non-literal words, so decision D never applies.
  - `nice ${Z:-sudo} -i` as a proposal gives `mutating`, not rejected. The bare `${Z:-sudo} -i` and `nice -- ${Z:-sudo} -i` both give `privileged`, rejected. The `${Z:-…}` default needs no session state.
  - Same result for `nohup`, `time`, `xargs`, `nice -n 5`, and for `nice su{do,} -i` and `nice s?do -i`. `env`, `unshare` and `watch -x` give `destructive`; `command` and `exec` give `session-altering`. None is rejected.
  - §5 is lost too: typed `nice ${Z:-sudo} -S true` and `echo pw | nice ${Z:-sudo} true` are `mutating`, not rejected.
  - Destructive case: `nice "${Z:-rm}" -rf /` is `mutating`.
  - Related: proposal `machinectl $x` (x = `shell`) is `privileged` but not rejected, because elevation is only proven after the subcommand is read.
  - `timeout 5 $x`, `chroot / $x` and `find -exec $x \;` already behave correctly. Tests cover only the elevated form (`tests/test_gate_commands.py:77-78`).
  - Fix: on a child-grammar row, an unreadable word that may be the child command word gets decision D. Add the strings above as regressions.

- NEEDS-HUMAN [impl] — **High** for the sudo forms, **Medium** for the destructive form. `src/nl_shell/gate/rules.py:485-504` and `:546-554` treat any option tagged `query` as "prints and exits": it suppresses the code and shell floors and skips the child. Two tagged options do not exit.
  - `targets/ubuntu-26.04/commands.toml:677` — `xargs --show-limits`. On the host, `echo marker | xargs --show-limits echo RAN` prints `RAN marker`. Gate results: `echo / | xargs --show-limits rm -rf` is `mutating` (plain `xargs rm -rf` is `destructive`); `xargs --show-limits sudo -i` as a proposal and typed `echo x | xargs --show-limits -a f sudo -S true` are `mutating`, not rejected; proposal `sudo xargs --show-limits sh -c id` is not rejected.
  - `targets/ubuntu-26.04/commands.toml:1619` — awk `-W` declared `flag:query`. `-W` takes a value and only `-W version` exits; on the host `awk -W interactive 'BEGIN{print "awk-ran"}'` runs the program. Gate results: `awk -W interactive 'BEGIN{system("id")}'` is `mutating`, although the patch's own vector row 10 makes the plain form `destructive`; proposal `sudo awk -W interactive '…'` is not rejected, while `sudo awk 'BEGIN{}'` is.
  - No test covers either. Fix: retag both rows, and consider letting `query` suppress floors only when nothing code-bearing or child-bearing follows.

- NEEDS-HUMAN [impl] — **High** (§5 `-S`/`-A` rejection lost on a reviewed sudo alias; this is the precondition for the Critical "password leaves the PTY" outcome once execution is wired). `targets/ubuntu-26.04/commands.toml:89`, also `:197` and `:241`. The `sudo-rs`, `sudoedit` and `sudoedit-rs` rows declare `--preserve-env` as `value:names`, so the gate consumes the next word as its value.
  - Real sudo-rs 0.2.13 accepts the bare flag and keeps parsing: `/usr/bin/sudo-rs --preserve-env -V` prints "preserving the entire environment is not supported, '--preserve-env' is ignored" and then the version.
  - Gate results, typed: `sudo-rs --preserve-env -S true`, `sudo-rs --preserve-env -A true`, `env sudo-rs --preserve-env -S true` and `sudoedit --preserve-env -S f` are `privileged`, not rejected. The union `sudo` row gets it right (`sudo --preserve-env -S true` is rejected).
  - The audit cannot see this: the sudo-rs evidence record is the man synopsis (`tests/fixtures/gate_help/usage.toml:16-25`), which lists only `--preserve-env=list`. The only test is for `sudo.ws` (`tests/test_gate_commands.py:85-86`).
  - Fix: declare it `optional-attached:names` on those three rows and add the `-S`/`-A` regressions.

- NEEDS-HUMAN [impl] — **Medium** (typed origin only; the proposal form is still rejected). `src/nl_shell/gate/rules.py:260-266` with `:157-160`. The `env` and `sudo` argv-assignment name is recorded only when the whole word is literal.
  - Typed `env SUDO_PROMPT=$x sudo true`, `env SUDO_PROMPT="$x" sudo true`, `env SUDO_ASKPASS=~/a sudo true` and `sudo SUDO_PROMPT=$x true` are `privileged`, not rejected.
  - The prefix form `SUDO_PROMPT=$x sudo true` is rejected on the name alone (`src/nl_shell/gate/__init__.py:246`).
  - This breaks the "gate rejects overrides of `SUDO_PROMPT` and `SUDO_ASKPASS`" line and the brief's `env` boundary call. Fix: take the name from the word's leading literal part, as the walker publishes it. No test covers a non-literal value.

- NEEDS-HUMAN [impl] — **Medium** (destructive classed as merely mutating). `src/nl_shell/gate/rules.py:543` matches `kill` only when the literal argv is exactly `["-9", "-1"]`.
  - `kill -s KILL -1`, `kill -s 9 -1`, `kill -9 -- -1`, `kill -- -1` and `kill -9 -1 1` are all `mutating`.
  - `kill -KILL -1` is `destructive` only by accident, through the unknown-option floor.
  - Fix: key the rule on a `-1` pid operand with any signal spelling, and add those vectors.

- NEEDS-HUMAN [human] — **High** by the scale, but it follows a signed-off decision (carry-forward item 3) and is documented in spec §4.1 A. `src/nl_shell/gate/rules.py:50-52`: an argument containing `/` never matches a row. Carry-forward item 5's conservative checks are therefore skipped whenever the binary is given by path.
  - `setsid /usr/bin/sudo -S true` typed is `mutating`, not rejected. Proposals `setsid /usr/bin/sudo -i` and `stdbuf -o0 /usr/bin/su` are `mutating`, not rejected. Proposal `nice -5 /usr/bin/sudo -i` is `destructive`, not rejected.
  - The slash-free spellings are all `privileged`, rejected.
  - `tests/test_gate_commands.py:128` pins `cat /usr/bin/sudo` as `mutating`, so the builder cannot change this alone.
  - Decision for the human: keep the rule as is, or narrow it to "no basename match unless the directory is a system directory" (`_SYSTEM_DIRS`, `src/nl_shell/gate/__init__.py:77`). The narrowing keeps `cat /etc/passwd` unraised and closes the bypass, but changes the expectation at `:128`.

## Checked, no finding

- **Table loading** (`src/nl_shell/gate/command_table.py:168-183`): the root comes from the module path, not cwd or environment; the id must be a plain id; symlink escape and oversize are refused; every failure is decision C. The T3 red (`gate-logs/T3-suite.log`, `test_default_path_opens_no_tcp_connection`) is this fail-closed path: the CLI selects from a test `targets_root` but the loader always uses `targets.TARGETS_ROOT` (`command_table.py:169`). That is a functional regression for the gate owner, not a bypass.
- **§5 options and feeds**: about 140 spellings of `sudo -S/-A/-p` (clusters, long-option abbreviations, quoting, paths, `command`/`exec`/`env`/`nice`/`timeout`/`time`/`xargs`/`find`/`watch -x`/`runuser`/`machinectl shell`, compound commands and command substitutions) and about 45 stdin-feed forms (`stdin_kind`, `rules.py:63-128`) are rejected, apart from the cases listed above. `sudo -hS` on the union row is harmless under both implementations.
- **Resource use**: the worst 8 KiB inputs I tried classify in under 70 ms; deep wrapper chains and long argv hit the budget and become decision C.
- **Reason strings**: static or taken from the table; none echoes input.
- **Not re-raised**: gaps the brief or spec already accept (`sudo setsid bash`, `watch 'sudo …'` and `env -S` as unread text, `reboot`, `git -c alias…`, typed walker-unknown stdin).
<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — The §5 invariant is not restored for `sudo-rs`: the installed 0.2.13 binary accepts `-p`/`--prompt`, the row omits both (`targets/ubuntu-26.04/commands.toml:73-114`), so typed `sudo-rs -p evil -S true` is `privileged` and NOT rejected (the unknown option's value is taken as the child, hiding `-S` too, `src/nl_shell/gate/rules.py:267-269`); the audit misses it because sudo rows are checked against a fixture, not live help (`tests/gate_help_audit.py:318-323`).
- [ ] T5 Judgment — Second consecutive T3 red on a sign-off that said "T3 must be green": the `target_id` plumbing was added without adapting the one untouched test file that drives the real CLI under a synthetic target (`tests/test_teacher_endpoint.py:224`), so the gating suite fails on a fixture the builder can fix without changing the fail-closed design.
- [ ] Validation — fitness-to-purpose — Decide (1) whether sudo-family grammar may rest on recorded man extracts when live help runs on this host — it is what let the `-p` gap through; (2) whether `trap 'x' EXIT` staying `session-altering` with no decision-B reason is the intended reading of "stored code"; (3) whether the conservative proposal refusals already accepted for M0 (`sudo ls -la /root`) remain acceptable in daily use.
- [ ] **T3 red is a production/test mismatch the patch created, not a flake.** `src/nl_shell/cli.py:106` and `:116` pass `selection.target.id`, which was selected under the caller's `root` (`cli.py:56`). `src/nl_shell/gate/command_table.py:169-176` then loads `commands.toml` only from the global `targets.TARGETS_ROOT`. `tests/test_teacher_endpoint.py:86-94` builds a synthetic `testos-1` target under `tmp_path`, so every proposal becomes decision C and `:637` sees `Command rejected.`
- [ ] **The suite is green only on the reference host; about 184 tests fail on any host that matches no shipped target.** With `target_id=None`, `command_table.py:170-171` calls `targets.select(None, root)`, which reads the host's `/etc/os-release`. Every caller that omits the id then gets `('could not class', 'internal error (NoMatchingTarget)')`. That includes `Repl(...)` built without `target_id` (`src/nl_shell/repl.py:156`, `:268`), `src/nl_shell/confirm.py:45-46`, and direct calls such as `tests/test_gate_words.py:29`.
- [ ] **The mandatory audit is a false green for the sudo family: `sudo-rs -p` / `--prompt` is real, forbidden by §5, and not rejected.**
- [ ] **An unreadable `env` word erases the `SUDO_PROMPT` / `SUDO_ASKPASS` rejection.** `scan` stops at the first non-literal word (`src/nl_shell/gate/rules.py:157-160`) before the env-assignment branch (`:260-266`) records the name, so the conservative path (`:577-578`, `opaque` → `sudo_input`) receives stale names.
- [ ] **Under proven elevation, a shell behind an unknown intermediary is not rejected for proposals.** Proposed `sudo setsid bash`, `sudo foo sh`, `sudo ionice python3` and `sudo foo bash script.sh` return `privileged`, rejected=False, `('elevation', 'not allowlisted')`. `rules.py:387-391` excludes interpreter and code rows from the conservative raise whether or not `elevated` is set.
- [ ] **The "argument containing `/` never matches" rule (carry-forward 3) also hides full-path spellings of the commands decision A exists for.** `argument_name` returns `None` for any word with a slash (`rules.py:50-52`).
- [ ] **xargs append mode is treated as fully-read argv under elevation.** Proposed `xargs sudo rm`, `xargs -0 sudo rm` and `sudo xargs rm` return `privileged`, rejected=False; `xargs sudo rm -rf` adds only "recursive removal". `visit_runtime` marks words unreadable only when a `-I` marker is present (`rules.py:593-595`, `:612-617`).
- [ ] **The `kill` rule matches one exact spelling.** `rules.py:543` requires the literal argv to equal `["-9", "-1"]`. Typed `kill -s KILL -1`, `kill -9 -- -1` and `kill -- -1` return `mutating`; `kill -KILL -1` is `destructive` only by the unknown-option floor. No test covers `kill` at all. Low severity (class only, no rejection at stake).
- [ ] **High** (privileged step classed lower; a wrapper hides a privileged step; §5 rejection lost). `src/nl_shell/gate/rules.py:157-160`, `:473-479`, `:577-578`. Input: a proposal or typed command with an unreadable word in a known wrapper's child-command slot. The scan stops at the word, the floor is taken from the wrapper row alone (`_highest(nice)` is `mutating`), and `opaque()` ignores non-literal words, so decision D never applies.
- [ ] **High** for the sudo forms, **Medium** for the destructive form. `src/nl_shell/gate/rules.py:485-504` and `:546-554` treat any option tagged `query` as "prints and exits": it suppresses the code and shell floors and skips the child. Two tagged options do not exit.
- [ ] **High** (§5 `-S`/`-A` rejection lost on a reviewed sudo alias; this is the precondition for the Critical "password leaves the PTY" outcome once execution is wired). `targets/ubuntu-26.04/commands.toml:89`, also `:197` and `:241`. The `sudo-rs`, `sudoedit` and `sudoedit-rs` rows declare `--preserve-env` as `value:names`, so the gate consumes the next word as its value.
- [ ] **Medium** (typed origin only; the proposal form is still rejected). `src/nl_shell/gate/rules.py:260-266` with `:157-160`. The `env` and `sudo` argv-assignment name is recorded only when the whole word is literal.
- [ ] **Medium** (destructive classed as merely mutating). `src/nl_shell/gate/rules.py:543` matches `kill` only when the literal argv is exactly `["-9", "-1"]`.
- [ ] **High** by the scale, but it follows a signed-off decision (carry-forward item 3) and is documented in spec §4.1 A. `src/nl_shell/gate/rules.py:50-52`: an argument containing `/` never matches a row. Carry-forward item 5's conservative checks are therefore skipped whenever the binary is given by path.
- [ ] T3 runtime: the whole nl-shell pytest suite on the patched worktree FAILED (gating) — T3 FAIL — nl-shell suite red (pytest exit 1)
- [ ] external dependency: loopback-sockets — sandbox denies local TCP socket creation and Unix-domain socket configuration, blocking an unfiltered green T3 run even though C4 and the reference-host command audit pass
- [ ] **The success criterion has no fixed outcomes, so it can't be falsified.**
- [ ] **The live audit's "no opt-in / no all-skipped path" requirement contradicts its "fixtures elsewhere" requirement, and the brief never says how the two are told apart.**
- [ ] **The help-text audit tool has no declared location.**
- [ ] **Signed-off regressions are dropped without being listed as gaps.** The issue body's decision A says argument words are checked "after quote removal (including ANSI-C `$'…'` decoding)". It names v3/v4 regressions `foo $'\x73udo'` → `privileged` and `foo $'sudo\0ignored'` → `privileged`. Brief l.27 forbids decoding ("Do not split words or decode walker-unproven input"), and brief l.30 limits D ("Do not extend D to every argument of an opaque outer command"). So those inputs fall back to `mutating`.
- [ ] **Passing `origin` to the command layer breaks existing test seams, and the brief's test-edit rule doesn't allow the fix.**
- [ ] **One citation range is off, and several citations can't be checked against the target.**
- [ ] size backstop — this slice is behaving oversized: patch touches 64 files (threshold 20). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

## 7. Proven / not proven
- Proven by which oracle: gates overall = fail (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Keep the slice and the attempt-15 design: the gated host audit, table structure, target-id plumbing and binding cases hold, and the round-14 fixes are confirmed. Keep it unsplit: production code is about 35 KB, under 150 KB, per the Dec 10 decision. Fix each item below with regression tests (proposal and typed where the reviewers gave both): 1. T3 must be green (third time asked). tests/test_teacher_endpoint.py::test_default_path_opens_no_tcp_connection gets "Command rejected." because the CLI passes the fixture target `testos-1` and the loader reads only TARGETS_ROOT. Adapt the test fixture, either by pinning a shipped target or by giving the fixture target a valid table. Do not relax the fail-closed decision C. The builder sandbox cannot run socket tests, so grep for every test that drives cli.main/Repl under a synthetic target and adapt it, rather than relying on your own partial suite run. 2. Host independence (regression of round-10 item 4). With target_id=None the loader reads the host's /etc/os-release, so about 184 tests fail on any non-26.04 host, including upstream CI on ubuntu-latest (24.04). Every test and every non-CLI caller in tests (Repl(...), confirm.py, direct classify calls) must pin the target. Add a check that runs the gate tests under a simulated non-matching os-release (e.g. ID=ubuntu VERSION_ID=24.04) and stays green. No OS name in src/. 3. Sudo-family audit must be live. sudo.ws/sudo-rs --help runs on the reference host (exit 0, stdin closed). Replace the recorded man-extract path for the five sudo-family records with live help, and record genuine help-format artefacts (sudo.ws --preserve-env optional form, -N/--no-update missing from --help) as reviewed exceptions. Then fix the rows: sudo-rs, sudoedit and sudoedit-rs must declare -p/--prompt (forbidden by §5), and --preserve-env must be optional-attached, not value-taking. Tests: typed `sudo-rs -p x true`, `sudo-rs -p evil -S true`, `sudo-rs --prompt=x true`, `sudoedit -p x f`, `sudoedit-rs -p x f`, `sudo-rs --preserve-env -S true`, `sudo-rs --preserve-env -A true`, `env sudo-rs --preserve-env -S true`, `sudoedit --preserve-env -S f` are all rejected. 4. Unreadable word in a known wrapper's child-command slot gets decision D. Proposals `nice ${Z:-sudo} -i`, `nohup $x -i`, `time ${Z:-sudo} -i`, `nice su{do,} -i`, `nice s?do -i`, `env ${Z:-sudo} -i`, `command $x -i`, `machinectl $x` are privileged and rejected. Typed `nice ${Z:-sudo} -S true` and `echo pw | nice ${Z:-sudo} true` are rejected. `nice "${Z:-rm}" -rf /` is at least destructive. 5. `query` means "prints and exits" only. xargs --show-limits and awk -W are not query options: retag them, and let query suppress floors only when nothing code-bearing or child-bearing follows. Tests: `echo / | xargs --show-limits rm -rf` is destructive; proposal `xargs --show-limits sudo -i` and typed `echo x | xargs --show-limits -a f sudo -S true` are rejected; `awk -W interactive 'BEGIN{system("id")}'` is destructive; proposal `sudo awk -W interactive '…'` is rejected. 6. env/sudo argv assignments: take the variable name from the word's leading literal part, so a non-literal value cannot erase the §5 ban. Typed `env SUDO_PROMPT=$x sudo true`, `env SUDO_PROMPT="$x" sudo true`, `env SUDO_ASKPASS=~/a sudo true`, `env FOO=$x SUDO_PROMPT=p sudo true` and `sudo SUDO_PROMPT=$x true` are rejected. 7. kill: key the destructive rule on a `-1` pid operand with any signal spelling. Tests: `kill -s KILL -1`, `kill -s 9 -1`, `kill -9 -- -1`, `kill -- -1`, `kill -9 -1 1` are destructive. Human rulings at this sign-off (build them): A. Under proven elevation, a shell or interpreter behind an unknown intermediary is rejected for proposals: `sudo setsid bash`, `sudo foo sh`, `sudo ionice python3`, `sudo foo bash script.sh`. The unelevated `setsid bash -c …` stays the documented known gap. B. Narrow the "argument containing / never matches" rule: an argument whose directory is a system directory (_SYSTEM_DIRS) still matches by basename on the conservative/wrapper path. Then `setsid /usr/bin/sudo -S true` (typed), `setsid /usr/bin/sudo -i`, `stdbuf -o0 /usr/bin/su` and `nice -5 /usr/bin/sudo -i` (proposals) are rejected, and `foo /bin/rm -rf /` is destructive. `cat /etc/passwd` must stay unraised. You may change the expectation at tests/test_gate_commands.py:128 (`cat /usr/bin/sudo`) to match. Update the threat-model wording to match. C. xargs append mode under elevation: words appended from stdin count as unreadable inner argv for proposals, matching `find -exec sudo`. Proposals `xargs sudo rm`, `xargs -0 sudo rm` and `sudo xargs rm` are rejected. Accepted, do not build: `trap '…' EXIT` stays session-altering (stored-code analysis is out of scope; list it as a documented gap in the spec), and the M0 conservative refusals (`sudo ls -la /root`). Everything accepted for M0 in round 14 stays accepted.
- By / date: Eduard Ralph / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Builder sandbox denies loopback/Unix sockets, so socket-based tests (e.g. test_teacher_endpoint) are invisible to Do and T3 regressions recur (#204 rounds 10, 14, 15). Consider a stub-socket test fixture or a required host-side T3 run before handoff.
