# Adversarial review: issue 280 / bashwalker-0.2.0 (iteration 3)

**Result: I tried to refute the fix and could not.** I found no NEEDS-HUMAN item in this diff. The notes below are what I attacked and what happened.

## Evidence (red→green)

- **Re-ran the bundle tests in the instance venv:** `tests/test_bashwalker_pin.py`, `tests/test_policy_gate.py`. They ran against `target/src` (confirmed through `nl_shell.__file__`), not an installed copy. Result: 181 passed, the same as the green leg of `gate-logs/C4-verify.log`. The installed metadata matches what the test asserts: bashwalker 0.2.0, tree-sitter 0.27.0, tree-sitter-bash 0.25.1. `requires("bashwalker")` returns `['tree-sitter==0.27.0', 'tree-sitter-bash==0.25.1', 'pytest>=8; extra == "dev"']`.
- **Red leg (C4 log):** the failure is the real one, `'==0.1.5' == '==0.2.0'` at `tests/test_bashwalker_pin.py:31`. The test reads the real `pyproject.toml` (`pyproject.toml:20-22`) and real package metadata, so there is no copy of production code in the test and nothing is mocked away. Assertions (2) and (3) (`tests/test_bashwalker_pin.py:32-34`) never fail on their own in the red leg, because (1) fails first. That is fine: neither of them can pass for the wrong reason.
- **`_tree_counts` change (`tests/test_policy_gate.py:345-347`):** I checked whether this independent oracle hides a mismatch with production. I compared it with `shell_layer(...).invocations` on 28 extra inputs that are not in the corpus. They include:
  - `[ ]`, an unterminated `[ -f x`, and `[ -f x ] ]` (ERROR tree)
  - `[` inside `while`, `case`, a function body, `$( … )` and backticks, with `!`, pipes and `&`
  - `x=$([ a = b ]) [ c ]`, `[[ … ]] || [ … ]`, `\[ -f x ]`, `"[" -f x ]`, `coproc [ x ]`, `time [ x ]`
  - `[ $(( 1 + $(rm x) )) -eq 1 ]`

  All 28 agree. I could not find an input where counting a `test_command` whose first child is `[` disagrees with the walker. The two inputs added to `KIND_COVERAGE` (`tests/test_policy_gate.py:248-249`) also agree, and they now cover the gap iteration 1 raised.
- **T3 count:** `gate-logs/T3-suite.log` shows 1506 passed, 1 skipped. This is consistent with the brief's figures: 1504 passed, 1 skipped and 1 failed at Plan. Add the 1 fixed Rule 2 test and the 1 new pin test, and you get 1506 passed. No other expectation was changed: the diff touches only `_tree_counts` and `KIND_COVERAGE` in `tests/test_policy_gate.py`.

## Fix / conformance

- `tests/test_bashwalker_pin.py:6-7` imports `packaging`, which neither `pyproject.toml` `dependencies` nor the `dev` extra (`pyproject.toml:25-28`) declares. It is present only because pytest itself depends on it, so any environment that can run the suite has it. Small hygiene point, not a refutation, and not escalated.
- `tests/test_bashwalker_pin.py:21`: `pin()` requires exactly one match. If a future bashwalker also lists tree-sitter under an extra (`tree-sitter>=…; extra == "x"`), the test fails with a false red. That would be a loud failure, not a silent pass, so it is acceptable for a pin guard. Not escalated.
- The threat model edit (`.oss-scanner/threat_model.md:211-212`) now names no version ("The pinned bashwalker also treats …"), so the round-2 finding is fixed. The ADR sentence (`docs/design/adr/0029-bashwalker-for-the-gates-walk.md:60-61`) is the one sentence the brief allows.

## Verdict claims

- I can't see `build-notes.md`, and the 0.1.5 wheel isn't available here, so I could not check the brief's verdict-diff requirement myself: the counts and the list of looser verdicts. No gate in `check-gates.json` covers it either. That review falls to the human at sign-off as part of Validation, as the brief already plans. It is not a defect in this diff, so I have not raised it as a NEEDS-HUMAN item.

**Attempted:** the red→green evidence, the production path versus a parallel oracle, edge cases for single-bracket counting, the pin test's parsing, and the round-2 threat-model regression. **I could not refute any of them.**
<!-- pdca:leaf-complete -->
