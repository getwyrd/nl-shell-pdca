# Result — issue 285 / gate-classify-text-operands

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: 
- Success criterion: Under ordinary pytest, `tests/test_gate_text_operands.py` verifies the named Ubuntu 26.04 `env -S` and arithmetic/name cases, runtime command words and decision B′ through the public classifier. Assert class, policy reasons, rejection and preservation of #291’s shared limits on the new nested Bash path. Preserve the §4 floor for `find` and `xargs` when the effective inner command is nonliteral.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: 

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (57 of 698 failed), green with it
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

**Task under review:** #285: extend the Ubuntu 26.04 policy gate so that more text operands it can actually read are classified by their real grammar instead of the conservative "runs code the gate cannot read" fallback. That covers `env -S`/`--split-string` splitting (uutils), arithmetic in `let`/`declare -i`, subscripted name operands, and command words forwarded through `$0`/`"$@"` in `sh -c`, the clean Bash `-c` and `-s --` launchers, `find -exec*` and `xargs`. Partial `bash -c` text gets the B′ rule (it can only raise a verdict or add a rejection, and keeps the B floor). This builds on #291 and #292, which are already in base `7269ca2e`: `literal_stdin` and the shared budget exist before the patch.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | NEEDS-HUMAN | The brief is specific and falsifiable. Its acceptance cases match the tests one for one (`tests/test_gate_text_operands.py:30-184`). The open question is prior art. The brief asks for prior art to be rechecked by path on the effective base, which contains #291 and #292. `$PDCA_TARGET` holds only one squashed commit (`97d7aba pre-fix base 7269ca2e…`), so I could not rerun that history check on gate/rules.py, text_operands.py, commands.toml, gate-vectors.toml, v1.md or threat_model.md. The human should confirm that no merged or closed PR after #255/#267/#268/#281/#282 already covers these grammars. Otherwise this cycle may duplicate or conflict with that work. |
| C2 Reproduction (red pre-fix) | PASS | I reran this myself. I stashed only `src/` and `targets/` and kept the test edits. The new file alone then fails 57 tests and passes 37, which matches `gate-logs/C4-verify.log`. All 57 failures are in `tests/test_gate_text_operands.py`, so the red does not depend on other test edits. I also probed the pre-fix tree directly. `env -S 'true'`, `sh -c '$0' true` and `bash -c "sudo -i $x"` were `destructive`, unrejected and carried "runs code the gate cannot read". `let 'n=1+2'` was rejected as an unparseable proposal. Every intended behaviour change therefore has a failing assertion. |
| C3 Change | PASS | The patch touches only the scoped surfaces: gate code (`src/nl_shell/gate/rules.py`, the new `text_operands.py`, and a 5-line hook at `__init__.py:205-209`), the `commands.toml` rows (sh/dash split out as `posix forwarding` at `:426`, `let` at `:688`, test/printf/read/getopts/wait/mapfile rows, `forward_argv` at `:409`), vectors, spec §4.1 (`v1.md:147-220`) and the threat model. `pyproject.toml` is untouched, and #206 stored-code and protected-name work stays deferred, as the brief requires. |
| C4 Verification (red→green) | PASS | I reran both legs myself in a fresh venv with the pinned bashwalker 0.2.1 and tree-sitter-bash 0.25.1. Green: 698 passed, 1 skipped across `tests/test_gate_text_operands.py` and `tests/test_gate_commands.py`. Red: 57 failed with the production hunks stashed. This matches `gate-logs/C4-verify.log` ("red without the fix (57 of 698 failed), green with it"). |
| C5 Causal adequacy | PASS | The fix adds the missing grammars rather than guarding a symptom. The new parsers read the operand and return `None` when unsure, and `None` falls back to decision B. There is no capability probe or runtime guard, so the symptom-guard smell test does not fire. I checked `split_env` (`text_operands.py:27`) against the real uutils `env` 0.10.0 on this host. Over 4,009 generated inputs, all 2,268 that the gate accepts gave the same argv as the real binary (0 mismatches). The other 1,741 stay opaque. Adversarial probes all held their floor. These include `sh -c '$0' '*'`, `sh -c '$0 *' ls`, `sh -e -c '$0' true`, `sh -c '"$@";' _ true`, `bash -c '$0' true` (no clean launcher), `let 'n=08'`, `let 'a[1]=2'`, `declare -ia 'n=1'` and `let 'n=1'; sudo -i`. All of them kept B or the walker rejection. |
| T1 Structure | PASS | No gate is configured, so I reviewed this by hand. The grammars sit in a separate pure module (`src/nl_shell/gate/text_operands.py`) that the rows select with the `text_operands`/`grammar` keys. `_rule` validates those keys (`rules.py:137`, and `literal_command` is restricted to bash grammar). One cost: `evaluate` now takes 4 more keyword flags (`reviewed`, `split_expanded`, `split_launcher`, `partial`), which raises its complexity. That is acceptable for this slice but worth watching. |
| T2 Shape | PASS | The `T2-threat-model` gate passed: the security-relevant paths changed and the threat model was updated (`gate-logs/T2-threat-model.log`). `.oss-scanner/threat_model.md` and spec §4.1 now describe B′, the env split, forwarding, arithmetic and subscripts, and the scope that is still deferred. |
| T3 Runtime | PASS | I reran the whole suite myself on the patched target: 2380 passed, 2 skipped in 196.65s. This matches `gate-logs/T3-suite.log`. The brief's external dependencies (`tree-sitter-bash` and the `bashwalker-work-count` budget) were exercised for real through the pinned PyPI packages. The `test_shared_nested_budgets` direct, split and aggregate cases are green. |
| T4 Contribution | PASS | The `host-docs` gate passed: docs immutability OK, 91 links with 0 broken, 30 ADRs with 0 problems (`gate-logs/host-docs.log`). The `T4-contribution` row is `deferred`, which I record as N/A. `pr-description.md` is drafted after Check, and the substantive audit reruns at publish. |
| T5 Judgment | NEEDS-HUMAN | The patch deliberately relaxes some existing verdicts, and one relaxation deletes an existing safety assertion. The human must accept these. (1) `"env -S sudo true"` is removed from the `test_possible_elevation` list (`tests/test_gate_commands.py`, previously asserted privileged and rejected for proposals). It is now privileged but **unrejected** for proposals, matching a direct `sudo true` (`tests/test_gate_text_operands.py:50`). (2) `__init__.py:205-209` drops the walker's "arithmetic on a value the walker cannot prove is a number" finding when the whole input is one reviewed numeric `let`/`declare -i`. That removes a proposal rejection, and the guard is tight: a single invocation, no redirects or functions, and a full-source match. (3) `sh`/`dash -c '$0' word` falls from destructive to mutating. All three follow the brief's invariant. They still lower the gate's verdict on proposal input, so sign-off should be explicit. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | The human must decide whether this slice gives users what #285 and #205 asked for. Reviewed forwarding and split-string forms now get direct-command verdicts, and `bash -c "sudo -i $x"` now rejects (I observed privileged, rejected, "opens a shell"). The trade-off is that more proposal shapes pass with a lower class (for example `sh -c '$0' rm` is mutating, like `rm`). Wider grammars (zsh/ksh, file-backed scripts, `[[ -v ]]`, #206) remain deferred. |
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — #285 gate-classify-text-operands

