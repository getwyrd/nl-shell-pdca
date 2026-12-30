# Build notes: issue 24, ubuntu-26-04-sudo-pty-vectors (round 3)

## Status: NOT DONE. The guest captures are still missing.

The success criterion is **not met**. I could not reach the reference guest, so no prompt bytes
were observed. The corpus, the findings and `manual-validation.md` do not exist. I invented
nothing and copied nothing from documentation in place of an observation.

NEEDS-HUMAN external dependency: reference VM (C7 slices: sudo, VM tests) — the Do sandbox cannot connect to libvirt, so none of the 13 required cases was captured; the corpus, the findings and manual-validation.md do not exist and the success criterion is unmet

Preflight on 2026-12-29, from inside the sandbox:

- `qemu:///session`: "Unable to create lock '/run/user/1000/libvirt/libvirtd.lock': Read-only
  file system"
- `qemu:///system`: "Failed to create socket: Operation not permitted"

The VM is probably defined on the host. The driver runs the VM doctor row there before each Do
and holds the bundle if it fails, and this bundle was dispatched. That is an inference; I did
not see the probe run. I propose no new doctor row: the dependency is registered, and probes run
outside the leaf sandbox, so no row would catch this.

## What you need to decide

How the captures get made. Another rebuild without that ends here again.

1. **Recommended: run the script below on the guest**, then iterate to Do and put the path of
   its `captures/` folder in the rationale. Do can then write the corpus, the findings and the
   selected byte ranges. Check needs someone on the guest anyway, for two witnessed cases.
2. **Give the Do leaf access to the guest.** This is a sandbox change, so it is yours to make.
3. **Allow Do to boot its own throwaway Ubuntu 26.04 cloud image** in QEMU. I did not do this:
   the brief says an operator provides the guest, and to report if it is unreachable. It would
   need a network allowance for the image and would be slow, as the sandbox has no `/dev/kvm`.
   It would also not be the pinned guest.

**Do not accept this patch, and do not discontinue the bundle.** Merging it alone turns `main`
red. Discontinuing makes `pdca cleanup` close #24 as "not planned"
(`src/pdca_harness/cleanup.py:38-39` in nl-shell-pdca), and the brief wants it left open.

## What is in the patch, and why

`tests/test_sudo_pty_vectors.py:1-182` (new): the offline check of the replay contract. It is
the only one of the three deliverables that can be written honestly without a guest.

| Round | Patch | Gate that failed |
|---|---|---|
| 1 | this test | T3: the corpus is absent |
| 2 | empty | host-docs: git rejects an empty patch |
| 3 | this test, clearer failure | T3 again: the corpus is absent |

This clears round 2's failure with real content, and it knowingly brings back round 1's. The
brief requires the test to fail while the corpus is absent, so **no honest patch passes every
gate until the captures exist**. I chose the red that names the real gap over an empty patch,
which gave a green T3 that meant nothing and a git error that looked like a docs problem.

Changes since round 1's test:

- `:58-63`: a missing corpus now fails with one line saying the bytes must come from the
  reference guest, instead of a `FileNotFoundError` traceback in each of 18 tests.
- `:3-5`: the docstring no longer cites a findings file that does not exist.

Ruled out:

- **A findings page with no findings, or a procedure page in its place.** About 20 lines, and no
  gate would fail. That is the problem: the bundle would look finished with no evidence in it.
- **A placeholder corpus.** 13 short entries, and C4 would go green on invented bytes. Round 1's
  adversary showed the test cannot tell them from real ones.
- **Skip or xfail while the corpus is absent.** One line. The brief requires a failure.
- **Running sudo on this host.** The brief forbids it.

## Results

- **T3** (`run-suite.sh`): **FAIL**, 23 failed, 8458 passed, 2 skipped.
  - 18 are this test, all "sudo-pty-vectors.toml is missing".
  - 5 are in `test_teacher_client.py` and `test_teacher_endpoint.py`: `PermissionError` on
    sockets my sandbox blocks. Round 1's Check run, outside this sandbox, had only the 18.
- **C4** (`run-verify.sh`): exit 77, unverifiable, because there is no production file to revert.
- **host-docs**, same steps as the gate: pass. **T2 threat model:** pass, no watched path touched.
- **gitleaks** on the test file: no leaks. I did not run `pre-commit` itself, which would have to
  fetch its gitleaks hook from GitHub.

## Refuting my own test

- **(a) Genuine red? Half proven.** It fails in the test body without the corpus. It has never
  been green on a real corpus.
- **(b) Production path? No.** The file it checks does not exist yet. On synthetic bytes in
  memory it accepted a valid corpus and rejected all 17 broken ones. That shows the logic works
  and says nothing about Ubuntu.
- **(c) Fixture includes the fault? No.** That needs the guest capture.

By the role's rule the item is not done.

## Capture on the guest

The script covers all 13 required cases in 11 captures; the three cache cases share one PTY and
so one capture. It records output only, refuses to run outside a virtual machine, and repeats
any case where the password was echoed.

**Tested only against stub commands, never against real sudo-rs, su or pkexec.**

1. Revert the guest to its clean snapshot and note the snapshot ID.
2. Log in as a password-required test account with a disposable dummy password. Use one with no
   `*` in it, and not a string that could appear in normal output.
3. Save the script as `capture24.py`, run `python3 capture24.py`, and follow its prompts.
4. Also record the `Defaults` lines in the sudoers files, which need root to read. They give the
   configured timeout and timestamp scope.
5. Copy only the `captures/` folder off the guest, then discard the guest state. If the script is
   interrupted, its temporary folder still holds the dummy password.
6. In `captures/manual-validation.md`, fill in the snapshot ID. Leave the outcomes and byte
   ranges for Do, or fill them in yourself.
