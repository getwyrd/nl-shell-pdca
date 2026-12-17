# Advisory security review: gate-classify-literal-bash-stdin (#292 / #284)

**Attacker-reachable inputs this diff touches:** the command text the policy gate classifies. That covers model proposals (threat model "Where untrusted input enters" item 5) and retrieved history (item 6). The diff changes how the gate reads the stdin script given to the reviewed clean Bash launcher (`/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc`) through direct literal `<<<` feeds and fully quoted `<<` feeds. A proposal supplies the outer argv, the redirects and the script bytes. Relevant properties: "Nothing that isn't read-only runs without a confirm", "The gate assumes nothing is safe until it has proof", and "Privileged commands always need a confirm" / sudo rejections. The worst outcome this lens looks for is a High: a privileged or destructive step classed lower, or a lost rejection.

## Findings

No finding. I looked for ways to make the bytes Bash actually executes differ from the bytes the gate assesses, and for ways to lose a rejection or raise. I did not find either.

## What I checked

I could not import the pinned toolchain from the target. I rebuilt it offline in this sandbox from the local uv cache (`bashwalker==0.2.1`, `tree-sitter==0.27.0`, `tree-sitter-bash==0.25.1`) and ran the patched `nl_shell.gate.classify` from `$PDCA_TARGET/src` against crafted inputs for both origins.

- **Effective fd 0 versus the bytes the gate assesses** (`src/nl_shell/gate/rules.py:298-312`, `classify` at `:721-729`):
  - Reordered feeds stay opaque when a reader ends up on fd 0. The `<<<` then `<<'EOF'` order with `read x` as the last body stays opaque. The reverse order, where the here-string wins, gives the correct `mutating`.
  - `cat | L <<< 'true'` gives `mutating`. That is correct because the here-string overrides the pipe.
  - Each of these keeps the floor: `<<< 'true' <&-`, `0>&-`, `2<&0`, `0<>f`, `<<< $'…'`, `<<< "$(…)"`, unquoted `<<EOF`, two here-docs on one line, and a here-doc whose closing line has a leading or trailing space (walker finding: "delimiter line bash does not end the body on").
  - The `<<` delimiter test at `rules.py:307-310` only checks the leading quote, so `<<'E'OF` would pass it. The walker marks partly quoted delimiters as untrusted, and an untrusted layer disables `trusted_launcher` (`src/nl_shell/gate/__init__.py:227-228`). The pinned test at `tests/test_gate_bash_stdin.py` (`E'O'F`) covers this.
  - The outer words must equal `literal_stdin` exactly (`rules.py:587-591`). `-s arg`, `--`, `-c … <<< …`, prefix assignments and `sudo` all stay opaque or rejected. The bash row has no `feed` attribute (`targets/ubuntu-26.04/commands.toml:397-406`), so the early return at `rules.py:524-532` skips no forbidden-feed rule. The `sudo` cases keep `forbidden stdin feed` and `rejected=True`, and tests cover them.
- **Proof that the script leaves its input stream intact** (`__init__.py:250-275`):
  - These scripts keep `runs code the gate cannot read`: `read`, `select`, `if read`, `for x in $(cat)`, `case $(cat)`, `true ${x:=$(cat)}`, `export x=$(cat)`, `true | true`, `true &`, `time true`, `exit`, `coproc`, `declare -x`, `readonly`, `export --`, `export a+=b`, `export -f`, `env true`, `env -i cat`, `true >&0`, and function definitions.
  - Substitutions inside `[[ ]]` and `(( ))` are untrusted walker findings, which retain the floor.
- **Parity with #291's `-c` path:**
  - `export` of `SUDO_PROMPT`, `SUDO_ASKPASS`, `BASH_ENV`, `ENV`, `PS4`, `PROMPT_COMMAND`, `SHELLOPTS`, `BASHOPTS`, `POSIXLY_CORRECT`, `BASH_XTRACEFD`, `IFS`, `PATH` and `LC_ALL`/`LC_CTYPE` gives the same class, rejection and reasons through `<<<` as through `-c`.
  - The nested stdin assessment cannot launch a further trusted launcher (`__init__.py:227-228`).
  - Both mixed budget pairs reach decision C (tests at `tests/test_gate_bash_stdin.py`, last test).
- **Non-findings:**
  - `L <<< 'while true; do :; done'` clears to `mutating` and hangs once confirmed. The direct `while true; do :; done` is also `mutating`, so this is parity and not caused by stdin.
  - The `export` of names such as `TMOUT`, `IGNOREEOF` and `HISTFILE` is `session-altering` for a child process that cannot alter the session. That over-classifies, which is safe.
- **Test coverage of the attacker-reachable cases:** the new test covers hostile cases, not only the friendly path:
  - readers, pipes, aliases (`1>&0`), unknown fd 0 (`0<&3`), unquoted, backslash and partly quoted delimiters, `<<-`, `trap`, `-s`;
  - the three cases from the round-1 carry-forward (`env -i cat`, `env true`, `export -f x`);
  - the sudo rejection, and redirect order between two here-strings.

  The order between a here-doc and a here-string, and `select`, are not pinned by tests, but both behave correctly today. That is a robustness note only, not a finding.

<!-- pdca:leaf-complete -->
