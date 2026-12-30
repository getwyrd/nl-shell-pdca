## Summary
**User impact:** nl-shell has a reviewed list of commands that only read, but it cannot yet check a command against that list. So it cannot explain why a command is outside it, or notice that a command such as a bare `cat` would sit waiting for you to type. At the prompt nothing changes with this PR: you are still asked to confirm every command.

This PR adds that check for assessment only. It gives nothing permission to run without confirmation, and the REPL does not switch it on yet.

Reported in [#198](https://github.com/getwyrd/nl-shell/issues/198).

## What to look at
- **The new matcher**, `src/nl_shell/gate/allowlist.py`, and the optional `target` argument of `gate.classify`.
- **Try it:** pass the selected target to `gate.classify` and compare the reasons for `ls -a`, `ls -la`, `cat` and `cat README.md`. Classifying a command does not run it.
- **One change applies without the new argument:** a here-document or here-string sent to a command that is not fully allowlisted now gets its own reason. This includes `bash <<<x` and `git apply <<<x`. Several existing test expectations gain that reason.
- **Choices worth a second opinion:**
  - `cat f -` at the keyboard is not a match, although the spec's terminal-read rule covers only commands with no file argument.
  - A redirect on a loop or a group counts against every command on the line.
  - Any argument the shell would expand (`$x`, a glob, `~`) means no match.
- **Limits:**
  - File ownership of the policy is not checked (#12).
  - File types are not checked, so `cat /dev/tty` can match (#190).
  - A list entry for `grep`, `tr` or `jq` would miss a keyboard read, because the format cannot say that the first argument is not a file. The shipped list has no such entry.
- **To correct before this leaves draft:** the new text in spec §6 says "The gate does not read `target.toml` again", and a comment in `tests/test_gate_allowlist.py` says much the same. That holds only for the allowlist step. Loading the command policy (`rules.load`) still reads the file on every call, without a size limit, as it did before this PR.

## Root cause
The allowlist was checked-in data that the gate never read. The command layer's default, "not allowlisted", was the same for every command and argument shape.

## Fix
- `classify` takes an optional `target`. Without it, or when it names a different target than `target_id`, nothing is allowlisted. There is no fallback to the working directory or environment.
- Only `allowlist.toml` inside the target folder is loaded, with a size cap. A missing, malformed or escaping file is an empty list.
- Each simple command is matched using the command layer's existing option grammar, so there is no second argument parser.
- A full match goes on to live-session resolution, which is still a stub and returns `mutating`.
- Adds vectors 19 and 20, and updates spec §6, the threat model and the building-block view. The allowlist data is unchanged.

## Verification
Line numbers are in the tree with this change applied.

- **Claim:** a full match still needs confirmation.
  **Checked:** `src/nl_shell/gate/live.py:15-19`; `tests/test_gate_allowlist.py:116-121`.
- **Claim:** a denial names the argument or the count.
  **Checked:** `src/nl_shell/gate/allowlist.py:125-134` and `:228-247`; `tests/test_gate_allowlist.py:155`.
- **Claim:** reading the terminal is reported, also when another argument is denied.
  **Checked:** `src/nl_shell/gate/allowlist.py:156-176`; `tests/test_gate_allowlist.py:259-314`; vectors 19 and 20 in `targets/ubuntu-26.04/gate-vectors.toml:114-128`.
- **Claim:** only a full match is exempt from the here-input reason.
  **Checked:** `src/nl_shell/gate/allowlist.py:179-205` and `:251-253`; `tests/test_gate_allowlist.py:323-384`.
- **Claim:** unusable or unrelated policy matches nothing, and a match lowers no higher class or rejection.
  **Checked:** `src/nl_shell/gate/allowlist.py:91-109` and `:254-258`; `tests/test_gate_allowlist.py:492` and `:581-659`.
- **Test:** `tests/test_gate_allowlist.py`, together with the updated gate tests. With the source change reverted, 408 of the 3114 tests run for this check fail; with it, all pass. The full suite passed with 2 skipped.

Fixes #198
