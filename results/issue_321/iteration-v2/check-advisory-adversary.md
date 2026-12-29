# Adversarial review: issue 321

Result: the typed rule and its red→green evidence were not refuted. Two points need a human decision. Neither is a defect the builder can fix by iterating.

## Findings

- NEEDS-HUMAN [human] — `pyproject.toml:20`: the pin also loosens verdicts for lines that **do** write, for typed input as well as proposals. The brief's looser input 2 covers proposals only and says "these lines write nothing". Measured with the 0.2.1 and 0.3.0 interpreters on this tree: `echo PROMPT_COMMAND=x >> ~/.bashrc` goes from `rejected=True` to `rejected=False` for **both** origins, and stays `mutating`. `echo PS4=x >f` does the same. `echo PROMPT_COMMAND=x | tee -a .bashrc` goes from rejected to confirmable as a proposal. With 0.3.0 the reasons no longer mention the code variable: they are `output redirection: >> ~/.bashrc` and `not allowlisted`. The first line puts code in the user's startup file. This is milder than a hidden command, because the redirect is still shown and `echo x >> ~/.bashrc` was already confirmable with 0.2.1. The new test at `tests/test_policy_gate.py:584` pins only `echo PS4` and `read PS4` as proposals, so no test added by the patch covers the redirect form. Decide whether this loosening is acceptable, and check that the verdict diff for the PR lists it for typed input too (I cannot see the build notes).
- NEEDS-HUMAN [human] — `src/nl_shell/gate/__init__.py:243`: the finding `expansion in text the parser did not read` also rejects very common typed lines whose command the gate already reads. Examples: `echo "$USER $(date)"`, `git commit -m "$x $(date)"`, `x="$a $(date)"`, and `mv "$f" "${f%.txt} $(date).md"` in a loop. `echo "$USER $(sudo id)"` is already classed `privileged` with `requests elevation`, so the reason for the rule ("neither the class nor the reasons show") does not hold there. The spec states this cost correctly (`docs/design/specs/policy-gate/v1.md:760-763`), but the brief's accepted-cost list does not include it. The finding name alone cannot separate these lines from `echo ${x#$(sudo id)}`, so a narrower rule needs a bashwalker change or a new decision. Accept the cost, or ask for a narrower finding upstream.

## Attempted to refute, could not

- **Red→green evidence.** `gate-logs/C4-verify.log` shows 50 of 3030 failing without the fix. The failures are the pin test and typed cases that go through the public `classify`, not a copy of the gate. I re-ran `tests/test_policy_gate.py` and `tests/test_bashwalker_pin.py` on the patched tree with 0.3.0: 686 passed. I did not re-run the red leg or the whole suite; for those I rely on the logs.
- **The proposal half.** It is green in the C4 red leg, as the brief says. Run with 0.2.1, 49 proposal cases in those two files fail, so these tests can fail.
- **Hidden `sudo` in typed input.** I combined about 45 prefixes (reserved words, assignments, descriptors, here-strings) with 4 inner prefixes and 8 suffixes. 108 results were confirmable with no word about elevation. By reading them, all are either input bash would refuse as a syntax error or the command word `!sudo`, which is not `sudo`. I did not run each one through bash.
- **The other new findings.** In the forms I tried, the three findings left confirmable still show and class the real command.
- **Spec §5 costs and ways out** (`docs/design/specs/policy-gate/v1.md:755-787`). The forms I probed with the classifier matched the text, including the round 1 corrections. Real bash 5.3.9 ran the hidden command for `${x#$(…)}` and `<<<$ …`, matched the backslash form literally, and left a `<<\E` body unexpanded.
- **The removed residual gap** (`.oss-scanner/threat_model.md:459`). `<<<$  sudo true` with two blanks, or with a tab, is now rejected for both origins, so removing it is correct.
- **Pins.** bashwalker 0.3.0 requires `tree-sitter==0.27.0` and `tree-sitter-bash==0.25.1`, equal to `pyproject.toml:21-22`.

<!-- pdca:leaf-complete -->
