# Adversarial review: issue 339 / gate-stdin-of-opened-shells

I ran the patched tree and the base commit side by side on about 150 commands, in both origins. This used a scratch environment with the pinned `bashwalker` and `tree-sitter` versions.

## Findings

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:1081` (`takewhile(lambda w: w.literal, args)`), with the early return at `:1141`: one non-literal word before the shell text removes the floor when stdin is the terminal.
  - These all stay `mutating`, not rejected, "not allowlisted", in both origins, exactly as on the base:
    - `runuser "$u" -c 'rm -rf ~'`, `runuser -l "$u" -c 'rm -rf ~'`, `runuser "$u" script.sh`, `unshare -r runuser "$u" -c 'rm -rf ~'`
    - `at -q "$q" -f job now`, `at "$when" -f job`
    - `chroot "$d" bash -c 'rm -rf ~'`, `nsenter -t "$pid" -m bash -c 'rm -rf ~'`, `unshare -w "$d" bash -c 'rm -rf ~'`, `setarch "$(uname -m)" -R bash -c 'rm -rf ~'`, `capsh --user="$u" -- -c 'rm -rf ~'`
  - The literal spellings I compared (`runuser bob -c …`, `chroot /mnt bash -c …`, `nsenter -t 1 -m bash -c …`, `unshare -w /d bash -c …`, `capsh --user=bob -- -c …`) are `destructive` with "runs code the gate cannot read". So making a word less readable lowers the verdict.
  - It contradicts the patch's own spec. `docs/design/specs/policy-gate/v1.md:421` and `:429` say the floor applies "whatever stdin is" for `-c TEXT` and `-f FILE`. `.oss-scanner/threat_model.md:479` says the same, and neither gap list names this form.
  - An unlisted spelling has the same effect: `runuser bob --comm='rm -rf ~'` stays `mutating`. The installed `runuser` 2.41.3 accepts the abbreviation `--comm`.
  - The tests miss it. In the `at -f "$job" now` case, `-f` comes before the non-literal word, so the option is still seen.
  - Possible fix: a non-literal word should still never prove a command. Words after it, or an unlisted option, should still be able to raise the result, for `-c`, `-f`, a shell as the command, and arguments for the login shell.

- NEEDS-HUMAN [human] — `src/nl_shell/gate/rules.py:1081`, `docs/design/specs/policy-gate/v1.md:396`: typed commands that clearly have their own non-shell command are now refused if their input mentions `sudo`.
  - `nsenter -t "$pid" -m cat <<<'why does sudo ask'` and `unshare -w "$PWD" tee notes <<<'run sudo apt update'` go from `mutating`, not rejected, to `privileged` and rejected, for typed input too.
  - Here the quoted variable is the value of an option that must take one, so it is always exactly one word. It cannot be an option or vanish, so `cat` and `tee` are certain to be the command.
  - `chroot "$dir" cat <<<'how to use sudo safely'` is refused as well. That case is more defensible, because `$dir` could hold an option.
  - The spec documents the rule and a test pins `chroot "$x" ls`, so this is a deliberate trade-off. The brief's "Must not change" list covers programs with a command of their own, but only with literal examples. Please decide whether refusing typed input is acceptable here, or whether a quoted option value should count as one known word.

## Tried and could not refute

- **Red→green evidence:** reproduced. The new test file gives 220 failed, 117 passed, 10 skipped on the base, and 337 passed, 10 skipped with the patch. This matches `gate-logs/C4-verify.log`. The tests call the public `gate.classify`, with no mocks or copied logic.
- **The 10 skipped tests:** the option-table audit (`tests/test_gate_opened_shell_stdin.py:352`) is skipped in the C4 run. I ran it on this Ubuntu 26.04.1 host with its marker enabled, and all 10 passed. It does not cover `at`, `batch`, `fakeroot*`, `capsh` or `gnuchroot`.
- **`at -V` with other arguments:** the at 3.2.5 source prints the version and exits before it reads a job (`at.c:967-971`), so treating it as a query is right.
- **Round 1 findings:** `at -f /dev/null now <<<'sudo ls'`, `at -b -l`, `runuser -c bash` with literal words, and `fakeroot-sysv` / `fakeroot-tcp` now behave as asked.
- **Ways around the literal-feed check:** two feeds (the last one counts), `0<<<`, here-documents, pipes on either side, `exec`, `command`, `nohup`, `nice`, `timeout`, `xargs -a`, quoted or escaped names, empty command words, `--`, abbreviated options and nested openers. None gave a verdict below the documented one.
- **Lost rejections:** in every command I compared, the patch kept the base's class or raised it, and kept all of its reasons and rejections.

I did not re-run the full suite; `gate-logs/T3-suite.log` shows it green. I also did not test the documented budget limits for long chains.

<!-- pdca:leaf-complete -->
