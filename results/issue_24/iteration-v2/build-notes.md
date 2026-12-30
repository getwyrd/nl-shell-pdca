# Build notes: issue 24, ubuntu-26-04-sudo-pty-vectors (round 2)

## Status: NOT DONE. `patch.diff` is empty on purpose.

The success criterion is **not met**, for the same reason as round 1: I could not reach the
reference guest, so there are no observed bytes to ship. The corpus, the findings and
`manual-validation.md` do not exist. Nothing was invented, and nothing was copied from
documentation in place of an observation.

NEEDS-HUMAN external dependency: reference VM (C7 slices: sudo, VM tests) — the Do sandbox cannot connect to libvirt, so none of the 13 required cases was captured; the corpus, the findings and manual-validation.md do not exist and the success criterion is unmet

**How to read the gates this round:**

- **T3 green is not progress.** It only says the unpatched base is green.
- **host-docs will fail, and it is gating.** It runs `git apply --cached` on the patch, and git
  rejects an empty file: "No valid patches in input". That is not a docs problem. I did not
  pad the patch to get past it.
- **C4 is unverifiable:** "bundle has no patch.diff".

**Do not accept or discontinue this bundle.** The brief says #24 stays open, but `pdca cleanup`
closes the issue as "not planned" for both outcomes (`src/pdca_harness/cleanup.py:38-39` in
nl-shell-pdca). Leave it at sign-off until the captures exist, then iterate to Do.

## What you need to decide

How the guest gets captured. Rebuilding again without a change will end here a third time.

- **Recommended: you capture on the guest** with the steps below, then iterate to Do and put
  the path of the captures in the iterate rationale. Do can then write the corpus and
  findings from them. Check needs someone on the guest anyway, to witness two cases.
- **Or give the Do leaf access to the guest.** That is a sandbox change, and yours to make.

## The guest probably exists

Round 1 recorded this as unknown. The brief names the VM row, and the driver runs that row's
probe on the host before every Do, holding the bundle if it fails
(`src/pdca_harness/plan_policy.py`, `dependency_reasons`; the default is `hold`, and
`pdca.toml` does not override it). The bundle was dispatched, so `virsh dominfo
nl-shell-26.04` most likely succeeded on the host. This is an inference; I did not see the
probe run. It would show only that the domain is defined, not that it boots or has a suitable
test account.

From inside the sandbox on 2026-12-29:

- `qemu:///session`: "Unable to create lock '/run/user/1000/libvirt/libvirtd.lock': Read-only
  file system"
- `qemu:///system`: "Failed to create socket: Operation not permitted"

I propose no new doctor row. The VM row is registered, and doctor probes run outside the leaf
sandbox, so no row could have caught this.

## What changed since round 1, and why

Round 1 put the validator test in the patch without the corpus. The brief requires that test
to fail when the corpus is absent, so T3 had to go red, and merging it would have broken
`main`.

- **`patch.diff`** is now empty. Nothing here can land without the captures. This clears the T3
  failure by withdrawing the test, not by making it pass.
- **`tests/test_sudo_pty_vectors.py`** ships beside the patch, not in it. It is round 1's file,
  unchanged; that review found no defect in it. It belongs in the patch together with the
  corpus.

Ruled out:

- **Same patch again:** 18 failures in T3, the rejected result.
- **Skip or xfail while the corpus is absent:** one line, and T3 goes green, but the brief
  requires a failure in the test body, and it would hide the gap on `main`.
- **A placeholder corpus:** the test would pass on made-up bytes. Round 1's adversary showed
  that it cannot tell them from real ones.
- **No `patch.diff` at all:** the driver then copies nothing into the bundle, so this report
  would not reach you.
- **Running sudo on this host**, although it is Ubuntu 26.04 too: the brief forbids it.

## Results

