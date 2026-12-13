# Adversarial review: issue 289 / bashwalker-0.2.1 (iteration 3)

**Verdict: I could not refute the fix.** The pin bump is correct, and the red→green proof holds on the production path. The new Rule 2 oracle matched bash on every input I tried that tree-sitter-bash parses correctly. The one disagreement I found depends on a tree-sitter misparse. It is recorded below, but it does not block.

## What I re-ran (instance venv, bashwalker 0.2.1, tree-sitter-bash 0.25.1)

- `tests/test_bashwalker_pin.py` and `tests/test_policy_gate.py` on the patched target: **191 passed**. This matches the green leg in `gate-logs/C4-verify.log`.
- The C4 red leg (`gate-logs/C4-verify.log`) fails at `tests/test_bashwalker_pin.py:31` with `'==0.2.0' == '==0.2.1'`. That is the real pyproject→installed-metadata check, not a re-implementation of it, so the red is genuine. The `==0.2.1` line at `:34` is never reached on the red leg because `:31` fails first. The brief predicts this.
- Rule 2 red on main: I swapped in the old oracle (parse the text as written). On `"echo hi >\\\n&3"` it returns 2 and the walker returns 1, which is the brief's failure. With the patch, `tests/test_policy_gate.py:371-372` returns 1. The test checks the oracle against the production `shell_layer`, not against a copy.

## Refutation attempts

- **Tried and failed to break the oracle, `tests/test_policy_gate.py:335-367`.** For each input below I compared the oracle count, the walker count and real `bash -c` behaviour (with `echo PWN` standing in for the payload). Oracle and bash agree on all of them:
  - `echo "a\⏎b"`;
  - `` echo `echo a\⏎b` ``;
  - `echo a\⏎\⏎b` (two joins in a row);
  - `echo ${x:-a\⏎b}`;
  - `echo $(# c \⏎echo y)`;
  - `echo $'a\⏎b'; echo z` (bash keeps the backslash-newline, the oracle treats it as literal);
  - `cat <<-'E'` with a tab-indented `x\⏎`;
  - `case x in a\⏎) …`;
  - the even/odd backslash-parity cases.

  I also checked the scan loop for bugs that would skip or double-count a run. After a join, `offset = match.start()` always restarts the search at the start of a backslash run. After a skip, the search restarts past the newline. So a search never starts in the middle of a run.
- **Here-doc delimiter pairing, `tests/test_policy_gate.py:341-345`.** `_literal_continuation` takes the *first* `heredoc_start` among the body's parent's children. My suspicion was that a line with several here-docs (`cat <<'A' <<B`, `cat <<A 2<<'B'`) would get the quoting from the wrong delimiter. Not exploitable in practice: tree-sitter-bash 0.25.1 never attaches the second here-doc as a `heredoc_body` at all. It parses `<<B` as `ERROR`/`file_redirect` (I dumped the trees), so the oracle and the walker see the same wrong tree. Both overcount compared with bash (3 vs 1, and 3 vs 2). Overcounting is the fail-safe direction, and none of these inputs is in the corpus.
- **Informational, not blocking: the new oracle splits from the walker on a tree-sitter misparse, `tests/test_policy_gate.py:341-345`.** Input: `"cat <<A; cat <<'B'\na\nA\nx\\\nB\necho y"`. tree-sitter-bash reads `A;` as the delimiter and treats everything up to `B` as one unquoted body. So the oracle joins `x\⏎B`, which bash keeps literal because `'B'` is quoted.
  - The new oracle returns **1**. The walker returns **2** (`cat`, `echo`). The old oracle also returned 2. Bash runs **3** (`cat`, `cat`, `echo PWN`).
  - If this string ever enters the corpus, `test_rule2_one_invocation_per_simple_command` will fail: oracle 1 against walker 2.
  - The walker's undercount compared with bash comes from tree-sitter and predates this diff. It is also caught downstream: with `sudo id` as the second command, `classify` gives `privileged`, rejected, under both origins.
  - The oracle can't do better than the tree it parses, so this is not worth a rebuild. It is a limit worth knowing about. The walker's miss should go to getwyrd/bashwalker or tree-sitter-bash, not into this PR.
- **Evidence scope.** C4 covers only the pin (`pyproject.toml`). The Rule 2 oracle changes and the three new test functions (`tests/test_policy_gate.py:421-450`) live in `tests/` and are not falsified by C4. The Rule 2 change was shown red on main (by the brief and by my re-run above), so this is not a gap in the fix. It does mean the gate log alone does not prove the oracle change.
- NEEDS-HUMAN [human] — `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:61-62` now says "Moving to bashwalker 0.2.1 also changed verdicts, as listed in the PR for #289". The brief (Scope) requires this sentence to say the verdicts did *not* change if the 0.2.0→0.2.1 verdict diff is empty. I can't see build-notes, and 0.2.0 isn't installed here, so I could not check that the corpus diff really shows changed verdicts. Before sign-off, confirm the build-notes verdict diff is non-empty and that every looser verdict is listed with its reason. If the diff is empty, this sentence is false.
- **Threat model, `.oss-scanner/threat_model.md:234-235`.** The version name is gone, as #280's review asked. No other bashwalker version string is left in the file; the only remaining mention is at `:212`, and it names no version. T2 passes. No finding.

Attempted to refute: the C4 red→green (the real metadata path), the Rule 2 red on main, oracle fidelity to bash across quoting, here-doc, comment, substitution and parity contexts, the scan-loop offsets, and here-doc delimiter pairing. I could not refute any of them. The only divergence I found comes from tree-sitter-bash and predates this diff.

<!-- pdca:leaf-complete -->
