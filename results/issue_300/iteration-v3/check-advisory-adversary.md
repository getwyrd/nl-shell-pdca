# Adversarial review: issue 300, iteration 3

**Verdict: refuted.** The regression that sent iteration 2 back is still reachable through a here-string.

- NEEDS-HUMAN [impl] — High: `src/nl_shell/gate/parse.py:261` (`text_end`) trusts `r.display` as redirect text, but the grammar can swallow the next argument into a here-string. `published_in_full` (`src/nl_shell/gate/parse.py:278`) then returns True although an argument is missing.
  - **Failing case:** `sh -c '"$@"' <<<$ _ sudo -S true`. The walker publishes the redirect as `<<<$ _`, drops the word `_`, and leaves the tree trusted. The gate takes `sudo` as the discarded slot and `-S` as the command. Bash passes `_` as `$0` and runs `sudo -S true`.
  - **Verdict lost:** with the patch it is `mutating`, not rejected, `not allowlisted` only, in both origins. On the base it is `privileged` and rejected in both origins, with `forbidden stdin option`, `forbidden stdin feed` and the unreadable-code reason.
  - **Other spellings:** `<<<\  _` (escaped space, then a space) and `<<<\<TAB> _` give the same result.
  - **Other routes:** `dash`, the clean launcher `-c` and `xargs sh -c` lose the class and the rejection the same way. `sh -c '"$@"' <<<$ _ rm -r x` falls from `destructive` to `mutating` and loses `recursive removal`. `find . -exec sh -c '"$@"' <<<$ _ rm -r x \;` loses the unreadable-code and removal reasons. The `$0` form is hit too: `sh -c '$0' <<<\  rm true` is `mutating`, while bash runs `rm`.
  - **Checked against bash 5.3.9** with harmless commands: `sh -c '"$@"' <<<$ _ printf '%s|' true` prints `true|`, so the word after `_` is the command. The same holds for `<<<\ ` through `sh` and the clean launcher.
  - **Related:** `>/dev/null$\  _ sudo -S true` also loses `privileged`, the unreadable-code floor and `forbidden stdin option`. It stays rejected only because the redirect target is not literal.
  - **Fix direction:** a redirect should count as covered only when its text is one operator and one bash word. If an unquoted blank, or an escaped one the grammar may skip, is followed by more text inside the redirect, `published_in_full` should be False.
- NEEDS-HUMAN [impl] — `tests/test_gate_runtime_forwarding.py:540` (`SKIPPED`) and `tests/test_gate_runtime_forwarding.py:594` (`test_skipped_text_anywhere_in_the_command`) put the hidden blank only between words or beside a complete redirect, never inside a redirect's published text. All 2035 tests therefore pass with the defect above present. Add `<<<$ _`, `<<<\  _` and `<<<\<TAB> _` before `sudo -S true` and `rm -r x`, in both origins, through `sh`, `dash`, the clean launcher, `find` and `xargs`. Keep `<<< x` and `<<< 'a b'` as proven controls.
- Unwarranted claim: `docs/design/specs/policy-gate/v1.md` §4.1 ("The walk must also show every argument bash passes") and `.oss-scanner/threat_model.md` say the floor and every refusal stay unless the text is exactly the published words and redirects. The case above meets that test and still hides an argument, so the published redirect text is not a safe unit. The wording needs to follow the fix. The C4 and T3 passes in `check-gates.json` do not cover this input.

## Attempted, could not refute

- **Red to green:** reproduced independently. 791 of 2035 tests fail on the base and all pass with the patch. They use the public `gate.classify`. The unproven-argv tests are preservation guards, as the brief says.
- **Forwarded against direct verdicts:** about 100 commands through `sh` and the clean launcher. No class was lower than the direct one. The direct-only rejections missing from the forwarded form concern session state in a short-lived child (`hash -p`, `shopt -s expand_aliases`, `declare -n`) or shell syntax that is not syntax as an argument (`coproc`, `if`, `{`).
- **Changed lookup or launch:** `BASH_CMDS`, `BASH_ALIASES`, `set -k`, `select PATH`, escaped spellings of `PATH`, and loader-variable writes. No lost floor found.
- **`find` and `xargs`:** repeated and mixed replacement options, `--replace=`, `{} +` followed by further actions, and file names or input words reaching `env`, `sh` or `sudo`. No lost floor found.
- **Word positions:** a random comparison of published words with real bash argv. Every mismatch came from a redirect that swallowed text, which is the first finding.

<!-- pdca:leaf-complete -->
