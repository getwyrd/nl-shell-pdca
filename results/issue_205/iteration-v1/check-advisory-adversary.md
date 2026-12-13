# Adversarial review — issue 205 / gate-read-command-text

Method: I read `patch.diff`, `brief.md`, `check-gates.json` and `gate-logs/C4-verify.log`. I installed the pinned deps (`bashwalker==0.2.0`) into a scratch venv in my cwd and called public `gate.classify` on the patched `$PDCA_TARGET`. For comparison I ran the same inputs against a `git archive HEAD` copy of the pre-fix base. No classified text was executed by the gate. The only real-bash runs were `echo` controls to check argv semantics.

The C4 red→green evidence holds up. The 30 red failures in the log are real assertion failures from public `classify` through production dispatch, and the fixture is swapped in only at the leaf (`tests/test_gate_text.py:714-730`). The tests do what they claim. The problem is a fail-open path that the tests never reach.

- NEEDS-HUMAN [impl] — **Readable `bash -c` text is lowered from `destructive` to `mutating` whenever an option comes after `-c`.** `targets/ubuntu-26.04/commands.toml:397` declares `-c` as a `required` (value-taking) option. Before this patch that was harmless because every `-c` was treated as opaque code. The patch now treats that "value" as the Bash program (`src/nl_shell/gate/rules.py:454-457`). Then `rules.py:554-556` returns early with "remaining operands and stdin are data", so the real program is never assessed. Real bash takes the first non-option operand as the program: `bash -ce`, `bash -c --`, `bash -c -e`, `bash -c -o errexit` and `bash -c +x` all ran my `echo` control. Concrete failing cases on the patched tree, for both `typed` and `proposal`:
  - `bash -ce 'rm -rf /'` → `mutating, ('not allowlisted',)`. The pre-fix base gave `destructive, OPAQUE`. Direct `rm -rf /` gives `destructive / recursive removal`.
  - `bash -c -- 'rm -rf /'`, `bash -c -e 'rm -rf /'`, `bash -c -o errexit 'rm -rf /'` and `bash -c +x 'rm -rf /'` → `mutating`, no opaque reason.
  - `bash -cx 'sudo -S true'` / `bash -c -- 'sudo -S true'` → `mutating, rejected=False`. Direct `sudo -S true` is `privileged, rejected=True`.

  The gate parses the stray token (`e`, `--`, `-e`, `+x`) as the whole Bash program. This is exactly the "lose an inner rejection or stronger verdict" failure the brief's Goal forbids, and it is worse than the #204 baseline. `bash -ce '…'` is a very common idiom. Fix: treat `-c` as a flag, take the program from the first operand after options end, and keep Decision B if that can't be proven. Add these inputs to `test_readable_rejection` / `test_unreadable_code`.

- NEEDS-HUMAN [impl] — **The test matrix has no `bash -c` variant with a clustered or trailing option, so the red anchors cannot catch the case above.** Every `bash -c` case in `tests/test_gate_text.py:65,68,88-89,110,155,166,171,179` puts `-c` last and the program right after it. The only control that bash itself parses ahead of `-c` is `bash -o errexit -c` (it works because `-o` takes its own value). The reviewer's "full decision procedure / same policy as direct input" claim is therefore supported only for that one argv shape.

- **Spec claim at `docs/design/specs/policy-gate/v1.md:146-148`** ("Reviewed literal Bash text … go through the full decision procedure … The enclosing command retains the highest class, each reason, and every rejection"). The first finding shows this is false for `bash -c<opts>` forms. The same claim is restated in `.oss-scanner/threat_model.md:136-139` ("A rejection or stronger verdict found in literal shell text … survives the enclosing shell"). Both should be corrected along with the code fix (same [impl] item).

- NEEDS-HUMAN [impl] — **`fc` read-only forms are over-classed (raise-only, not a security hole).** `targets/ubuntu-26.04/commands.toml:665-671` combined with `rules.py:443` (`role == "history-text"` → `self.code`) makes `fc -l` → `destructive, OPAQUE`. The base gave `mutating`. `fc -l` only lists history. The brief scopes the "declared `fc` text effect" to re-execution (`-s`/`-e`). Listing shouldn't hit the Decision B floor.

- Things I tried to break and could not:
  - Nested `bash -c "bash -c \"sudo -S true\""` keeps the rejection.
  - Sibling commands joined by `&` or `;` keep the rejection.
  - The final `<` / `0<&3` overrides of a here-string fall back to opaque.
  - `bash foo <<<` stays opaque.
  - `env -S` handles `$`, `${}`, `\q` and unbalanced quotes by returning `None` → B.
  - `env -S '-- sudo -S true'` and `'FOO=1 sudo -S true'` keep the rejection.
  - `let` handles a variable read, `$(…)`, `==`, `<=` and non-numeric subscripts → B.
  - `let '++SUDO_PROMPT'` rejects.
  - Unparseable inner text gives B (and rejects for a proposal).
  - Ordinary nested scripts (for/case/heredoc/arrays/`[[ ]]`) did not hit spurious budget Decision C. The budget is root 4096 + shared 4096 per classification (`src/nl_shell/gate/parse.py:213-231`).

- Housekeeping: importing the patched tree from my scratch venv wrote ignored `__pycache__/` folders under `target/src/nl_shell/` and `target/src/nl_shell/gate/`. `git status` is otherwise unchanged. Per the leaf rules I did not delete them.

<!-- pdca:leaf-complete -->
