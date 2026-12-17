# Adversarial review — #285 gate-classify-text-operands

I tested this on the patched tree at `$PDCA_TARGET` with the harness venv, comparing each result against the pre-fix base (`git archive HEAD`). I also checked the claims about shell behaviour against the real `dash`, `bash` 5.3 and uutils `env` 0.10.0 on this host. All probe payloads were harmless.

## Evidence (C4): stands
- The red→green proof is genuine. `gate-logs/C4-verify.log` has 68 of 702 failing with the production hunks reverted and all passing with them applied. Every test calls the public `classify()` (`tests/test_gate_text_operands.py:20-41`), so the production path is exercised, not a copy of it. I reproduced the brief's headline cases on the patched tree: `env -S 'true'` and `sh -c '$0' true` give `mutating` / `not allowlisted`, the same as direct `true`.
- I ran `text_operands.env_split` (`src/nl_shell/gate/text_operands.py:32-88`) against real uutils `env -S` on 10 inputs: `\c`, `\_#`, quoted `#`, `''#x`, backslash-newline, `\t`, `\x41`, `\ `, a single-quoted backslash, and `\c` inside double quotes. The gate's argv matched uutils every time, and `None` came back in exactly the cases uutils rejects. I could not refute the split parser.
- The iteration-1 `--` finding is fixed. On the host, `sh -c '"$@"' -- echo hi` prints `hi`, so `--` really is `$0`. The gate now classes `sh -c '"$@"' -- sudo -i` as privileged and rejected, and `sh -c '$0 -i' -- sudo` as mutating. Both are correct.
- Other refutation attempts that failed:
  - Bash exported functions (`BASH_FUNC_true%%`). This does reach plain `bash -c '"$@"' _ true`, but that form stays `destructive`+OPAQUE. Only the `env -i` launcher drops the floor, and `env -i` strips the function. `dash` ignores the variable.
  - `IFS` from the environment. Both `dash` and `bash` ignore it, so unquoted `$0` with `axb` stays one word.
  - Brace or glob positionals (`{sudo,-i}`, `~/x`) stay OPAQUE.
  - Keyword-looking forwarded words (`time`, `!`, `{`, `if`, `coproc`) over-class, which is safe.
  - `xargs`/`find` cases where input supplies `sudo` arguments keep `indeterminate elevation option` and the rejection.

## Findings
- NEEDS-HUMAN [impl] — **Forwarded `trap … EXIT` is classed as deferred session code, but it runs immediately when the inner shell exits.** The source is `src/nl_shell/gate/rules.py:767-771` (`shell_text` → `forward` at `:532`). It hands the reconstructed argv to `self.command` using outer-session semantics. The `alias`/`trap` row (`targets/ubuntu-26.04/commands.toml:570`) then treats the action as stored session code (`session builtin`). Inside `sh -c`, that trap fires at once. On the host, `sh -c '"$@"' _ trap 'echo FIRED-ON-EXIT' EXIT` prints `FIRED-ON-EXIT`. Base → patched, same for proposal and typed:
  - `sh -c '"$@"' _ trap 'sudo -i' EXIT`: `destructive`+OPAQUE → `session-altering`, `rejected=False`, no unreadable-code reason. A root shell gets past both the decision B floor and the `opens a shell` rejection.
  - `dash -c '"$@"' _ trap "$v" EXIT`: `destructive`+OPAQUE → `session-altering`. Unreadable runtime code loses decision B outright, which violates the brief's invariant.
  - `sh -c '"$@"' _ trap 'shred -u ~/.bashrc' EXIT` and `xargs sh -c '"$@"' _ trap 'sudo -i' EXIT` drop the same way.

  For comparison, the clean Bash launcher keeps `destructive`+OPAQUE for the same argv, and so does literal `sh -c 'trap "sudo -i" EXIT'`. The fix is to assess posix-forwarded argv in nested / inner-process mode, or to treat stored-code effects as `code` when forwarding. Then add a regression row to `test_forwarded_command_policy` (`tests/test_gate_text_operands.py:124-137`).
- NEEDS-HUMAN [impl] — **The new `test`/`[` row only recognises `-v` as a leading option, so a later subscripted `-v` operand escapes the unreadable-code floor.** The row is at `targets/ubuntu-26.04/commands.toml:693-696` (`required = ["-v"]`, effect `name`) and the check at `src/nl_shell/gate/rules.py:623`. With `bash --norc -c`, the host runs the substitution for both `test ! -v 'a[$(echo PWN1 >&2)]'` and `test -n x -a -v 'a[$(…)]'`. Typed origin gives `mutating`, `rejected=False`, no OPAQUE for:
  - `test ! -v 'a[$(id)]'`
  - `test -n x -a -v 'a[$(id)]'`
  - `[ -n x -o -v 'a[$(id)]' ]`
  - `[ x = x -a -v 'a[$(id)]' ]`

  `test -v 'a[$(id)]'` gets `destructive`+OPAQUE, so the gate is inconsistent with itself. The brief requires unresolved `[ -v … ]` forms to keep at least `destructive` and the reason. Proposals are only still rejected through the walker's parse refusal. The fix is to scan every `-v` operand position in `test`/`[` expressions. The tests (`tests/test_gate_text_operands.py:61-62`) only cover the leading form and assert only the proposal origin, so the typed gap could not go red.
- NEEDS-HUMAN [human] — **B′ only covers the `bash` grammar.** `shell_text` applies `immediate_argv` only when `grammar == "bash"` (`src/nl_shell/gate/rules.py:772`). So these proposals stay `destructive` and unrejected, although the established command identity is `sudo -i`:
  - `sh -c "sudo -i $x"` and `dash -c "sudo -i $x"` (the reviewed `posix forwarding` row)
  - `env -S "sudo -i $x"`
  - `bash -c "sudo -i \"$x\""` (the hole is wrapped in escaped quotes)

  `bash -c "sudo -i $x"` is rejected. This isn't a regression from base, and the brief only names Bash. But the same root-shell proposal can avoid rejection just by switching to `sh -c` or quoting the hole. A human should decide whether B′ belongs on the `posix forwarding` row and `env -S` within #285, or in a follow-up.
- Note, outside this diff (not a NEEDS-HUMAN item): `declare -a 'x=([$(echo PWN4 >&2)]=1)'` runs the substitution on host bash. The gate classes it `session-altering` without OPAQUE (typed) both before and after the patch, because `literal_name` (`src/nl_shell/gate/text_operands.py:142-151`) only checks the name before `=`. The patch's `name_operands = "all"` on the declare row (`targets/ubuntu-26.04/commands.toml:682-686`) doesn't reach compound-assignment subscripts. This is existing debt next to the brief's subscripted-assignment case, so I'm recording it only for the tracker.

## Verdict
My verdict is refuted, at advisory level. The evidence is sound and the `env -S` grammar, the `--` fix, `xargs`/`find` and arithmetic all held up. But the `posix forwarding` path classes `trap … EXIT` lower than the base did, and that drops a `sudo -i` rejection. The `test`/`[` row also misses `-v` operands that aren't in leading position. Both are concrete, reproducible implementation defects.

<!-- pdca:leaf-complete -->
