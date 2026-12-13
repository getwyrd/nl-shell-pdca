**Task under review (issue 204, `gate-command-table-engine`):** replace the command-layer stub that calls every invocation `mutating` / "not allowlisted" with a data-driven command table for the Ubuntu 26.04 target (builtin floors, destructive and elevating commands, §5 rejections, decisions A–D), backed by a mandatory live host-usage audit.

**Outcome: not acceptable as it stands.** The gating T3 suite is red because of the patch, and the classifier refuses everyday inputs the brief does not ask it to refuse (`cat /etc/passwd` as a proposal, `"$EDITOR" notes.txt` as typed input). The repro, the red→green and the live audit all hold up on independent re-run.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief is falsifiable and its binding cases are testable; two behaviours it leaves open (whether a typed unreadable command word is rejected, whether path arguments count as "naming" a command) drive the C5 findings and should be pinned before the next round. |
| C2 Reproduction (red pre-fix) | PASS | Re-run on the pre-fix tree: `rm -r build`, `sudo true` (typed) and `sudo -S true` (proposal) all return `mutating`, "not allowlisted", `rejected=False`, as the brief's repro states. |
| C3 Change | FAIL | The diff strips a backslash from two unrelated doc lines (`docs/design/specs/policy-gate/v1.md:414`, `.oss-scanner/threat_model.md:20`; `patch.diff:9-10`, `:173-174`), so the spec and threat model now misdescribe bash escaping and the raw-bash input prefix. |
| C4 Verification (red→green) | PASS | Independently reproduced: 283 passed with the patch, 113 of 283 failed with `src`, `targets` and `scripts` reverted, no collection errors, and the live audit executed (not skipped) on a host matching the recorded release. This covers the two bundle files only; the full suite is T3. |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | The classifier over-rejects against the brief's own text and leaves one §5 bypass: argument basenames reject `cat /etc/passwd` proposals (`src/nl_shell/gate/rules.py:301`), every typed variable command word is refused (`rules.py:271`, `:338`), and typed `nice -5 sudo -S true` escapes the stdin-option ban (`rules.py:388`). Details in findings 2–5. |
| T1 Structure | PASS | Files land where the brief's deliverable boundary puts them, `parse.py` and dependencies are untouched, and production code is about 33 KB against the 150 KB threshold; binary-specific literals remain in `rules.py:290-296`, `:406-409`, `:436-440`. |
| T2 Shape | PASS | Gate log shows the threat model was updated alongside the security-relevant paths (`gate-logs/T2-threat-model.log`); the corrupted line 20 in that file is counted under C3. |
| T3 Runtime | FAIL | Reproduced in a fresh venv: 1 failed, 1608 passed, 1 skipped. `tests/test_targets.py:680` forbids OS names in package code and the patch adds two (`src/nl_shell/gate/command_table.py:1`, `:14`); this is a patch defect, not a host fault. |
| T4 Contribution | N/A | The contribution audit is deferred by design: `pr-description.md` is drafted after Check and the gate re-runs at publish. The host-docs row passes per its log, and the prior-art check holds: no open PRs, and the only closed-unmerged PR (#227) touches a workflow file. |
| T5 Judgment | NEEDS-HUMAN | Decide whether this slice may rewrite spec norms: §4's enumerated destructive list becomes prose and loses the truncating-redirect clause (`patch.diff:63-68`), and spec vector row 16 flips to typed-rejected (`targets/ubuntu-26.04/gate-vectors.toml:48`) while `v1.md:342` still says "mutating at least". |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the rejection surface is usable: proposals such as `sudo ls -la /root` and `sudo apt-get install -y x` are refused as "undeclared inner option" (brief-sanctioned, `rules.py:319-321`), while `reboot`, `shutdown -h now`, `userdel -r bob`, `rsync --delete` and `ssh host 'rm -rf /'` stay `mutating`. |

## Findings

All verdicts below were observed by calling `nl_shell.gate.classify` on the patched tree; none of the strings was executed.

### 1. T3 is red because the patch puts the OS name in package code (gating)

- `src/nl_shell/gate/command_table.py:1` (docstring "Ubuntu reference target") and `:14` (`TARGET = "ubuntu-26.04"`) trip `tests/test_targets.py::test_no_os_name_in_package_code` (`tests/test_targets.py:677-689`).
- The failure is deterministic: both harness attempts and my own run fail on the same assertion.
- Rewording the docstring is not enough; line 14 hard-codes the target id. The fix has to source the id without a literal, and the brief forbids cwd, environment and CLI wiring as selectors, so the builder should say which route it took.

### 2. Path arguments are matched by basename against elevating rows

`Classifier.conservative` takes the basename of every argument (`rules.py:301`), so a data file named like a command counts as that command.

| Proposal | Before | After |
|---|---|---|
| `cat /etc/passwd` | `mutating`, not rejected | `privileged`, rejected |
| `grep root /etc/passwd` | `mutating`, not rejected | `privileged`, rejected |
| `cat /etc/crontab` | not checked | `privileged`, rejected |
| `grep mount /etc/fstab` | not checked | `privileged`, rejected |
| `cd mount` | not checked | `privileged`, rejected |
| `which sudo` | not checked | `privileged`, rejected |

- Typed `cat /etc/passwd` becomes `privileged`.
- The brief scopes the basename lookup to command words under decision D and says "Do not extend D to every argument of an opaque outer command".
- The brief's accepted over-raise is for "ordinary prose arguments naming commands"; `/etc/passwd` is a path, not a command name.
- No test covers a path argument whose basename collides with a row.

### 3. Every typed command with a variable command word is refused

- Typed `$runner true`, `"$EDITOR" notes.txt`, `$HOME/bin/tool x`, `${CC:-gcc} x.c`, `$(which python3) x.py` and `echo hi | $pager` all return `privileged`, `rejected=True`, with the reason "sudo-family invocation receives a possible stdin feed".
- Before the patch these were `mutating`, not rejected. `v1.md:45` defines rejected as "cannot be confirmed or run at all", and the gate is already wired into the REPL (#263).
- Cause: the walker publishes `stdin.kind == "unknown"` whenever the command word is non-literal (it reports `terminal` for `ls` and `sudo true`). `_feed` passes that through (`rules.py:93-95`, `:127`), and `sudo_feed` treats `unknown` as a feed (`rules.py:271`) on the decision-D path (`rules.py:338`).
- Appending `</dev/null` makes the same command acceptable, which shows the rejection is about the missing stdin fact, not about a feed.
- The brief's typed D case is `$runner -S true`, rejected for the sudo input-option rule; that implies a plain typed `$runner true` is `privileged` but runnable. No test pins that case.
- The patch flips existing typed expectations to match (`tests/test_policy_gate.py:192-193`, `:213`, and spec vector row 16).

### 4. A typed §5 bypass through an unknown wrapper option

- Typed `nice -5 sudo -S true` returns `privileged`, not rejected; `nice -n 5 sudo -S true` is rejected for the forbidden stdin option.
- `/usr/bin/nice -5 /usr/bin/true` exits 0 on this host, so the legacy form is real, but the `nice` row does not declare it (`targets/ubuntu-26.04/commands.toml:657-667`).
- An uncertain scan only applies the sudo option check when the row itself is in the §5 family (`rules.py:388`). The brief's invariant says an unproven command boundary must not erase a rejection.
- The live audit cannot catch this because `nice --help` does not advertise the numeric form.
- Related, for the human rather than the builder: typed `sudo $'-S' true` is not rejected either, because non-literal words are skipped in the option check (`rules.py:284`). The brief restricts ANSI-C decoded text to decision A's raise, so this looks like an accepted boundary, but it is not documented as one.

### 5. Misleading reason on plain `rm`

- `rm x` and `rm -f x` stay `mutating` but carry the reason "recursive removal".
- The row's `reason` is added at the row floor for every invocation (`rules.py:356-357`, `commands.toml:168-172`). Reasons are shown to the user.

### 6. Spec and threat-model edits beyond the slice

- Dropped backslashes at `v1.md:414` (was `` `\` ``, now an empty code span) and `threat_model.md:20` (the raw-bash mode prefix).
- §4's enumerated destructive list is replaced by prose. The clause "redirection that truncates an existing file (`>`) outside the cwd" disappears without a replacement (`patch.diff:68`).
- Vector row 16 loses its class and becomes `rejected = true` for typed input (`gate-vectors.toml:44-49`); the spec table row at `v1.md:342` is unchanged.

### 7. Audit exceptions live in parser code, not in recorded evidence

- `tests/gate_help_audit.py:188` appends `-fn`, `-fa` and `-RR` to screen's advertised set instead of recording them as row-only with a source.
- `compare`'s `unsupported=` parameter (`gate_help_audit.py:227`) is never used by `live_report`.
- The brief asks for row-only and unsupported options to be recorded with evidence. I found no case where this hides a real mismatch; the gpasswd skip at `:201` only drops synopsis duplicates.

## What holds up

- **Binding cases:** every public-classifier case in the brief's tables that I spot-checked returns the stated class, rejection and reason.
- **Live audit:** it runs in plain pytest on this host and with `PDCA_WORKTREE` set, and passes with no mismatches. The host matches the inventory (`ID=ubuntu`, `VERSION_ID=26.04`, `VERSION="26.04.1 LTS (Resolute Raccoon)"`, both sudo aliases present).
- **Man-page evidence:** the sudo family and 17 other aliases are audited from sha256-pinned man pages rather than help output; the brief permits this where a safe help mode is unavailable.
- **Inventory:** `scripts/harvest_inventory.py` regenerates `targets/ubuntu-26.04/inventory.toml` byte-identically on this host.
- **Dependencies:** `bashwalker==0.2.0`, `tree-sitter==0.27.0` and `tree-sitter-bash==0.25.1` installed from the index into a scratch venv; no shim or fixture stood in for them.
- **Existing seams:** the `tests/test_policy_gate.py` fakes only gained the `origin` keyword (`:823`, `:863`).

## How I ran it

- Scratch venv in the review directory with the pinned parser dependencies and pytest 9.2.0; system Python 3.14.4.
- Green leg: `tests/test_gate_commands.py` and `tests/test_policy_gate.py` on the patched tree.
- Red leg: `git stash push -u -- src targets scripts` in `$PDCA_TARGET`, same two files, then `git stash pop`; the patch was restored and the stash list is empty.
- Full suite on the patched tree for T3.
- Upstream PR list via `gh` for the prior-art check.

<!-- pdca:leaf-complete -->
