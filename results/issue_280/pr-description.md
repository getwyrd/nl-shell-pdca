## Summary
**User impact:** nl-shell checks every command before running it, and some
unusual shell constructs can be misread by that check. With this upgrade, when
the model suggests a command using `coproc`, or one of several newly recognised
tricky test or redirect forms, nl-shell rejects the suggestion instead of relying
on a reading it cannot trust.

This PR upgrades the library that reads shell commands for the safety check
(bashwalker 0.1.5 → 0.2.0, with tree-sitter 0.26.1 → 0.27.0). On our comparison
set of commands, nothing became more permissive.

Reported in [#280](https://github.com/getwyrd/nl-shell/issues/280).

## What to look at
- The upgrade itself is two version numbers. The question for review is whether
  the changes in what gets accepted or rejected are acceptable: see
  **Verdict comparison** below.
- One existing test had to learn that `[ -f x ]` is now reported as running the
  `[` command, while `[[ -f x ]]` is not.
- To try it, install the updated dependencies and run
  `python3 -m pytest tests/test_bashwalker_pin.py tests/test_policy_gate.py`.

## Root cause
The project pinned bashwalker 0.1.5, which lacks the stricter handling of
`coproc`, some `[[ ]]` and redirect forms, and the assignment-role fixes in
0.2.0. 0.2.0 also adds the word-level API (`Word.parts`, `Walk.construct_words`)
that #204 is planned on; this PR does not use it yet.

## Fix
- `pyproject.toml`: pin `bashwalker==0.2.0` and `tree-sitter==0.27.0`.
  `tree-sitter-bash` stays at `0.25.1`.
- `tests/test_policy_gate.py`: count a single-bracket test as one simple command,
  and add two inputs (a command substitution inside `[ … ]`, and `[ … ]` as an
  `if` condition).
- `tests/test_bashwalker_pin.py` (new): each of the three pins must be exact and
  match the installed package, and the tree-sitter pins must match what
  bashwalker requires.
- ADR-0029 notes that this upgrade changed verdicts. The threat model records
  that the pinned bashwalker treats `coproc` and misread `[[ … ]]` and redirect
  forms as untrusted.

No code under `src/` changes.

## Verdict comparison
As ADR-0029 requires, the same source was run with bashwalker 0.1.5 /
tree-sitter 0.26.1 (CPython 3.13) and 0.2.0 / 0.27.0 (CPython 3.14) through
`nl_shell.gate.classify`. The corpus is every string literal in `tests/` plus
each Rule 4 operator × descriptor × target combination after `echo x `, `cat `,
`sudo tee `, `cd /tmp && echo x ` and `eval x; echo `: 9,850 distinct commands.

| Origin | Unchanged | Stricter | Looser |
| --- | ---: | ---: | ---: |
| proposal | 9,834 | 16 | 0 |
| typed | 9,850 | 0 | 0 |

"Unchanged" includes 792 proposal and 808 typed results where only the reason
text changed. There are no looser verdicts.

All 16 stricter verdicts went from accepted `mutating` to rejected `mutating`.
They are test-data strings (flags, URL queries, JSON and TOML snippets) fed
through the gate as commands:

| New rejection reason | Inputs |
| --- | --- |
| Assignment to a name that is not a bash identifier (2) | `--color=auto`, `?mode=ro&immutable=1` |
| Single-bracket test that cannot be split into words (13) | `["network"]`, `["ubuntu-26.04"]`, `["x"]`, `[1]`, `[]`, `[]\n`, `[sudo]`, `[model]\ntimeout_s = 0.5\n`, `[model]\ntimeout_s = 30\n`, `frobnicate = 1\ntarget = "testos-1"\n[future]\nanything = "x"\n`, `teacher_model = "qwen"\n[model]\ntimeout_s = 2.5\n`, the "Test OS 1" target TOML (`tests/test_targets.py:46`), the Ubuntu 26.04 target TOML (`tests/test_targets.py:32`) |
| Word joined to a bracket, and the single-bracket words could not be split (1) | ``missing required table `[sudo]` `` |

## Verification
- **Claim:** the declared versions are the ones the gate runs on, and match
  bashwalker's own requirements.
  - **Checked:** `pyproject.toml:20-22`.
  - **Test:** `tests/test_bashwalker_pin.py:10-34` fails with the old pins
    (`==0.1.5` vs `==0.2.0`) and passes with the new ones.
- **Claim:** every simple command, including `[ … ]` but not `[[ … ]]`, gives
  exactly one invocation.
  - **Checked:** `tests/test_policy_gate.py:248-249` (new inputs) and `:345-347`
    (counting rule).
  - **Test:** `test_rule2_one_invocation_per_simple_command` fails under
    bashwalker 0.2.0 with the old counting rule (`assert 1 == 0`) and passes with
    the new one.
- **Claim:** the upgrade loosens no verdict on the corpus.
  - **Checked:** the comparison above, for both origins.
- **Claim:** the documentation matches the new behaviour.
  - **Checked:** `.oss-scanner/threat_model.md:211-217` and
    `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:60-61`.
- **Full suite:** 1506 passed, 1 skipped.

Fixes #280
