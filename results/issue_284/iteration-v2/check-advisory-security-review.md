# Advisory security review — #284 bounded classification of literal Bash text

**Attacker-reachable inputs this diff touches:** the model's proposal text (threat-model input 5) and typed text. Both now reach a nested walk: literal `bash`/`sh`/`dash` `-c` programs, `eval` operands, quoted here-docs and literal here-strings used as shell stdin, and `unshare`/`chroot /` argv. Session state (inputs 3 and 4: `BASH_ENV` in the environment) now affects how readable those programs are.

Rated against `.oss-scanner/threat_model.md` (severity scale under "How we rate severity"). I ran probes against the patched tree at `$PDCA_TARGET` through `nl_shell.gate.classify`, using an existing interpreter with bashwalker 0.2.1 and tree-sitter 0.27.0. I ran no shell commands from the probe samples. The only real-bash checks were harmless `printenv` calls, used to confirm how `-k` behaves.

## Findings

- NEEDS-HUMAN [impl] — **High** (the ADR-0015 `SUDO_PROMPT`/`SUDO_ASKPASS` rejection is lost for a proposal, which is the gate's guard for the property "the sudo password never leaves the PTY"). Location: `targets/ubuntu-26.04/commands.toml:400`. The `bash` row lists `-k` (keyword mode) as a plain flag, and `src/nl_shell/gate/rules.py:616` (`shell`) then reads the `-c` program with ordinary Bash argument rules. Under `bash -k`, every `NAME=value` word *anywhere* in a simple command goes into that command's environment, not just the prefix words. I confirmed this with real bash: `bash -kc 'printenv FOO_K FOO_K=bar'` prints `bar`, and without `-k` it prints nothing. The input is proposal text from the model.
  - **Probe:** `bash -kc 'sudo true SUDO_PROMPT=x'` gives `privileged`, `rejected=False` for **both** origins. Its only reasons are `not allowlisted` and `requests elevation`.
  - **Direct equivalents:** `SUDO_PROMPT=x sudo true` is rejected for both origins (`assignment to SUDO_PROMPT is rejected`). `set -k; sudo true SUDO_PROMPT=x` is rejected as a proposal (`a shell option that changes how bash reads the line`).
  - **Second probe:** `bash -kc 'bash -c true BASH_ENV=/tmp/evil'` gives typed `mutating`, even though the inner bash runs `/tmp/evil` (it should be `destructive`, the unreadable-code verdict).
  - **Effect:** a model proposal can override the prompt that passthrough detection depends on and still reach privileged confirmation. Before this patch the payload was opaque.
  - **Fix:** treat `-k` like `-O`/`-o`, i.e. `"-k" = "shell-program"`, so the program stays opaque. Also audit the other bash and dash flags that change how words are read.
  - **Missing test:** `tests/test_gate_text.py:106-140` (`test_opaque_programs_keep_decision_b`) has no `-k` case. Add `bash -kc 'sudo true SUDO_PROMPT=x'` and expect a rejection or decision B.

- NEEDS-HUMAN [human] — **Medium** (a command that runs unreadable code is classed as only `mutating`). Location: `src/nl_shell/gate/__init__.py:214` and `src/nl_shell/gate/rules.py:619`.
  - **What it checks:** `bash_env` is set only by an explicit `BASH_ENV` in the classified text: a prefix assignment, `env` operands, or the layer's own assignments.
  - **What it misses:** a `BASH_ENV` already exported in the session (threat-model inputs 3 and 4: `~/.bashrc`, direnv, an earlier confirmed `\cmd`) is not consulted. So `bash -c 'true'` now gives `mutating` with no `runs code the gate cannot read` reason. A non-interactive bash runs `$BASH_ENV` before its program, so the shell would run arbitrary code at that class.
  - **Before this patch:** the same command was `destructive` (decision B).
  - **Why §7 doesn't cover it:** §7 rule 5 (`docs/design/specs/policy-gate/v1.md:265-270`) compares `V`, which includes `BASH_ENV`, only against the *baseline*. A `BASH_ENV` already in the baseline is never noticed, and when one changes, §7 still yields only `mutating`. The new spec text (`v1.md:160-163`) promises opacity only for "explicit `BASH_ENV` settings in the assessed command".
  - **Probe:** in a session started with `BASH_ENV=$HOME/x` exported, classify `bash -c 'true'` and expect `destructive`.
  - **Decision needed:** this is a scope question. Should readable-text classification depend on the live snapshot's `V` record (#192/§7), or should the spec and threat model name this as a known gap? It is not something the builder can settle by iterating.

## Checked, no finding

The patched classifier behaved correctly on all of the following:

- **Fixes from the previous round:**
  - A known stdin feed now reaches the commands inside a stdin program, so typed `bash <<'EOF'\nsudo -i\nrm -rf /etc\nEOF` is rejected (`forbidden stdin feed`). The same holds for `sh`, `eval`, `bash -c 'sudo -i' <<<…` and the nested `bash`/`eval` forms.
  - `-i`, `-l`, `--login`, `--rcfile`, `--init-file`, `+i`, `-O`, `-o` and `--posix` keep the program opaque.
  - Dash text is limited to a safe character class (`rules.py:265-266`), so `sh -c 'sudo$IFS-i'` and the `$'…'` here-doc forms stay opaque.
- **Stdin selection:** when several here-strings are given, the last one wins, matching bash: `bash <<<'sudo -i' <<<'true'` gives `mutating` and the reverse order gives `privileged`. The following stay opaque or rejected: `bash -c 'bash' <<<…`, `exec bash`, `f() { bash -s; }; f <<<…`, `exec 0<<<…; bash -s`, and `3<&0` replay.
- **Wrapper and path forms:**
  - `time`, `command`, `nohup`, `timeout` and `xargs` in front of `bash -c 'sudo -i'` keep `opens a shell` and the proposal rejection.
  - `./bash` and `/tmp/bash` stay opaque.
  - `unshare` with a non-shell child (`/usr/bin/sudo -i`) stays privileged and rejected.
  - `unshare -r /bin/bash -c 'rm -rf /'` gives `destructive`, and `sudo bash -c 'rm -rf /etc'` keeps `elevated`.
- **Other policy stages in nested text:** fd-3 redirects (`eval 'echo x >&3'`), `alias` and `shopt expand_aliases`, function definitions, and `BASH_ENV` set inside a nested program or `eval` all hit the same rejections as direct input. Sensitive-path and `env` results match direct input; both are pre-existing stubs.
- **Work budget** (`parse.py:80-90`, `__init__.py:160-163`):
  - `eval`×1600, nested `bash -c 'eval …'`, 600 sibling wrappers, and three 6 KB siblings all end in decision C (`work budget exceeded`) in under 50 ms each.
  - Processing is breadth-first through a deque, so there is no recursion blow-up.
  - Because every walk spends the shared allowance, the number of parses is bounded.
- **Gate evidence:** C4 shows the new tests red before the fix (55 of 875 failed) and green after. The T3 suite is green. T2 confirms the threat model was updated, and its new text in the patch matches the code's behaviour, apart from the `-k` gap above.

<!-- pdca:leaf-complete -->
