# Advisory security review — #285 classify text operands / runtime command words

**Attacker-reachable inputs this diff touches:** the model's proposal (threat model, input 5): every new grammar (`env -S` split strings, `sh`/`bash -c` `$0`/`"$@"` forwarding, B′ simple-Bash argv, arithmetic/subscript operands, the Bash `-s --` stdin forwarding). Also file names (input 2) and xargs input, which reach these grammars as runtime command words through `find … {}` and `xargs`.

Rubric: `.oss-scanner/threat_model.md` (severity scale: "a privileged or destructive step is classed lower" = High). I ran every probe below through the public `nl_shell.gate.classify(…, target_id="ubuntu-26.04")` with the harness `.venv`. I compared patched `$PDCA_TARGET` against a base copy (HEAD with the patch reverted), and checked shell and `env` behaviour against this host's dash and uutils `env` 0.10.0.

## Findings

- NEEDS-HUMAN [impl] — **High** (threat-model rubric: "a privileged … step is classed lower"; the class matches base, but the patch drops the decision-B reason). **`find … -exec sh -c '"$@"' {} +` makes the literal `+` the forwarded command word, even though a file name supplies the real one.**
  - **Where:** `src/nl_shell/gate/rules.py:795-802` (`shell_text`) with `src/nl_shell/gate/text_operands.py:109-110` (`forwarding`, `"$@"` branch).
  - **Root cause:** The walker reports `{}` as nonliteral, so `find_actions` (`rules.py:870-875`, `_literal(args[i-1]) == "{}"`) never recognises the `{} +` terminator. It hands the inner command `['sh','-c','"$@"','{}','+']`. The new forwarding then takes `{}` as `$0` and treats `+` as `"$@"`. It forwards the literal argv `['+']` and returns `True`, which skips the `code()` path that used to add `runs code the gate cannot read`.
  - **Who controls it:** The proposal and the file names (find's starting points and directory entries).
  - **What actually runs:** `sh -c '"$@"' f1 f2 …`, which executes the second file name as a command. On this host, `find / /usr/bin/id -maxdepth 0 -exec sh -c '"$@"' {} +` prints `uid=1000(…)`.
  - **Reproducer (proposal origin):**
    - `find / /usr/bin/su -maxdepth 0 -exec sh -c '"$@"' {} +` runs `/usr/bin/su`, a root shell. Patched: `destructive`, reasons `('not allowlisted', 'find executes a command')`, `rejected=False`. Base: `destructive` and unrejected too, but with `runs code the gate cannot read`.
    - The sibling the brief lists, `find / /usr/bin/su -maxdepth 0 -exec sh -c '"$@"' _ {} +`, is now `privileged`, `rejected=True`, with `unreadable command word`.
    - `-execdir` behaves the same.
  - **Why it matters:** The patch's own threat-model text (`.oss-scanner/threat_model.md:256-258`, "keeps filesystem and input-derived words unresolved") is false for this form. The proposal is not rejected, even though a filename-supplied command word elsewhere gets `privileged` plus rejection.
  - **Fix direction:** In forwarding, treat a trailing literal `+` after a `{}` placeholder as find's terminator rather than an argument. Or refuse forwarding when any positional is a `{}` replacement.
  - **Test gap:** `tests/test_gate_text_operands.py` covers only the `_ {}` and `$0 … sudo {} +` (`:244`) shapes, not `'"$@"' {} +`. Add that case for `-exec` and `-execdir`.

## Checked, no finding

- **`env -S` (uutils):** I checked `\_` delimiters, `#` comments (at start, after `\_`, ending at a newline), `--split-string[=]`, `-S<value>`, `-iS`/`-0S`/`-vS` (these stay at decision B), `--split`/`--spl` abbreviations (`privileged`, rejected via `indeterminate inner command`), nested `-S` inside the split, and `-C`/`--argv0`/`-u` before `-S`.
  - `env -a -S sudo -i` drops from base `privileged`/rejected to `mutating`. This is correct: real uutils treats it as argv0=`sudo` and runs the command `-i` (`env -a -S echo hi` → `'hi': No such file or directory`).
  - Comment handling matches the host's uutils output.
- **`sh -c` forwarding:**
  - Child shells do not import IFS from the environment (dash and bash both checked), so the `$0` splitting assumption holds.
  - An unquoted `$0` with a non-plain value is refused, a quoted `"$0"` is forwarded, and an unresolved `"$X"` gets `privileged` and rejection.
  - Forwarded `trap` keeps decision B for every spelling dash accepts (`EXIT`, `exit`, `Exit`, `0`, `00`, `--`, multi-signal).
  - `eval`, `alias` and `.` keep decision B. `exec`/`command sudo -i` are rejected.
- **xargs:** `-I%`/`-i`/`--replace`, `-Ix` with a placeholder inside a word, and `"$@"` without `_` all stay at least `destructive`; the input-supplied forms are `privileged` and rejected.
- **Bash `-s --` stdin forwarding and the reviewed `-c` launcher:** `sudo -i` is rejected and `true` is `mutating`.
- **B′:** `bash -c -- 'sudo -i'`, `-x` and `-i` (options after `-c`) classify the same as base. `shell_text` only adds to the bash grammar.
- **Arithmetic and name operands:**
  - `let`/`declare -i` writes to `PATH`, `IFS`, `PS1`, `BASH_ENV` and `SUDO_PROMPT` keep `session-altering` or the protected-assignment rejection.
  - Subscripts holding `$(…)` in `printf -v`, `read`, `test -v`, `[ -v`, `let` and `mapfile -C` keep or raise to `destructive` with the decision-B reason.
  - `declare -i PATH=1` loses only the incidental parse-refusal rejection and stays `session-altering`.
- **Resource limits:** 600 nested `sh -c '"$@"' _` levels (8 000 bytes) and an 8 KiB `env -S` string both finish within 0.05 s. Deep nesting fails closed with `could not class` / `command work budget exhausted` (decision C); no `RecursionError` escapes.
- **Not filed (pre-existing, unchanged by this diff, #206 scope):** `printf -v SUDO_PROMPT x`, `read PATH` and similar name writes are `mutating`, unrejected, on base and patched alike.

<!-- pdca:leaf-complete -->
