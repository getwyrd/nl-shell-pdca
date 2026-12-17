# Advisory security review: gate-classify-literal-bash-stdin (#292)

**Attacker-reachable inputs this diff touches:** the command text passed to `nl_shell.gate.classify`. With proposal origin it is model output (threat model, untrusted item 5); with typed origin it is trusted text that still goes through the gate. The new code reads it at `src/nl_shell/gate/rules.py:298-317` (`_literal_stdin`), `src/nl_shell/gate/rules.py:588-605` (`literal_script`), `src/nl_shell/gate/rules.py:720-740` (`classify` launcher eligibility) and `src/nl_shell/gate/__init__.py:199-200,249-280` (`_preserves_script_stdin`). It also adds the `literal_stdin` row at `targets/ubuntu-26.04/commands.toml:406`.

**Verdict: no finding.** Scale: the threat model's "How we rate severity". On purpose, the patch lowers the reviewed launcher fed by a literal here-string or quoted here-doc from `destructive` (opaque) to the class of its script. So the main risk is "a privileged or destructive step is classed lower" (High) or "destructive classed as merely mutating" (Medium). I looked for any input that gets the lower class while Bash would run something stronger. I didn't find one.

## What I checked

I ran each probe through the patched `gate.classify` (`target_id="ubuntu-26.04"`, both origins). I used the harness venv, which has the pinned bashwalker, with the patched tree on `sys.path`. The probe scripts are in this sandbox under `probe/`.

- **Bytes the gate reads vs bytes Bash runs.**
  - `<<"E\"F"`, `<<"$x"`, `<<''`, a delimiter line with leading or trailing space, an unterminated here-doc and backslash-newline in the body: the walker flags them untrusted, so they stay `destructive`/opaque, and proposals are rejected.
  - `<<< $'true\nrm -rf ~'` is not treated as literal, so it stays opaque.
  - `<<'EOF'\n$(rm -rf ~)\nEOF` and the backtick form under `<<"EOF"`: the script is assessed and comes out `privileged` with an unreadable command word, and proposals are rejected.
  - A command after the here-doc terminator (`…<<'EOF'\ntrue\nEOF\nrm -rf ~`) is classed at the outer level as `destructive` ("recursive removal").
- **Order of redirects and the final stream** (`rules.py:298-317`, `:731`).
  - `<<< 'true' <<'EOF'\nrm -rf ~\nEOF` correctly assesses the last feed (`destructive`).
  - Stdin is rejected or kept opaque when a redirect names a descriptor other than 0, is not a here-feed, or is unquoted `<<`/`<<-`. Probes: `2>&1`, `1>&0`, `>out`, `0<&-`, `0<&0`, `<>`, `<file`, `0<&3`.
  - `<<< "$(rm -rf ~)" <<< 'true'` keeps the substitution's own `destructive` class.
- **Context of the enclosing command.** Here-strings take priority over an outer `{ …; } <file`, `cat | { …; }`, `while … done < f` and `&`, and the gate gets each of those right (the stream Bash reads really is the literal). `exec <file;` before the launcher, `in_function`, `time`, and an elevated `sudo` outer command all keep the conservative path. `sudo … <<< 'true'` still gives `forbidden stdin feed` and is rejected.
- **A script that reads its own stream** (`__init__.py:249-280`). The allowlist only accepts `:`, `true`, `false`, `env -i …true` chains and a single static `export`. Everything else is opaque: `read`, `exec`, `command true`, `enable -n`, `trap`, `env -i /usr/bin/true`, a nested launcher, `export BASH_ENV=x`, assignments, redirects and process substitution. Inside the script, stdin is forced from `terminal` to `unknown` (`rules.py:728-729`), so a nested `-c` launcher can't qualify either.
- **Resource use.** I nested quoted here-docs 1 to 120 deep. From depth 2 onward the result is opaque (the inner layer has redirects). Depth 60 (4.4 KiB) runs in 46 ms. At depth 120 the 8 KiB limit gives decision C. Shared budgets apply (the test covers 679 `:` commands and 128 `env -i` prefixes). Recursion errors would fail closed at `__init__.py:143-146`.
- **Hidden characters and NUL.** The nested `_assess` runs `render.has_hidden` on the script text, and `_literal_stdin` refuses NUL (`rules.py:301`).
- **Test coverage.** `tests/test_gate_bash_stdin.py` runs every case under the proposal origin. That covers rejection parity, the elevated feed, an opaque inner `sudo -S`, eleven unproven-stream forms and the walker's refusals for unsupported here-doc forms. The attacker-reachable cases are covered, not just the friendly path.
- **Threat model.** The T2 gate passed. The text added at `.oss-scanner/threat_model.md:239,245-248` matches what the code does.

## Non-blocking observations (no action needed)

- A child-shell `export X=1` fed on stdin is classed `session-altering`, the same as a direct `export`. That over-classifies, since a child shell cannot change the session, but it is fail-safe and the brief asks for parity with direct assessment.
- A possible extra regression vector, at the builder's discretion: a body followed by an outer command after the terminator (`<<'EOF'\ntrue\nEOF\nrm -rf ~` must stay `destructive`). The gate handles it correctly today.

No NEEDS-HUMAN items.

<!-- pdca:leaf-complete -->