Method: I read the frozen C4 and T3 logs. I then ran the **patched public classifier** (`nl_shell.gate.classify(..., origin=…, target_id="ubuntu-26.04")`) from `$PDCA_TARGET` through the harness `.venv`. Where a comparison was needed, I also ran it on the stashed base. In total I probed about 200 inputs.

**Evidence.** The red→green evidence holds up:
- C4 shows 57 failures in `tests/test_gate_text_operands.py` with the production hunks reverted, and green with them applied.
- The tests go through the public `gate.classify` path, not a re-implementation.
- T3 is green: 2380 passed.

The `env -S` uutils subset is conservative on every escape, quote, comment and `$` case I tried (`\c`, `#`, `\_` inside quotes, `-S'…'`, `-iS`, a second `-S`, nested `env -S`). The `$0` / `"$@"` forwarding and the `find` / `xargs` §4 floor also held on every variant I tried (`{}` spellings, `-I` with a nonliteral replacement, `-i`/`--replace`, input-appended words).

The findings below are real gaps in the new code.

- NEEDS-HUMAN [impl] — **B′ partial template drops the direct elevation-option rejection.** At `src/nl_shell/gate/rules.py:594` (`if partial: return`), `evaluate` returns before the `unknown` and elevation-option checks run, so the trailing hole is never treated as an unknown argv word. Concrete failing cases (proposal):
  - `bash -c "sudo $x"`, `bash -c "sudo -u $x"`, `bash -c "su $x"`, `bash -c "doas $x"` and `bash -c "pkexec $x"` all return `privileged`, `rejected=False`.
  - The direct equivalents `sudo "$x"`, `sudo -u "$x" true`, `su "$x"`, `doas "$x"` and `pkexec "$x"` all return `privileged`, `rejected=True` with `indeterminate elevation option`.
  - The hole is word-split by the inner shell, so `$x=-i` opens a root shell. That is at least as dangerous as the direct form.
  - The same applies to wrappers: `bash -c "env $x"` and `bash -c "nice $x"` are `destructive`/unrejected, while `env "$x"` and `nice "$x"` are `privileged`/rejected (`unreadable command word`).

  Spec §4.1 (`docs/design/specs/policy-gate/v1.md:149-152`) promises B′ "adds raises or rejections from independently established facts". A literal elevator followed by an unresolved argument is such a fact in the direct policy. Fix: evaluate the prefix with a nonliteral placeholder `Word` for the hole instead of returning early. Then add `bash -c "sudo $x"` (rejected) to `tests/test_gate_text_operands.py:152-161`. No current test covers a hole in option position.

