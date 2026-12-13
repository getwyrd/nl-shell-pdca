# Issue 204 build notes

**The directory fix passes its regression tests. Reference-lane sign-off remains open.** The installed release and both sudo package records selected the live audit. Nine scoped help probes returned sandbox diagnostics. Full C4 and T3 both failed in this process. The live test and its acceptance conditions are in `tests/test_gate_commands.py:694` and `tests/test_gate_commands.py:784`.

## Target and change

The cumulative patch targets `getwyrd/nl-shell` main at `0085a2d`. Its tree and the clean folded base `69aeda5` both have ID `7479be00f6ad7efaa233013750af117d964acb09`. I applied the source diff named in the latest carry-forward to the clean worktree before making the directory change. References below use the patched target unless identified as base references.

- The inventory records `/bin/sudo` and its setuid realpath at `targets/ubuntu-26.04/inventory.toml:584`. The package's executable directory is also present at `targets/ubuntu-26.04/inventory.toml:1754`. The `/bin/env` record demonstrates why resolved paths count for coreutils at `targets/ubuntu-26.04/inventory.toml:134`.
- I derived the 14 exact parent directories of all shipped `program.path` and `program.realpath` records and put them in the target policy at `targets/ubuntu-26.04/commands.toml:6`. This includes the package-helper directories as well as the two Cargo directories. The OpenSSH example is recorded at `targets/ubuntu-26.04/inventory.toml:1784` and exercised at `tests/test_gate_commands.py:171`. Equality against both inventory columns detects a missing or surplus directory at `tests/test_gate_commands.py:491`.
- The policy decoder requires a nonempty array of canonical absolute directories and rejects the filesystem root. The assessment uses a frozen set from that target and compares the lexical parent of a whole word by exact membership. Ordinary basename lookup, walker word eligibility and option classification use the existing paths. See `src/nl_shell/gate/rules.py:174`, `:196`, `:271` and `:296`. Relative and noncanonical policy spellings exercise decision C at `tests/test_gate_commands.py:438`. Section 4.1 documents exact matching at `docs/design/specs/policy-gate/v1.md:136`.
- Adding just the two Cargo names to the old Python constant would omit the inventoried helper at `targets/ubuntu-26.04/inventory.toml:1784` and put package layout in application code. Reading the inventory or resolving symlinks on each assessment would introduce a second runtime source for policy. The reviewed target file provides the runtime input at `src/nl_shell/gate/rules.py:199`. The harvester identifies files and resolves links at inventory time at `scripts/harvest_inventory.py:43` and `:87`. These boundaries follow `docs/design/adr/0023-os-targets.md:35` and `docs/design/adr/0029-bashwalker-for-the-gates-walk.md:31`.

## Refuting the test

**(a) Genuine red.** I restored the pre-iteration engine and policy together, leaving the final tests and every other source file in place. The project suite runner selected `test_inventory_path_arguments`. Eighteen cases failed at the public verdict assertion and six controls passed. Restoring the fix gave **24 passed**. The assertions cover class, rejection and reason for both origins at `tests/test_gate_commands.py:159` and `:177`. The six passing controls cover nonrecursive removal, a home directory and an unlisted child directory.

The complete-patch reversal is a separate measurement. I ran the project's C4 wrapper with `PYTEST_ADDOPTS='-k test_public_stub_verdicts -vv --tb=short'`. With the patch, all four passed. After C4 reversed production, all four ran and failed at `tests/test_gate_commands.py:47`. C4 reported `ran 4, failed 4, setup errors 0, import/collection errors 0` and restored the patch. The scoped C4 log is `.pdca-do/c4-public.log:23`. The unfiltered C4 result appears below.

| Public assessment | Reverted (class, rejected) | Patched (class, rejected) |
| --- | --- | --- |
| Typed recursive removal | mutating, false | destructive, false |
| Typed ordinary sudo | mutating, false | privileged, false |
| Proposed sudo stdin option | mutating, false | privileged, true |
| Typed sudo stdin option | mutating, false | privileged, true |

