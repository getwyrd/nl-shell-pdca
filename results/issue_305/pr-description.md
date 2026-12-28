## Summary
**User impact:** nl-shell is meant to refuse outright any command that feeds
text into `sudo`, where it could answer a password prompt. If the `sudo` sat
inside a script that was itself fed to a new shell, the command was not
refused. It only asked for the usual confirmation for elevated commands, both
for typed commands and for model proposals.

This change makes the safety check follow the feed into those scripts and
refuse them too. When it cannot prove that the command reads something else,
it refuses, so some harmless commands are now refused as well.

Reported in [#305](https://github.com/getwyrd/nl-shell/issues/305).

## What to look at
In the examples, `L` stands for
`/usr/bin/env -i LC_MESSAGES=C /usr/bin/bash --noprofile --norc`. They are
input for the classifier (`nl_shell.gate.classify`, target `ubuntu-26.04`);
none needs to be run.

| Command | Before | After |
|---|---|---|
| `L <<< 'sudo ls'` | can be confirmed | refused |
| `echo y \| bash -c 'sudo ls $x'` | typed input can be confirmed | refused |
| `L <<< 'sudo ls </dev/null'` | can be confirmed | unchanged |
| `L <<< 'which sudo'` | can be confirmed (typed) | unchanged |

The main judgment call is how strict to be:

- **Refused although no feed arrives**, for example `sudo ls &`,
  `{ sudo ls; } </dev/null`, `dpkg --list sudo` or
  `systemd-run --pipe which sudo` inside a fed script.
- **Refused for size or shape**: brace ranges with very long numbers, very
  large brace lists, and some long or deeply nested fed commands that run out
  of the gate's work allowance.
- **Still not caught**: among others, a command hidden in a variable in some
  positions, and a replaced program found under a trusted name. Also a
  here-string script such as `L <<< '[ "$(id -u)" = 0 ] || sudo ls'`: the gate
  does not read that script at all, before or after this change, although it
  does read the same text from a `<<'EOF'` here-document.

This builds on #313, #314 and #315 (forwarding scripts, `env -S` strings and
`bash -c` text).

## Root cause
The walk of a nested script started afresh and did not know that the shell
running it had a feed as its stdin. The rule that refuses a feed into an
elevating command looked only at each command's own pipes and redirects.

## Fix
- The fact "this shell's stdin may be a feed" is now carried into nested
  scripts, `-c` strings, split strings and forwarding scripts, and applied to
  the complete text of `bash -c TEXT`.
- An elevating or unreadable command counts as receiving the feed unless
  another stdin is proven: its own redirect, a wrapper whose target row says
  so, such a wrapper directly after `setsid`, or a command to which the name is
  only data. The last three are withdrawn when the script may change what a
  name finds or loads.
- The feed only adds the refusal and the `privileged` class. Other findings
  stay, except when the shared work allowance runs out.
- A new `gate/braces.py` reproduces bash's brace expansion, so a list such as
  `{x,-exec}` cannot hide a command or a `find` action. It does not read every
  number of a long range, which is one of the documented gaps.
- The policy facts are in `targets/ubuntu-26.04/commands.toml`. The policy-gate
  spec (§4.1, §5), architecture §8.3 and the threat model are updated.

## Verification
- **Claim:** the feed reaches the commands of a nested script.
  - **Checked:** `src/nl_shell/gate/__init__.py:207-225` and
    `src/nl_shell/gate/rules.py:1441` carry it inward;
    `src/nl_shell/gate/rules.py:1095-1096` and `:1706` refuse on it.
  - **Test:** `tests/test_gate_bash_stdin.py:730-732`, typed and proposal
    origin, with the exact set of reasons compared.
- **Claim:** `bash -c TEXT` with a pipe or here-feed is covered.
  - **Checked:** `src/nl_shell/gate/rules.py:1005-1010`.
  - **Test:** `tests/test_gate_bash_stdin.py:770-772`.
- **Claim:** only a proven replacement of stdin avoids the refusal.
  - **Checked:** `src/nl_shell/gate/parse.py:182`,
    `src/nl_shell/gate/rules.py:843-895` and
    `targets/ubuntu-26.04/commands.toml:37`.
  - **Test:** `tests/test_gate_bash_stdin.py:940` onwards, commands that keep
    their previous verdict.
- **Claim:** brace words match what bash makes of them.
  - **Checked:** `src/nl_shell/gate/braces.py`.
  - **Test:** `tests/test_gate_bash_stdin.py:1067-1118` compares with
    `/usr/bin/bash` 5.3.9.
- **Red and green:** with the production changes reverted, 578 of the 989
  tests in `tests/test_gate_bash_stdin.py` fail; with them, all pass. The full
  suite reports 7,789 passed and 2 skipped.
- **Not run live:** `systemd-run` and `run0` were not run for the final
  revision.

Fixes #305
