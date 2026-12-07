## Summary
**User impact:** On Ubuntu 26.04, every command nl-shell proposes, including
plainly harmless ones like `cat notes.txt` or `pwd`, asks for confirmation.
No reviewed list exists yet of the commands that are safe to run without asking.
This PR changes nothing users see today. It adds that list for review, so
the later work that turns it on has vetted data to start from.

This PR adds a small, conservative read-only allowlist for the Ubuntu 26.04
target, a test that pins it, and a written rule for when that file may be
trusted. It does not enable the list, and nothing new runs without a confirm.

Reported in [#139](https://github.com/getwyrd/nl-shell/issues/139).

## What to look at
- **The data:** `targets/ubuntu-26.04/allowlist.toml` has 21 entries: `cat`, `head`,
  `wc`, `ls`, `realpath`, `readlink`, `basename`, `dirname`, `cut`, `base64`,
  `md5sum`, `sha256sum`, `pwd`, `echo`, `dirs`, `uname`, `nproc`, `hostname`,
  `date`, `env` and `printenv`. Each entry cites its Ubuntu 26.04 manual page
  (or the Bash reference for builtins) and explains how it was narrowed.
- **What was left out, and why:** see the "Deliberate deferrals" block in the
  same file. This is the part most worth a second opinion.
- **The trust rule:** see the new entry in the Trusted list of
  `.oss-scanner/threat_model.md`, which matches the header of the allowlist.
- **Try it:** `pytest tests/test_target_allowlist.py`. It needs no extra
  packages and runs no commands.

**Deliberate trade-off to confirm.** This data is narrower than the examples
in the policy-gate/v1 spec. With it, conformance rows 1, 2, 3, 5, 6, 28, 41 and
52 (e.g. `ls -la`, `du -sh ~/*`, `systemctl status ssh`, `grep -r token ~/src`)
and the `cd` note would still ask for confirmation, although the spec expects
read-only. The allowlist lists each row. Making a command stricter is allowed
within v1, but the rows are normative, so #12/#198 must settle them with a
versioned spec and vector update before this target's gate vectors can pass.

**Open questions for the entry review:**
- `df` is left out because it can reach network mounts. But `ls`, `cat`,
  `realpath` and `readlink` accept any path, and that path could sit on
  NFS or autofs. #198 should decide whether the "no network" rule covers
  network-backed *paths*. If it does, path readers need a remote-mount rule.
  If not, the `df` comment should say why `df` is different.
- `echo -e` and `base64 -d` can print raw terminal escape sequences. They rely
  on the output-rendering filter, which must be in place before live use.
  Reviewers may prefer to drop `-e`.

## Root cause
policy-gate/v1 §6.1 (`docs/design/specs/policy-gate/v1.md:142`–145) requires
one `allowlist.toml` per target and says that a target without one starts
empty. `targets/ubuntu-26.04/` had no such file, so there was nothing reviewed
for the consumer in #12/#198 to load. The spec also left the trust anchor for
target data undecided.

## Fix
- `targets/ubuntu-26.04/allowlist.toml` (new) uses only the §6.2 entry fields
  (`v1.md:146`–151). Each "flags" row from §6.4 is derived from the named
  command's Resolute manual and narrowed under §6.3 (`v1.md:152`–153). Commands
  are left out when they do NSS name lookups (`stat`, `id`, `ls -l`), start
  pagers or helpers (`less`, `man`, `systemctl`, `journalctl`, `dpkg`), depend on
  unchecked environment variables (`ps`/`PS_FORMAT`, `file`/`MAGIC`, apt/`APT_CONFIG`)
  or can echo secrets (`history`). The same applies to forms §6.2 cannot pin
  exactly: `--color`'s optional attached value, uutils `tail`/`uniq` `+N`
  parsing, and grep/jq/tr non-file operands. `env`, `printenv`, `hostname` and
  `date` take no operands, so the setter forms cannot be used.
- For #198, the comments on the stdin readers say that `-`, `/dev/stdin`,
  `/dev/fd/0` and `/proc/self/fd/0` must not count as file operands under the §2
  keyboard-sink rule. So `cat -` must be treated like bare `cat` (vector 19).
- `.oss-scanner/threat_model.md` Trusted list gets the deployment decision: the
  system package's installed `targets/` root, located from the installed
  application (never cwd, user config or a checkout). The whole selected folder
  is covered: `target.toml`, `allowlist.toml`, `sensitive.toml`, prompts and
  conformance inputs. It must be root-owned and protected against non-root
  writes, ancestor swaps and symlink replacement. There is no fallback to another
  target, and if verification fails, nothing is read-only. This PR records the
  decision only. It adds no loader.
- `tests/test_target_allowlist.py` (new) compares the shipped file against
  independent literal expectations and forbidden shapes.

No grammar change, §7 change or loader was added. Extending the schema would
revise §6.2, and revising live checks is a v2 change (`v1.md:239`–244). An
in-folder digest cannot prove the folder is trusted.

## Verification
- **Claim:** nothing new runs without a confirm.
  **Checked:** `src/nl_shell/gate/rules.py:26`–28 (`classify` always returns
  `mutating`/not-allowlisted) and `src/nl_shell/gate/live.py:12`–19 (`resolve`
  downgrades any read-only verdict) on `main` (`da545f6`). Neither file is
  touched.
- **Claim:** the data uses only §6.2 fields, with the exact reviewed values.
  **Checked:** `docs/design/specs/policy-gate/v1.md:146`–151 against the schema and
  type checks at `tests/test_target_allowlist.py:125`–154. The expected entries
  are literals at `tests/test_target_allowlist.py:8`–68, written separately from
  the TOML.
- **Claim:** the dangerous shapes are excluded. This covers every §6.4 negative
  family plus `history -a/-w/-c/-d`, `ss -K`, `file -C`, `hostname -F/-b`,
  `date -s/--set` and `sort -T`.
  **Checked:** `OMITTED`, `FORBIDDEN_OPTIONS` and `FORBIDDEN_SUBCOMMANDS` at
  `tests/test_target_allowlist.py:69`–121, against `v1.md:156`–185.
- **Claim:** the trust decision fits the existing model.
  **Checked:** it is added after the Trusted list at
  `.oss-scanner/threat_model.md:97`–109. Today's checkout selection is not a trust
  boundary: `src/nl_shell/targets.py:1`–12, 27–29 and 145–169. The package-owner
  check (`targets/ubuntu-26.04/target.toml:25`, `v1.md:197`–199) stays a separate
  check.
- **Test:** `tests/test_target_allowlist.py`. On `main` it fails at line 126
  (`missing shipped Ubuntu policy`). It passes with this change.
- **Full suite:** it ran to `tests/test_reader.py:291` (897 passed, 1 skipped)
  and stopped there because the build sandbox blocks loopback IPv4 sockets.
  Unpatched `main` fails the same way in that sandbox. The full suite was not
  run green in an environment that allows loopback sockets.
- **Still needed:** a human security review of each entry against its cited
  manual (required for new allowlist entries by Versioning, `v1.md:241`–242), and
  approval of the installed-package trust anchor.

Fixes #139
