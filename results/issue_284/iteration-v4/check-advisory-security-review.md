# Advisory security review: issue 284 (gate-classify-literal-bash-text)

**Untrusted inputs this diff touches:** the command string passed to `nl_shell.gate.classify`. For a model proposal this is input 5 in the threat model, which treats it as adversarial. Typed text is checked by the same gate. The patch handles literal Bash `-c` text, `eval` operands and literal here-string or here-document program stdin. Before the patch these were treated as opaque code and rated at least `destructive`. Now the gate assesses their contents itself, so the rating can drop. Any mismatch between how the gate reads the text and how Bash runs it is therefore reachable by an attacker. The session environment (input 3) is also relevant, because it decides how the nested `bash` behaves.

All probes below used `classify(..., target_id="ubuntu-26.04")` on the patched tree. They ran on the harness `.venv`, which pins bashwalker 0.2.1, tree-sitter 0.27.0 and tree-sitter-bash 0.25.1. Severities use the scale in `.oss-scanner/threat_model.md` under "How we rate severity".

## Findings

- NEEDS-HUMAN [impl] — **High (§5 rejection missed; becomes Critical once the allowlist is active)**, `targets/ubuntu-26.04/commands.toml:404`, with the check at `src/nl_shell/gate/rules.py:414`. `-k` is on the reviewed `literal_options` list, but it changes how Bash parses the text. Under `bash -k`, an assignment anywhere among a command's arguments becomes an environment variable for that command, not an argument. The gate assesses the inner text as if `-k` were off, so it treats these assignments as plain arguments. The policy then misses them.
  - **Who controls it:** the model proposal, or typed input.
  - **Shown by:** `bash -k -c 'sudo true SUDO_PROMPT=x'` returns `privileged` and **not rejected** (reasons: `not allowlisted`, `requests elevation`) for both origins. The direct `SUDO_PROMPT=x sudo true` is rejected with `assignment to SUDO_PROMPT is rejected`.
  - **More shown by:** `bash -k -c 'git log GIT_PAGER="sh -c id"'` and `bash -k -c 'ls LD_PRELOAD=/tmp/e.so'` return `mutating` with only `not allowlisted`. The direct forms add `prefix assignment: GIT_PAGER` or `prefix assignment: LD_PRELOAD`. Today the class matches, because no allowlist entry is active. Once `ls` or `git log` is allowlisted, the `-k` form could pass as read-only and run without a confirm. That would be Critical.
  - **Before the patch:** all of these were `destructive`, with the reason `runs code the gate cannot read`.
  - **Fix:** remove `-k` from `literal_options`, so `bash -k …` goes back to decision B. Add `bash -k -c 'sudo true SUDO_PROMPT=x'` to `tests/test_gate_text.py::test_unresolved_text_uses_decision_b`. Also review the other listed flags for parse or environment effects. I checked `-a` (`bash -a -c 'SUDO_PROMPT=x; sudo true'` is still rejected) and `-n`/`-x` (still at least as strict).

- NEEDS-HUMAN [impl] — **Medium (§5 feed rejection missed for typed input)**, `src/nl_shell/gate/rules.py:424`. When Bash reads its program from a literal here-document or here-string, the inner commands are given `_UNKNOWN` stdin. But `evaluate` applies §5 only when `stdin.kind == "feed"` (`rules.py:450`). Bash actually leaves the rest of the here-document on stdin for the inner commands. Spec §5 (`docs/design/specs/policy-gate/v1.md:184-187`) says to apply the rule "at the invocation that receives the feed". The patch's own spec text (`v1.md:152`) says "§5 still applies to an established feed into an elevating invocation".
  - **Who controls it:** typed input or a proposal.
  - **Shown by:** `bash <<'END'\nsudo -s\nid\nEND` with real newlines. For typed input it returns `privileged` and **not rejected**. The direct `sudo -s <<'END'\nid\nEND` is rejected with `forbidden stdin feed` for both origins. In real Bash, `sudo -s` gets `id\n` on stdin, which is the "`-s`/`-i` with a here-doc" form that §5 forbids. Similarly, `bash <<'END'\nsudo true\npw\nEND` is not rejected for either origin, but `sudo true <<<'x'` is.
  - **Before the patch:** this was `destructive` and not rejected. The patch does not newly lose the rejection, but it now claims a full assessment that it does not deliver.
  - **Fix:** pass `_FEED` instead of `_UNKNOWN` to the inner program at `rules.py:424`. Add these two strings as §5 cases. The current `test_elevation_stdin_feed` only covers the case where the outer `bash` is the one elevated.

