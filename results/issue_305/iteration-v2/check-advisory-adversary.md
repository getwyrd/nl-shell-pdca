# Adversarial review: issue 305

**Outcome: the fix was not refuted.** The code meets the brief. One documentation claim is wrong, and one new false positive goes unmentioned. Both are P3.

## Findings

- NEEDS-HUMAN [impl] — **The threat model's residual-gap list leaves out ordinary cases** (`.oss-scanner/threat_model.md:291-296`). It says the gap "concerns" a function body, a nonliteral command word, a group with its own redirect, `0<&0-`, and words beside unread code. That reads as a complete list, but these scripts under `L <<< '…'` also get no `forbidden stdin feed`. In real bash the elevated command does get the script feed (checked by putting a `readlink /proc/$$/fd/0` probe in place of `sudo`):
  - `exec 2>/dev/null; sudo ls`: `privileged`, not rejected for either origin. A redirect of another descriptor in an earlier statement is enough to avoid the new rejection.
  - `sudo ls | cat &`: `privileged`, not rejected for either origin. Bash gives `/dev/null` to a simple background command, but not to the first command of a background pipeline.
  - `sudo ls </dev/stdin`: `privileged`, not rejected for either origin. The direct `sudo ls <<< x </dev/stdin` is not rejected either.
  - `eval true; sudo ls`: not rejected when typed. The list covers only `eval sudo ls`.

  The gate's behaviour here follows the brief, which says any other `unknown` gains nothing, so no code change is needed. The fix is to add these cases or word the list as examples, as `docs/design/specs/policy-gate/v1.md:224` does with "such as". It matters because the human signs off on this text.

- **New conservative false positive: `xargs -a -`** (`src/nl_shell/gate/rules.py:981`). `L <<< 'xargs -a - sudo ls'` goes from not rejected to rejected when typed. With GNU xargs 4.10.0, `-a -` reads the arguments from stdin and the child gets `/dev/null` (checked with the probe), just as for plain `xargs sudo ls`, which the brief says must not gain the rejection. The gate treats every `-a` value as leaving stdin to the command, and the new test covers only `-a f` (`tests/test_gate_bash_stdin.py:258`). The direct `xargs -a - sudo ls <<< x` was already rejected before the patch, so the cause is older and the new result matches the direct form. A follow-up issue is enough.

## Attempted and not refuted

- **Red→green evidence.** Reproduced with the pinned bashwalker 0.2.1, tree-sitter 0.27.0 and tree-sitter-bash 0.25.1. The new test file on the unpatched source gives 64 failed and 179 passed; on the patched source all 243 pass. This matches `gate-logs/C4-verify.log`. The tests call the public `classify`, with no mocks or copied logic. I did not re-run the full suite; for that I rely on `gate-logs/T3-suite.log`.
- **Lost class, reason or rejection.** I compared the verdicts before and after the patch for about 120 scripts, each in five nestings (`L <<<`, `L -c`, and three two-level combinations) and both origins. None lost anything, including `su`, `sudo su`, `sudo bash` and the inner `-c` launcher.
- **Wrongly proven inheritance** (`_stdin` and `_copies_stdin` in `src/nl_shell/gate/rules.py`). I checked the same scripts against real bash: subshells, loops, `case`, command and process substitutions, background commands, `exec` variants and descriptor copies. Apart from `xargs -a -`, I found no new rejection where bash had replaced the feed. The documented `<&0` limit was not counted.
- **The round 1 finding on forwarded redirects.** `sh -c '$0 ls </dev/null' sudo` and `sh -c '"$@" </dev/null' _ sudo ls` no longer gain the rejection, and tests now cover both.
- **Feeds to partially read `bash -c` text.** `env sudo true "$x"` is rejected with a feed. `xargs sudo true "$x"`, `</dev/null` and `<<< y </dev/null` gain nothing.

<!-- pdca:leaf-complete -->