- NEEDS-HUMAN [impl] — **Monotonicity inversion: fully literal text is classed more leniently than partial text.** `_PARTIAL` at `src/nl_shell/gate/text_operands.py:16-18` requires at least one trailing `$PARAM`. So for a proposal:
  - `bash -c "sudo -i $x"` → `privileged`, rejected (`opens a shell`).
  - `bash -c 'sudo -i'`, `sh -c 'sudo -i'` and `sh -c "sudo -i"` → `destructive`, **unrejected**.
  - The same text with *less* information unknown gets the weaker verdict.
  - The same leak appears through the new forwarding: `sh -c '"$@"' _ bash -c 'sudo -i'` → `destructive`, unrejected.

  Allowing zero holes in the same reviewed template (rules.py:571-574) would close it. If the builder argues a non-clean `bash -c` literal is deliberately left opaque, the same argument applies to the partial form. Either way the asymmetry should be resolved or recorded in §4.1.

- NEEDS-HUMAN [impl] — **`let` to a session name is classed `mutating`, loses the session-assignment reason, and is newly unrejected.** `proves_standalone_arithmetic` (`src/nl_shell/gate/__init__.py:205-209`, `text_operands.py:147`) discharges the walker finding. However, `_Assessment.arithmetic` (`rules.py:736-741`) only checks `forbidden_names` (`SUDO_PROMPT`/`SUDO_ASKPASS`), not the session-name policy at `__init__.py:284-285`. Concrete proposal cases:
  - `let PATH=0`, `let IFS=1` and `let HISTFILE=0` → `mutating`, `rejected=False`, reason `not allowlisted` only.
  - `PATH=0` → `session-altering` + `assignment to PATH`, and `declare -i PATH=0` → `session-altering` + `assignment to PATH`.
  - On the base, `let PATH=0` was rejected (walker parse refusal), so this patch turns a rejected proposal into an unflagged `mutating` one that sets the session's PATH to `0`.

  The brief's "retain the direct builtin policy" covers `let n=1+2` → `mutating`. It does not cover dropping the established per-name assignment policy.

- NEEDS-HUMAN [impl] — **Spec claim "An explicit arithmetic assignment to a §5 protected name also supplies the corresponding rejection reason" (`docs/design/specs/policy-gate/v1.md:213-214`) is only true for plain `=` chains.** `_ASSIGNMENT_CHAIN` (`text_operands.py:11`) does not match compound or comma forms. Concrete cases (typed origin, where no parse-refusal rejection backs it up):
  - `let 'SUDO_PROMPT+=1'`, `let 'SUDO_PROMPT|=1'`, `let 'SUDO_PROMPT++'`, `let '++SUDO_PROMPT'`, `let 'SUDO_PROMPT = 1'` and `let 'n=1,SUDO_PROMPT=2'` all → `destructive`, **`rejected=False`**, with no `assignment to SUDO_PROMPT is rejected`.
  - Typed `SUDO_PROMPT+=x` → rejected, and typed `let 'SUDO_PROMPT=1'` → rejected.

  The brief itself says "a generic arithmetic parse refusal alone does not demonstrate that the write was checked", and for typed input not even that refusal applies. Either narrow the spec sentence to plain `=` or detect a protected name on the left of any arithmetic assignment operator / `++` / `--`. (For proposals, the parse refusal still rejects.)

