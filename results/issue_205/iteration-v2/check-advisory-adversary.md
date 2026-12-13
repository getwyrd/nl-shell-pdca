# Adversarial review — issue 205 / gate-read-command-text (iteration 2)

**Evidence.** I re-ran `tests/test_gate_text.py` against the patched target in a scratch venv with bashwalker 0.2.0: 85 tests passed. `gate-logs/C4-verify.log` shows the red leg with 57 of 872 failing. The new tests go through public `gate.classify`. Only the leaf rows are substituted. The nested verdict, the grammar and the dispatcher are not mocked. I found no tautology. Both carry-forward defects are fixed on this tree:
- Elevated parity holds: `sudo bash -c zsh` and `sudo bash -c 'tar -x f'` now reject, the same as `sudo zsh` and `sudo tar -x f`.
- The `-c` program is now taken from the operands. `bash -c -e`, `bash -c +x`, `bash -c --` and `bash -ce` all assess the real program.
- `fc -l` is back to `mutating`.

I compared base and patched trees side by side on about 90 commands. Three confirmed regressions remain. All three come from the same gap: once the program text is readable, the patch treats the child `bash` as if it were the user's session. But a child bash also runs code from its startup environment and runs trap handlers at its own exit.

- NEEDS-HUMAN [impl] — **An elevated proposal loses its rejection when the nested text sets a trap: `sudo bash -c 'trap "rm -rf /" EXIT'`.** The base gave `privileged/REJ`, with "runs code the gate cannot read". The patch gives `privileged` with `rejected=False` (proposal origin). `src/nl_shell/gate/rules.py:393-400` (`bash_text`) merges the nested verdict and drops the OPAQUE floor. The nested `trap` row is only `session-altering`/"session builtin", because direct `trap` is classed as stored code (#206). In a child `bash -c`, though, the EXIT/ERR handler is not stored for later: it runs as root before the command returns. The unelevated `bash -c 'trap "rm -rf /" EXIT'` also drops from `destructive` (OPAQUE) to `session-altering`. This breaks the brief's invariant: "neither nested composition … lower[s] an existing decision". Fix: when the text sets a `trap` handler (anything except `trap -p`/`-l`/`-`), keep `code()` (the OPAQUE floor plus the elevated-proposal rejection). Add a `sudo bash -c 'trap … EXIT'` parity case to the test matrix.
- NEEDS-HUMAN [impl] — **A `BASH_ENV`/`PS4` set for the child brings the destructive floor down to `session-altering` or `mutating`.** Typed origin, base → patched:
  - `BASH_ENV=./x bash -c 'ls'`: `destructive` → `session-altering`
  - `env BASH_ENV=./x bash -c ls`: `destructive` → `mutating`
  - `env -S 'BASH_ENV=./x bash -c ls'`: `destructive` → `mutating`
  - `SHELLOPTS=xtrace PS4='$(id)' bash -c ls` and `env SHELLOPTS=xtrace 'PS4=$(id)' bash -c ls`: `destructive` → `session-altering` / `mutating`

  A non-interactive `bash -c` sources `$BASH_ENV` (unread file code) and expands `PS4` under xtrace. So these commands run code the gate cannot read. Compare `BASH_ENV=./x bash -s <<< ls`, which stays `destructive`.
  - Cause: `src/nl_shell/gate/rules.py:418-425` (`bash_shell`, operand-text branch) never looks at the prefix/`env` assignments for the child, and `targets/ubuntu-26.04/commands.toml:403` only declares `--rcfile/--init-file/-l/-i` as `file-code`.
  - Spec conflict: this contradicts the patch's own new text, "File … code inputs retain the unreadable-code floor" (`.oss-scanner/threat_model.md`, added bullet) and "File and pipe code inputs … raise the result to at least `destructive`" (`docs/design/specs/policy-gate/v1.md`, §4.1 addition).
  - Scope: proposal origin still rejects through the existing "variable bash runs as code" reason, so this lowers the class, not the rejection.
  - Fix: when a bash-runner variable (`BASH_ENV`, `ENV`, `PS4`, `SHELLOPTS`, `BASHOPTS`, …) is assigned for the readable bash child, keep `code()`.
- NEEDS-HUMAN [human] — **Scope of "same policy as direct input" for a child process.** The two findings above show where literal parity with direct input is the wrong standard. Trap handlers and startup-environment code are deferred in the session but run immediately in a child `bash -c`. The brief scopes stored code to #206. A human should decide whether this slice owns trap/startup-env effects of a child shell, or whether they should stay Decision B here until #206 lands. The base was conservative on all of them, so deferring would mean accepting a regression in this PR.
- Attempted and could not refute:
  - Options before and after `-c` (`-ce`, `-c --`, `-c +x`, `+O`, `-O extglob`, `-o posix`, `-c -O …`).
  - `bash -c ls -- 'rm -rf /'`: correct, since those operands are `$0`/`$1` data.
  - Literal versus piped stdin, including `bash -c 'bash' <<< …` and `bash - <<< …`.
  - `"$@"`/`$0` command positions (now `privileged/REJ`).
  - Unknown expansions inside single quotes (`eval "ls '$x'"` stays OPAQUE through the count check in `src/nl_shell/gate/text.py:38`).
  - `enable -f`, `hash -p`, `alias`, `PROMPT_COMMAND` and `printf -v 'a[$(id)]'` in nested text (all still reject).
  - `find -exec bash -c`.
  - `fc -s`/`-ls`/`-e`.
  - `let 'LD_PRELOAD=1'`.

<!-- pdca:leaf-complete -->
