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