- NEEDS-HUMAN [impl] — **Forwarded command words skip the §2 per-word rules.** `forward` (`rules.py:784-791`) calls `self.command` directly. `_shell_rules` (`__init__.py:288-306`) only runs on the outer invocation's command word. Concrete cases:
  - `sh -c '$0' /tmp/x`, `sh -c '$0' ./x` and `sh -c '"$@"' _ /tmp/x` → `mutating` with only `not allowlisted`.
  - Direct `/tmp/x` and `./x` carry `command word is a path outside the system directories: …`.

  The class is unchanged today, which is why `expect()`'s `result == classify("true")` check (`tests/test_gate_text_operands.py:21-27`) passes for the `true` cases. But a forwarded path is reported to the user without the reason the direct form shows. The trailing-slash/dot rule at `__init__.py:303-306` is skipped in the same way. Low severity, but it bends the "compare to direct" contract the brief sets.

- NEEDS-HUMAN [human] — **New rows for name-writing builtins still leave protected names unchecked.** The new rows at `targets/ubuntu-26.04/commands.toml:699-711` (and `read`/`printf -v`) parse the name operand but only resolve subscripts (`rules.py:723-734`). As a result, `read SUDO_PROMPT`, `read 'SUDO_PROMPT[0]'`, `printf -v SUDO_PROMPT %s x` and `printf -v 'SUDO_PROMPT[0]' %s x` are `mutating`/unrejected in both origins, while `declare SUDO_PROMPT=x` rejects. This is unchanged from base and the brief defers "additional protected-name rules" to #206. I raise it because the patch now has a parsed name in hand at exactly these sites. A human should confirm the deferral is intended rather than an oversight.

Attempted and could not refute:
- the `env -S` escape, quote, comment and `$` grammar against uutils 0.10.0 semantics, including the `\_`-delimiter case and double-quoted `\_`;
- the second `-S` splice guard;
- `$0` with a word that needs splitting or glob expansion, a nonliteral `$0`, or `$0` given as an option (`-i`, `-c`);
- the stdin `-s --` form, which only forwards no-argument builtins;
- the `find` `{}` placeholder spellings (`'{}'`, `"{}"`, `\{\}`, `x{}y`) and `xargs -I`/`-i`/`--replace` with nonliteral or input-supplied commands (all keep ≥`destructive` or reject);
- the budget charging on the `env -S` path (`rules.py` `split_env` spends before recursing).

Note: my first probe runs, made without `-B`, left git-ignored `__pycache__/` directories under `$PDCA_TARGET/src/nl_shell/`. They are not source changes.
<!-- pdca:leaf-complete -->

### Advisory — security-review

# Advisory security review — #285 gate-classify-text-operands

**Attacker-reachable inputs this diff touches:** the model's proposal text (threat model, untrusted input item 5). The new rules read `sh`/`dash -c` command strings and their positional words, Bash `-c`/`-s --` forwarding, `env -S`/`--split-string` text, `find -exec*`/`xargs` inner argv, the `let`/`declare -i` arithmetic operands, and subscripted name operands. Through `find {}` and `xargs` input, file names and command output (items 1–2) also reach the forwarded positional words.

## Findings

