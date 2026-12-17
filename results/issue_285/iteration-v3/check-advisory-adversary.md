# Adversarial review: #285 gate-classify-text-operands (round 3)

How I checked: I ran the public `nl_shell.gate.classify(..., target_id="ubuntu-26.04")` from the patched `$PDCA_TARGET/src` with the harness venv's interpreter. I compared each result against the pre-fix tree, which is `git archive HEAD` of `$PDCA_TARGET`. Where a shell's behaviour mattered, I ran dash on this host to confirm it.

The C4 red→green evidence holds up. The red leg fails 107 of 753, and all of those failures are in the new public-classifier assertions; the green leg passes. The C4 evidence is valid, but the bypass below is a case the tests never exercise.

- NEEDS-HUMAN [impl] — **A non-literal `$0` slot lets `"$@"` forwarding misread argv positions, lowering a class from `destructive` to `mutating`.** The code is at `src/nl_shell/gate/text_operands.py:109` (`if head == '"$@"' and not tail: return list(positionals)`), called from `src/nl_shell/gate/rules.py:795` (`zero=args[0]`) and `rules.py:846` (the reviewed launcher path).
  - **The flaw.** For `"$@"`, `forwarding` drops `zero` without checking it. It assumes each outer word is exactly one argv entry. But an unquoted `$v`, a glob `*`, a brace expansion `{_,sudo}` or a quoted `"${a[@]}"` in the `$0` slot can expand to zero words or to several. That moves the real `"$@"`.
  - **Confirmed on this host (dash).** `v='_ echo'; sh -c '"$@"' $v X` runs `echo X`. With `v='_ sudo'`, `sh -c '"$@"' $v -i` runs `sudo -i`.
  - **Classifier output, base → patched**, for both proposal and typed origin:

    | Input | Base | Patched |
    |---|---|---|
    | `sh -c '"$@"' $v -i` | `destructive` + OPAQUE | `mutating`, `['not allowlisted']`, unrejected |
    | `sh -c '"$@"' * -i` | `destructive` + OPAQUE | same as above |
    | `sh -c '"$@"' {_,sudo} -i` | `destructive` + OPAQUE | same as above |
    | `sh -c '"$@"' "${a[@]}" -i` | `destructive` + OPAQUE | same as above |
    | `xargs sh -c '"$@"' $v -i` | `destructive` + OPAQUE | same as above |
    | `/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc -c '"$@"' $v -i` | `destructive` + OPAQUE | same as above |
    | `find . -exec sh -c '"$@"' $v -i \;` | `destructive` + OPAQUE | stays `destructive` only through the find floor, and loses the OPAQUE reason |

  - **Threat model.** This is the "privileged or destructive step classed lower" case, on attacker-controlled proposal input.
  - **The `$0` branch is already safe.** At `text_operands.py:113-115` a non-literal zero ends up as argv[0], so the gate flags it.
  - **Fix.** For `"$@"`, require `zero` to be a single-word value: a literal, or a fully quoted scalar expansion. Otherwise return `None` or keep decision B. Then add these cases to `tests/test_gate_text_operands.py`. Today the forwarding tests only put `"$v"` in the *positional* slots (`tests/test_gate_text_operands.py:173-175`). They never put an unquoted or multi-word value in the `$0` slot, so the suite stays green.

- NEEDS-HUMAN [impl] — **The spec text states the faulty premise as a rule.** `docs/design/specs/policy-gate/v1.md:177-178` says "The first operand after the command string supplies `$0` … `"$@"` takes the operands after that slot." That holds only when every outer word before the slot expands to exactly one field. The sentence at `:179` limits unquoted `$0` to a "proven single-word value", but it is applied only to the `$0` head. Extend it to the `$0` slot whenever `"$@"` is used, together with the code fix above.

- Attempted to refute, could not:
  - **`env -S` / `--split-string` grammar** (`rules.py` `expand_split`). Combined flags such as `-iS` and `-0S` safely keep decision B. `-S'…'`, `-C dir -S`, trailing argv after the split, and a nested `-S`/`--split-string=` all reach `sudo -i` → `privileged`, rejected for proposals.
  - **`declare` / `typeset` / `local` with `-i`.** Combined or split forms (`-ix`, `-xi`, `-i -x`, `-ia`) with a substitution-bearing value are all `destructive` + OPAQUE.
  - **`let` and `declare -i` writes to session names** (`PATH`, `BASH_ENV`, `PS1`). These keep the session-altering reason, and proposals still reject.
  - **Subscripted name operands** (`read -a`, `readonly`, `unset`) are now `destructive` + OPAQUE. `unset -v 'a[1]'` stays `session-altering`.
  - **`sh -c '"$@"' -- sudo -i`** now correctly yields `privileged` and rejects.
  - **Pre-existing, not filed:** `export 'a[$(id)]=1'` gets no OPAQUE reason, but it is unchanged from base, so it is not part of this diff.
<!-- pdca:leaf-complete -->
