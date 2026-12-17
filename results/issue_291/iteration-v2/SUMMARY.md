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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (17 of 236 failed), green with it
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

**Task under review:** issue #284 / tracker #291 (new feature). The Ubuntu 26.04 gate should re-classify a proven-literal `-c` operand of the reviewed clean launcher `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '…'` with the full policy, instead of treating it as unreadable code. The 4,096-unit walker allowance and the 32,768-unit command-work allowance become shared across the whole top-level classification, siblings included.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief is falsifiable and scoped. The base reproduction is concrete: launcher `-c 'true'` gives `destructive` with "runs code the gate cannot read". Acceptance cases are enumerated, out-of-scope items are listed, and the prior-art check is recorded by affected path (gate source, rows, vectors, tests, spec, threat model; the only closed PR, #227, touched CI only). The round-1 carry-forward (no test for an extra `NAME=value` inside `env -i`) is named explicitly. |
| C2 Reproduction (red pre-fix) | PASS | I re-ran this myself on the pre-fix tree (`git stash`, new test kept). Launcher `-c 'true'` gives `destructive ('not allowlisted','runs code the gate cannot read')` for both origins. Launcher `-c 'true &&'` loses the parse reason and the proposal rejection (direct: `unparseable proposal: missing token`, rejected=True). The `env -i`×128 direct sibling pair gives `mutating`. All three match the brief's Falsifiability line. |
| C3 Change | PASS | The patch touches the gate (`__init__.py`, `parse.py`, `rules.py`), the target rows (`commands.toml:240`, `:405`), vectors 53–56, draft spec §4.1 and the threat model. Every file is inside the brief's Scope. No dependency change and no `sh -c`, stdin-script or `eval` handling. The existing `sh -c` spec requirement is kept (spec "await implementation"). |
| C4 Verification (red→green) | PASS | I reproduced it independently, beyond reading `gate-logs/C4-verify.log`. In a fresh venv with the real `bashwalker==0.2.1` (`MAX_WORK=4096`), the bundle tests give 236 passed with the fix and 17 of 46 failing in `tests/test_gate_bash_command_string.py` without it. The count matches the log. The external dependencies (`tree-sitter-bash`, the walker work count) were actually exercised, not shimmed. |
| C5 Causal adequacy | PASS | The fix removes the cause: it routes the literal operand through `_assess` (`src/nl_shell/gate/__init__.py:171`) instead of guarding a capability, so the symptom-guard smell test does not fire. Fail-closed probes all held: `max_work=0` refuses at the first node (bashwalker `core.py:1560`). `$'…'`, `-c -- x`, `-c x --`, bare `env`/`bash`, `/bin/…` paths, `< /dev/null`, piped stdin, `time`, `nice`, `xargs` and `-i -- LC_MESSAGES=C` all keep the opaque floor. `sudo` keeps privileged/reject. Nesting is capped by the 8 KiB input limit (7 levels max, verdict preserved at every level). |
| T1 Structure | PASS | The per-call `remaining` moved from `_Assessment` into a shared `rules.CommandBudget` (`rules.py:307`) carried by `_Budget` (`__init__.py`). The walker allowance is threaded through `parse.shell_layer(max_work=…)` and reduced by `layer.work` (`__init__.py:185`). `rules.classify` has a new required signature, and its only production caller (`__init__.py:218`) is updated. `confirm.py:91` uses the unchanged `shell_layer` default. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log`: the security-relevant paths were touched and `.oss-scanner/threat_model.md` was updated. The new threat-model text states the shared allowances, the exact launcher, the opaque floor for extra assignments, and what is still out of scope. Rows are validated at load (`rules.py` `_rule`: `command_string` must end in `-c` with a `text` effect on a bash shell row). |
| T3 Runtime | PASS | `gate-logs/T3-suite.log` shows 2169 passed and 2 skipped. I re-ran the whole suite on the patched tree with the same result (2169 passed, 2 skipped, 190 s). It includes the budget regression (`tests/test_policy_gate.py:820`) and the vector table with the new rows 53–56. |
| T4 Contribution | N/A | `T4-contribution` is `deferred` because `pr-description.md` is not drafted yet. The substantive audit re-runs at publish. The companion `host-docs` row passed (`gate-logs/host-docs.log`: docs immutability OK, 91 links with 0 broken, 30 ADRs with 0 problems). |
| T5 Judgment | PASS | The round-1 carry-forward is addressed. `test_unproven_context_stays_opaque` now covers `env -i LC_MESSAGES=C PATH=. …` and `env -i PATH=. …` (`tests/test_gate_bash_command_string.py:88-89`), plus vector row 56, so loosening the exact-prefix check at `rules.py:555` would now fail a test. Two advisory notes, neither a defect. (1) The parse-error exemption at `__init__.py:193` hard-codes the walker's feature strings `"syntax error"`/`"missing token"`. If bashwalker renamed them, the result would drift toward more caution (destructive), not less. (2) The nested `export`/`exec` keep the "session builtin"/session-altering class even though they run in a child shell. That is over-cautious, but the brief requires it to match direct input. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether one exact launcher string, rather than a general `bash -c` interpretation, is the right first step for #284, and whether to accept the deliberate behaviour change. Long direct sibling invocations whose combined command work exceeds 32,768 now get decision C (privileged, rejected) where the base gave `mutating`. This tightens the gate for every user, not only for nested text, so it needs a product sign-off. The next-wave stdin child depends on this shared-budget contract. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: gate-classify-literal-bash-command-string (#284 / issue_291)

**Bottom line:** I could not break the fix itself. I found one test gap that could let a real bypass back in, and one note on how the confirm prompt reads.

## Evidence I re-ran

- I installed the pinned `bashwalker==0.2.1` into a local venv and ran `tests/test_gate_bash_command_string.py` and `tests/test_policy_gate.py` against `$PDCA_TARGET`: **236 passed**.
- The red run in `gate-logs/C4-verify.log` (17 of 236 failed on the base) checks out:
  - The failures are real behaviour changes seen through the public `nl_shell.gate.classify`: `destructive` versus `mutating`, missing parse reasons, and a missing decision C on sibling exhaustion.
  - The tests call the production path. The only monkeypatch is an observing wrapper around `gate.parse.walk`, which still calls the real walker.
  - None of the tests is circular or re-implements production logic.

## Attempts to break it (none succeeded)

- **Operand-text fidelity.** I compared the text the gate passes to the nested walk against the operand Bash actually receives, over 15 quoting forms: `\<newline>` inside double quotes, `\$(…)`, `` \` ``, mixed `'a'"b"`, `\\`, `"\x"`, `$'…'`, `$"…"`, `${x-…}`, and backslash-escaped words.
  - Every literal case matched exactly.
  - Every non-literal case fell back to the opaque floor (`rules.py:457-465`).
- **Syntax errors after earlier commands.** `bash -c` runs line 1 before it hits a syntax error on line 2. I checked whether the walker drops commands that come before the error.
  - Inputs: `rm -rf ~\n)`, `rm -rf ~; )`, `rm -rf ~ &&` and `fi\nrm -rf ~`.
  - All of them keep `recursive removal` and give `destructive`, matching the direct input.
- **Reaching code that the nested shell stores or loads.**
  - `trap` forms all keep `runs code the gate cannot read` (`rules.py:543`): `builtin`, `command`, `command --`, `\trap`, `'trap'`, `tr''ap`, `exec`, `time`, and `trap` inside a function, subshell, brace group, `if` or `for`, with EXIT, ERR, DEBUG or RETURN.
  - So do `PROMPT_COMMAND`, `PS4` with `set -x`, `declare -n` to PS4, `BASH_ENV`, `ENV`, `enable -f`, `hash -p`, `shopt -s expand_aliases` with `alias`, `coproc` and `mapfile -C`.
- **Losing the outer context.** Each of these stays opaque or keeps the outer class:
  - `sudo` launcher, and launchers behind `nice` or `env`;
  - stdin from `< /dev/null`, `<<<` or a pipe;
  - a trailing `&`, a prefix assignment, `-O extglob`, or a positional argument;
  - an extra `PATH=.` inside `env -i`, `--debug` in place of `-i`, and `/usr/bin/sh` or `/usr/bin/rbash`.
- **Bash's default PATH after `env -i`.** On this Ubuntu 26.04.1 host, `bash 5.3.9` gives `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin`. It has no `.`, so command lookup in the clean shell cannot reach the cwd.
- **Budgets.**
  - `Limits(max_work=0)` refuses the first node (bashwalker `core.py:1560`), so a fully used allowance cannot turn into "no limit".
  - On a realistic input under 8 KiB without wrapper chains, the shared 32,768 command allowance stays well below the ceiling, so ordinary sibling scripts should not hit the new decision C.

## Mutation testing

I mutated a scratch copy in my cwd and re-ran both test files.

- **Caught (7):** removing any of these makes the tests fail:
  - the stored-code check;
  - the assignment check, the stdin check, and the literal-operand check;
  - an exact match on only the first two words of the env prefix;
  - per-walk allowance (no sharing);
  - a fresh command allowance for each nested call;
  - dropping the child's rejection;
  - forcing the nested origin to `typed`.
- **Survived but harmless (5):** each is redundant given the exact prefix match.
  - `kind == "command"`: declaration and unset invocations cannot start with `/usr/bin/env`.
  - `len(words) == len(prefix)`: lists of different lengths already compare unequal.
  - Both `not unknown` checks.
  - The `not clean_environment` chain check: nesting `env -i` again is semantically the same.
- **Survived and matters (1):** the next finding.

## Findings

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/__init__.py:193`: no test covers the nested guard `if nested and feature not in {"syntax error", "missing token"}: raise_to("destructive", OPAQUE)`.
  - I replaced it with `if False:` in a scratch copy, and all 236 tests in both files still passed.
  - It is the only thing keeping some nested inputs at the opaque floor. Example: with the guard removed, `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'hash -p ./evil ls; ls'` drops from `destructive` / "runs code the gate cannot read" to typed `session-altering`, `rejected=False`. That command runs `./evil` from the cwd, and the prompt would ask only for a plain `y`.
  - Fix: add the `hash -p ./evil ls; ls` operand to `test_unproven_context_stays_opaque` (`tests/test_gate_bash_command_string.py:99`), or a similar feature-only case such as `enable -f ./x.so cat; cat x`.