- NEEDS-HUMAN [impl] — **High** (threat model: "a privileged or destructive step is classed lower"). The bug is at `src/nl_shell/gate/rules.py:526-536` with `src/nl_shell/gate/text_operands.py:104-107` (row `targets/ubuntu-26.04/commands.toml:426`). The proposal is attacker-controlled. The new `posix forwarding` path hands `text.forwarding()` the `args` list that the row's option scanner returns. That scanner treats `--` as end-of-options and drops it (`rules.py:869`). For `sh`/`dash` (and Bash), a `--` after the `-c` string is **not** an option terminator. It becomes `$0`. The gate therefore shifts every positional by one: it treats the real `$1` as `$0` and drops it from `"$@"`. Confirmed on this host (dash, Ubuntu): `sh -c 'echo "0=$0 1=$1"' -- a b` prints `0=-- 1=a`, and `sh -c '"$@"' -- printf 'X%sY\n' z` prints `XzY`. Using the patched target with the harness venv, `classify(..., origin="proposal", target_id="ubuntu-26.04")` gives:
  - `sh -c '"$@"' -- sudo -i` → `mutating`, reasons `('not allowlisted',)`, `rejected=False`. Pre-patch it was `privileged`, `rejected=True`, `opens a shell`. dash really runs `sudo -i`.
  - `dash -c '"$@"' -- sudo -i` gives the same result.
  - `xargs sh -c '"$@"' -- sudo -i` → `mutating`, unrejected. Pre-patch it was `privileged`, rejected.
  - `find . -exec sh -c '"$@"' -- sudo -i \;` → `destructive`, unrejected. The §4 floor holds, but the privileged step and its rejection are lost. Pre-patch it was `privileged`, rejected.
  - `sh -c '"$@"' -- rm -rf ~` → `mutating`. Pre-patch it was `destructive` with `recursive removal`.

  A steered proposal can therefore open a root shell behind a plain `mutating` confirm, which skips clean-room re-derivation and the proposal rejection. The clean Bash launcher path (`literal_command`, which slices raw `words`) is not affected: `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '"$@"' -- sudo -i` stays `privileged`/rejected.

  **Fix:** take the positionals from the raw words after the `-c` value rather than from the scanner's `args`. Alternatively, refuse forwarding (and keep decision B) when the scanner consumed a `--`. **Test gap:** `tests/test_gate_text_operands.py` only covers the friendly `_` placeholder (`:105-106`, `:125`, `:138`). Add `sh -c '"$@"' -- sudo -i` (expect `privileged`, `rejected=True`, `opens a shell`), plus the `xargs` and `find` variants above.

## Checked, no finding

- **`env -S` grammar (`text_operands.py` `split_env`, `rules.py` `split_env`).**
  - I compared the patch's parser with the real `env (uutils coreutils) 0.10.0` on this host. Over about 5,000 random strings the parser accepted (backslashes, both quote kinds, `\_`, `\c`, `#`, `$`, `\v`/`\f`/`\r`/newline, `=`, `-`, `S`), argv matched exactly every time. Where the parser returns `None`, the input stays opaque.
  - Second-splice probes against the real binary:
    - `-S … -S`, `-vS`, `--split-string` in the trailing option/assignment run: the gate falls back to opaque. This is correct, because uutils really re-splits `-vS`.
    - `-iS` and `-uS` after an expanded `X=1`/`-i`: uutils runs a program literally named `-iS`, or refuses. The gate's `mutating` matches.
    - `--split-s`: the gate gives `privileged`, which is over-classification.

    No under-classification found.