**(b) Production path.** The path table calls public `gate.classify` with the shipped target at `tests/test_gate_commands.py:51`. The public stub cases use the CLI with an explicitly selected target and nonmatching OS. The scripted interactive method constructs the real REPL with its production kwargs and captures its assessment at `tests/test_gate_commands.py:15` and `:45`. These routes reach the real command engine at `src/nl_shell/gate/__init__.py:195` and `src/nl_shell/gate/rules.py:622`. The inputs are assessed as strings.

**(c) Fixture includes the fault.** The tests use complete unknown-wrapper argv with literal Cargo paths, recursive and nonrecursive operands, a shell option, and piped and unpiped input. A separate pipe-only case makes stdin attribution observable without the forbidden option. Exact verdicts include the lexical normalization and off-directory controls at `tests/test_gate_commands.py:163` through `:174`. The test reads the shipped policy and inventory at `tests/test_gate_commands.py:483`. Running with the old directory logic produced ordinary mutation for all eighteen protective cases.

## Verification on this host

| Run through the project runner | Observed result |
| --- | --- |
| Command-policy test file | 592 passed, one failed, zero skipped. The failure was `test_reference_live_usage`. |
| Requested live-only run as uid 1000 | `PYTEST_ADDOPTS='tests/test_gate_commands.py -k live_usage -vv --tb=short'` through `engine/scripts/run-suite.sh`. One failed, 592 deselected. 69 option sets matched, four permission exclusions validated, nine scopes failed. |
| Full C4 | 1,366 passed, 52 failed, one skipped, zero collection or setup errors. C4 stopped on the patched leg. The focused C4 reversal above supplies the named assertion evidence. |
| Full T3 | 2,045 passed, 53 failed, two skipped. Failures occurred in the live test, one reader test, 49 teacher-client tests and two endpoint tests. The skips were the VM-only command-provider test and unavailable IPv6 loopback. |
| Target pre-commit | The installed `git hook run pre-commit` passed both configured gitleaks checks on the cumulative staged patch. The forbidden-filename check matched no files. The hook configuration is `.pre-commit-config.yaml:17` and `:23`. This target configures no formatter hook. |
| Target documentation | Six checker tests passed, immutability passed, 91 relative links had zero failures and the index validated 30 ADRs. The configured host-docs command used a temporary index under the worktree. |

Run evidence is in the worktree at `.pdca-do/paths-reverted.log:131`, `.pdca-do/paths-restored.log:3`, `.pdca-do/c4-public.log:91`, `.pdca-do/live.log:14`, `.pdca-do/c4.log:2364`, `.pdca-do/t3.log:179`, `.pdca-do/pre-commit.log:1` and `.pdca-do/host-docs.log:9`. The gates are configured in the harness at `pdca.toml:960`. Git staging, scratch files, and pytest temporaries were isolated under the supplied worktree. A fresh index initialized from `origin/main` accepted the full patch with Git whitespace checks enabled. The resulting index matched the edited files, and the bundled test was byte-identical to the worktree file.

NEEDS-HUMAN external dependency: reference-usage-context — the lane user needs genuine package help with the reference host's UID mapping, setuid semantics and audit interface. The live audit ran and nine scopes could not supply usable help.

```toml
[[doctor.checks]]
id = "reference-usage-context"
cmd = '''
python3 - <<'PY'
import os
import subprocess
checks = {
    "/usr/bin/sudo": "--stdin", "/usr/bin/sudo-rs": "--stdin", "/usr/bin/sudo.ws": "--stdin",
    "/usr/bin/sudoedit": "--help", "/usr/bin/sudoedit-rs": "--help",
    "/usr/bin/chage": "--list", "/usr/bin/gpasswd": "--delete",
    "/usr/sbin/mount.cifs": "user=", "/usr/sbin/mount.smb3": "user=",
}
assert os.getuid() != 0
for path, token in checks.items():
    probe = subprocess.run([path, "--help"], cwd="/", stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                           timeout=5, env={"LC_ALL": "C", "PATH": "/usr/bin:/usr/sbin"})
    if token not in probe.stdout:
        raise SystemExit(f"{path} lacks its usage entry {token}")
PY
'''
hint = "Run Check as the ordinary user on the provisioned Ubuntu host with its native package ownership, setuid modes and audit interface visible."
level = "MISSING"
```

