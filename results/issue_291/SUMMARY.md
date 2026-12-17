# Result — issue 291 / gate-classify-literal-bash-command-string

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The selected Ubuntu 26.04 command policy treats even a proven literal Bash `-c` operand as unreadable code. The current walker and command assessment start their allowances per shell layer and invocation respectively. [Issue #284](https://github.com/getwyrd/nl-shell/issues/284)
- Success criterion: `tests/test_gate_bash_command_string.py` exercises the public classifier for typed and proposal origins on Ubuntu 26.04. The clean launcher with `-c 'true'` yields `mutating`, `rejected=False`, and the same reasons as direct `true` (`not allowlisted`). The acceptance cases verify full nested policy, outer class and rejection preservation, decision B for unproven execution context, and one walker allowance and one command-assessment allowance per top-level classification, each with its own decision C reason.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Cover the reviewed Ubuntu 26.04 clean launcher’s single literal `-c` operand with no positional arguments and established default noninteractive Bash semantics. Apply the existing 4,096 walker-work ceiling and 32,768 command-work ceiling to the total root and nested work, with each walk bounded by the available allowance from its start. This includes non-nested sibling invocations whose combined command work crosses the existing ceiling and now yields decision C. Align the target rows and vectors, draft spec §4.1 and threat model with that behaviour. Stdin scripts, dependency changes, other grammars, immediate `eval`, runtime command-word handling, decision B′ and #206’s stored-code interpretation and protected variables are out of scope. Preserve the existing `sh -c` spec requirement and its pending implementation.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (17 of 232 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/policy-gate/v1.md src/nl_shell/gate/__in
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Task under review: issue #284/#291 (new feature). On Ubuntu 26.04, a proven-literal Bash `-c` operand under the reviewed clean launcher (`/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '<text>'`) should be classified by the full gate policy, not given a blanket "runs code the gate cannot read". The walker budget (4,096) and command-work budget (32,768) should apply once per top-level classification across root and nested work.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | brief.md is complete: success criterion, falsifiability, invariant (policy-gate v1 §1/§4.1, ADR-0013/0015/0029), scope with explicit exclusions, acceptance cases and prior-art by path (#203/#255/#204/#289; closed #227 touches only a workflow file). I could not re-query merged or closed PR history from this sandbox, so the prior-art claim is accepted as the brief states it. |
| C2 Reproduction (red pre-fix) | PASS | Re-ran on the pre-fix base (`git stash`, keeping only the new test). On a9af7af6 the launcher with `-c 'true'` gives `destructive` and `('not allowlisted','runs code the gate cannot read')` for both origins. `-c 'true &&'` gives the same and misses the parse reason and the proposal rejection. Two sibling copies of `env -i`×128 `true` give `mutating`. All of this matches brief.md:4/8. The new test failed 17 of 42 cases on the base. |
| C3 Change | PASS | The change covers the 6 code/data files in scope plus the spec and threat model, and has no dependency changes. `_assess` is extracted with shared `WalkBudget`/`CommandBudget` (src/nl_shell/gate/__init__.py:167, parse.py:214/223, rules.py:294). The clean-env/literal-command gate is at rules.py:501/560, with data rows at targets/ubuntu-26.04/commands.toml:240/405. The 3 edits to test_policy_gate.py only widen fake signatures to accept `**kwargs`. No assertions were weakened. |
| C4 Verification (red→green) | PASS | My own re-run with bashwalker 0.2.1 from PyPI, pinned tree-sitter, Python 3.14 on Ubuntu 26.04: red = 17 failed / 25 passed in tests/test_gate_bash_command_string.py with production hunks reverted; green = 838 passed / 1 skipped across test_gate_bash_command_string, test_policy_gate and test_gate_commands. This agrees with gate-logs/C4-verify.log (red 17/232, green 232/232). |
| C5 Causal adequacy | PASS | The fix changes the cause rather than guarding around it: the blanket opaque handling is replaced by real nested assessment, and the budgets move from per-layer/per-invocation to per-classification. No capability probe or try/fallback was added, so the symptom-guard smell-test does not fire. Mutation checks all fail the suite: disabling the nested-untrusted guard (__init__.py:195) fails 2 tests; disabling the nested stored-code floor (rules.py:413) fails 2; loosening the clean-env prefix match (rules.py:501-507) fails the 4 `PATH=.` cases. The carry-forward findings from iterations 1 and 2 are addressed. |
| T1 Structure | PASS | The change fits existing seams. Root and nested share one `_assess` path, so nested text cannot bypass a stage. The label is still applied once at the top. Budgets are explicit objects threaded through. The launcher shape is data-driven from commands.toml and validated in `_rule` (mode must be argv/shell, absolute first word). |
| T2 Shape | PASS | gate-logs/T2-threat-model.log shows the security paths touched together with an update to .oss-scanner/threat_model.md. The diff's threat-model and spec §4.1 text matches the implemented scope: clean launcher only, stdin scripts and `sh -c` pending, #206 pending, shared budgets. |
| T3 Runtime | PASS | gate-logs/T3-suite.log: 2165 passed, 2 skipped, exit 0, which includes the vector table and the budget regression. I re-ran the gate-relevant subset (838 passed). The bashwalker work-count dependency was really exercised (pinned 0.2.1 installed, not shimmed), and test_walker_allowance_spans_nested_strings checks the per-walk `max_work` values 4096 → remaining → remaining. |
| T4 Contribution | PASS | host-docs passes (gate-logs/host-docs.log: immutability OK, 0 broken links, 0 ADR problems). The T4-contribution row is `deferred` (N/A): pr-description.md and commit-msg are drafted after Check, and their audit re-runs at publish. |
| T5 Judgment | NEEDS-HUMAN | Decision owed: accept that nested text inherits the root policy's existing gaps exactly. Probe result: nested `PATH=. ls` → `mutating` and `PATH=.; ls` → `session-altering`, identical to typing them directly. That is the same "./ls from cwd" risk the iteration-1 review rated Medium at the env layer, but it was already reachable at root and protected names are #206 (out of scope). Separately, the whole-classification command budget now sends direct sibling commands to decision C. The brief scopes that in, but it is a user-visible behaviour change for long multi-command lines. Everything else I probed was conservative: alias, shopt, `set -o`, hash -p, trap, `&`, pipes, `$'…'`, redirects, elevated and nested-in-nested launchers. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decision owed: is exact-argv matching of one launcher line (absolute env/bash paths, only `LC_MESSAGES=C`, terminal stdin, no redirects/assignments/positional args) the right first unlock for #291's stdin follow-up wave? Every deviation stays at the `destructive`/opaque floor, so this unlocks only model proposals using that exact form. I confirmed on this host (Ubuntu 26.04.1, bash 5.3.9) that `env -i … bash --noprofile --norc -c` gets a default PATH without `.` and with expand_aliases off, which supports the "established default noninteractive" premise. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue #291 (literal Bash `-c` under the clean Ubuntu 26.04 launcher)

I re-ran the evidence instead of trusting it. I used the harness venv (`bashwalker 0.2.1`) against `$PDCA_TARGET` with the patch applied. I also extracted a copy of the `a9af7af6` base and mutation-tested the patch's guards in a scratch copy.

## Evidence (C4 / T3): holds

- `tests/test_gate_bash_command_string.py`: 42/42 pass on the patched tree. `gate-logs/C4-verify.log` shows 17 red on the base, all from the new file, through the public `nl_shell.gate.classify` (`tests/test_gate_bash_command_string.py:19-20`). No re-implementation and no mocked-away defect: the only monkeypatch (`:146-158`) wraps the real `parse.walk` and passes through to it. Two kinds of test pass on the base. `test_unproven_context_stays_opaque` (`:86-108`) and `test_elevated_opaque_payload_rejects_proposal` (`:122-125`) guard behaviour that should be retained, which is what the brief asks for. I could not show that any red→green test passes for the wrong reason.

## Refutation attempts that landed

- NEEDS-HUMAN [impl] — **The launcher's context guards are mostly unpinned by tests. Removing them leaves all 838 tests in `test_gate_bash_command_string.py`, `test_policy_gate.py` and `test_gate_commands.py` green.** I removed each guard in turn from a scratch copy:
  - `src/nl_shell/gate/rules.py:702` `and stdin == "terminal"` survives removal. With it gone, `printf / | /usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'xargs rm -rf'` stops reporting `runs code the gate cannot read` and is assessed as if stdin were the terminal. The brief limits this to "ordinary stdin", and nothing tests a pipe into the launcher. The only stdin case is `-c 'true' <<< 'true'` (`tests/…:94`), and the redirect guard catches that one too.
  - `rules.py:704` `and not invocation.redirects` survives removal. `<launcher> -c 'true' 2>/dev/null` silently flips from `destructive`/OPAQUE to `mutating`.
  - `rules.py:569` `or not words[-1].literal` survives removal. `<launcher> -c $'true'` flips from OPAQUE to `mutating`, so the ANSI-C operand is assessed as decoded text.
  - `src/nl_shell/gate/__init__.py:214` (the outer `untrusted`/`functions` guard) and `rules.py:505-506` / `:705` (`not elevated`, `not unknown`, `not invocation.in_function`) also survive. With these inputs (`sudo <launcher>`, `f(){ <launcher> …; }; f`, `alias x=y⏎<launcher>`), other code paths keep the verdict OPAQUE, so these guards look redundant today. Either pin them or document them as defence in depth.

  Only `rules.py:413` (nested stored-code floor) and `rules.py:703` (assignments) turn a test red when removed. **Fix:** add `echo x | <launcher> -c 'cat'`, `<launcher> -c 'true' 2>/dev/null` and `<launcher> -c $'true'` to `test_unproven_context_stays_opaque` (`tests/test_gate_bash_command_string.py:86-108`). This is the same kind of gap as the iteration-1 `PATH=.` finding.

## Attempted to refute; could not

- **Execution-context drift between the nested fresh Bash and direct assessment.** On this Ubuntu 26.04.1 host (bash 5.3.9), `env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c` gives `PATH=/usr/local/sbin:…:/bin` with no `.`, `HOME` empty, `expand_aliases` off and posix off. `rm -rf "$HOME/"` is `destructive` both directly and nested. Nested `eval`/`source` gets the OPAQUE floor from `rules.py:413`. `exec rm -rf /`, `f(){ rm -rf /; }; f` and `$0` keep their direct verdicts or something higher.
- **Wrappers smuggling the launcher.** `nice`, `time`, `xargs`, `find -exec`, `sudo`, `&`, `while … done < file`, pipes, `PATH=.` inside `env -i`, `env -i -i …` and a second `-c` all stay `destructive`/OPAQUE, because `launcher=` is only passed at the top-level `command()` call (`rules.py:698-708`).
- **Syntax-error carve-out (`__init__.py:195`).** `-c $'rm -rf /tmp/x\nif'` gives the same verdict as the direct input (`destructive`, with the proposal rejected), so the early-executing prefix is not hidden.
- **Budget threading.** `parse.py:222-226` charges `walked.work` only after a successful walk, and passes the remaining allowance into `Limits(max_work=…)`, which is equivalent to the `dataclasses.replace` that bashwalker's docstring recommends. Exhaustion surfaces as `ParseRefused` → `GateFailure` → decision C. `CommandBudget` is created once per `_classify` (`__init__.py:159`), so a fresh call is clean. The test at `tests/…:141-162` checks the per-walk start allowance through the real `parse.walk`.
- **Label/rejection survival.** The model label is applied once, after the nested assessment (`__init__.py:161-163`). Nested rejections write into the shared `_Tally`, so they cannot be lost.

## Observations (not this diff)

- `coproc bash -c 'rm -rf /'` is `mutating` with no OPAQUE reason on **both** the base and the patched tree (the walker does not surface the coprocess's invocation). This is pre-existing and out of scope. The patch does not make it worse, and the nested path floors it (`__init__.py:195`).
- Nested session builtins are reported as they are for direct input (e.g. `export SUDO_PROMPT=x` → `session-altering`), even though a child Bash cannot change the user's session. The brief requires parity with the direct verdict, so I am not filing this.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory security review: issue #291 (literal Bash `-c` under the clean launcher)

**Attacker-reachable inputs this diff touches:** the command string under classification, which is a model proposal (threat model "Where untrusted input enters" item 5). Command words are also shaped by session state (item 4: functions/aliases/hooks), which affects how the reviewed launcher's absolute paths resolve. The patch moves one trust decision. A literal `-c` operand behind `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc` is no longer opaque (`destructive`). It is now assessed through the full gate and receives that nested verdict.

## Findings

No finding that needs a rebuild or a human decision. Below is what I checked against the patched source in `$PDCA_TARGET`, using the harness `.venv` (bashwalker 0.2.1). I ran each probe through the public `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`, mostly with proposal origin:

- **Exact-prefix match is tight (`src/nl_shell/gate/rules.py:507`, `:560-575`, `targets/ubuntu-26.04/commands.toml:240`, `:405`).** I tried these variants: `-i -i`, `--ignore-environment`, `-iv`, `-0i`, `-C/tmp -i`, a duplicate `LC_MESSAGES=C`, extra `PATH=.` (before or inside `env -i`), and `-i -- LC_MESSAGES=C`. Paired with `-c 'rm -rf ~'`, all of them kept `destructive` plus `runs code the gate cannot read`. Some variants put extra words after the assignment, for example `… LC_MESSAGES=C -- /usr/bin/bash …`, `… LC_MESSAGES=C -i …`, `… -u X …` and `… -C /tmp …`. These came back `mutating` without the nested reasons. That matches what actually runs: I confirmed on this host that GNU env takes `--`/`-i` as the program name and fails (`env: '--': No such file or directory`, rc 127). So the nested path was never taken, and nothing runs.
- **Launcher eligibility (`rules.py:700-706`, `src/nl_shell/gate/__init__.py:214`).** Each of these stays opaque: pipes and here-strings (stdin not `terminal`), prefix assignments, redirects, function bodies, an outer line with walker-untrusted features or function definitions, `sudo`/`time`/wrappers, `$'…'`/`"$HOME"` operands, and extra positional arguments. `$(launcher -c 'rm -rf ~')` comes back `privileged`/rejected. The walker already marks the outer line untrusted for variables bash runs as code, so a nested `BASH_ENV=./x …`, `PS4=…` or `SHELLOPTS=…` never reaches the nested path and keeps the opaque floor and the rejection.
- **Nested verdicts match the direct ones or are stricter.** I compared these for both origins: `rm -rf ~`, `sudo rm -rf /`, `eval`/`source`/`.`, `f(){ rm -rf ~; }; f`, `command_not_found_handle(){…}`, `exec rm -rf ~`, `true >&3`, `exec 3>&-` (fd 3 control-channel rejections are kept), `true​` (hidden-character rejection is kept), `export PATH=.`, `IFS=/`, `hash -p`, `enable -f`, `set -o posix`, `trap 'rm -rf ~' EXIT`, and the alias plus `shopt -s expand_aliases` multi-line trick. Where the direct form gets a lower class, for example `trap …` and `hash -p` (`session-altering`), the nested form is raised to `destructive` by the guard at `__init__.py:195`. Nothing came out lower than the direct form.
- **Clean-environment semantics.** I checked on this Ubuntu 26.04 host that `env -i … bash --noprofile --norc -c` gets the compiled-in PATH `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin`, with no `.`. It also has `expand_aliases` off and does not get `BASH_ENV`/`SHELLOPTS`/exported functions. So "same verdict as direct" is no weaker than the real execution context.
- **Resource bounds (`src/nl_shell/gate/parse.py:220-226`, `rules.py:293-300`).** Walker and command work are both shared across root and nested assessment, and running out is decision C. The worst case I could build was 7 nested levels in a 4.8 KiB input (shell quoting growth limits the depth before the 8 KiB cap does), or ~8 KiB of sibling launchers. Both classified in under 50 ms, with no recursion error. Any internal error would still fail closed as `could not class`.
- **Test coverage of the attacker-reachable cases.** `tests/test_gate_bash_command_string.py` covers several attacker-reachable cases: unproven-context variants, including the round-1 `PATH=.` additions; nested rejections that are kept for both origins; the `coproc` untrusted-feature floor, which was round 2's `__init__.py:195` gap; `sudo` plus the opaque payload; and both budget exhaustions followed by a fresh call. The gate logs show C4 red→green (17 of 232 failed before the fix) and T3 green.

Informational only, not a finding (known gap: §7 live resolution is outstanding, and `src/nl_shell/gate/live.py` is a stub). On this host, bash lets a session function shadow an absolute path: `/usr/bin/env() { echo FUNC; }; /usr/bin/env -i true` prints `FUNC`. Suppose a confirmed `source` or `~/.bashrc` defines `/usr/bin/env` or `/usr/bin/bash` as a function. The reviewed launcher with `-c 'true'` is then classed `mutating` (confirm still required), where the base classed it `destructive`. This is no worse than the attacker shadowing a plain `true`, which the gate already classes `mutating`. So the patch adds no new reach beyond the known gap. However, the new spec text ("Both executable paths … must match the reviewed argv") relies on absolute paths settling which program runs, so #192's live check should also cover function names that contain a slash.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] T5 Judgment — Decision owed: accept that nested text inherits the root policy's existing gaps exactly. Probe result: nested `PATH=. ls` → `mutating` and `PATH=.; ls` → `session-altering`, identical to typing them directly. That is the same "./ls from cwd" risk the iteration-1 review rated Medium at the env layer, but it was already reachable at root and protected names are #206 (out of scope). Separately, the whole-classification command budget now sends direct sibling commands to decision C. The brief scopes that in, but it is a user-visible behaviour change for long multi-command lines. Everything else I probed was conservative: alias, shopt, `set -o`, hash -p, trap, `&`, pipes, `$'…'`, redirects, elevated and nested-in-nested launchers.
- [x] Validation — fitness-to-purpose — Decision owed: is exact-argv matching of one launcher line (absolute env/bash paths, only `LC_MESSAGES=C`, terminal stdin, no redirects/assignments/positional args) the right first unlock for #291's stdin follow-up wave? Every deviation stays at the `destructive`/opaque floor, so this unlocks only model proposals using that exact form. I confirmed on this host (Ubuntu 26.04.1, bash 5.3.9) that `env -i … bash --noprofile --norc -c` gets a default PATH without `.` and with expand_aliases off, which supports the "established default noninteractive" premise.
- [x] **The launcher's context guards are mostly unpinned by tests. Removing them leaves all 838 tests in `test_gate_bash_command_string.py`, `test_policy_gate.py` and `test_gate_commands.py` green.** I removed each guard in turn from a scratch copy:
- [x] external dependency: loopback-tcp — the sandbox denies the TCP socket needed by the existing reader test. C4 and the gate tests ran, while a full T3 pass requires a runner with localhost socket access.
- [x] **I could not check the tracker record.** This sandbox has no `notes.json` and no `sources/` directory; the only input is `brief.md`. So I can't check whether the problem statement matches the #284/#301 thread, or whether a maintainer constraint or failed attempt was left out. The human should confirm the brief against the thread, especially the decision to put the shared work budget in this child and not in a separate issue (see the scope finding).
- [x] **The success criterion leaves one key assertion undefined.** "its reason changes from `runs code the gate cannot read` to the ordinary policy reason" does not name the expected reason string(s). The direct `true` input already has some reason on the base. The criterion should say the launcher's reasons must equal (or contain) the direct `true` input's reasons for the same origin, plus whatever the `env -i LC_MESSAGES=C` prefix legitimately adds. Otherwise a test can pass on any reason that isn't OPAQUE. "Proven nested text receives the full policy" is also only falsifiable through the listed controls, so the controls are the real criterion. They should be listed as concrete inputs, not categories ("unresolved startup, parsing options, input context or stored code…").
- [x] **The scope holds a second logical change.** (1) Interpreting a literal `bash -c` operand (rules.py text/shell handling at `:338-380`, `:509`) and (2) moving both work budgets from per-layer/per-invocation to per-top-level-call are separable. (2) changes `walk(source)` at `parse.py:215`, which is called today with no limits argument, plus `_Assessment.remaining`'s lifetime (`rules.py:295`, `:642`) for **every** input, nested or not. That is a behaviour change to all existing multi-invocation commands: sibling invocations at `__init__.py:193` would now share 32768 units where each got its own before. Recursion does need a bound, but the brief should say outright that non-nested multi-invocation inputs near the ceiling will newly hit decision C. It should also add a regression check that the existing vector corpus (`tests/test_policy_gate.py`, `:820` "work budget" case) stays green.
- [x] **The surface declaration doesn't match the scope.** `Surfaces: data` sits alongside required code changes in `src/nl_shell/gate/{__init__,parse,rules}.py`, edits to `commands.toml` rows, vectors, "draft spec §4.1 and threat model". That is code, data, spec and docs. Downstream sizing and review routing that rely on `Surfaces` will under-scope this bundle. The spec and threat-model edits are also review surface that no falsifiability line covers.
- [x] **One walker API claim can't be verified from the target.** The brief says "The pinned walker provides `Limits.max_work` and `Walk.work`". `pyproject.toml:20` pins `bashwalker==0.2.1`, but the walker source isn't in the target tree, and `parse.py:19-34` imports neither `Limits` nor any limits parameter for `walk`. The brief also asserts a reason string `work budget exceeded` for walker visits. If 0.2.1 lacks a caller-supplied remaining allowance (not just a fixed `max_work`), "the remaining allowance governing each walk from its start" needs a dependency change, which the Scope explicitly rules out ("dependency changes … are out of scope"). The human should confirm that the pinned API accepts a per-call remaining budget.
- [x] **The falsifiability text has an opaque line.** "C4 keeps the new test file on the red leg with both upstream prerequisites" names no gate or command. The reviewer can't tell what C4 is or how to check it. Also, the "fresh allowances on a subsequent top-level call" assertion is green on the base, since budgets are already fresh per invocation. It can't contribute to red, so it should be marked as a guard rather than counted toward "establish red independently".
- [x] **The launcher-specific scope is narrow but its boundary is unstated.** The brief covers only "the reviewed clean launcher" (`/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '…'`). It doesn't say what happens to `bash -c 'true'` without `env -i`, where `BASH_ENV` and the inherited environment are unproven. It also doesn't cover `rbash`, which shares the row at `commands.toml:396`. Each should get an explicit expected result (decision B kept, presumably) and a control test. Otherwise the implementation may generalise to them silently.
- [x] size backstop — this slice is behaving oversized: 2 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.
- [x] external dependency: loopback-tcp — sandbox denies the local TCP socket required by the reader test, so the full T3 suite cannot pass here
- [x] `src/nl_shell/confirm.py:114` together with `tests/test_gate_bash_command_string.py:53`: matching the direct input makes nested session builtins report `session-altering`. The confirm prompt then shows "This changes the shell session: later commands may be classed differently." That is false for a child `bash -c`, which cannot change the user's session.
- [x] external dependency: ipv4-loopback-listener — the sandbox denies socket creation for the unchanged reader test, so the full T3 suite could not be verified here

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow up on separating the shared work limits, including their effect on long direct command lines and #292’s dependency.
- Track inherited command-lookup and protected-variable behavior in nested Bash with #192 and #206.
- Review whether the exact clean Bash launcher is sufficient for the first rollout and #292.
- Add regression coverage for piped input, redirects, and ANSI-C quoting at the launcher boundary.
- Reconcile the advisory loopback limitations with the recorded full T3 pass.
- Verify the tracker lineage and resolve the unavailable #301 reference.
- Reconcile carried-forward findings with the current brief and tests for verdict parity, the pinned walker API, C4 falsifiability, and bare Bash and restricted Bash controls.
- Review whether the data surface label routes the code, policy, spec, and threat-model changes to the right reviewers.
- Correct the confirmation text when changes are confined to the child Bash session.