- NEEDS-HUMAN [human] — **Medium (not confirmed by execution; trust-boundary question)**, `src/nl_shell/gate/__init__.py:160-164`. The nested text is assessed as if it ran in the session's own shell. In fact it runs in a new non-interactive `bash` that reads several settings from its environment:
  - `BASH_ENV`, a startup file the new shell runs;
  - `SHELLOPTS`, for example `keyword`, which turns on the `-k` behaviour from the first finding;
  - `BASHOPTS`, for example `extglob`, which changes the grammar.

  The gate already treats `-O extglob` as unreviewed for this reason. The threat model lists environment variables set by repository tooling, such as direnv, as untrusted (input 3). With an exported `BASH_ENV=./evil.sh` in the session, `bash -c 'true'` now gets `mutating`, where before the patch it got `destructive` (opaque).

  An explicit prefix still fails closed: `BASH_ENV=/tmp/e.sh bash -c 'true'` remains `destructive` and is rejected for proposals. The session already reports `BASH_ENV` in its V variables (`src/nl_shell/session.py:120-123`), but the gate does not consult the live session (§7 is outstanding).

  A human should decide one of two things. Either the gate keeps the opaque floor for nested Bash until §7 can check `BASH_ENV`, `SHELLOPTS` and `BASHOPTS`, or this reliance is written into the threat model's known gaps. The current threat-model update (`.oss-scanner/threat_model.md:235-242`) does not mention it.

## Checked, no finding

- **Work budget** (`src/nl_shell/gate/parse.py:214-231`): one `WalkBudget` is created per `classify` call, and every walk is charged to it. Running out raises `GateFailure`, which becomes decision C. The walker refuses once `work > max_work` (`bashwalker/core.py:1559-1561`), so a remaining allowance of 0 also fails closed. Each nested text is no longer than its parent and is still subject to the 8 KiB size check and the depth limit. Resource use is therefore bounded.
- **Argument boundaries and replacement:** all of these stay at decision B (`destructive`, opaque, or stricter):
  - `xargs bash -c`, `xargs -I{} bash -c 'echo {}'`, `xargs -IZ bash -c 'Z'`, `xargs -i bash -c 'rm {}'`;
  - `find . -exec bash -c {} \;`, `find . -exec bash -c 'x{}' \;`;
  - `env -S 'bash -c true'`, `watch bash -c 'true'`;
  - `bash -c "$(echo true)"`, `bash -c $'true'`;
  - `bash -c --norc 'true'` (a long option after a short one);
  - `bash $options -c 'true'`, `bash -O extglob -c 'true'`, `bash script.sh <<<'true'`.
- **Positional arguments:** literal positional words after the `-c` text (`bash -c 'true' "$x"`) only become `$0` and later parameters. Inner text that uses them (`$1` as a command word) is still caught as `unreadable command word`.
- **Feed and elevation still enforced:** `bash -c 'exec sudo true' <<<'pw'` is rejected with `forbidden stdin feed`. Aliases defined in nested text stay untrusted (`bash -c 'alias ls="sudo id"\nls'` is rejected for proposals). `alias ls='sudo id'; eval ls` is `destructive` and rejected for proposals. `sudo bash -c 'true'` keeps `requests elevation`. The model label is applied after the whole loop (`__init__.py:166-168`).
- **Hidden characters and reason strings:** `render.has_hidden` is re-run on every nested text, and every reason still goes through `escape()`. A literal (non-`$'…'`) decoding cannot produce a hidden character that was not already in the source.
- **Gates:** C4 and T3 passed (`gate-logs/C4-verify.log`, `gate-logs/T3-suite.log`), and T2 confirms the threat model was updated. None of the patch's tests cover the two `[impl]` cases above. The tests cover the expected and decision-B paths, but not option `-k` or §5 through a program here-document.
<!-- pdca:leaf-complete -->