- NEEDS-HUMAN [human] — `src/nl_shell/confirm.py:114` together with `tests/test_gate_bash_command_string.py:53`: matching the direct input makes nested session builtins report `session-altering`. The confirm prompt then shows "This changes the shell session: later commands may be classed differently." That is false for a child `bash -c`, which cannot change the user's session.
  - Example: the clean launcher with `-c 'export PATH=.; ls'` gives `session-altering`. It used to be `destructive` / opaque.
  - This is not a safety regression: `session-altering` ranks equal to `mutating`, and the brief asks for the direct-input result.
  - Decision needed: is the misleading warning acceptable, or should nested results map `session-altering` to `mutating`? That is a spec and UX choice, not a builder fix.

## Reviewer claims I checked

- I found no unwarranted claim in `check-gates.json`.
- C4 "red without the fix (17 of 236 failed), green with it" is supported by the log and by my re-run.
- T3 includes the existing budget regression (`tests/test_policy_gate.py`), and it passes.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory security review: gate-classify-literal-bash-command-string

**Attacker-reachable input this diff touches:** the model's proposal text (threat model "Where untrusted input enters" item 5). Typed input from the user is trusted, but it uses the same code path. The diff changes how the gate classifies the reviewed Ubuntu 26.04 clean launcher `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '<literal>'`. The gate now runs the literal operand through the full policy instead of giving it the opaque `destructive` floor. That is where a class could be lowered, so I tested it against the "What must hold" list ("a privileged or destructive step is classed lower" is High; "a destructive command is classed as merely mutating" is Medium).

