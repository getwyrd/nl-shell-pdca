# Adversarial review — gate-classify-literal-bash-stdin (#292 / #284), iteration 3

**Bottom line: I could not refute the fix.** I re-ran the proof, tried about 50 hostile inputs and removed each guard one at a time. No input got past the gate. I have no NEEDS-HUMAN items. The notes below are for information only.

## Evidence
- **Green re-run.** I ran the tests with the harness `.venv` (bashwalker 0.2.1) against `$PDCA_TARGET`. `tests/test_gate_bash_stdin.py` and `tests/test_gate_bash_command_string.py` gave 114 passed. Under guard mutations, the run that also included `tests/test_policy_gate.py` stayed at 304 passed.
- **Red.** `gate-logs/C4-verify.log` shows 26 of 114 failing once the production hunks are reversed. Those 26 include all six `test_literal_stdin` cases, the SUDO_PROMPT/SUDO_ASKPASS parity cases and both budget-pair cases. The red comes from this bundle's new tests, not from #291's guard edit, and the tests call the public `gate.classify` with `target_id="ubuntu-26.04"` rather than a copy of the logic.
- **Tautology check.** `test_literal_stdin` compares the launcher's result against direct `true` and also pins the expected result literally as `("mutating", False, ("not allowlisted",))`. It cannot pass just because both sides moved together.

## Attempts that failed to break the fix
- **Redirect order and aliasing** (`src/nl_shell/gate/rules.py:298-312`). I tried `<<'EOF' … rm -rf ~ … EOF <<< 'true'`. It gives `mutating`, which is correct: the last feed wins and the here-doc body never runs. The reverse order is opaque and keeps `recursive removal`. `0<&0`, `<&-`, `0<&-`, `1>&0`, `1>/dev/stdin`, `0<>/dev/tty`, `3<<< x` and `1<<< x` all keep `runs code the gate cannot read`. `<< 'EOF'` (with a space) and `0<<< 'true'` are accepted correctly. `0<<'EOF'` is refused by the pinned walker, which is conservative and not something this diff introduced.
- **Script-content gate** (`src/nl_shell/gate/__init__.py:248-283`). None of these got past the text-to-invocation matching:
  - comments (`true # ; true`), backslash-newline and `\r`
  - `$'…\n…'` and command substitutions inside `export` values (`$(cat)`, `` `cat` ``, `$(</dev/stdin)`, `<(cat)`, `${x:=$(cat)}`, `true $(read)`)
  - functions, `case`/`{ }` and tab-separated `export\tPATH=/tmp;env -i true`
  - `export` of `BASH_XTRACEFD`, `SHELLOPTS`, `BASH_ENV`, and `export x='$(cat)'` followed by `${x@P}`

  Every case kept `runs code the gate cannot read`. The walker's findings and the nested policy reasons stayed in the result too.
- **Parity.** `export LD_PRELOAD=…` and `export PATH=/tmp; true` give `session-altering` with no opaque reason, the same as running them directly. The script exits before anything else runs, so this matches the brief's parity requirement and is not a hole.
- **Outer context** (`src/nl_shell/gate/rules.py:729`). With `launcher=True`, any invocation with a literal stdin script can enter the launcher check, but it is only used against `clean_environment` rows. `assess_literal_bash` (`:584`) then requires an exact `literal_stdin` match, so `-c … <<<`, `-s arg <<<`, other interpreters and `sudo` all keep their earlier verdicts. `<<< 'true' &`, `| cat` and `; rm -rf ~` classify correctly as well.

## Test-strength notes (not NEEDS-HUMAN)
- **Guards that no test pins on its own.** When I removed these one at a time, all 304 tests still passed:
  - `src/nl_shell/gate/rules.py:304` (descriptor) and `:311` (last feed)
  - each term of `src/nl_shell/gate/__init__.py:250`
  - the statement count at `:255`
  - the literal-word check at `:267`

  I probed each mutant with the inputs above. Only the `:267` mutant changed a verdict: `L <<< 'export y=$x'` and `L <<< 'export y=${x@E}'` lose the opaque floor and become `session-altering`. Neither expansion runs code or reads fd 0, so I found no exploit. These guards are defence in depth that overlaps with the text match.

  If the maintainers want `:267` pinned, the fix is one line: add `f"{LAUNCHER} <<< 'export y=$x'"` to `test_unproven_stream_is_opaque` (`tests/test_gate_bash_stdin.py:114`). I'm not routing this back to Do: I have no concrete failing input, and this would be a third rebuild for the same kind of redundant-guard finding.
- **Lookup before `/usr/bin`.** The `env -i … true` allowance looks up `env` on bash's default PATH, which checks `/usr/local/{s,}bin` before `/usr/bin`. That is the same assumption #291 makes for `-c`, so it is not new debt from this diff.

## Verdict
I tried to refute the evidence (red/green, production path, tautology), the stream proof (redirect order, aliasing, delimiter forms), the script allowlist (parse-around tricks, substitutions, special variables, prompt expansion) and the budget and outer-rejection behaviour. I could not refute any of them. I have nothing to add to SUMMARY §6.

<!-- pdca:leaf-complete -->