- **New test, no corpus:** 18 of 18 fail in the test body with `FileNotFoundError`.
- **C4** (`run-verify.sh`): exit 77, "bundle has no patch.diff".
- **host-docs:** I ran only its `git apply --cached` step, which exits 128 on the empty patch.
- **T3** (`run-suite.sh`) on the unpatched base `2ea4d5e`: 5 failed, 8458 passed, 2 skipped.
  The five are in `test_teacher_client.py` and `test_teacher_endpoint.py`; my sandbox refuses
  the sockets they open. Round 1's gate run, outside this sandbox, had no failures in them
  (8463 passed), so expect T3 to be green at Check.
- **gitleaks** on the test file: no leaks. The full pre-commit set was not run; there is
  nothing to commit.

## Refuting my own test

- **(a) Genuine red? Yes, but only half the proof.** It fails without the corpus. It has never
  been seen green on a real one.
- **(b) Production path? No.** The file it checks does not exist yet. On an in-memory corpus of
  synthetic bytes, the checker accepted the valid form and reported all 17 breakages. That
  shows the logic works and says nothing about Ubuntu.
- **(c) Fixture includes the fault? No.** That needs the guest capture.

By the role's rule the item is not done.

## Capture steps, on the disposable guest only

1. Revert to the clean snapshot. Record its ID, the date, the locale, the `Defaults` lines in
   sudoers, the PAM files for sudo and su, and `dpkg-query -W` for sudo-rs, libpam-modules,
   libpam-runtime, util-linux, login, polkitd, pkexec and doas (note any not installed).
2. Use a password-required account with a disposable dummy password. Record its length only.
3. Save this as `capture.py`. It gives the command a real PTY and records output only, with no
   header lines to strip. I tested it here on a harmless no-echo prompt, not on sudo.

   ```python
   import os, pty, sys
   with open(sys.argv[1], "wb") as out:
       def read(fd):
           data = os.read(fd, 1024)
           out.write(data)
           return data
       status = pty.spawn(sys.argv[2:], read)
   print("exit", os.waitstatus_to_exitcode(status))
   ```

4. Run `sudo -k`, then `python3 capture.py <id>.out <command>`, for each case. Unset
   `SUDO_PROMPT` and `SUDO_ASKPASS` unless the row sets them.

   | Case | Command after `capture.py <id>.out` |
   |---|---|
   | `sudo-default` | `sudo true` |
   | `sudo-env` | `env 'SUDO_PROMPT=[nl-shell sudo 0123456789abcdef] password: ' sudo true` |
   | `sudo-option` | `sudo -p 'OPT: ' true` |
   | `sudo-option-over-env` | `env 'SUDO_PROMPT=ENV: ' sudo -p 'OPT: ' true` |
   | `sudo-askpass-configured` | `env SUDO_ASKPASS=/path/to/helper sudo -A true`; the helper also touches a marker file |
   | `sudo-askpass-unconfigured` | `sudo -A true` |
   | `sudo-pwfeedback` | `sudo true`; type a few characters, erase some, then enter the password |
   | `su-baseline` | `su -c true` |
   | `pkexec-baseline` | `pkexec true` |
   | `doas-baseline` | `sh -c 'command -v doas'`; if present, capture `doas true` |

   The three cache cases must share one PTY, so take them in one capture:

   ```sh
   python3 capture.py sudo-cache.out sh -c '
     echo "== cold"; sudo true; echo "exit $?"
     echo "== warm"; sudo true; echo "exit $?"
     sudo -k
     echo "== after-invalidation"; sudo true; echo "exit $?"'
   ```

   They then share one digest and differ in byte range. The contract does not forbid that, but
   it is my reading of it.
5. Search every capture for the dummy password. Discard and repeat any that contains it.
6. In `manual-validation.md`, record for each case the command, the exit status, the outcome,
   `xxd <id>.out`, `sha256sum <id>.out` and the byte range to replay. The corpus value is
   `xxd -p -s <offset> -l <length> <id>.out | tr -d '\n'`.
7. At Check, independently repeat or witness `sudo-default` and `sudo-option-over-env`.

## For the findings, once written

The brief cites `.oss-scanner/threat_model.md:121-128` for the password and warm-cache rules.
On this base those lines are about target-folder trust; the rules are at lines 138-150.