## Findings

No finding. I found no input that gets a lower class than the same text gets when typed directly. I also found none that gets past the opaque floor without a proven clean context. Each case below was checked through `nl_shell.gate.classify` (patched tree, harness `.venv`), for both `typed` and `proposal` origin.

- **Exact-prefix gate** (`src/nl_shell/gate/rules.py:549-556` and `:457-468`; `targets/ubuntu-26.04/commands.toml:240`, `:405`):
  - These keep the opaque floor: `env -i PATH=. …`, `env -i LC_MESSAGES=C PATH=. …`, `env -i -- LC_MESSAGES=C …`, `bash -c -- '…'`, `x=1 <launcher>`, `time <launcher>` and `<launcher> &`.
  - These also keep it, because stdin is not established as terminal (`rules.py:734-736`): `<launcher> < /etc/shadow`, `0<&0` and `<&2`.
  - `env -i LC_MESSAGES=C -- /usr/bin/bash … -c 'rm -rf x'` gives `mutating`. Here the gate treats `--` as the command name, and that matches GNU env, which exits 127 (`env: '--': No such file`). The env row already worked this way before the patch, so it is not a regression.
  - The iteration-1 test gap is closed: `tests/test_gate_bash_command_string.py:88-89` now includes both `PATH=.` variants.
