## Summary
**User impact:** A command you type can hide another command inside backticks, such as a `sudo` call, and nl-shell treats it as something you can approve with a plain `y`, without saying what is hidden. The shipped CLI does not run commands yet, so today this is a wrong safety verdict, not an unwanted execution.

This PR refuses typed input that uses either of two such forms, as model suggestions with them are already refused:

- backticks nested inside other backticks;
- backticks in the body of a here-document whose delimiter is not quoted.

Reported in [#213](https://github.com/getwyrd/nl-shell/issues/213). The report tested model suggestions, which #245 has since fixed. Refusing **typed** input too is an extension of that report, and a change to the gate's rules.

## What to look at
The rule itself is small, in `src/nl_shell/gate/__init__.py`. The rest is documentation and tests.

To try it, classify this typed text (it is only classified, never run):

```python
classify("echo `echo \\`sudo id\\``", origin="typed", target_id="ubuntu-26.04")
```

Before the change it is not rejected. After it, it is rejected and the reason names the nested backticks.

**The cost to weigh:** some harmless input is now refused with no way to confirm it, for example escaped backticks in Markdown written through `cat <<E`. Writing `$(…)` instead works where the backticks were meant to run a command. Quoting the whole delimiter (`'E'` or `"E"`) works where nothing in the body should be expanded. Neither helps a body that needs both variable expansion and a literal backtick.

This change sits on top of the fix for #212 and edits text next to it, so that one should land first.

## Root cause
The parser (bashwalker) already reports both forms as input it cannot vouch for. The gate rejected such input for model proposals, but for typed input only raised it to at least `mutating`.

## Fix
- Typed input is now rejected when the parser reports one of exactly those two findings. No other finding rejects typed input by itself.
- The rule applies to the typed line and to scripts the gate assesses in full through the clean Bash launcher (`-c` or literal stdin). Text the gate does not read, such as a plain `bash -c '…'`, is unaffected.
- Classes and reason texts are unchanged. The gate does not read the text between the backticks, so harmless or already visible commands are rejected too. This includes delimiters such as `<<\E` and a backtick inside `$(…)` in a here-document body.
- The policy-gate v1 spec (§1 and §5), the threat model and the architecture notes are updated. The change only makes verdicts stricter, so it stays in v1.

## Verification
- **Claim:** both forms are rejected for typed input and proposals, with the class unchanged and a reason naming the form.
  - **Checked:** `src/nl_shell/gate/__init__.py:72-80` (the two findings) and `:238-244` (the typed branch).
  - **Test:** `tests/test_policy_gate.py:342-381` and `:434-441`, `test_backtick_findings_are_rejected`.
- **Claim:** single-level backticks, `$(…)`, quoted text and other unparseable input keep their verdict.
  - **Test:** `tests/test_policy_gate.py:382-432` and `:444-451`, `test_other_backticks_and_findings_are_unchanged`.
- **Claim:** a command the gate can already read keeps its reasons.
  - **Test:** `tests/test_policy_gate.py:454-458`.
- **Red to green:** with the production change reverted, 29 of 534 tests in `tests/test_policy_gate.py` fail; with it, all pass.
- **Renamed findings:** the tests depend on the parser's exact finding names, so a later parser version that renames one makes them fail instead of silently dropping the rule.
- **Full suite:** 8133 passed, 2 skipped.

Fixes #213
