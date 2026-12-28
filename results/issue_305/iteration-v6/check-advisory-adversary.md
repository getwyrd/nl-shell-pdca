# Adversarial review: issue 305, iteration 5 rework

**Result:** the red→green proof holds. One concrete input breaks the fix, and two points need a human decision.

## Findings

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:1401-1411` (and `:1358-1361`): **a brace expansion supplies the `-exec`, and `sudo` gets the feed without a refusal.**
  - Failing case, inside `L <<< '…'`: `find . -name {x,-exec} sudo ls \;`. Bash passes `-name x -exec sudo ls ;`. The gate returns `destructive`, `rejected=False` for both origins, with neither `FEED` nor `requests elevation`.
  - Checked in real bash and find with `readlink /proc/self/fd/0` as the command: it printed the same pipe as the script's own stdin.
  - Cause: the option-value branch only acts when `value.text in exec_actions`. The text of `{x,-exec}` is not in that set, so the words after it are never judged.
  - The unreadable form also passes: `y=sudo; find . -name {x,-exec} $y ls \;` and `y=sudo; find . -maxdepth 0 {-exec,env} $y ls \;` are only `destructive`. The second goes through `:1358`, where `conservative` skips `$y`. Written without braces, `find . -name x -exec $y ls \;` is refused.
  - This contradicts sign-off item 1 and the new spec sentence that a word after such an expansion "counts as a command, also when the gate cannot read it". The threat model's residual gap (`.oss-scanner/threat_model.md:312-314`) covers only a *variable* that holds the action. Here `-exec` is visible in the source.
  - Suggested fix: treat a brace word whose parts can yield an exec action like an exec action, in both branches, and pin these three scripts for both origins.
- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:765` and `:902`: **the work-limit regression is fixed for plain `find` only.** Two other new `feed_only` readings still use up the shared allowance and lose the base verdict and reasons.
  - `L <<< 'setsid find . -exec <126 × "/usr/bin/env -i "> /usr/bin/true \;'`
  - `bash -c '<127 × "/usr/bin/env -i "> true $x' <<< y`
  - With 128 prefixes, the base gives `destructive`, not rejected, for both. The patch gives `privileged`, rejected, with only `could not class` and `command work budget exhausted`. Nothing in them elevates.
  - `x=1; find . -exec <128 prefixes> /usr/bin/true {} +` does the same, but sign-off item 3 allows a second reading when there is a `+`.
  - `test_long_find_action_keeps_its_verdict` (`tests/test_gate_bash_stdin.py:758`) covers only a plain top-level `find`, so the green suite does not show this. It contradicts the brief's "no input … loses a reason".
  - It fails closed and needs an absurdly long command. Decide whether to accept and document it, or ask for another round.
- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:723` (no such reading for an unresolved forwarding script): **an unreadable command word behind a forwarding script is not refused.**
  - `L <<< 'y=sudo; sh -c '\''"$@"'\'' _ "$y" ls'` is `destructive`, not rejected, and so is `sh -c '$0 ls' "$y"`. In the same script, `"$y" ls` and `sh -c '"$@"' _ env "$y" ls` are refused. With `readlink` as the value, the feed reached the command.
  - The spec requires a literal command word for these forms, and the brief excludes text the gate does not read today, so this may be intended. The threat model's residual list does not name it. Decide whether to document the gap or bring it into scope.

## Attempted and not refuted

- **Evidence.** I re-ran the bundle test with the pinned dependencies: 681 passed on the patch, and 368 failed / 313 passed on the base with the new test file. This matches `gate-logs/C4-verify.log`. The tests call the public `classify`, and the expected base verdicts are written out per command. I did not re-run the full suite; I only read its log.
- **Sign-off items 1, 2 and 4.** The `$x -name -exec $y` forms are refused, also behind `setsid` and `env`. `dpkg --pre-invoke su` is refused in every quoting I tried, and `dpkg -l sudo` is not. The backslash-newline false positive is documented and pinned.
- **Rule 1 (redirects).** Tried `{x}</dev/null`, `<&0-`, `<>`, `0<&1`, `<self/fd/0`, `$'…'` targets, globs, and `4<&0 <fd/4`. The last is rejected by the redirect rules.
- **Rules 2 and 3 (wrappers).** Tried clustered and attached options of `xargs` and `systemd-run`, abbreviations, `StandardInput…` properties, `chroot`, `ssh-agent` and `busybox`.
- **Names and loader variables.** Tried `BASH_CMDS`, `printf -v`, `declare`, `${!n:=…}`, `set -a` with `for`, `read` and `:=`, and `set -k`. I found no form that kept a data-name exemption it should have lost.
- **Data names.** I suspected that `apt-get -o KEY= su` runs `su` as a hook. In apt 3.2.2, `apt-config dump` shows that apt does not take the next word as the value, so this is not a finding.

<!-- pdca:leaf-complete -->