- **Execution-context drift inside the operand:**
  - These stay `destructive` with the opaque reason (and are rejected for a proposal where the direct form is): `alias`/`trap` stored code (the new `nested` stored-code raise at `rules.py:543-544`), `hash -p`, `enable -f`, `. ./x`, `builtin eval`, `mapfile -C`, `set -o history; … fc -s`, and `shopt -s expand_aliases` with an alias and a newline.
  - `declare -x BASH_ENV=./x; bash -c :` is rejected.
  - `PATH=.; ls` gives `session-altering`, the same as the direct form (protected names are the Known gap / #206).
  - The default `PATH` that `env -i bash` uses on this Ubuntu 26.04 host is `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin`, with no `.`. So a bare command word cannot pick up a binary from the cwd of a cloned repo.
- **Taint and decoding of the operand:** `words[-1].literal` is false for `$'…'`, so `-c $'rm\x1b -rf x'` stays opaque, and decoded control characters never reach the nested assessment or its reason strings. The hidden-character check also runs again on nested text (`__init__.py:178`).
- **Rejections and outer class survive nesting:** `sudo -S`, `SUDO_PROMPT` assignment, fd-3 redirects and `privileged` labels all propagate (`rules.py:466-467` adds every nested reason with its class and `rejected`).
- **Resource exhaustion:**
  - The walker allowance is shared. `Limits(max_work=0 or <0)` makes bashwalker raise `work budget exceeded` (`bashwalker/core.py:1560`); it does not treat that value as unlimited.
  - The command allowance is shared through `CommandBudget`. Both start fresh for each top-level `classify` (`__init__.py:164`).
  - Nesting depth is limited by the 8 KiB cap: the deepest `shlex.quote` nesting is 7 levels, which classifies in about 35 ms. Any `RecursionError` would become decision C (`__init__.py:155`).
- **Display vs run:** unchanged. The gate classifies the exact outer text; this diff adds no rewrite.

Forward note, not a finding: `live.resolve` is still the fail-closed stub (`src/nl_shell/gate/live.py:15-19`). When #192 adds real session-snapshot resolution, nested invocations will reach it through `__init__.py:221`. Their real context is the clean child (no functions or aliases, default `PATH`), not the outer session. #192 should take this into account.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] Validation — fitness-to-purpose — Decide whether one exact launcher string, rather than a general `bash -c` interpretation, is the right first step for #284, and whether to accept the deliberate behaviour change. Long direct sibling invocations whose combined command work exceeds 32,768 now get decision C (privileged, rejected) where the base gave `mutating`. This tightens the gate for every user, not only for nested text, so it needs a product sign-off. The next-wave stdin child depends on this shared-budget contract.
- [ ] `src/nl_shell/gate/__init__.py:193`: no test covers the nested guard `if nested and feature not in {"syntax error", "missing token"}: raise_to("destructive", OPAQUE)`.
- [ ] `src/nl_shell/confirm.py:114` together with `tests/test_gate_bash_command_string.py:53`: matching the direct input makes nested session builtins report `session-altering`. The confirm prompt then shows "This changes the shell session: later commands may be classed differently." That is false for a child `bash -c`, which cannot change the user's session.
- [ ] external dependency: ipv4-loopback-listener — the sandbox denies socket creation for the unchanged reader test, so the full T3 suite could not be verified here
- [ ] **I could not check the tracker record.** This sandbox has no `notes.json` and no `sources/` directory; the only input is `brief.md`. So I can't check whether the problem statement matches the #284/#301 thread, or whether a maintainer constraint or failed attempt was left out. The human should confirm the brief against the thread, especially the decision to put the shared work budget in this child and not in a separate issue (see the scope finding).
- [ ] **The success criterion leaves one key assertion undefined.** "its reason changes from `runs code the gate cannot read` to the ordinary policy reason" does not name the expected reason string(s). The direct `true` input already has some reason on the base. The criterion should say the launcher's reasons must equal (or contain) the direct `true` input's reasons for the same origin, plus whatever the `env -i LC_MESSAGES=C` prefix legitimately adds. Otherwise a test can pass on any reason that isn't OPAQUE. "Proven nested text receives the full policy" is also only falsifiable through the listed controls, so the controls are the real criterion. They should be listed as concrete inputs, not categories ("unresolved startup, parsing options, input context or stored code…").
- [ ] **The scope holds a second logical change.** (1) Interpreting a literal `bash -c` operand (rules.py text/shell handling at `:338-380`, `:509`) and (2) moving both work budgets from per-layer/per-invocation to per-top-level-call are separable. (2) changes `walk(source)` at `parse.py:215`, which is called today with no limits argument, plus `_Assessment.remaining`'s lifetime (`rules.py:295`, `:642`) for **every** input, nested or not. That is a behaviour change to all existing multi-invocation commands: sibling invocations at `__init__.py:193` would now share 32768 units where each got its own before. Recursion does need a bound, but the brief should say outright that non-nested multi-invocation inputs near the ceiling will newly hit decision C. It should also add a regression check that the existing vector corpus (`tests/test_policy_gate.py`, `:820` "work budget" case) stays green.
- [ ] **The surface declaration doesn't match the scope.** `Surfaces: data` sits alongside required code changes in `src/nl_shell/gate/{__init__,parse,rules}.py`, edits to `commands.toml` rows, vectors, "draft spec §4.1 and threat model". That is code, data, spec and docs. Downstream sizing and review routing that rely on `Surfaces` will under-scope this bundle. The spec and threat-model edits are also review surface that no falsifiability line covers.
- [ ] **One walker API claim can't be verified from the target.** The brief says "The pinned walker provides `Limits.max_work` and `Walk.work`". `pyproject.toml:20` pins `bashwalker==0.2.1`, but the walker source isn't in the target tree, and `parse.py:19-34` imports neither `Limits` nor any limits parameter for `walk`. The brief also asserts a reason string `work budget exceeded` for walker visits. If 0.2.1 lacks a caller-supplied remaining allowance (not just a fixed `max_work`), "the remaining allowance governing each walk from its start" needs a dependency change, which the Scope explicitly rules out ("dependency changes … are out of scope"). The human should confirm that the pinned API accepts a per-call remaining budget.
- [ ] **The falsifiability text has an opaque line.** "C4 keeps the new test file on the red leg with both upstream prerequisites" names no gate or command. The reviewer can't tell what C4 is or how to check it. Also, the "fresh allowances on a subsequent top-level call" assertion is green on the base, since budgets are already fresh per invocation. It can't contribute to red, so it should be marked as a guard rather than counted toward "establish red independently".
- [ ] **The launcher-specific scope is narrow but its boundary is unstated.** The brief covers only "the reviewed clean launcher" (`/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '…'`). It doesn't say what happens to `bash -c 'true'` without `env -i`, where `BASH_ENV` and the inherited environment are unproven. It also doesn't cover `rbash`, which shares the row at `commands.toml:396`. Each should get an explicit expected result (decision B kept, presumably) and a control test. Otherwise the implementation may generalise to them silently.
- [ ] external dependency: loopback-tcp — sandbox denies the local TCP socket required by the reader test, so the full T3 suite cannot pass here

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Auto-iterate (round 2): rebuilding for the implementation-level findings — `src/nl_shell/gate/__init__.py:193`: no test covers the nested guard `if nested and feature not in {"syntax error", "missing token"}: raise_to("destructive", OPAQUE)`.. Deferred, not addressed here: 9 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