The release was `26.04.1 LTS (Resolute Raccoon)`. Both sudo package records satisfied `tests/gate_usage.py:24`. The five sudo/sudoedit scopes reported “no new privileges”, chage and gpasswd could not open the audit interface, and both CIFS aliases reported unavailable setuid-root operation. The process reported `NoNewPrivs: 1`, and the namespace presented the sudo executables and `/etc/sudo.conf` as owned by UID 65534. The audit accumulated the failures at `tests/test_gate_commands.py:787`.

NEEDS-HUMAN external dependency: local-test-sockets — the lane must permit local Unix and loopback socket tests. The sandbox denied socket operations with EPERM, blocking full C4 and T3 and causing the IPv6 skip.

```toml
[[doctor.checks]]
id = "local-test-sockets"
cmd = '''
python3 - <<'PY'
import socket
import tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as folder:
    for family, address in [(socket.AF_UNIX, str(Path(folder) / "probe")),
                            (socket.AF_INET, ("127.0.0.1", 0)),
                            (socket.AF_INET6, ("::1", 0))]:
        with socket.socket(family, socket.SOCK_STREAM) as listener:
            listener.bind(address)
            listener.listen(1)
PY
'''
hint = "Use the normal reference test lane with local Unix, IPv4 and IPv6 sockets available."
level = "MISSING"
```

For sign-off, run the configured unfiltered C4 and T3 wrappers on the provisioned lane as its ordinary user with the bundle and patched worktree selected. C4 should pass the patched leg with zero skips, then report the four public failures on reversal. Confirm the live-only selection passes there. The probes, scope equality and final coverage assertions are at `tests/gate_usage.py:33`, `tests/gate_usage.py:166` and `tests/test_gate_commands.py:784`.

## Source map for the cumulative patch

| Change | Target anchors |
| --- | --- |
| CLI prompt and target selection passed to both startup paths | `src/nl_shell/cli.py:56`, `:103`, `:111`. Trusted root and containment peer at `src/nl_shell/targets.py:28` and `:145`. |
| REPL selection, fallback assessment, and confirming re-assessment | `src/nl_shell/repl.py:152`, `:169`, `:186`, `:199`, `:246`, `:268`, `:322`, `:338`. Standalone confirmation and injected protocol at `src/nl_shell/confirm.py:41`, `:69`, `:82`. |
| Decision C and command composition into shell verdicts | `src/nl_shell/gate/__init__.py:140`, `:148`, `:159` and `:195`. Base integration sites at `src/nl_shell/gate/__init__.py:143` and `:199`, with the old command stub at `src/nl_shell/gate/rules.py:26` on main. |
| Command grammar, floors, stdin, uncertain argv, find actions and option scanning | `src/nl_shell/gate/rules.py:63`, `:80`, `:174`, `:244`, `:296`, `:367`, `:510`, `:538`. Reviewed rows start at `targets/ubuntu-26.04/commands.toml:24`, vectors at `targets/ubuntu-26.04/gate-vectors.toml:81`. |
| Inventory and audit evidence | `scripts/harvest_inventory.py:20`, `:43`, `:87`, `targets/ubuntu-26.04/inventory.toml:1`, `tests/gate_usage.py:166`, `:214`, `:273`, `:299`, `:352`. Versioned records at `tests/fixtures/gate-usage/exceptions.toml:1`, `tests/fixtures/gate-usage/packages.toml:1`, `tests/fixtures/gate-usage/restricted-scopes.toml:4`. |
| Published boundaries and gaps | `docs/design/specs/policy-gate/v1.md:127`, `:136`, `:162`, `:310` and `.oss-scanner/threat_model.md:231`. |
| Direct, synthetic-target and end-to-end caller migrations | `tests/test_agent_loop.py:151`, `tests/test_backend.py:135`, `tests/test_charsafety.py:71`, `tests/test_gate_words.py:29`, `tests/test_input_modes.py:79`, `tests/test_policy_gate.py:57`, `tests/test_repl.py:35`, `tests/test_targets.py:149`, `tests/test_teacher_client.py:737`, `tests/test_teacher_endpoint.py:95`, `tests/test_turn_pipeline.py:126`. |
