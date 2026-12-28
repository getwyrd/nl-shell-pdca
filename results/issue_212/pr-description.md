## Summary
**User impact:** nl-shell refuses to run a command that feeds text into `sudo`, but a redirect that changes nothing switched that refusal off. `echo hi | sudo tee /etc/y </dev/stdin` could be confirmed and run, and `sudo` still received the piped text. This applied to commands you type and to commands the model proposes.

This PR keeps the refusal in place unless the redirect clearly gives `sudo` some other input. The same applies to `su`, `pkexec` and `doas`.

Reported in [#212](https://github.com/getwyrd/nl-shell/issues/212). The wrong facts listed there for `PATH=…`/`LD_PRELOAD=…` prefixes and `coproc` are already right on `main`; this PR adds tests for them. For the `</dev/stdin` form, `main` reports the input as unknown, but still did not refuse the command.

## What to look at
The question is which redirects may end the refusal. To try it, pass these strings to `nl_shell.gate.classify` with `target_id="ubuntu-26.04"`; nothing is executed:

| Command | Before | After |
|---|---|---|
| `echo hi \| sudo tee /etc/y </dev/stdin` | can be confirmed | rejected |
| `echo hi \| { sudo tee /etc/y; } <&0` | can be confirmed | rejected |
| `echo hi \| exec sudo tee /etc/y 2>/dev/null` | can be confirmed | rejected |
| `echo hi \| sudo tee /etc/y </dev/null` | can be confirmed | unchanged |
| `sudo tee /etc/y </dev/stdin` (no pipe) | can be confirmed | unchanged |

Decisions worth a reviewer's attention:

- **Policy.** v1 §5 presumed an inherited feed only for text run by a shell that has one. This extends the presumption to commands and groups on the line itself.
- **Versioning.** The change only makes verdicts stricter, and stays in v1. §Versioning names class raises as compatible but says nothing about new outright refusals.
- **Extra refusals.** `echo hi | sudo ls <&2` is now rejected although `sudo` does not read the pipe. A few unusual `exec -a NAME` forms are also refused although bash accepts them, such as a NAME taken from an array element.
- **Length limit.** A line with a pipe and such a command is analysed twice, so it can be rejected as too costly to class at about half the usual length.
- **Still not covered.** Some forms can still be confirmed, for example `{ sudo ls; } <<E` without a pipe, or a line that also holds `exec 2>/dev/null`. The threat model lists them.

## Root cause
The §5 refusal acted only when the command's stdin was reported as a pipe or here-feed. bashwalker reports `unknown` for `sudo … </dev/stdin` both with and without a pipe before it, so the refusal never fired.

## Fix
- When a command's stdin is unknown and its own redirects do not prove another one, the gate has bashwalker walk the line a second time with the unproven redirects moved to descriptor 1. If that walk shows a pipe on the same command, it is refused (`parse.piped_without_unproven`). bashwalker stays the only source of stdin facts (ADR-0029) and stays pinned at 0.2.1.
- A here-document or here-string of the command itself is judged from its redirects, without a second walk (`rules._keeps_here_feed`).
- `exec` with a redirect leaves the walk no stdin for any command, so the second walk reads it under another name unless it is proven to be a lone `exec`.
- If the two walks do not list the same commands, every unproven stdin counts as the feed.
- The second walk spends the existing walker allowance.
- policy-gate v1 (§5 and *Work limits*), the threat model and architecture §8.2 are updated to match.

## Verification
- **Claim:** a redirect that can leave stdin on the feed no longer removes the refusal, for typed input and proposals.
  - **Checked:** `src/nl_shell/gate/rules.py:1120-1125` asks for the second walk only at the feed refusal; `src/nl_shell/gate/parse.py:464` performs it.
  - **Test:** `tests/test_policy_gate.py::test_unproven_redirect_keeps_the_feed_refusal` and `test_unproven_redirect_rejected_for_its_path_keeps_both_reasons`.
- **Claim:** a proven other stdin, a line without a feed, and a feed that goes to a different command keep their verdicts.
  - **Test:** `tests/test_policy_gate.py::test_redirect_without_a_kept_feed_changes_nothing`.
- **Claim:** the second walk runs only where it is needed and is bounded.
  - **Checked:** `src/nl_shell/gate/__init__.py:265-267` caches one walk for the line.
  - **Test:** `tests/test_policy_gate.py::test_only_a_pipe_and_an_elevating_command_cost_a_second_walk` and `test_the_second_walk_spends_the_walker_allowance`.
- **Claim:** the other forms in #212 are classed correctly.
  - **Test:** `tests/test_policy_gate.py::test_rule3_stdin_of_issue_212` and `test_facts_of_issue_212`. These pass without the fix too.
- **Red → green:** with the source changes reverted, 139 of the 436 tests in `tests/test_policy_gate.py` fail; with them, all pass. The full suite passed (8,035 passed, 2 skipped).

Fixes #212
