# Advisory security review — issue 289 (bashwalker 0.2.1)

**Attacker-reachable inputs this diff touches:** the model's proposal text (threat model, "Where untrusted input enters" item 5). The `pyproject.toml:20` bump replaces the walker that parses every proposal and every typed line in `nl_shell.gate`. Typed input is trusted, but its class still has to be right. The other hunks are tests, the ADR and threat-model prose (`tests/test_policy_gate.py:335-368,417-430`, `tests/test_bashwalker_pin.py:34`, `docs/design/adr/0029-…:61-62`, `.oss-scanner/threat_model.md:234`). They touch no input.

## Method
I installed bashwalker 0.2.0 with `--no-deps` into this scratch directory, next to the instance venv's 0.2.1. The tree-sitter pins are the same for both. I ran `nl_shell.gate.classify` from the patched `src/`, with `origin` set to `proposal` and to `typed`, over a 163-input corpus aimed at what 0.2.1 changes:
- backslash-newline split inside every command word (`s\⏎udo id`, `e\⏎val id`, …);
- `\\\⏎` and `\\⏎` parity cases;
- continuations inside comments, `'…'`, `"…"`, `$'…'` and quoted or unquoted here-doc bodies;
- `>\⏎&3`, `3\⏎>f`, `${x:=…}`, `for`/`select`/`case`/`[[ ]]`/`a=(…)` words;
- nested backticks;
- the #212 and #213 inputs.

Each was put after the five Rule 4 prefixes. That gives 326 verdicts. Then I checked each disputed reading against real bash.

## Findings
- **No finding: the bump loosens no verdict that bash disagrees with.** 67 of 326 verdicts changed:
  - **61 stricter.** Example: typed `s\⏎udo id` (also `e\⏎val id`, `s\⏎ource id`, `echo x ; s\⏎udo id`) went from `mutating` under 0.2.0 to `privileged` under 0.2.1. Under 0.2.0 that was a privileged step classed lower (High on the scale). The bump fixes it.
  - **6 looser, one pattern:** `echo x \\\⏎sudo id` and the same after the `cat `, `cd /tmp && echo x ` and `eval x; echo ` prefixes. These went from `privileged` to `mutating`, or to `destructive` behind `eval`. Bash runs no `sudo` here: `printf 'sudo(){ echo RAN-SUDO; }\necho x \\\\\\\nsudo id\n' | bash` prints `x \sudo id`. `\\` is a literal backslash and the `\⏎` joins `sudo` into echo's argument. So 0.2.0 misread these lines and 0.2.1 reads them right. Every input containing a backslash-newline is still marked `unparseable: backslash-newline`, so proposals are still rejected and threat-model property (1) (`.oss-scanner/threat_model.md:208-210`) still holds. I could not see build notes; the human should check that the PR's verdict diff lists this loosening.
- **No finding:** #212 (`PATH=/tmp/evil $(true)`, `LD_PRELOAD=/tmp/x.so $empty`) gives `privileged` under both versions. The three #213 backtick inputs give the same verdict under both versions. Typed `` echo `echo \`sudo id\`` `` and the here-doc `` `sudo id >&3` `` stay `mutating`. That is #213's existing gap, not made worse by this diff, and the brief puts it out of scope.
- **No finding:** `.oss-scanner/threat_model.md:234` drops the version name. That matches the brief (#280 review), and the sentence is still true under 0.2.1. The rest of property (1) (`:208-212`) still describes 0.2.1: backslash-newline outside single quotes still makes the tree untrusted.
- **Low (test strength, test-only oracle; informational, not raised as NEEDS-HUMAN).** `tests/test_policy_gate.py:335-368` (`_literal_continuation` / `_tree_counts`). The iteration-1 cases are fixed: the comment, `<<'E'` and `<<\E` contexts now match bash and the walker, and I confirmed that `$'…'` keeps `\⏎` in bash, as the oracle assumes. One remaining mismatch: `cat <<E""⏎x\⏎E⏎echo y`. Bash runs 2 commands (`cat`, `echo`); the oracle and 0.2.1 both count 1. Tree-sitter fails to parse the partly quoted delimiter, so the oracle shares the walker's blind spot. There is no security effect: the gate marks the tree untrusted ("here-doc delimiter is not a plain or fully quoted word"), so a proposal is rejected. The typed `cat <<E""⏎x\⏎E⏎sudo id` is `mutating` under both 0.2.0 and 0.2.1, a gap this diff did not create. Unquoted `cat <<E⏎x\⏎E⏎echo y` is the other way round: the oracle gives 1, as bash does, and the walker gives 2. The extra invocation is conservative. Neither case is in the corpus, and T3 is green (2118 passed).
- **Suggestion, not a finding:** no gate vector locks in the stricter 0.2.1 readings (for example typed `s\⏎udo id` → `privileged`). The only guard is the version pin, so a later bump that brings back the 0.2.0 reading would show up only in that bump's verdict diff. The brief limits test changes to raising existing expectations, so adding vectors is a scope call for the human. I raise no NEEDS-HUMAN bullet for it.

I checked the input listed above (model proposals through the bumped walker) against redirect/fd-3 reachability, privileged-step classification, continuation splitting of command words, here-doc and backtick contexts, and the #212/#213 inputs. No verdict loosened without a reason that bash confirms, and no NEEDS-HUMAN item is raised.

<!-- pdca:leaf-complete -->
