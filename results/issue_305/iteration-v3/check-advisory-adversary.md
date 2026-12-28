# Adversarial review: issue 305, iteration 3

**Result:** I could not refute the fix or the red→green evidence. Two residual behaviours need a human decision. There is also one small documentation inaccuracy.

## Findings

- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:655`: **a word that is only data can switch the new rejection off.** Under `L <<< '…'`, typed `flock f sudo ls` is rejected with `forbidden stdin feed`. `flock /bin/sh sudo ls`, `flock bash sudo ls` and `strace -o sh sudo ls` are not (`privileged`, `rejected=False`). In real bash 5.3 a `readlink /proc/self/fd/0` probe in place of `sudo ls` shows that `flock /bin/sh` passes the script's pipe on, so the command does receive the feed.
  - Proposals for these inputs are still rejected, but for another reason, as before the patch. The gap therefore affects typed input. It is not a regression, and the direct form `flock bash sudo ls <<< y` is still rejected.
  - The spec states the rule at `docs/design/specs/policy-gate/v1.md:249`. The threat model's list (`.oss-scanner/threat_model.md:298-306`) only mentions words beside *code the gate does not read*, and here `bash` is a lock file name, not code. That list does say it is incomplete.
  - Decision: accept this gap, or treat such a word as unproven only when it can really be the program that starts the rest.
- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:627`: **scripts that only mention `sudo` are now hard-rejected for typed input.** `L <<< '[ -x /usr/bin/sudo ] && true'`, `L <<< 'which sudo'`, `L <<< 'man sudo'` and `L <<< 'apt install sudo'` go from `privileged`, not rejected, to `rejected=True` with `forbidden stdin feed`. None of them feeds an elevating command.
  - This is conservative and matches the direct forms (`which sudo <<< y` was already rejected). The threat model documents it with `echo sudo`.
  - The cost is new: the user could confirm these scripts before and now cannot. Decide whether that is acceptable for typed input.
- `docs/design/specs/policy-gate/v1.md:238` (minor, not blocking): the text says the feed does not count for `systemd-run` "without `--pipe`, `--pty`, `--pty-late` or `--scope`". It does not cover options the gate cannot read. systemd 259 accepts the abbreviation `--pip`, but typed `L <<< 'systemd-run --pip sudo ls'` and `L <<< 'systemd-run $o sudo ls'` get no feed rejection, because `rules.py:908` treats a missing recognised option as `/dev/null`. The spec states this limit for `xargs` only. One sentence would fix it.

## Attempted and not refuted

- **Red→green.** I re-ran the bundle test in my own environment with bashwalker 0.2.1. The base gives 86 failed and 231 passed, and the patched tree gives 317 passed. This matches `gate-logs/C4-verify.log`. The tests call the public `classify`, not a copy.
- **"May only raise a verdict".** I compared base and patched output for 19,707 generated commands in both origins: wrappers, nested wrappers, both launcher nestings, and `bash -c '… "$x"' <<< y`. No class dropped, no reason or rejection was lost, and the only new reason was `forbidden stdin feed`.
- **Test strength.** Of 16 single-line mutations of the new logic in `rules.py`, 12 were killed. The other 4 passed the bundle test. I replayed three of them over the same corpus and saw no difference in output. I did not replay the fourth, which drops the `terminal` check at `rules.py:783`.
- **Inheritance in real bash.** `find -exec`, `xargs -a f`, `$(…)`, `<(…)`, `nohup`, `setsid`, `timeout` and `env -S` pass the feed on. `xargs`, `find -ok` and `cmd &` give `/dev/null`. The patch agrees on each. It also rejects `sudo ls <&0 &`, and bash does pass the feed there.
- **Unusual redirects.** `<&0 0>/tmp/f`, `<&0 {x}<&0-`, `<&0 <>/tmp/f` and `</dev/null sudo ls <&0` do not gain the feed reason.
- **Launcher exception.** The root `-c` launcher with a feed stays `destructive` and not rejected, as the brief requires.

## Not verified

- I did not re-run the full suite (T3) or the host docs checks. I relied on their gate results.
- I did not run `systemd-run` with a service. Its `/dev/null` and `--pipe` behaviour is taken from the patch's documentation.
- My scripts left ignored `__pycache__` directories under `$PDCA_TARGET/src/nl_shell`. No tracked file changed.

<!-- pdca:leaf-complete -->
