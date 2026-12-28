## Summary
**User impact:** Some shell commands only pass their own arguments on to another command, for example `sh -c '"$@"' -- true`. nl-shell treated them as unreadable code and asked for the stronger "destructive" confirmation, even when the command that would run was plain to see.

This PR rates such commands by the command they actually run, with its warnings and refusals. When nl-shell cannot prove which command that is, it stays as cautious as before.

Reported in [#300](https://github.com/getwyrd/nl-shell/issues/300).

## What to look at
The question to review is when nl-shell may trust that it knows which argument is the command. Being wrong there would hide a `sudo` or a removal behind a harmless-looking word.

To try it, classify these without running them:

| Command | Expected |
|---|---|
| `sh -c '"$@"' -- true` | rated like `true` |
| `sh -c '"$@"' -- sudo -S true` | privileged and rejected |
| `find . -exec sh -c '"$@"' {} +` | still destructive and unreadable: file names are not a known command |
| `sh -c '"$@"' $v true` | still destructive and unreadable: `$v` can shift which word runs |

Things that behave differently beyond the headline:

- A custom command policy with a `literal_stdin` table must now set `positional`, or it fails to load. The shipped Ubuntu 26.04 policy is updated.
- `wait -p` naming a loader variable now keeps the floor for the clean launcher.
- `xargs --process-slot-var` naming `PATH`, a loader variable or a forbidden variable keeps the floor on a forwarding script.
- The reviewed here-string form is deliberately narrow: only `/usr/bin/true` as the forwarded command.

This builds on the loader-variable rule for #295 (commit `6a830742b8b46e278be4dfe1718e260c412582ca`). If that is not on `main` yet, it needs to land first.

## Root cause
The gate applied the unreadable-code floor to every `sh -c` text, and the clean Bash route accepted only an exact argv with no positional arguments. It had no way to assess the argv that a forwarding script would run.

## Fix
- A script that is only `"$@"`, or `$0` with literal arguments, is assessed as the runtime argv, under the same command rules and shared work limits.
- Only rows marked `forwards` (`sh`, `dash`) and the clean Bash launcher qualify. `zsh`, `ksh`, `fish` and `static-sh` do not.
- The parser can skip an escaped blank, or take the next argument into a redirect or a word. A position is trusted only if the source text is exactly the published words and provably single-word redirects, separated by plain blanks.
- A bare command name is not trusted when the input could change `PATH`.
- The spec (policy-gate v1 §4.1), architecture §8.3, the threat model and the shipped vectors are updated.

Known limits:

- Forwarded `.` or `source` with no file operand (`sh -c '"$@"' _ . --help`) loses the unreadable-code reason that the direct command keeps. No spelling that also runs code was found.
- The hidden-argument check applies to the forwarding forms only. Direct commands such as `<<<$ sudo true` or `env -u \  sudo true` still have the gap, as before.
- Some safe inputs keep the old verdict, such as a redirect target containing an expansion or a command with an unquoted `$(…)`.
- `PATH`, functions or aliases set by an earlier command line are not seen (#192).

## Verification
Line numbers are for the files as changed by this PR.

- **Claim:** Proven forwarded argv gets the direct command's verdict.
  **Checked:** `src/nl_shell/gate/rules.py:355` (which argv a script runs) and `:839` (assessed like a command of its own); `tests/test_gate_runtime_forwarding.py:73` and `:99`, both origins.
- **Claim:** Hidden or uncertain arguments keep the floor and refusals.
  **Checked:** `src/nl_shell/gate/parse.py:272` and `:302`; tests at `:212`, `:554`, `:640`, `:668`.
- **Claim:** `find` file names and `xargs` input never count as a known command.
  **Checked:** `src/nl_shell/gate/rules.py:755` and `:909`; tests at `:419`, `:425`, `:492`.
- **Claim:** The predicted command matches what real shells run for the `-c` forms.
  **Checked:** test at `:755`, through `sh`, `dash`, the clean launcher, `xargs` and `find … \;`. It does not cover `find … +`, the here-string form, or `xargs` with input or replacement; replacement is tested on the classifier only, apart from a one-off manual probe.
- **Claim:** Forwarding shares the work limits.
  **Checked:** tests at `:851`, `:882`, `:891`.
- **Test:** `tests/test_gate_runtime_forwarding.py`: 2968 tests pass with the change; with the production change reverted, 942 fail. The whole suite passes (5511 passed, 2 skipped).

Fixes #300