- **`sh -c '$0 …'`:** `positionals[0]` is restricted to `[A-Za-z0-9_./+-]+`. dash ignores an inherited `IFS` (tested: `env IFS=x sh -c '$0 a' echoxhi` runs `echoxhi`), so the word cannot re-split. A `--` here only makes the gate over-classify (`sh -c '$0 -i' -- sudo` → `privileged`; dash runs `--`).
- **Standalone arithmetic skip (`gate/__init__.py:205-209`, `proves_standalone_arithmetic`):** this applies only to a single invocation with no redirects or functions, where every operand is purely numeric and the whole source equals the joined word sources. It cannot hide another construct. `declare -i n=SUDO_PROMPT=1`, `let SUDO_PROMPT=1` and `let SUDO_ASKPASS=1+2` are still rejected with the protected-assignment reason.
- **Subscript names:** `test -v`, `printf -v`, `read -a`, `declare 'a[$(…)]=x'` and similar keep `runs code the gate cannot read` when unresolved. Proposals that embed `$(…)` are still rejected by the walker. A `-v` in a later `test` expression position (`test x = x -a -v 'a[$(id)]'`) is not read by the new grammar, but the walker still rejects it as a proposal. Typed input is `mutating`, the same as the base, so nothing regresses.
- **`find`/`xargs` `{}` and `-I` substitution:** this is substring-based (`_replaced`), so `x{}` and `true{}` become nonliteral. The `find executes a command` destructive floor is always added. `xargs -i`, `--replace`, `-I{} … {}` and `xargs sh -c '"$@"' _` stay ≥ `destructive`.
- **B′ partial (`rules.py` partial `evaluate`):** this only raises. It returns before any default or no-command lowering, `find` is excluded, and decision B's reason is added first.
- **Row changes:** `unset` lost `operand_role = "writes"`, but that role has no code consumer (only `stored-code` is read, `rules.py:514`). `unset SUDO_PROMPT`, `read SUDO_PROMPT` and similar classify the same as the base. Protected-name rules for these builtins are #206's deferral (threat model "awaits #206"), so I did not raise them.
- **Budget:** the new `split_env`, `forward` and `literal_command` paths spend shared work (`budget.spend`) before recursing.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C1 Spec — The brief is specific and falsifiable. Its acceptance cases match the tests one for one (`tests/test_gate_text_operands.py:30-184`). The open question is prior art. The brief asks for prior art to be rechecked by path on the effective base, which contains #291 and #292. `$PDCA_TARGET` holds only one squashed commit (`97d7aba pre-fix base 7269ca2e…`), so I could not rerun that history check on gate/rules.py, text_operands.py, commands.toml, gate-vectors.toml, v1.md or threat_model.md. The human should confirm that no merged or closed PR after #255/#267/#268/#281/#282 already covers these grammars. Otherwise this cycle may duplicate or conflict with that work.
- [ ] T5 Judgment — The patch deliberately relaxes some existing verdicts, and one relaxation deletes an existing safety assertion. The human must accept these. (1) `"env -S sudo true"` is removed from the `test_possible_elevation` list (`tests/test_gate_commands.py`, previously asserted privileged and rejected for proposals). It is now privileged but **unrejected** for proposals, matching a direct `sudo true` (`tests/test_gate_text_operands.py:50`). (2) `__init__.py:205-209` drops the walker's "arithmetic on a value the walker cannot prove is a number" finding when the whole input is one reviewed numeric `let`/`declare -i`. That removes a proposal rejection, and the guard is tight: a single invocation, no redirects or functions, and a full-source match. (3) `sh`/`dash -c '$0' word` falls from destructive to mutating. All three follow the brief's invariant. They still lower the gate's verdict on proposal input, so sign-off should be explicit.
- [ ] Validation — fitness-to-purpose — The human must decide whether this slice gives users what #285 and #205 asked for. Reviewed forwarding and split-string forms now get direct-command verdicts, and `bash -c "sudo -i $x"` now rejects (I observed privileged, rejected, "opens a shell"). The trade-off is that more proposal shapes pass with a lower class (for example `sh -c '$0' rm` is mutating, like `rm`). Wider grammars (zsh/ksh, file-backed scripts, `[[ -v ]]`, #206) remain deferred.
- [ ] **B′ partial template drops the direct elevation-option rejection.** At `src/nl_shell/gate/rules.py:594` (`if partial: return`), `evaluate` returns before the `unknown` and elevation-option checks run, so the trailing hole is never treated as an unknown argv word. Concrete failing cases (proposal):
- [ ] **Monotonicity inversion: fully literal text is classed more leniently than partial text.** `_PARTIAL` at `src/nl_shell/gate/text_operands.py:16-18` requires at least one trailing `$PARAM`. So for a proposal:
- [ ] **`let` to a session name is classed `mutating`, loses the session-assignment reason, and is newly unrejected.** `proves_standalone_arithmetic` (`src/nl_shell/gate/__init__.py:205-209`, `text_operands.py:147`) discharges the walker finding. However, `_Assessment.arithmetic` (`rules.py:736-741`) only checks `forbidden_names` (`SUDO_PROMPT`/`SUDO_ASKPASS`), not the session-name policy at `__init__.py:284-285`. Concrete proposal cases:
- [ ] **Spec claim "An explicit arithmetic assignment to a §5 protected name also supplies the corresponding rejection reason" (`docs/design/specs/policy-gate/v1.md:213-214`) is only true for plain `=` chains.** `_ASSIGNMENT_CHAIN` (`text_operands.py:11`) does not match compound or comma forms. Concrete cases (typed origin, where no parse-refusal rejection backs it up):
- [ ] **Forwarded command words skip the §2 per-word rules.** `forward` (`rules.py:784-791`) calls `self.command` directly. `_shell_rules` (`__init__.py:288-306`) only runs on the outer invocation's command word. Concrete cases:
- [ ] **New rows for name-writing builtins still leave protected names unchecked.** The new rows at `targets/ubuntu-26.04/commands.toml:699-711` (and `read`/`printf -v`) parse the name operand but only resolve subscripts (`rules.py:723-734`). As a result, `read SUDO_PROMPT`, `read 'SUDO_PROMPT[0]'`, `printf -v SUDO_PROMPT %s x` and `printf -v 'SUDO_PROMPT[0]' %s x` are `mutating`/unrejected in both origins, while `declare SUDO_PROMPT=x` rejects. This is unchanged from base and the brief defers "additional protected-name rules" to #206. I raise it because the patch now has a parsed name in hand at exactly these sites. A human should confirm the deferral is intended rather than an oversight.
- [ ] **High** (threat model: "a privileged or destructive step is classed lower"). The bug is at `src/nl_shell/gate/rules.py:526-536` with `src/nl_shell/gate/text_operands.py:104-107` (row `targets/ubuntu-26.04/commands.toml:426`). The proposal is attacker-controlled. The new `posix forwarding` path hands `text.forwarding()` the `args` list that the row's option scanner returns. That scanner treats `--` as end-of-options and drops it (`rules.py:869`). For `sh`/`dash` (and Bash), a `--` after the `-c` string is **not** an option terminator. It becomes `$0`. The gate therefore shifts every positional by one: it treats the real `$1` as `$0` and drops it from `"$@"`. Confirmed on this host (dash, Ubuntu): `sh -c 'echo "0=$0 1=$1"' -- a b` prints `0=-- 1=a`, and `sh -c '"$@"' -- printf 'X%sY\n' z` prints `XzY`. Using the patched target with the harness venv, `classify(..., origin="proposal", target_id="ubuntu-26.04")` gives:
- [ ] external dependency: local-sockets — the sandbox denies IPv4 and Unix-domain socket creation for reader and teacher integration tests, blocking a green whole-suite T3 result
- [ ] **The tracker record is missing, so the problem statement can't be checked.** My cwd has only `brief.md` and `dependency-state.json`. There is no `notes.json` and no `sources/`. I couldn't check the brief's claims against the thread: "The tracker entry has no comments, and the parent notes record the maintainer's triage" (brief:31), the #205 operand-family list, and the "reserved for #285" split (brief:6). The human should confirm the thread before sign-off. Acceptance case 2 depends on it ("Cover each reviewed arithmetic/name operand family from #205"), and so does acceptance case 3.
- [ ] **A prerequisite is used but not declared.** `Depends on: 292` (brief:9) is the only declaration, and `dependency-state.json` lists only `"292": {"exists": true, "state": "PLANNED"}`. But the brief also needs #291 for several things: the nested-Bash classification path, the "classification-wide work bound", and "the public verdict's budget evidence from #291" (brief:7, 10, 18, 29). #291 is reached only transitively through #292, and the driver isn't shown resolving it. On the target base, the only budget is the per-instance `remaining: int = 32768` / `spend()` in `src/nl_shell/gate/rules.py:295-307`, and I found no nested `bash -c` classification. So acceptance case 5 and every "nested Bash" assertion would be uneven if #291 isn't folded in. Either declare #291 explicitly or confirm the driver folds transitive prerequisites. Also, #292 is still `PLANNED`, so this bundle can't leave Do until #292 is accepted. The brief's "hold" clause (brief:6) covers this, but it should be stated as a blocking precondition.
- [ ] **The scope is several policy changes, not one fix.** brief:12 bundles four separately reviewable policy extensions:
- [ ] **The brief doesn't address a spec MUST in §4.** `docs/design/specs/policy-gate/v1.md:124-125` says: "`xargs` and `find -exec` with a non-literal inner command are at least `destructive`." Acceptance case 3 has an "established value" forwarded by `find`/`xargs` get "its direct policy outcome with the wrapper floor", which can be below `destructive`. The brief only lists updating "spec §4.1" (brief:12). Say whether §4 :122-125 is amended. If it isn't, state that `find`/`xargs` forwarding never drops below `destructive`. Also, `xargs` inner arguments come from stdin, so explain how a value is ever "established" there. Separately, §4.1 :156 currently says "The command layer does not perform executable-text interpretation (#205)". The brief should name that line as one it rewrites, so the threat-model touch check has a concrete target.
- [ ] **Parts of the success criterion are open-ended and can't be checked.** "Cover each reviewed arithmetic/name operand family from #205" (brief:26) and "For each reviewed row that can forward a command word" (brief:27) don't list their cases, and neither does any file in the bundle. A reviewer can't check completeness, and C4 can only show that *some* cases go from red to green. List the concrete families (e.g. `unset -v`, `declare -i`, `let`, `((…))`, `[[ -v ]]`, `printf -v`, `read -a`…) and the forwarding rows (`sh -c`, `bash -c`, `env`, `xargs`, `find -exec*`, …) in the brief, with one literal and one unresolved case each.
- [ ] **One acceptance case has unclear semantics.** For GNU `env -S`, `\_` is a space escape, so `env -S '\_true'` may produce argv `" true"` (leading space, not the command `true`) rather than `true`. The expected `mutating`/unrejected outcome (brief:25) passes either way, because an unknown command is also `mutating` "not allowlisted" (`rules.py:360-361`). That means the case doesn't show the grammar decodes `\_` correctly. Specify the expected decoded argv, or assert a reason that tells the two readings apart.
- [ ] **The brief's red baseline isn't the base C4 runs on.** The reproduction (brief:11) is pinned to #204 head `57b742b…`. C4 runs on the folded base with #291 and #292, which adds bounded nested `bash -c` classification and may already change `sh -c '$0' true` or the B′ examples. The brief admits this ("verify the red outcomes on the exact effective base… and hold", brief:6), but gives no red outcomes on that base. Make Do record per-case red results on the effective SHA, and drop any case that is already green there rather than keep it as decoration.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — **B′ partial template drops the direct elevation-option rejection.** At `src/nl_shell/gate/rules.py:594` (`if partial: return`), `evaluate` returns before the `unknown` and elevation-option checks run, so the trailing hole is never treated as an unknown argv word. Concrete failing cases (proposal):; **Monotonicity inversion: fully literal text is classed more leniently than partial text.** `_PARTIAL` at `src/nl_shell/gate/text_operands.py:16-18` requires at least one trailing `$PARAM`. So for a proposal:; **`let` to a session name is classed `mutating`, loses the session-assignment reason, and is newly unrejected.** `proves_standalone_arithmetic` (`src/nl_shell/gate/__init__.py:205-209`, `text_operands.py:147`) discharges the walker finding. However, `_Assessment.arithmetic` (`rules.py:736-741`) only checks `forbidden_names` (`SUDO_PROMPT`/`SUDO_ASKPASS`), not the session-name policy at `__init__.py:284-285`. Concrete proposal cases:; **Spec claim "An explicit arithmetic assignment to a §5 protected name also supplies the corresponding rejection reason" (`docs/design/specs/policy-gate/v1.md:213-214`) is only true for plain `=` chains.** `_ASSIGNMENT_CHAIN` (`text_operands.py:11`) does not match compound or comma forms. Concrete cases (typed origin, where no parse-refusal rejection backs it up):; **Forwarded command words skip the §2 per-word rules.** `forward` (`rules.py:784-791`) calls `self.command` directly. `_shell_rules` (`__init__.py:288-306`) only runs on the outer invocation's command word. Concrete cases:; **High** (threat model: "a privileged or destructive step is classed lower"). The bug is at `src/nl_shell/gate/rules.py:526-536` with `src/nl_shell/gate/text_operands.py:104-107` (row `targets/ubuntu-26.04/commands.toml:426`). The proposal is attacker-controlled. The new `posix forwarding` path hands `text.forwarding()` the `args` list that the row's option scanner returns. That scanner treats `--` as end-of-options and drops it (`rules.py:869`). For `sh`/`dash` (and Bash), a `--` after the `-c` string is **not** an option terminator. It becomes `$0`. The gate therefore shifts every positional by one: it treats the real `$1` as `$0` and drops it from `"$@"`. Confirmed on this host (dash, Ubuntu): `sh -c 'echo "0=$0 1=$1"' -- a b` prints `0=-- 1=a`, and `sh -c '"$@"' -- printf 'X%sY\n' z` prints `XzY`. Using the patched target with the harness venv, `classify(..., origin="proposal", target_id="ubuntu-26.04")` gives:. Deferred, not addressed here: 11 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-13

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 7 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
