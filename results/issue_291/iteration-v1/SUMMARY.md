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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (23 of 232 failed), green with it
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

**Task under review:** issue #284 / #291 (`gate-classify-literal-bash-command-string`). On Ubuntu 26.04, the reviewed clean Bash launcher `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '<literal>'` should run its single literal operand through the full gate policy. That replaces the blanket `destructive` / "runs code the gate cannot read" floor. Walker work (4,096) and command work (32,768) become one allowance per top-level classification.

Reviewer re-runs (all in `$PDCA_TARGET`, using the pinned `bashwalker==0.2.1`, `tree-sitter==0.27.0` and `tree-sitter-bash==0.25.1` installed into my scratch dir):
- **Green:** `tests/test_gate_bash_command_string.py` and `tests/test_policy_gate.py` give 232 passed.
- **Red:** after `git stash`, the new test gives 23 failed and 19 passed. This matches the C4 log exactly. Calling the public classifier directly on the base confirms the brief's falsifiability claims:
  - the launcher with `-c 'true'` gives `destructive` with "runs code the gate cannot read";
  - `-c 'true &&'` loses the parse reason and the proposal rejection;
  - the direct sibling pair of 128 `env -i` prefixes gives `mutating`.
- **`git stash pop`:** the tree is restored.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief names an observable criterion (launcher `-c 'true'` gives `mutating`, `rejected=False`, `("not allowlisted",)`). It gives a falsifiable base behaviour, which I reproduced, and enumerates acceptance cases. The prior-art check is stated by affected path (gate source, rows/vectors, tests, spec, threat model; the only closed PR #227 touched a workflow file). I could not settle that mechanically because the target is a single squashed base commit. No decision is owed beyond accepting the brief's account. |
| C2 Reproduction (red pre-fix) | PASS | I reproduced it independently with `git stash`: 23 of 42 tests in `tests/test_gate_bash_command_string.py` fail on base `a9af7af6`. Direct classifier calls show the launcher is `destructive` + opaque and the sibling env-chain pair is `mutating`, as the brief claims. The red is established through `nl_shell.gate.classify`, not only through changed legacy assertions. |
| C3 Change | PASS | The diff stays inside scope. It adds `WalkBudget` (`src/nl_shell/gate/parse.py:213-226`), a classification-wide `CommandBudget` (`src/nl_shell/gate/rules.py:299-306`) and the literal-launcher recursion (`src/nl_shell/gate/rules.py:446-455`). It adds the `clean_environment` / `literal_command` row keys and validates them (`src/nl_shell/gate/rules.py:164-174`; `targets/ubuntu-26.04/commands.toml:240,405`), and updates the spec §4.1, the threat model and the vectors. There is no stdin, `eval` or other-grammar work, and there are no dependency changes. |
| C4 Verification (red→green) | PASS | `gate-logs/C4-verify.log` shows green 232/232 and red 23 failed out of 232 with the production hunks reverted. My own stash/unstash re-run matches both legs exactly, against the real pinned bashwalker 0.2.1 and not a shim. |
| C5 Causal adequacy | PASS | The cause (no interpreter for proven literal Bash text, and per-layer/per-invocation allowances) is removed, not guarded. The symptom-guard smell-test does not fire: `budget is None` in `parse.shell_layer` is an optional parameter, not a capability probe. Probes show the nested result is never below the direct one. `eval`, `source`, `exec`, `command`, functions, `hash -p`, `enable -f` and `sudo` keep their direct class and rejection. Alias/trap and `PROMPT_COMMAND`/`BASH_ENV`/`PS4` text go *up* to the opaque floor, because the stored-code rule applies and bashwalker reports stdin `unknown`. The budget edges hold: `Limits(max_work<=0)` raises `ParseRefused`, giving decision C, and 8 levels of launcher nesting reach the 8 KiB cap, giving decision C. |
| T1 Structure | PASS | `_classify` is split into `_Classification` (shared policy and budgets) plus a re-entrant `_assess` (`src/nl_shell/gate/__init__.py:158-236`). The label raise stays only at the top level. `rules.classify` now has 7 positional parameters. The two test fakes in `tests/test_policy_gate.py:890,930` take `*context` to absorb this, so callers outside the gate that call `rules.classify` positionally would need updating. That is acceptable but worth knowing. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log` reports that the security-relevant paths are touched and `.oss-scanner/threat_model.md` is updated. The threat-model text (shared 4,096 / 32,768 allowances; the launcher keeps the highest class and all rejections; unproven context keeps the opaque floor) matches the code I read and probed. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: the whole suite gives 2165 passed and 2 skipped (exit 0). That covers the existing budget regression and the vector table, including the 4 new launcher vectors in `targets/ubuntu-26.04/gate-vectors.toml:175-200`. I re-ran the bundle subset locally (232 passed). The full 3-minute suite I accepted from the log. |
| T4 Contribution | N/A | `T4-contribution` is `deferred`: `pr-description.md` has not been drafted yet, and the substantive audit re-runs at publish (see `gate-logs/T4-contribution.log`). The companion `host-docs` row passed (docs immutability OK, 91 links with 0 broken, 30 ADRs with 0 problems, per `gate-logs/host-docs.log`). |
| T5 Judgment | PASS | The tests use the public classifier. They cover both origins, compare against direct input rather than hard-coded classes, and include the brief's negative cases (rbash, `-O`, extra arg, here-string, trap, `BASH_ENV`, non-clean env). They also cover the walker remaining-allowance chain via `parse.walk` and fresh calls after exhaustion. The scope expansion (non-nested sibling invocations now share the command allowance and can reach decision C) is named explicitly in the brief, so it is not creep. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the composed verdict is the user-facing behaviour you want. Nested state changes in a child Bash are still reported as `session-altering` (e.g. `-c 'export SUDO_PROMPT=x'`), even though they cannot alter the nl-shell session. Each launcher also adds an outer "not allowlisted" reason. This matters because it sets the precedent the stdin child in the next wave will inherit, and it keeps over-reporting conservative rather than precise. To see it: `PYTHONPATH=src python3 -c "from nl_shell import gate; print(gate.classify(\"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'export SUDO_PROMPT=x'\", origin='typed', target_id='ubuntu-26.04'))"`. |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue #291 (gate-classify-literal-bash-command-string)

**Verdict: I tried to refute this fix and could not.** None of the findings below block accept. The two observations are advisory only.

## Evidence (C4 / T3)

- I re-ran the bundle tests on the patched `$PDCA_TARGET` using the harness `.venv` (`bashwalker==0.2.1`). Result: `232 passed`, which matches `gate-logs/C4-verify.log`.
- The red leg in the log fails 23 tests, all in `tests/test_gate_bash_command_string.py`. They fail on the production assertion `('destructive', False) == ('mutating', False)` and on missing decision C. The legacy `tests/test_policy_gate.py` edits do not cause any of these failures.
- Every test calls the public `nl_shell.gate.classify`. There is no mirrored re-implementation.
- The walker test (`tests/test_gate_bash_command_string.py:599-625`) wraps the real `parse.walk`. It checks two things:
  - Each nested walk's `max_work` equals the previous limit minus the previous walk's `work`.
  - The second nested walk raises.
- **Possible tautology I checked and ruled out.** `test_unproven_context_stays_opaque` would also pass on the base, but it is a guard, not the red proof.
- **Zero-budget edge.** At `src/nl_shell/gate/parse.py:226`, `remaining` can reach exactly 0. bashwalker's check (`core.py:1560`, `self.work > max_work`) then refuses on the first node, so a zero budget does not mean unlimited. This fails closed.

## Refutation attempts (all failed)

I probed about 75 inputs for both origins. In none of them does the nested launcher come out laxer than the same text run directly.

- **Prefix spoofing** (`src/nl_shell/gate/rules.py:450`, `:553`): reordered `--norc --noprofile`, `--debug` in place of `-i`, extra `FOO=bar` or `--` in the env argv, `-O extglob`, trailing positional args, `/usr/bin/rbash`, and `$'true'` as the operand. All of these stay `destructive` with `runs code the gate cannot read`, because both lists are compared exactly and by length.
- **Execution context**: piped stdin, `< /dev/null`, a here-string, a background `&`, `time`, `nice`, `sudo -u nobody`, and `BASH_ENV=… launcher`. All stay opaque. `launcher_position` reaches the inner command only through plain `sudo` (`rules.py:556`).
- **Bash's real PATH on this host**: I checked the default PATH and expand_aliases under the clean launcher (Ubuntu 26.04, bash 5.3.9):
  - `env -i … bash --noprofile --norc -c 'echo $PATH'` prints `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin`. There is no `.`, so cwd hijacking of an allowlisted name is not possible.
  - `expand_aliases` is off.
- **Stored or deferred code inside the operand**: `trap` (also via `builtin`, `command`, `\trap`, a quoted name, `--`, inside a function, inside `if`, inside `$(…)`), `alias … ; ls`, `eval`, `source`/`.`, `complete -C`, `mapfile -C`, `PROMPT_COMMAND`, `enable -f`, `hash -p`, `x=rm; $x`, `read x; $x`.
  - Each result is at least as strict as the direct form.
  - Every class or rejection difference I found goes toward stricter.
  - The `sudo` + launcher forms are also at least as strict as `sudo <text>`. For example, a proposal of `sudo L -c 'trap … EXIT'` is rejected.
- **Composition** (`rules.py:455`): the nested `cls` and `rejected` are re-added once per nested reason. A nested reasons list is never empty: `_assess` always appends at least `no simple command to class`, and `-c ''` confirms this. So a class or rejection cannot be lost by looping over zero reasons. `_Assessment` starts at `mutating`, so a nested verdict cannot lower the launcher's floor.
- **Recursion and budgets**: deep launcher nesting is bounded by the shared 4,096 walker allowance and the 8 KiB input limit. Even a `RecursionError` would fall into the `except Exception` decision C at `src/nl_shell/gate/__init__.py:146-149`. The only other `shell_layer` caller is `src/nl_shell/confirm.py:91`, which counts invocations and calls without a budget. That is unchanged and is not a gate verdict.

## Non-blocking observations (no rebuild requested)

- `src/nl_shell/gate/rules.py:446` checks `words` (any argument), not an actual stored-code operand. As a result, listing forms inside an operand are floored to `destructive` with `runs code the gate cannot read`:
  - `L -c 'trap -p'` gives `destructive`, while direct `trap -p` gives `session-altering`.
  - `-p` is an option, not stored code, so this is broader than the spec text ("Stored-code operands … retain the unreadable-code floor").
  - It only ever over-classifies, never under-classifies, so it is not a safety defect. It is a precision nit for a later change.
- `src/nl_shell/confirm.py:91` counts only outer invocations. For example, `L -c 'rm -r a; rm -r b'` is shown as "destructive (1 command)". This display was the same before the patch, when the launcher was opaque, and the class is correct. It is a UX detail outside this diff's scope.

No NEEDS-HUMAN items. I could not find a concrete input that breaks the fix, a red→green that passes for the wrong reason, or an unwarranted claim in `check-gates.json` or `brief.md`.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Security review (advisory): gate-classify-literal-bash-command-string

**Attacker-reachable inputs this diff touches:** command text proposed by the model (threat model "Where untrusted input enters" item 5, `origin="proposal"`), and the text the user types. In both cases the input is the clean-launcher `-c` operand. Before this patch the gate treated that operand as opaque (`destructive`). Now it is parsed and classed through the full gate (`src/nl_shell/gate/rules.py:446-455` → `src/nl_shell/gate/__init__.py:173-175`). The diff also changes how the walker work allowance and the command-work allowance are charged (`parse.py:213-226`, `rules.py:299-306`). I used the threat model at `.oss-scanner/threat_model.md` and its severity scale. AGENTS.md has no reviewer protocol that applies here.

## Findings

- **No Critical, High or Medium finding.** I could not get the launcher classed lower than the same text typed directly, or lower than `mutating`. I used the pinned harness venv (bashwalker 0.2.1) against the patched target and checked both origins:
  - **Floor.** The `env` and `bash` row floors are added before the nested assessment runs (`rules.py:444`). That means the launcher is never `read-only`, so the Critical outcome "a non-read-only command runs with no confirm" cannot happen this way.
  - **Nested text compared with direct input.** I ran these through the launcher and directly: `hash -p /usr/bin/rm ls; ls -rf ~`, `enable -f ./x.so evil; evil`, `. ./env.sh`, `eval "$X"`, `f() { rm -rf ~; }; f`, `sudo -S true`, `exec 3>&1`, the `shopt -s expand_aliases` / `alias` combination, `set -T; trap … DEBUG`, `printf -v PS4 x`, `command_not_found_handle() {…}`, nested `bash -c`, `kill -9 -1`, and text containing a NUL. In every case the nested result had the same or a higher class and the same or stricter rejection.
  - **Context the launcher must prove.** None of these get nested assessment, and each stays opaque (`destructive`, or `privileged` under sudo):
    - an extra `env` assignment: `env -i BASH_ENV=./x …`, `env -i LC_MESSAGES=C PATH=. …`, `SHELLOPTS=xtrace PS4='$(id)'`;
    - a `command` wrapper, `sudo -E`, or `echo | …` on stdin;
    - `0</dev/tty` (also rejected for the redirect);
    - an assignment prefix on the outer launcher (`launcher_position=not invocation.assignments`, `rules.py:731`).
  - **Composition and errors.** The highest class, every reason and every rejection carry over through `add` (`rules.py:453-454`). A `GateFailure` or any other exception, including a `RecursionError` from deep nesting, becomes decision C (`__init__.py:144-149`). The 8 KiB input cap limits nesting to about 13 levels. With a walk limit of `max_work=0`, bashwalker refuses on the first node (`core.py:1560`, `work > max_work`). So when the shared walker allowance hits 0, the result is decision C rather than an unlimited walk.
  - **Child execution context.** On Ubuntu 26.04, `env -i … /usr/bin/bash --noprofile --norc -c` gets the compiled-in PATH `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin`, which has no `.`. It also starts with no functions or aliases and with `extglob` off. So the child is no less constrained than the session the gate assumes for direct input.
- NEEDS-HUMAN [impl] — Low (test gap, not a live bug). **Where:** `rules.py:549-554` (`clean_environment` exact-prefix check) and `targets/ubuntu-26.04/commands.toml:240`. **Input:** a model proposal that adds a variable to the clean launcher, for example `/usr/bin/env -i LC_MESSAGES=C PATH=. /usr/bin/bash --noprofile --norc -c 'ls'`. **What goes wrong:** nothing yet. The exact-prefix match is the only thing that stops the operand being assessed as if `PATH`, `LC_ALL`, `GCONV_PATH`-style variables or others were unset. `BASH_ENV`, `PS4` and `SHELLOPTS` are also caught independently by the walker; `PATH` is not. **Gap:** `tests/test_gate_bash_command_string.py:73-90` swaps `-i` for `--debug` and puts an assignment before the outer launcher. It has no case with an *extra* `NAME=value` inside the `env -i` argv. If the check were loosened to accept any assignment after `-i`, no current test would fail. A loosened check would let an attacker-chosen `PATH=.` run `./ls` from a cloned repo with `mutating`, missing the `destructive` floor (Medium on the threat model's scale). **Fix:** add `f"/usr/bin/env -i LC_MESSAGES=C PATH=. /usr/bin/bash --noprofile --norc -c 'ls'"` and an `env -i PATH=. …` variant to `test_unproven_context_stays_opaque`.

## Notes (not findings)

- **Stored code and session resolution (#206, §7).** In nested text, `hash -p /usr/bin/rm ls; ls -rf ~` is `session-altering`, the same as when typed directly. The walker marks it unparseable, so a proposal is rejected. This is the threat model's known gap (#206 and §7), and the patch does not make it worse than the direct form, which the model could already propose.
- **Future live resolution (#192).** `live.resolve` will check nested invocations against the *outer* session snapshot, but the child bash has its own environment: no functions or aliases and the default PATH. Today `live.resolve` is a fail-closed stub, so this has no effect yet. Whoever builds #192 should decide which snapshot applies to nested text. I'm not raising it as an item because this diff doesn't make it reachable.
- **Gates.** C4 is red without the fix (23 of 232 tests fail) and green with it. The T3 suite passes (2165 passed). T2 confirms the threat model was updated. The new threat-model text at `.oss-scanner/threat_model.md:229-244` matches the behaviour I observed.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] Validation — fitness-to-purpose — Decide whether the composed verdict is the user-facing behaviour you want. Nested state changes in a child Bash are still reported as `session-altering` (e.g. `-c 'export SUDO_PROMPT=x'`), even though they cannot alter the nl-shell session. Each launcher also adds an outer "not allowlisted" reason. This matters because it sets the precedent the stdin child in the next wave will inherit, and it keeps over-reporting conservative rather than precise. To see it: `PYTHONPATH=src python3 -c "from nl_shell import gate; print(gate.classify(\"/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c 'export SUDO_PROMPT=x'\", origin='typed', target_id='ubuntu-26.04'))"`.
- [ ] Low (test gap, not a live bug). **Where:** `rules.py:549-554` (`clean_environment` exact-prefix check) and `targets/ubuntu-26.04/commands.toml:240`. **Input:** a model proposal that adds a variable to the clean launcher, for example `/usr/bin/env -i LC_MESSAGES=C PATH=. /usr/bin/bash --noprofile --norc -c 'ls'`. **What goes wrong:** nothing yet. The exact-prefix match is the only thing that stops the operand being assessed as if `PATH`, `LC_ALL`, `GCONV_PATH`-style variables or others were unset. `BASH_ENV`, `PS4` and `SHELLOPTS` are also caught independently by the walker; `PATH` is not. **Gap:** `tests/test_gate_bash_command_string.py:73-90` swaps `-i` for `--debug` and puts an assignment before the outer launcher. It has no case with an *extra* `NAME=value` inside the `env -i` argv. If the check were loosened to accept any assignment after `-i`, no current test would fail. A loosened check would let an attacker-chosen `PATH=.` run `./ls` from a cloned repo with `mutating`, missing the `destructive` floor (Medium on the threat model's scale). **Fix:** add `f"/usr/bin/env -i LC_MESSAGES=C PATH=. /usr/bin/bash --noprofile --norc -c 'ls'"` and an `env -i PATH=. …` variant to `test_unproven_context_stays_opaque`.
- [ ] external dependency: loopback-tcp — sandbox denies the local TCP socket required by the reader test, so the full T3 suite cannot pass here
- [ ] **I could not check the tracker record.** This sandbox has no `notes.json` and no `sources/` directory; the only input is `brief.md`. So I can't check whether the problem statement matches the #284/#301 thread, or whether a maintainer constraint or failed attempt was left out. The human should confirm the brief against the thread, especially the decision to put the shared work budget in this child and not in a separate issue (see the scope finding).
- [ ] **The success criterion leaves one key assertion undefined.** "its reason changes from `runs code the gate cannot read` to the ordinary policy reason" does not name the expected reason string(s). The direct `true` input already has some reason on the base. The criterion should say the launcher's reasons must equal (or contain) the direct `true` input's reasons for the same origin, plus whatever the `env -i LC_MESSAGES=C` prefix legitimately adds. Otherwise a test can pass on any reason that isn't OPAQUE. "Proven nested text receives the full policy" is also only falsifiable through the listed controls, so the controls are the real criterion. They should be listed as concrete inputs, not categories ("unresolved startup, parsing options, input context or stored code…").
- [ ] **The scope holds a second logical change.** (1) Interpreting a literal `bash -c` operand (rules.py text/shell handling at `:338-380`, `:509`) and (2) moving both work budgets from per-layer/per-invocation to per-top-level-call are separable. (2) changes `walk(source)` at `parse.py:215`, which is called today with no limits argument, plus `_Assessment.remaining`'s lifetime (`rules.py:295`, `:642`) for **every** input, nested or not. That is a behaviour change to all existing multi-invocation commands: sibling invocations at `__init__.py:193` would now share 32768 units where each got its own before. Recursion does need a bound, but the brief should say outright that non-nested multi-invocation inputs near the ceiling will newly hit decision C. It should also add a regression check that the existing vector corpus (`tests/test_policy_gate.py`, `:820` "work budget" case) stays green.
- [ ] **The surface declaration doesn't match the scope.** `Surfaces: data` sits alongside required code changes in `src/nl_shell/gate/{__init__,parse,rules}.py`, edits to `commands.toml` rows, vectors, "draft spec §4.1 and threat model". That is code, data, spec and docs. Downstream sizing and review routing that rely on `Surfaces` will under-scope this bundle. The spec and threat-model edits are also review surface that no falsifiability line covers.
- [ ] **One walker API claim can't be verified from the target.** The brief says "The pinned walker provides `Limits.max_work` and `Walk.work`". `pyproject.toml:20` pins `bashwalker==0.2.1`, but the walker source isn't in the target tree, and `parse.py:19-34` imports neither `Limits` nor any limits parameter for `walk`. The brief also asserts a reason string `work budget exceeded` for walker visits. If 0.2.1 lacks a caller-supplied remaining allowance (not just a fixed `max_work`), "the remaining allowance governing each walk from its start" needs a dependency change, which the Scope explicitly rules out ("dependency changes … are out of scope"). The human should confirm that the pinned API accepts a per-call remaining budget.
- [ ] **The falsifiability text has an opaque line.** "C4 keeps the new test file on the red leg with both upstream prerequisites" names no gate or command. The reviewer can't tell what C4 is or how to check it. Also, the "fresh allowances on a subsequent top-level call" assertion is green on the base, since budgets are already fresh per invocation. It can't contribute to red, so it should be marked as a guard rather than counted toward "establish red independently".
- [ ] **The launcher-specific scope is narrow but its boundary is unstated.** The brief covers only "the reviewed clean launcher" (`/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '…'`). It doesn't say what happens to `bash -c 'true'` without `env -i`, where `BASH_ENV` and the inherited environment are unproven. It also doesn't cover `rbash`, which shares the row at `commands.toml:396`. Each should get an explicit expected result (decision B kept, presumably) and a control test. Otherwise the implementation may generalise to them silently.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — Low (test gap, not a live bug). **Where:** `rules.py:549-554` (`clean_environment` exact-prefix check) and `targets/ubuntu-26.04/commands.toml:240`. **Input:** a model proposal that adds a variable to the clean launcher, for example `/usr/bin/env -i LC_MESSAGES=C PATH=. /usr/bin/bash --noprofile --norc -c 'ls'`. **What goes wrong:** nothing yet. The exact-prefix match is the only thing that stops the operand being assessed as if `PATH`, `LC_ALL`, `GCONV_PATH`-style variables or others were unset. `BASH_ENV`, `PS4` and `SHELLOPTS` are also caught independently by the walker; `PATH` is not. **Gap:** `tests/test_gate_bash_command_string.py:73-90` swaps `-i` for `--debug` and puts an assignment before the outer launcher. It has no case with an *extra* `NAME=value` inside the `env -i` argv. If the check were loosened to accept any assignment after `-i`, no current test would fail. A loosened check would let an attacker-chosen `PATH=.` run `./ls` from a cloned repo with `mutating`, missing the `destructive` floor (Medium on the threat model's scale). **Fix:** add `f"/usr/bin/env -i LC_MESSAGES=C PATH=. /usr/bin/bash --noprofile --norc -c 'ls'"` and an `env -i PATH=. …` variant to `test_unproven_context_stays_opaque`.. Deferred, not addressed here: 8 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
