# Adversarial review — #292 gate-classify-literal-bash-stdin

How I checked this: I installed the `bashwalker==0.2.1` / tree-sitter pins into a scratch venv in my cwd. I ran the bundle tests on the patched `$PDCA_TARGET` (165 passed) and then sent about 90 hostile inputs through the public `gate.classify`. I also ran 15 single-guard mutants against a scratch copy, using `test_gate_bash_stdin.py`, `test_gate_bash_command_string.py`, `test_policy_gate.py` and `test_gate_commands.py`.

- NEEDS-HUMAN [impl] — The new loader validation for `literal_stdin` has no tests (`src/nl_shell/gate/rules.py:170-185`). I replaced the "exact reviewed system path" check at `rules.py:184-185` with `if False:` and all 961 tests across the four gate test files still passed. The same applies to the field-set, mode/grammar and declarations checks in that block. Nothing exercises them. This load-time check is the only thing that enforces round 5's "every executable has a reviewed absolute path" guarantee for the target row. Concrete failing case: change `targets/ubuntu-26.04/commands.toml:414-415` to `wrapper = ["env", "-i"]` / `leaf = "true"`. The loader accepts it without complaint, which reopens the default-PATH hole that round 5 closed. The behavioural test `test_default_path_does_not_certify_an_env_chain` only covers the row as shipped, not the loader rule. Suggested fix: follow the tamper pattern at `tests/test_gate_commands.py:835-853`. Rewrite the row to a bare `leaf`/`wrapper[0]` (and to a missing or extra field) and assert that `classify("true")` gives `privileged`, `rejected=True`, `could not class`.
- Not a refutation; just a note. Some other mutants survived, but they look equivalent or harmless on the inputs I tried:
  - removing `layer.untrusted` at `rules.py:329` (Rule 1 already raises opaque for untrusted features);
  - removing `len(argv) == 1` at `:335` (`true x` / `: x` with literal args don't read fd 0);
  - removing `len(argv) > 1` at `:338` (a bare `export` only prints);
  - removing the final-feed equality at `:321` (I couldn't build an all-literal fd-0 feed sequence where it differs);
  - removing the descriptor guard at `:313`. This would certify `2<<< 'x' <<< 'true'`, where fd 2 becomes a read-only here-string and none of the allowed statements can use it.

  These guards are defensive, but no test pins them. I'm not flagging them because I found no input that exploits their absence.
- Tried to refute the stream proof in `preserves_script_stdin` (`rules.py:324-348`) and `_literal_stdin` (`:308-321`), and could not. All of these keep the unreadable-code floor:
  - comments, `&`, `|`, `&&`, `!`, `time`, braces and subshells, `case`, `for`, functions;
  - backslash-newline, `\r`, ANSI-C `$'…'`, quoted/escaped/brace/tilde/glob `export` values, `PATH+=`, `export -n`, `export =x`, `export PATH=a;b`;
  - a trailing `;` after the standalone env chain;
  - `/usr/bin/env -i /usr/bin/true` after any other statement;
  - expanding-then-literal feed order (`<<< "$x" <<< 'true'` in both orders);
  - a heredoc delimiter line with surrounding whitespace, an unterminated heredoc, two heredocs on one line, `<<'E'OF`, `<<"E"OF`, `<<'EOF'""`, `<<"E$x"`;
  - `0<&0`, `0<>`, `>/dev/null`, `2>/dev/null`, `2>&1` alongside the feed;
  - `exec`, `command`, `nohup`, `nice`, `time` or a prefix assignment in front of the launcher.

  Hard rejections survive: `export SUDO_ASKPASS=/tmp/x` (nested), `0<&3`, and `sudo` + feed. Things the gate now allows correctly match Bash: `echo x | L <<< 'true'` (the here-string wins), `<<'EOF' <<< 'true'` with `read x` in the heredoc (the last feed wins), `coproc L <<< 'true'` (typed `mutating`; proposal stays rejected), and `<< 'EOF'` with a space (it is fully quoted, so the brief allows it).
- Evidence check (`gate-logs/C4-verify.log`): the red→green result holds up. I re-ran the green leg locally (165/165). The red leg fails 27 tests, all on the production path through public `gate.classify` with `target_id="ubuntu-26.04"`. Those failures include the new file's three positive-feed `test_literal_true` cases for both origins, independent of #291's sibling-test edit. I found no tautology or mocked-away defect. I could not check the brief's "record the effective prerequisite SHA" requirement, because `build-notes.md` is withheld from this lens.
- Housekeeping disclosure: my `pip install -e` of the target left an ignored `src/nl_shell.egg-info/` under `$PDCA_TARGET`. It shows as `!!` in `git status --ignored` and contains no source changes. I did not remove it, per the harness cleanup rule.

Bottom line: I found no input that breaks the fix. The one actionable finding is the untested loader guard (the [impl] item above).

<!-- pdca:leaf-complete -->
