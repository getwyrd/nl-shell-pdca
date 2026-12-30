## Summary
**User impact:** some everyday programs open a shell of their own when you give them no command, and that shell runs whatever is fed to it. The safety check did not notice. A command that feeds `sudo -i` or `rm -rf ~` to `unshare`, `chroot` or `at`, whether you typed it or the model proposed it, was rated as an ordinary change and was not refused.

This change makes the check treat that input as code: it is rated at least destructive, what can be read in it is judged, and input that asks for elevation is refused.

Reported in [#339](https://github.com/getwyrd/nl-shell/issues/339).

**Merge order:** draft PR #346 (for #198) changes the same gate files and conflicts with this one in `src/nl_shell/gate/rules.py`. Neither depends on the other, but whichever merges second needs a rebase and a new test run.

## What to look at
The heart of it is one question: will this command open a shell that reads the input? These examples are only classified, never run:

- `unshare <<<'sudo -i'` and `at now <<<'sudo rm -rf /'`: now privileged and refused.
- `echo 'rm -rf ~' | unshare`: now destructive. The piped text itself is not read.
- `unshare ls`, `chroot /mnt ls`, `at -l`: unchanged.
- `chroot "$dir" tee f <<<'sudo ls'`: the input goes to `tee`, so it is destructive but not refused.

Deliberate trade-offs and new refusals to weigh:

- A quoted value can itself be an option. With `o=--skip-chdir`, `chroot "$o" /srv <<<'sudo -i'` opens a shell that reads `sudo -i`; it is rated destructive but not refused, and no elevation is shown.
- The text is judged cautiously, so `unshare <<<'which sudo'` is refused.
- `sudo unshare` or `sudo chroot /mnt` at the terminal opens a root shell and is now refused when the model proposes it.

## Root cause
A program without a row in the target data was only "not allowlisted", and a row without a command only added a fixed verdict. Literal stdin was assessed for the reviewed clean Bash launch alone, so text read by a shell that another program opens was never looked at.

## Fix
- `targets/ubuntu-26.04/commands.toml` gets an `opens_shell` table: `unshare`, `nsenter`, `chroot`/`gnuchroot`, `setarch` and its aliases, `script`, `at`/`batch`, `runuser`, `fakeroot` and its two variants, and `capsh`.
- `src/nl_shell/gate/rules.py` decides whether such a shell may open, including when some words are not literal, and adds the destructive floor. `src/nl_shell/gate/__init__.py` assesses the literal feed under the same work limits as the outer command. Verdicts are only added to.
- Policy-gate v1 §4.1 (with the review of the other Ubuntu 26.04 programs), the threat model, architecture §8.3 and the gate vectors are updated.
- Deeply nested openers can now exhaust the work allowance and are then rejected.

Known limits, beyond the open gaps listed in the spec:

- A literal `@` inside a quoted `"$(…)"` or `"${…}"` before the command can cause a false refusal: `chroot "$(printf /srv/root@v1)" cat <<<'foo > bar'`, or `at -q "$(printf %.1s a@b)" -l <<<'sudo ls'`.
- From reading the code (not run): a directory change by a wrapper in front of the opener (`env -C /dev unshare <<<'echo x > sda'`, `find … -execdir`) is not seen, so that relative redirect is not refused. It was not refused before either.

## Verification
- **Claim:** literal input to an opened shell is judged as code, for typed and proposed commands.
- **Checked:** `src/nl_shell/gate/rules.py:1171` (`open_shell`) and `src/nl_shell/gate/__init__.py:304-318` (nested assessment with the shared budgets).
- **Claim:** a visible command keeps the floor without its input being judged, and a proven listing mode of `at` reads no script.
- **Checked:** `src/nl_shell/gate/rules.py:1248-1299` (`reads_no_script`, `shows_command`, `names_shell`).
- **Claim:** the programs under review each have an entry or a written reason.
- **Checked:** `targets/ubuntu-26.04/commands.toml:47-133` and `docs/design/specs/policy-gate/v1.md:498-523`.
- **Test:** `tests/test_gate_opened_shell_stdin.py` (both origins, through `nl_shell.gate.classify`). Without the fix 594 of 857 tests fail; with it all 857 pass (10 reference-host tests skipped).
- **Suite:** 9320 passed, 12 skipped.

Fixes #339