7. At Check, independently repeat or witness `sudo-default` and `sudo-option-over-env`.

```python
"""Capture the issue #24 cases. Run on the disposable Ubuntu 26.04 guest only."""
import datetime, getpass, hashlib, os, pathlib, pty, subprocess, sys, tempfile

if subprocess.run(["systemd-detect-virt", "--quiet", "--vm"]).returncode != 0:
    sys.exit("refusing: this is not a virtual machine")
password = getpass.getpass("Dummy password (used for the askpass helper and leak check): ").encode()
if not password:
    sys.exit("a dummy password is required")
out = pathlib.Path("captures")
out.mkdir()                                     # fails if it exists: never mix two runs
private = pathlib.Path(tempfile.mkdtemp())      # holds the password: never copy it off the guest
helper, marker = private / "askpass", private / "askpass-ran"
(private / "answer").write_bytes(password + b"\n")
helper.write_text(f"#!/bin/sh\n: >'{marker}'\ncat '{private}/answer'\n")
helper.chmod(0o700)

CACHE = """echo '== cold'; sudo true; echo "exit $?"
echo '== warm'; sudo true; echo "exit $?"
sudo -k
echo '== after-invalidation'; sudo true; echo "exit $?" """
CASES = [  # capture name, extra environment, command, what to do
    ("sudo-default", {}, "sudo true", "enter the password"),
    ("sudo-env", {"SUDO_PROMPT": "[nl-shell sudo 0123456789abcdef] password: "}, "sudo true",
     "enter the password"),
    ("sudo-option", {}, "sudo -p 'OPT: ' true", "enter the password"),
    ("sudo-option-over-env", {"SUDO_PROMPT": "ENV: "}, "sudo -p 'OPT: ' true",
     "enter the password"),
    ("sudo-askpass-configured", {"SUDO_ASKPASS": str(helper)}, "sudo -A true",
     "the helper answers; type only if asked"),
    ("sudo-askpass-unconfigured", {}, "sudo -A true", "enter the password only if asked"),
    ("sudo-pwfeedback", {}, "sudo true",
     "type 4 characters, press Backspace twice, press Ctrl-U, then enter the password"),
    ("sudo-cache", {}, CACHE, "enter the password each time you are asked"),
    ("su-baseline", {}, "su -c true", "enter the password; root is normally locked, so it may fail"),
    ("pkexec-baseline", {}, "pkexec true", "enter the password if asked"),
    ("doas-baseline", {}, "command -v doas && doas true", "enter the password if asked"),
]

def run(name, extra, command):
    """Run command on a new PTY; return its exit status and its output bytes."""
    data = bytearray()
    def read(fd):
        chunk = os.read(fd, 1024)
        data.extend(chunk)
        return chunk
    for key in ("SUDO_PROMPT", "SUDO_ASKPASS"):
        os.environ.pop(key, None)
    os.environ.update(extra)
    status = pty.spawn(["sh", "-c", "sudo -k\n" + command], read)
    return os.waitstatus_to_exitcode(status), bytes(data)

def dump(data):
    return "\n".join(f"{i:08x}  {data[i:i+16].hex(' '):<47}  "
                     + "".join(chr(b) if 32 <= b < 127 else "." for b in data[i:i+16])
                     for i in range(0, len(data), 16)) or "(no output)"

FACTS = """date -Is; locale; cat /etc/os-release; uname -r; systemd-detect-virt
dpkg-query -W sudo-rs sudo libpam-runtime libpam-modules util-linux login polkitd pkexec doas opendoas
sudo --version; tail -n +1 /etc/pam.d/sudo /etc/pam.d/su /etc/pam.d/common-auth"""
facts = subprocess.run(["sh", "-c", FACTS], stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout
report = ["# Guest captures for #24", "Snapshot ID: FILL IN", "Capture mode: pty.spawn, output only",
          f"Dummy password length: {len(password)}", "```\n" + facts.decode(errors="replace") + "```"]
for name, extra, command, action in CASES:
    print(f"\n### {name}: {action}")
    marker.unlink(missing_ok=True)
    while True:
        started = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
        code, data = run(name, extra, command)
        # feedback asterisks can sit between echoed characters, so look without them too
        if password not in data and password not in data.replace(b"*", b""):
            break
        print("### the password was echoed; discarded, repeating")
    (out / f"{name}.out").write_bytes(data)
    env = "".join(f"{k}={v!r} " for k, v in extra.items()).replace(str(private), "<private>")
    report.append(f"## {name}\n\n- Started: {started}\n- Command: `{env}{command.strip()}`\n"
                  f"- Exit status: {code}\n- Askpass helper ran: {marker.exists()}\n"
                  f"- SHA-256: {hashlib.sha256(data).hexdigest()}\n- Outcome: FILL IN\n"
                  f"- Replay byte range: FILL IN\n\n```\n{dump(data)}\n```")
(out / "manual-validation.md").write_text("\n\n".join(report) + "\n")
for path in private.iterdir():
    path.unlink()
private.rmdir()
print(f"\nDone: {out.resolve()}")
```

## For the findings, once written

- `.oss-scanner/threat_model.md:121-128`, as cited in the brief, is about target-folder trust on
  this base. The password and warm-cache rules start at lines 138 and 143.
- `08-crosscutting-concepts.md:148-150` has moved too. The `pwfeedback` claim is at line 206.

I read more than `brief.md` this round: the archived attempts its carry-forward names, including
their reviews, and the driver's source, to see how it handles a blocked Do.

`.scratch-24/` in the worktree is my untracked working folder, and it is not in the patch. The
captures in it are **stub output from testing the script, not evidence**.
