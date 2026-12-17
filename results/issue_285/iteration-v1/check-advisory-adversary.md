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
