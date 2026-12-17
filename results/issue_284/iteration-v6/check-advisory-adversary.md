# Adversarial review — issue 284 (gate-classify-literal-bash-text)

I ran every probe below with the harness venv's pinned bashwalker against the public `nl_shell.gate.classify(..., target_id="ubuntu-26.04")`. I ran each one twice: on the patched `$PDCA_TARGET/src` and on an extracted copy of its `HEAD` base. `P` means `/usr/bin/env -i /usr/bin/bash --noprofile --norc`.

- NEEDS-HUMAN [impl] — **An outer `cd` no longer reaches Rule 4 once the body is walked, so a write into a device that the top level rejects is now accepted.** At `src/nl_shell/gate/rules.py:64`, `Program` carries only `stdin` and `elevated`. Each body gets its own walk at `src/nl_shell/gate/__init__.py:187`. `_unplaced_targets` (`src/nl_shell/gate/parse.py:264`–`:286`) only sees a cwd move made inside the same layer. A clean-start child inherits the cwd, because `env -i` clears the environment but not the working directory.
  - **Failing case:** `cd /dev; P -c 'echo hi > sda'` (and `cd /proc; P -c 'true > sysrq-trigger'`, `cd /dev && …`, `pushd /dev; …`).
    - Base: non-rejected `destructive` with `runs code the gate cannot read`.
    - Patched: non-rejected **`mutating`** with `output redirection: > sda`, for both origins.
    - The top-level equivalent `cd /dev; echo hi > sda` is **rejected** with `target relative to a cwd or ~ the command moves…`.
  - **Why it matters:** this is a lowered verdict plus a lost rejection. The brief's invariant says a body gets "the same applicable policy stages as top-level text… with the actual enclosing… context", and this case contradicts it. `tests/test_gate_text.py` has no test where the enclosing program moves the cwd.
  - **Fix:** carry a "cwd/HOME may have moved" flag on `Program`, taken from the enclosing layer's Rule 4 `moves` computation. Apply it to the nested layer's relative redirects, or keep decision B when it is set.
- **An ordinary `bash -s` from the terminal changed from non-rejected `mutating` to `destructive` with the opaque reason, for both origins** (`src/nl_shell/gate/rules.py:591`–`:592`, `stdin_program`). This is stricter, so it fails closed and is not a refutation. It is still a typed-command verdict change outside the brief's regression table, and no test pins it. Mention it in the PR so it isn't a silent behaviour change.
- **I tried to break the rest of the patch and could not:**
  - **Fail-closed paths stayed conservative:**
    - Startup: ordinary `bash -c`, `env` with extra options, and `BASH_ENV=` inside the body.
    - Reading mode: `shopt -s expand_aliases` or `set -o posix` plus `alias` inside the `-c` body or the `-s` here-string; `: ${POSIXLY_CORRECT:=1}; eval`; `eval` before a `shopt` inside a `for` loop; `enable -n`.
    - Code-later forms: `trap … ERR`, `trap … EXIT`, `source`/`.`, `eval -- …`, `eval "cd /dev"; true > sda`.
  - **Feeds and elevation were enforced:**
    - The §5 feed rule fired through `\eval`, `ev""al`, `exec sudo true` and `true; eval 'sudo true'` with a here-string.
    - An fd-3 here-string relay into the body is already rejected at the outer layer.
    - `sudo P -c 'true'` keeps the proposal rejection (`elevated executable text`).
  - **Other checks:**
    - Non-literal or option-like positionals after `-c` fall back to `_bash_source` → `None` (`rules.py:312`).
    - When a stdin program is untrusted, `_starts_with_invocation` fails closed on trailing `|`, `&`, `<<<` and comments.
    - Budget: bashwalker refuses when `work > max_work` (`bashwalker/core.py:1560`). The remaining allowance cannot go negative, and a zero allowance refuses at the first node.
- **Red→green evidence (C4):** `gate-logs/C4-verify.log` shows 47 of 289 cases red on the base and all green with the fix. The tests call the public `classify` with the real walker; nothing is mocked or reimplemented. I found no tautological assertions. The gap is coverage: the Rule 4 case above is untested, so a green C4 does not prove the invariant "same applicable policy stages with the enclosing context".
- **No `reviewer` verdict was in my inputs.** The only claims I could check are the gate rows in `check-gates.json`. C4, T3 and host-docs are accurate as gate results. T4 contribution is `deferred`, not passed.

<!-- pdca:leaf-complete -->
