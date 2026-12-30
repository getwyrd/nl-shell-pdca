# Adversarial review: issue 339

**Evidence: not refuted.** I re-ran the bundle test in a fresh environment. On the base 166 tests fail and 97 pass. On the patched tree 263 pass. It goes through the public `nl_shell.gate.classify`, with no mock or copy. The 10 `reference_host` audits were skipped in `gate-logs/C4-verify.log`, so the gate evidence does not cover the option tables. I ran them on Ubuntu 26.04.1 and all 10 pass.

## Findings

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:1106`, `targets/ubuntu-26.04/commands.toml:111`: `runuser -c TEXT` counts as a "command of its own", so the gate adds nothing. But that text goes to a shell, and it can open one that reads stdin. `runuser -c bash <<<'sudo -i'`, `unshare -r runuser -c bash <<<'sudo -i'` and `unshare -r runuser -c "rm -rf ~"` all stay `mutating`, not rejected, "not allowlisted", in both origins. For `script -c …` the floor comes from the `script` row; `runuser` has no row, so nothing supplies it. The base gives the same verdict, so this is a missed case and not a regression. The brief's invariant covers it ("whichever program opens the shell"), and it is undocumented: the gap lists at `docs/design/specs/policy-gate/v1.md:442` and `.oss-scanner/threat_model.md:479` name only `runuser -u USER`. Either give `-c`, `--command` and `--session-command` the unreadable-code floor, or add the form to both gap lists.
- NEEDS-HUMAN [impl] — `targets/ubuntu-26.04/commands.toml:120`: the entry lists only `fakeroot`. The same Ubuntu package also installs `/usr/bin/fakeroot-sysv` and `/usr/bin/fakeroot-tcp`. `fakeroot-sysv` ends in `${SHELL:-/bin/sh}` when it gets no arguments, and `echo 'echo RAN' | fakeroot-sysv` printed `RAN` here. `fakeroot-sysv <<<'sudo -i'` and `fakeroot-tcp <<<'rm -rf ~'` stay `mutating`, not rejected, while the `fakeroot` spelling is raised. Add both names, as was done for `gnuchroot` and the `setarch` aliases. I executed only the `sysv` variant.

## Minor notes (no decision needed)

- `docs/design/specs/policy-gate/v1.md:424` and `targets/ubuntu-26.04/commands.toml:98` say that a later `-b` can choose `batch` again after `-l`, `-r`, `-d` or `-c`. The upstream at 3.2.5 source does not do that: each of those options replaces the `getopt` string with one that has no `b` (`at.c:921`, `:929`, `:946`), so `at -l -b now` ends in `usage()`. The rule only over-raises, so it is safe, but the stated reason and the test comment above `at -l -b now` are wrong.
- `.oss-scanner/threat_model.md:523` points to what is said about opened shells "below"; that paragraph is above, at line 471.

## Attempted and could not refute

- **A lost finding.** 40,000 random commands in both origins (wrappers, openers, options, feeds, pipes, groups, functions, `exec <f`, the clean launcher), base against patched: no lower class, no lost rejection, no lost reason and no new "could not class".
- **Option arity.** The short-option strings in the installed `unshare`, `nsenter`, `script` and `runuser` binaries agree with the table, including `nsenter -S` and `-G`, where `--help` misleadingly shows an optional value.
- **Queries that still open a shell.** `at -V now` exits without queueing (`at.c:967-971`). `capsh ==` and `capsh =+` start nothing without a following `--`.
- **Other spellings.** `unshare ''`, `unshare --`, `fakeroot ''`, abbreviated long options, quoted or escaped names, `/bin/unshare`, `busybox unshare`, chained openers, background jobs, pipelines and command substitution are all raised.
- **"Must not change".** `chroot /mnt ls <<<'x'`, `sudo echo look at this`, `sudo unshare -r ls` and `sg`/`newgrp` keep their base verdicts.
- **Budget.** `chroot /mnt apt-get install` with 1,500 packages and 150 `chroot` lines classify as before. The new exhaustion starts at 12 chained `unshare sudo` and by 185 chained `unshare`, fails closed within about 0.05 s, and matches the spec text.

<!-- pdca:leaf-complete -->
