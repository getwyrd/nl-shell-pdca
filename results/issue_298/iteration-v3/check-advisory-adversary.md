# Adversarial review: gate-env-split-string (round 3)

Two findings and one test note. The decoder itself held up.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/uutils_env.py:105` (called with `_tilde` from `src/nl_shell/gate/rules.py:878`): **a tilde word ends the split search, but its value can still be an option or an assignment.**
  - Failing case: `HOME=A=1; env ~ -S 'sudo -S true'` is `mutating`, unrejected and without the unreadable-code reason, in both origins. The direct form `HOME=A=1; env ~ sudo -S true` is `privileged` and rejected with `forbidden stdin option`. `HOME=A=1; env ~ -S 'rm -r x'` is also only `mutating`.
  - Checked on the installed uutils 0.10.0: `HOME=A=1; env ~ -S 'printf [%s]\n split'` prints `[split]`, and `HOME=-i` does the same. `env` does split the string there.
  - The base gives the same verdict, so this is not a regression. The patch does add claims that are false for it: the `expand` docstring ("still cannot be an option or an assignment", `uutils_env.py:90-91`), spec `docs/design/specs/policy-gate/v1.md:326` and `.oss-scanner/threat_model.md:279` (the floor stays for a runtime value where `env` still looks for options). `tests/test_gate_env_split.py:126` pins the lenient result for the plain `~/x` form.
  - Possible fix: keep the floor when a split option follows a tilde word, at least when the input writes `HOME`, and add this case in both origins. The alternative is to state the exception in the spec and the threat model.

- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:884-891`: **when the split text decodes fully but `env` is not "established", the decoded argv is discarded, and its refusals go with it.**
  - `A=1 env -S 'sudo -S true'` is `destructive` and unrejected in both origins. `A=1 env sudo -S true` is `privileged` and rejected (`forbidden stdin option`).
  - `env -S 'PATH=/x SUDO_ASKPASS=/x sudo true'` is `destructive` and unrejected. Its direct form is rejected for `SUDO_ASKPASS`, and so is the same string behind `/usr/bin/env`.
  - `env -S 'PATH=/x sudo ls' <<< x` loses `forbidden stdin feed` in the same way.
  - A harmless prefix or the text `PATH` therefore hides a refusal. The loader case behaves differently: `export LD_PRELOAD=/x; env -S 'sudo -S true'` keeps the floor and also assesses the decoded argv, so it is rejected.
  - The base gives the same verdicts, and the spec does say that the floor stays for such an `env`. The brief sets `destructive` as the floor for unproven syntax or runtime values, and these strings are neither. Decide whether to assess the decoded argv beside the floor here too, or to accept the gap and name it as residual in the threat model. This is tagged for you because the last sign-off said to keep the policy code.

- Minor, no action required: `src/nl_shell/gate/uutils_env.py:16`. Removing `\r` and `\f` from `_BLANKS` leaves the split tests and `tests/test_gate_commands.py` green. The shipped set is correct: the real `env` splits on both. Two more parameters in `test_split_equals_the_argv_it_gives` would pin it.

## Attempted and not refuted

- **Red to green.** Reproduced with the pinned dependencies: 255 pass with the fix, and the same file on the pre-fix base gives 145 failed and 110 passed, which matches the C4 log. The tests call the public `gate.classify`, not a copy of it. I did not re-run the whole suite. For that I rely on `gate-logs/T3-suite.log` (5766 passed, 2 skipped).
- **Split grammar.** 15,000 random strings (quotes, escapes, comments, line breaks, blanks) gave the same argv, or the same refusal, as the installed uutils 0.10.0.
- **Argument pass.** For 8,364 random option, assignment and split mixes that the gate treats as readable, the real `env` never succeeded with a result different from that of the decoded argv.
- **Parity with the direct form.** In 9,804 generated pairs, the lower verdicts I inspected were of two kinds: the `PATH` case above, and `env -S '… sudo' -S true`. The second is correct, because `env` consumes that second `-S` too.
- **Wrappers and options.** Nested `env`, `find`, `xargs` (including `-I`), forwarding scripts, abbreviated options (`--split=`, `--argv=`) and `LD_*` handed to a child `env` gave no wrongly lowered verdict.
- **Test strength.** I tried 28 mutations of the new code. Four survived: the two blank ones above, and two that look equivalent (`not elevated` in `split_string`, and `a`/`f` in `_VALUE_LETTERS`), because another check already keeps the floor.
- **Round 2 requests.** The loader-variable, `LD_LIBRARY_PATH`, stdin-launcher and forwarding-on-stdin cases are all documented and tested, and the mutation that let the forwarding script through is now killed.

<!-- pdca:leaf-complete -->
