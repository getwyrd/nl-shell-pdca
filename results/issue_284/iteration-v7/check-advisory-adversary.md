# Adversarial review — issue 284 (bounded classification of literal Bash text)

I ran the patched public classifier (`nl_shell.gate.classify`, `target_id="ubuntu-26.04"`, both origins) at `$PDCA_TARGET`. It used the pinned bashwalker 0.2.1, tree-sitter 0.27.0 and tree-sitter-bash 0.25.1 wheels from the local uv cache with Python 3.13, and I compared the results with real `/usr/bin/bash`. I found one concrete refutation.

- NEEDS-HUMAN [impl] — **A clean-start stdin program can make Bash run a command the gate never classified.** The problem is at `src/nl_shell/gate/rules.py:404-411` (the `-s` / no-operand branch of `literal_program`) and `src/nl_shell/gate/__init__.py:254`. The gate takes the walker's literal here-doc or here-string value as the whole program and walks it like a `-c` string. A Bash stdin program is different. Bash reads it from fd 0 incrementally, and every inner command inherits that same fd 0. An inner reader can therefore consume program text, and Bash then parses whatever is left. That remainder can differ from what the walker saw. Concrete failing case (both origins):
  ```
  /usr/bin/env -i /usr/bin/bash --noprofile --norc -s <<'EOF'
  read -rN 1 _
  #rm -rf ~
  EOF
  ```
  The classifier returns non-rejected `mutating`, `('not allowlisted',)`, for both `typed` and `proposal`, because the walker sees line 2 as a comment. Real Bash runs it: `read` eats the `#`, and Bash then executes `rm -rf ~`. I reproduced this harmlessly with `#touch PWNED_comment`, and the file was created. The same happens with `#sudo reboot`: both origins get non-rejected `mutating`, the proposal is not rejected, and the hidden `sudo` runs with the program's own stdin feed. A here-string (`-s <<< 'read -rN 5 _\necho touch X'`) also runs `touch`. On base every one of these inputs gets `destructive` + `runs code the gate cannot read`, so this is a downgrade the patch introduces. Any fd-0 reader works the same way (`read`, `head -c`, `dd`, `cat` with partial consumption). The stdin-provenance rule ("tail input … counts as a feed") only rejects at *elevating* recipients, so it does not cover this. Suggested fix: walk a stdin program only when it is proven that no inner invocation can read the inherited fd 0, meaning every invocation's fd 0 is replaced, per `_stdin` at `rules.py:281`. Otherwise keep decision B. Add a `tests/test_gate_text.py` case shaped like the one above for both origins.

- NEEDS-HUMAN [human] — **The brief's success criterion and the reviewer's adequacy verdict assume a stdin-program body equals the here-doc text.** That is the "Startup and shell state" / "Stdin provenance" framing in brief.md, mirrored in the spec hunk "remaining stdin program input" (patch.diff, `docs/design/specs/policy-gate/v1.md` §4/§5 hunks). The C4 regression set only checks `-s` with bodies that never read stdin (`true`), so the green run says nothing about reader-induced desync. Someone needs to decide whether stdin programs stay in this slice under the stricter "no inherited fd-0 reader" rule, or go back to decision B and move to a follow-on. The [impl] fix above is the minimal path; dropping `-s` is the conservative one.

- **Attempted and could not refute.** Each case below kept decision B or a rejection on the patched tree:
  - Environment re-introduction: `env -i BASH_ENV=… bash`, `BASH_ENV=… env -i`, `env -i -- bash`, `env -i -u X bash`.
  - Unreviewed option placement: `-O extglob` before `-c`, a trailing `-x` positional.
  - Here-doc changes: `<<-` tab stripping (rejected as unparseable `<<-`), `$'…'` bodies, backslash-newline.
  - stdin replacement through `0<&3` / `exec 3<>/dev/tcp` (rejected).
  - Hidden `eval` (`builtin eval`, `command eval`, `eval` after `set -o vi`).
  - Nested `builtin trap`, `command trap`, `trap` EXIT.
  - Rule 4 placement through `cd /dev`, `pushd /dev`, `cd "$d"` after the program, double nesting, and `cd` inside an `eval` body.
  - Walker `max_work=0` at exact exhaustion. It refuses on the first node (`bashwalker/core.py:1560`), so this fails closed.
  - The `-c` path (`rules.py:412-421`) has no equivalent desync, because its body comes from argv, not fd 0.

- **Gate evidence.** `gate-logs/C4-verify.log` shows 68 of 321 red on base and green post-fix through the public classifier, not a re-implementation. `gate-logs/T3-suite.log` shows 2254 passed. I accept both as valid for what they assert. The gap above lies outside what they assert.

<!-- pdca:leaf-complete -->
