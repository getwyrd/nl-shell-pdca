# Adversarial review: issue 339

All cases below were run through `gate.classify` on the patched `$PDCA_TARGET` and on its base commit. No sample was executed, except harmless `echo` probes of `capsh` and `setarch`.

## Findings

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:1272-1287` (`shell_behind`): the gate classes the inner command, finds that it elevates, and then drops that result. The trial's reasons are added only when `trial.shell_seen` is set. The only other case handled is an unreadable or indeterminate inner command. `shell_seen` is not set by `sudo -s` or `sudo -i`, although they open a shell.
  - Failing case: `setarch x86_64 env -S 'sudo -s' <<<'rm -rf /'` is `mutating`, not rejected, with only "not allowlisted", for both origins. A root shell reads that stdin as its script. `unshare env -S 'sudo -s' <<<'rm -rf /'` and `runuser -u bob -- env -S 'sudo -s' <<<'rm -rf /'` give the same result, and so does `unshare -r env -S 'sudo -i'` at the terminal.
  - Contrast: `env -S 'sudo -s' <<<'rm -rf /'`, `setarch x86_64 sudo -s <<<'rm -rf /'` and `env -S 'setarch x86_64 sudo -s' <<<'rm -rf /'` are all `privileged` and rejected with "forbidden stdin feed". The patch does raise the milder `unshare env -S 'bash -c ls'` to `destructive`.
  - The base gives the same low verdict, so this is a missed case and not a regression. It still breaks the brief's invariant ("whichever program opens the shell"), and neither gap list names it (`docs/design/specs/policy-gate/v1.md`, "Open gaps"; `.oss-scanner/threat_model.md`, "Residual gaps"). The spec sentence at `v1.md:419` ("Any other command of its own changes nothing") hides it.
  - Suggested fix: also merge the trial's verdict when it shows elevation or a rejection, and add these forms to the tests.

- NEEDS-HUMAN [impl] — `targets/ubuntu-26.04/commands.toml:130` and `src/nl_shell/gate/rules.py:508,1127,1191`: the `capsh` entry always assumes `/bin/bash`, but `capsh --help` lists `--shell=/xx/yy   use /xx/yy instead of /bin/bash for --`. I confirmed that it works: `capsh --shell=/bin/echo -- hi` prints `hi`.
  - Failing case: `capsh --shell=/usr/bin/sudo -- -i` is `mutating`, not rejected, for both origins, because it is judged as `bash -i`. It runs `sudo -i`, which is `privileged` and rejected as a proposal. The base verdict is the same.
  - The new review table states the wrong fact as well (`docs/design/specs/policy-gate/v1.md:470`, "it starts `/bin/bash` with the words after `--`").
  - The impact is narrow: with a feed, or with most other arguments, the `destructive` floor already applies. Suggested fix: use the literal `--shell=` value as the command word and apply the floor when it is not literal, or record the form as a gap.

## Attempted to refute; could not

- **Red→green evidence.** I re-ran the new test file: 460 failed and 153 passed on the base, 613 passed on the patch. This matches `gate-logs/C4-verify.log`. The tests call the public `gate.classify` with no mocks. The 153 that pass on the base are consistent with the "Must not change" group.
- **"Lowers nothing" (`rules.py:1110`, `open_shell`).** I compared base and patch on 15,000 random commands in both origins, mixing openers, wrappers, options, non-literal words and feeds. There was no lower class, lost rejection or lost reason.
- **Earlier rounds' findings.** `at -f /dev/null now <<<'sudo ls'`, both orders of `-b` and `-l`, `runuser -c`, the `fakeroot-*` names and a non-literal word before the shell text all behave as asked.
- **`at -V` as a query (`commands.toml:104`).** I suspected that `at -V now <<<'sudo …'` still queues the job. The at 3.2.5 source exits right after printing the version, so the entry is right. Its mode checks also match the spec's text on a second mode.
- **Option arity.** I compared the entries with `--help` of the installed `unshare`, `nsenter`, `setarch`, `script`, `chroot`, `runuser` and `fakeroot` and found no wrong arity. `setarch --show bash …` does exit without running the command.
- **stdin under another name for `at -f`.** `/proc/self/fd/0`, `./stdin`, `~/stdin`, `/dev/tty`, and `fd/0` after a `cd` all keep the rejection. A symlink to stdin gets only the floor.
- **Work limits.** Chains of 300 to 900 openers and 1,000 unknown words finish in under 0.1 s. When the allowance runs out, the command is rejected, as the spec says.

I did not re-run the full suite. For T3 I rely on the frozen log (9076 passed, 12 skipped).

<!-- pdca:leaf-complete -->
