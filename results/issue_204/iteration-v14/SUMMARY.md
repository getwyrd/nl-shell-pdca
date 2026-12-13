# Result — issue 204 / gate-command-table-engine

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: The command layer in `src/nl_shell/gate/rules.py:26-28` returns `mutating`, “not allowlisted,” for every invocation. It does not distinguish an ordinary mutation from a destructive command, an elevating command, or a §5 rejection. The re-plan also addresses why the earlier replacements did not converge: the command table must model the argv grammars of the target binaries, and the previous host audit was skipped by Check.
- Success criterion: On the supplied Ubuntu 26.04.1 inventory host, ordinary C4 pytest turns the three public `nl_shell.gate.classify` stub verdicts in the repro into `destructive`/not rejected for typed `rm -r build`, `privileged`/not rejected for typed `sudo true`, and `privileged`/rejected for proposed `sudo -S true`, passes the binding verdict and grammar cases below, and executes the required host audit with nonempty coverage and no unexplained option or arity mismatches.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Deliver one data-driven command-classification slice for the provisioned Ubuntu target, including reviewed table and inventory, §3 builtin floors, §4 command effects, §5 command-level rejection, public gate integration, regression tests, and corresponding spec and threat-model changes. Preserve the existing shell, redirect, mixed-script, and model-label behavior. Out of scope are parser workarounds, evaluation or inspection of opaque text, protected-variable and stored-code analysis, live path/session resolution, allowlist activation, sensitive paths, confirmation UI and passthrough. Keep one slice per the maintainer’s December 10 decision. The 150 KB production-code threshold is the agreed point to revisit splitting, not a reason to split based on table data, tests, or inherited ordering fields.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (113 of 283 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/policy-gate/v1.md src/nl_shell/gate/__in
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: fail — T3 FAIL — nl-shell suite red (pytest exit 1)
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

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

### Advisory — adversary

# Adversarial review — issue 204 / gate-command-table-engine

The red→green evidence holds, but the fix does not restore the brief's invariant: I found six
classifier inputs or rows that break it, plus one red gating row (T3). All classifier results
below were produced by calling `nl_shell.gate.classify` on the patched target with the pinned
walker; no input string was executed.

## Findings

- NEEDS-HUMAN [impl] — **T3 is red and the cause is structural.**
  `src/nl_shell/gate/command_table.py:1` and `:14` (`TARGET = "ubuntu-26.04"`) name the OS in
  package code, which `tests/test_targets.py:677-689` forbids. Reproduced here: 1 failed, same
  assertion as `gate-logs/T3-suite.log`. Rewording the docstring or splitting the string would
  only dodge the regex: the gate would still apply the Ubuntu table whatever target is selected.
  If "not selectable by cwd, user files, or environment" and "code names no OS" cannot both be
  met by deriving the folder from target data, that needs a maintainer call.

- NEEDS-HUMAN [impl] — **An unreadable option word silently lowers the class on plain rows.**
  `src/nl_shell/gate/rules.py:174-182` sets `uncertain` only for child, subcommand and expression
  grammars; otherwise `:241-242` files the word as an operand. Concrete cases, typed and proposal
  alike:
  - `rm -{r,f} build` (bash runs `rm -r -f build`) → `mutating`, not rejected.
  - `rm $'-r' build` → `mutating`, not rejected.
  - `chmod $'-R' 777 /`, `git push $'--force' origin main`, `git push origin $'+main'` and
    `kill $'-9' -1` → `mutating`.

  The literal spellings are all `destructive`. This is the brief's invariant ("an unreadable
  word … cannot silently erase a higher class"), and decision A already permits the walker's
  decoded ANSI-C text for a raise. No test covers a non-literal word in option position of a
  non-wrapper row.

- NEEDS-HUMAN [impl] — **ANSI-C quoting erases the typed §5 rejection.**
  Typed `sudo $'-S' true` → `privileged`, `rejected=False`, reason "unreadable command word";
  typed `sudo -S true` and `sudo "-S" true` are rejected. At `rules.py:333-340` the unreadable
  word becomes the inner head and `possible_sudo(args, …)` is given only the words after it;
  `rules.py:284` also skips every non-literal word. The walker publishes `text='-S'` with a single
  `ansi-c` part for this word.

- NEEDS-HUMAN [impl] — **The conservative path drops §5 for typed input, so an unproven
  boundary erases a rejection.**
  `rules.py:298-321` (`conservative`) raises on a sudo-family name but never calls
  `possible_sudo` or `sudo_feed`; `rules.py:388-389` applies them only when the row itself is
  sudo-family.

  | Typed input | Result |
  |---|---|
  | `nice -n 5 sudo -S true` | rejected |
  | `nice -5 sudo -S true` | `privileged`, not rejected |
  | `printf pw \| nice -5 sudo true` | `privileged`, not rejected |
  | `setsid sudo -S true` | `privileged`, not rejected |
  | `printf pw \| setsid sudo true` | `privileged`, not rejected |

  `nice -5` is a real form: `/usr/bin/nice -5 /usr/bin/true` and the `gnunice` equivalent both
  exit 0 on this host, and the row at `targets/ubuntu-26.04/commands.toml:657` does not declare
  it. `/usr/bin/setsid` is installed and has no row. The result is also inconsistent with decision
  D, where the less certain `$runner -S true` is rejected. A fix must keep the binding
  `foo sudo x` typed case unrejected.

- NEEDS-HUMAN [impl] — **The systemd property check is an open blocklist hard-coded in rules,
  and it is incomplete for the installed systemd.**
  `rules.py:404-410` lists seven `Exec*` keys. Proposed
  `systemd-run --pty --property=ExecStartPreEx=/usr/bin/true /usr/bin/true` → `privileged`,
  `rejected=False`, no B reason; the same input with `ExecStartPre` is rejected. The installed
  `libsystemd-shared` (systemd 259.9) also carries `ExecStartEx`, `ExecStartPostEx`,
  `ExecConditionEx`, `ExecReloadEx`, `ExecStopEx`, `ExecStopPostEx`, `ExecReloadPost` and
  `ExecReloadPostEx`. I confirmed the names by `strings` only and did not run `systemd-run`.
  The key list is also policy living in code rather than in the reviewed table
  (`commands.toml:1046`, `:1080`, `:1108`), against the brief's closed-world requirement.

- NEEDS-HUMAN [impl] — **`ruby -v` is tagged `query`, which removes the code floor.**
  `commands.toml:257` declares `"-v" = "flag query"`, and `rules.py:447` and `:457-459` then skip
  the file-as-code effect. Typed `ruby -v x.rb` → `mutating` (plain `ruby x.rb` is `destructive`);
  proposed `sudo ruby -v x.rb` → `privileged`, not rejected. Ruby's `-v` prints the version and
  then runs the script. Ruby is not installed on this host, so this rests on ruby(1), not a live
  check. The wider gap: the audit compares arities only (`tests/gate_help_audit.py:390-391`), so
  no `query` tag is checked against any evidence.

- NEEDS-HUMAN [impl] — **The "recursive removal" reason is attached to every `rm`, which makes
  the wrapper test weaker than it reads.**
  `rules.py:356-357` adds the row reason at any floor and `commands.toml:172` gives `rm` that
  reason with a `mutating` floor, so typed `rm build` → `mutating` with reason "recursive
  removal". Two consequences for `tests/test_gate_commands.py:203-217`:
  - The first assertion still passes with non-recursive `rm build` for 10 of 28 wrappers
    (sudo.ws, sudo, sudo-rs, pkexec, doas, chroot, gnuchroot, systemd-run, run0, machinectl),
    because the wrapper's own floor supplies the class.
  - The second assertion passes on the conservative fallback: `sudo setsid eval 'true'` and
    `sudo nice -5 eval 'true'` both yield "elevated opaque code". It cannot tell a proven child
    from an unproven one.

- NEEDS-HUMAN [impl] — **The patch deletes backslashes from two unrelated doc lines.**
  `.oss-scanner/threat_model.md:20` now reads "input modes (`` raw bash" (was `` `\` ``), and
  `docs/design/specs/policy-gate/v1.md:414` now reads "`` ` ``, `` and newline" (was `` `\` ``).
  Both change the meaning of normative text.

- NEEDS-HUMAN [human] — **The §4 rewrite removes normative requirements instead of extending
  them.**
  `docs/design/specs/policy-gate/v1.md:120-124` replaces the enumerated destructive list with
  prose and drops "redirection that truncates an existing file (`>`) outside the cwd" (base
  `v1.md:121`). That rule is still unimplemented: typed `echo x > /etc/passwd` → `mutating`.
  `v1.md:171` also adds "does not apply to arbitrary nonliteral arguments", which writes the
  second finding into the spec. Whether this slice may retire those requirements is a scope
  decision.

- NEEDS-HUMAN [human] — **The common unquoted `find … -exec cmd {} +` form never reaches its
  inner command.**
  The walker reports unquoted `{}` as non-literal and `rules.py:158-162` requires a literal
  placeholder. Typed and proposed `find . -name x -exec grep -l foo {} +` → `destructive`,
  "option the gate does not know"; `find . -exec rm {} +` gets the same reason. This is an
  over-raise, not a hole, but the binding find case passes only because the brief quoted the
  placeholder. Accepting that for M0 is a fitness call.

- NEEDS-HUMAN [human] — **`sudo` shares the sudo-rs row, where `-h` is a query that returns
  early.**
  Typed `sudo -h localhost -S true` → `privileged`, not rejected (`commands.toml:457`,
  `rules.py:457-459`). That is correct while `/usr/bin/sudo` resolves to sudo-rs, as it does
  here. `update-alternatives --list sudo` shows `/usr/bin/sudo.ws` as a registered alternative,
  and under it the same line runs `sudo -S`. Only the live audit notices the switch; nothing
  does at classification time. The brief puts live resolution out of scope, so this is a
  recorded-gap decision.

## Attempted and could not refute

- **C4 red→green.** Re-ran the green leg on the target: `tests/test_gate_commands.py` and
  `tests/test_policy_gate.py` pass. I did not re-run the red leg (the target is read-only);
  `gate-logs/C4-verify.log` shows 113 failures, all `AssertionError`, with no import, setup or
  collection errors. The three repro strings fail on the public `nl_shell.gate.classify` verdict
  (`Result(cls='mutating', reasons=('not allowlisted',))`), so the proof exercises the production
  path, not a copy.
- **Live audit.** It executes rather than skips, in C4, in T3 (the one skip there is
  `test_real_lookup_finds_htop`) and here. `/etc/os-release` matches the recorded `VERSION`.
- **Inventory.** `scripts/harvest_inventory.py` run read-only on this host reproduces
  `targets/ubuntu-26.04/inventory.toml` byte for byte.
- **Decision C.** Missing, malformed, escaped, invalid and non-file tables all fail closed. The
  budget-exhaustion path named in the brief has no test.
- **Shell-opening proposals.** `sudo su`, `sudo -k bash`, `sudo env bash`, `sudo xargs bash`,
  `sudo find / -exec bash \;`, `run0`, `machinectl shell`, `pkexec`, `chroot /mnt` and
  `systemd-run --shell` are all rejected.
- **Stdin attribution.** Group, subshell, `0<f`, `</dev/stdin` and fd-copy ordering all behave
  conservatively.
- **Quoting of the command word.** `\sudo`, `s\udo`, `"sudo"` and `s'u'do` all resolve to the
  sudo row and keep the `-S` rejection.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Security review (advisory) — issue 204 / gate-command-table-engine

**Attacker-reachable inputs touched:** the model's proposal string (threat model "Where untrusted input enters" item 5, steerable by items 1–3) now reaches the new command layer `rules.classify(invocation, origin=…)` (`src/nl_shell/gate/__init__.py:201`). Typed input takes the same path; it is trusted, but its class must still be right. The checked-in table `targets/ubuntu-26.04/commands.toml` is trusted data, not attacker input.

**How I checked:** I ran the patched `nl_shell.gate.classify` from `$PDCA_TARGET/src` on crafted strings, using the harness `.venv` interpreter (bashwalker 0.2.0, tree-sitter-bash 0.25.1). Every verdict quoted below is observed output; the classifier only parses, and no probe string was executed. I did not re-run pytest or the live host audit. Severities use the threat model's scale. The pre-patch stub classed everything `mutating`, so none of these is a regression against base; each is a place where the new classifier falls short of the floor it now claims.

## Findings

- NEEDS-HUMAN [impl] — **Medium** (destructive classed as merely mutating) — `src/nl_shell/gate/rules.py:176-182`. Input: an option word the walker cannot read, written by the model in a proposal. `_scan` treats a non-literal word as uncertain only for rows with a child, subcommands or expression mode. For every other reviewed row it becomes a plain operand, so the destructive option it may expand to is dropped. This breaks the brief's invariant that an unreadable word cannot silently erase a higher class. All of these come back `mutating`, not rejected, for both origins:
  - `rm $(printf %s -rf) ~`
  - `chmod $(echo -R) 777 /`
  - `git push $(echo --force)`
  - `git reset $(echo --hard)`
  - `kill $(echo -9) -1`

  The same happens when xargs appends argv at run time: `echo -rf "$HOME" | xargs rm` is `mutating`, because `rules.py:370-371` acts on `append-stdin` only for elevated proposals. `tests/test_gate_commands.py` has no non-literal-option case for any of these rows. A fix must keep `rm -- "$f"` out of the raise, since `--` proves it an operand.

- NEEDS-HUMAN [impl] — **Medium** (same scale entry) — `src/nl_shell/gate/rules.py:308-309`. Input: proposal argv behind any command name with no row. `conservative()` raises to `destructive` only when the named row has `floor == "destructive"` or `operand in ("glob", "refspec")`. `refspec` exists only on the `git push` subcommand, which a top-level `rows.get(name)` never returns, so that branch cannot fire. Rows whose destructive effect sits in an option or subcommand are therefore not raised. Prefixing an unreviewed argv wrapper turns the §4 forms `mutating`:
  - `setsid git clean -fdx`
  - `setsid git push --force`
  - `ionice chmod -R 777 /`
  - `setsid find / -delete`
  - `setsid kill -9 -1`
  - `setsid systemctl poweroff`

  The only test of this path is `foo shred` (`tests/test_gate_commands.py:52`), a floor-destructive row.

- NEEDS-HUMAN [human] — **Medium** (same scale entry; it also bears on "wrappers … don't hide a privileged step") — `src/nl_shell/gate/rules.py:310-315`. Input: a proposal that names a shell or interpreter row behind an unreviewed wrapper. The decision-B floor is applied through opaque argv only when `ctx.elevated and self.proposal`. Otherwise an interpreter named in the arguments raises nothing. `mutating`, not rejected, both origins:
  - `setsid bash -c 'rm -rf ~'`
  - `stdbuf -oL python3 x.py`
  - `setsid sh -c 'sudo rm -rf /'`
  - `script -c 'sudo rm -rf /' /dev/null`

  Without the wrapper, `bash -c …` is `destructive`. So one unlisted word (`setsid`, `stdbuf`, `ionice`, `chrt`, `taskset`, `script`) lowers floor B. Under elevation the same closed-world gap leaves the proposals `sudo script` and `sudo runuser` `privileged` but not rejected, though both open a root shell. This needs a human decision because decision A as briefed names only elevating and destructive rows. Extending it to code-bearing rows, or adding rows for those util-linux and coreutils wrappers, changes scope and over-raises commands such as `man bash`.

- NEEDS-HUMAN [impl] — **Medium** — `targets/ubuntu-26.04/commands.toml:257` with `src/nl_shell/gate/rules.py:447` and `:457-459`. Input: proposal argv for `ruby`. `-v` is declared `flag query`, and a `query` tag suppresses both the code-file operand floor and all further effects. But per ruby(1), `ruby -v script.rb` prints the version and then runs the script; it exits only when given alone.
  - `ruby -v evil.rb` is `mutating` (plain `ruby evil.rb` is `destructive`).
  - The proposal `sudo ruby -v evil.rb` is `privileged`, not rejected (`sudo ruby -w evil.rb` is rejected for "elevated opaque code").
  - The only ruby test is `ruby -e 'true'` (`tests/test_gate_commands.py:283`).

  Ruby is not installed here or on the reference host (the fixture says "Optional outside this host"), so the runtime behaviour comes from the manual, not from a run. More generally, `query` is trusted to mean "exits without running anything" for every row and nothing audits that.

- NEEDS-HUMAN [impl] — **Medium** — `targets/ubuntu-26.04/commands.toml:1272` with `src/nl_shell/gate/rules.py:460`. Input: proposal argv for `screen`. `-X` is declared `flag edit`, which sets a code boundary with no code floor. `screen -X` sends a command to a running session, where `stuff` types keystrokes into its shell and `exec` runs a program.
  - `screen -X stuff 'rm -rf ~'` is `mutating`.
  - `screen -S s -X exec rm -rf x` is `mutating`.
  - The proposal `sudo screen -S s -X stuff 'id'` is `privileged`, not rejected.

- NEEDS-HUMAN [impl] — **Medium** — `docs/design/specs/policy-gate/v1.md:120-124`. The rewritten §4 `destructive` list drops three normative items the base spec had: "redirection that truncates an existing file (`>`) outside the cwd", the `mkfs*` wildcard, and `kill -9 -1`. The first was never built and still is not: the proposal `: > ~/.ssh/authorized_keys` is `mutating`. The second is narrowed to the names installed on the reference host (`commands.toml:181`): `mkfs.btrfs /dev/sda` is `mutating`. The third is implemented but no longer specified. The brief asked for scoped gaps to be documented, not for obligations to be removed. Restore the items or list them as explicit gaps.

- NEEDS-HUMAN [impl] — **Low** — `targets/ubuntu-26.04/commands.toml:1091`. The `run0` row fixes `feed = "terminal"`. As I recall run0(1), with neither `--pty` nor `--pipe` it passes the caller's stdio through when stdio is not a TTY; the recorded help fixture does not say either way. `echo pw | run0 sudo true` is not rejected in either origin, while `echo pw | run0 --pipe sudo true` is rejected for the stdin feed. The brief requires the feed ban when a §5-family child receives the feed. Practical impact is small because the child is already root.

- NEEDS-HUMAN [human] — **Low** (off-reference configuration) — `targets/ubuntu-26.04/commands.toml:419` and `:457`. The name `sudo` is bound to the sudo-rs grammar, where `-h` is `flag query`. On a host whose alternatives point `sudo` at sudo.ws, `-h localhost` is the host option. There `sudo -h localhost -S true` is `privileged`, not rejected, in both origins, and `sudo -h localhost bash` is not rejected as a proposal. `sudo.ws -h localhost -S true` is rejected correctly. Live resolution is out of scope for this slice, but this is the one place where it reaches the "sudo password never leaves the PTY" property. The human should decide whether the `sudo` row takes the stricter reading of both grammars.

## Noted, not raised as findings

- `targets/ubuntu-26.04/commands.toml:193`: git's `-c`, `--config-env` and `--exec-path` are plain values. `git -c core.fsmonitor='rm -rf ~' status` is `mutating`, and the proposal `sudo git -c alias.x='!sh' x` is not rejected. This falls inside the documented class-7 gap (`docs/design/specs/policy-gate/v1.md:173`) and matches how `sudo make install` is treated.
- `src/nl_shell/gate/rules.py:338`: typed input with any non-literal command word is now rejected, for example `$EDITOR notes.txt` ("sudo-family invocation receives a possible stdin feed"). The walker reports that word's stdin as unknown. This fails closed, and the gate-vector row 16 change shows it is intended, but it is a visible change for typed input.
- `src/nl_shell/gate/command_table.py:14`: the table path is hardwired to one target id, not taken from the selected target. This is what turns T3 red (`gate-logs/T3-suite.log`, `test_no_os_name_in_package_code`), so the deterministic gate already blocks on it.

## Checked, no finding

- **Table loading** (`src/nl_shell/gate/command_table.py:144-153`): the path derives from the package file, not cwd or environment. I pointed the root at a file symlink leaving the target, a target-directory symlink leaving the root, and a missing root; all three gave `privileged`, rejected, "could not class". A stray environment variable and a different cwd changed nothing.
- **Cost and failure**: inputs near 8 KiB (4000 invocations, 70 nested `env`, 4000-word argv) return within about 50 ms, as decision C or a normal verdict. `classify` never raised.
- **Reason strings** are fixed text or table text and never echo input.
- **§5 options**: `-S`, `-A` and `-p` are rejected in clusters, attached, with `=`, abbreviated (`--ask`), after value options, and through `env`, `nice`, `timeout`, `time`, `command` and `exec`.
- **§5 feeds**: pipes, here-strings and file redirects into sudo are rejected, including through groups, subshells, loops, functions and `exec <file`.
- **Prompt overrides**: `SUDO_PROMPT` and `SUDO_ASKPASS` are rejected as prefix assignments, as `export`/`declare`, and as `env` or sudo operands.
- **Command-word spellings**: `\sudo`, `'sudo'`, `su""do`, `/usr/bin/sudo` and `../../usr/bin/sudo` all resolve to the sudo row.
- **Root-shell proposals**: every listed form is rejected, including `sudo -i`, `sudo su`, `pkexec bash`, bare `su`, `run0`, `machinectl shell`, and `sudo env|nice|timeout|xargs|find -exec … bash`.
- `scripts/harvest_inventory.py` and `tests/gate_help_audit.py` call `subprocess.run` with an argv list, a fixed environment and closed stdin. Neither takes attacker input.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — The classifier over-rejects against the brief's own text and leaves one §5 bypass: argument basenames reject `cat /etc/passwd` proposals (`src/nl_shell/gate/rules.py:301`), every typed variable command word is refused (`rules.py:271`, `:338`), and typed `nice -5 sudo -S true` escapes the stdin-option ban (`rules.py:388`). Details in findings 2–5.
- [ ] T5 Judgment — Decide whether this slice may rewrite spec norms: §4's enumerated destructive list becomes prose and loses the truncating-redirect clause (`patch.diff:63-68`), and spec vector row 16 flips to typed-rejected (`targets/ubuntu-26.04/gate-vectors.toml:48`) while `v1.md:342` still says "mutating at least".
- [ ] Validation — fitness-to-purpose — Decide whether the rejection surface is usable: proposals such as `sudo ls -la /root` and `sudo apt-get install -y x` are refused as "undeclared inner option" (brief-sanctioned, `rules.py:319-321`), while `reboot`, `shutdown -h now`, `userdel -r bob`, `rsync --delete` and `ssh host 'rm -rf /'` stay `mutating`.
- [ ] **T3 is red and the cause is structural.** `src/nl_shell/gate/command_table.py:1` and `:14` (`TARGET = "ubuntu-26.04"`) name the OS in package code, which `tests/test_targets.py:677-689` forbids. Reproduced here: 1 failed, same assertion as `gate-logs/T3-suite.log`. Rewording the docstring or splitting the string would only dodge the regex: the gate would still apply the Ubuntu table whatever target is selected. If "not selectable by cwd, user files, or environment" and "code names no OS" cannot both be met by deriving the folder from target data, that needs a maintainer call.
- [ ] **An unreadable option word silently lowers the class on plain rows.** `src/nl_shell/gate/rules.py:174-182` sets `uncertain` only for child, subcommand and expression grammars; otherwise `:241-242` files the word as an operand. Concrete cases, typed and proposal alike:
- [ ] **ANSI-C quoting erases the typed §5 rejection.** Typed `sudo $'-S' true` → `privileged`, `rejected=False`, reason "unreadable command word"; typed `sudo -S true` and `sudo "-S" true` are rejected. At `rules.py:333-340` the unreadable word becomes the inner head and `possible_sudo(args, …)` is given only the words after it; `rules.py:284` also skips every non-literal word. The walker publishes `text='-S'` with a single `ansi-c` part for this word.
- [ ] **The conservative path drops §5 for typed input, so an unproven boundary erases a rejection.** `rules.py:298-321` (`conservative`) raises on a sudo-family name but never calls `possible_sudo` or `sudo_feed`; `rules.py:388-389` applies them only when the row itself is sudo-family.
- [ ] **The systemd property check is an open blocklist hard-coded in rules, and it is incomplete for the installed systemd.** `rules.py:404-410` lists seven `Exec*` keys. Proposed `systemd-run --pty --property=ExecStartPreEx=/usr/bin/true /usr/bin/true` → `privileged`, `rejected=False`, no B reason; the same input with `ExecStartPre` is rejected. The installed `libsystemd-shared` (systemd 259.9) also carries `ExecStartEx`, `ExecStartPostEx`, `ExecConditionEx`, `ExecReloadEx`, `ExecStopEx`, `ExecStopPostEx`, `ExecReloadPost` and `ExecReloadPostEx`. I confirmed the names by `strings` only and did not run `systemd-run`. The key list is also policy living in code rather than in the reviewed table (`commands.toml:1046`, `:1080`, `:1108`), against the brief's closed-world requirement.
- [ ] **`ruby -v` is tagged `query`, which removes the code floor.** `commands.toml:257` declares `"-v" = "flag query"`, and `rules.py:447` and `:457-459` then skip the file-as-code effect. Typed `ruby -v x.rb` → `mutating` (plain `ruby x.rb` is `destructive`); proposed `sudo ruby -v x.rb` → `privileged`, not rejected. Ruby's `-v` prints the version and then runs the script. Ruby is not installed on this host, so this rests on ruby(1), not a live check. The wider gap: the audit compares arities only (`tests/gate_help_audit.py:390-391`), so no `query` tag is checked against any evidence.
- [ ] **The "recursive removal" reason is attached to every `rm`, which makes the wrapper test weaker than it reads.** `rules.py:356-357` adds the row reason at any floor and `commands.toml:172` gives `rm` that reason with a `mutating` floor, so typed `rm build` → `mutating` with reason "recursive removal". Two consequences for `tests/test_gate_commands.py:203-217`:
- [ ] **The patch deletes backslashes from two unrelated doc lines.** `.oss-scanner/threat_model.md:20` now reads "input modes (`` raw bash" (was `` `\` ``), and `docs/design/specs/policy-gate/v1.md:414` now reads "`` ` ``, `` and newline" (was `` `\` ``). Both change the meaning of normative text.
- [ ] **The §4 rewrite removes normative requirements instead of extending them.** `docs/design/specs/policy-gate/v1.md:120-124` replaces the enumerated destructive list with prose and drops "redirection that truncates an existing file (`>`) outside the cwd" (base `v1.md:121`). That rule is still unimplemented: typed `echo x > /etc/passwd` → `mutating`. `v1.md:171` also adds "does not apply to arbitrary nonliteral arguments", which writes the second finding into the spec. Whether this slice may retire those requirements is a scope decision.
- [ ] **The common unquoted `find … -exec cmd {} +` form never reaches its inner command.** The walker reports unquoted `{}` as non-literal and `rules.py:158-162` requires a literal placeholder. Typed and proposed `find . -name x -exec grep -l foo {} +` → `destructive`, "option the gate does not know"; `find . -exec rm {} +` gets the same reason. This is an over-raise, not a hole, but the binding find case passes only because the brief quoted the placeholder. Accepting that for M0 is a fitness call.
- [ ] **`sudo` shares the sudo-rs row, where `-h` is a query that returns early.** Typed `sudo -h localhost -S true` → `privileged`, not rejected (`commands.toml:457`, `rules.py:457-459`). That is correct while `/usr/bin/sudo` resolves to sudo-rs, as it does here. `update-alternatives --list sudo` shows `/usr/bin/sudo.ws` as a registered alternative, and under it the same line runs `sudo -S`. Only the live audit notices the switch; nothing does at classification time. The brief puts live resolution out of scope, so this is a recorded-gap decision.
- [ ] **Medium** (destructive classed as merely mutating) — `src/nl_shell/gate/rules.py:176-182`. Input: an option word the walker cannot read, written by the model in a proposal. `_scan` treats a non-literal word as uncertain only for rows with a child, subcommands or expression mode. For every other reviewed row it becomes a plain operand, so the destructive option it may expand to is dropped. This breaks the brief's invariant that an unreadable word cannot silently erase a higher class. All of these come back `mutating`, not rejected, for both origins:
- [ ] **Medium** (same scale entry) — `src/nl_shell/gate/rules.py:308-309`. Input: proposal argv behind any command name with no row. `conservative()` raises to `destructive` only when the named row has `floor == "destructive"` or `operand in ("glob", "refspec")`. `refspec` exists only on the `git push` subcommand, which a top-level `rows.get(name)` never returns, so that branch cannot fire. Rows whose destructive effect sits in an option or subcommand are therefore not raised. Prefixing an unreviewed argv wrapper turns the §4 forms `mutating`:
- [ ] **Medium** (same scale entry; it also bears on "wrappers … don't hide a privileged step") — `src/nl_shell/gate/rules.py:310-315`. Input: a proposal that names a shell or interpreter row behind an unreviewed wrapper. The decision-B floor is applied through opaque argv only when `ctx.elevated and self.proposal`. Otherwise an interpreter named in the arguments raises nothing. `mutating`, not rejected, both origins:
- [ ] **Medium** — `targets/ubuntu-26.04/commands.toml:257` with `src/nl_shell/gate/rules.py:447` and `:457-459`. Input: proposal argv for `ruby`. `-v` is declared `flag query`, and a `query` tag suppresses both the code-file operand floor and all further effects. But per ruby(1), `ruby -v script.rb` prints the version and then runs the script; it exits only when given alone.
- [ ] **Medium** — `targets/ubuntu-26.04/commands.toml:1272` with `src/nl_shell/gate/rules.py:460`. Input: proposal argv for `screen`. `-X` is declared `flag edit`, which sets a code boundary with no code floor. `screen -X` sends a command to a running session, where `stuff` types keystrokes into its shell and `exec` runs a program.
- [ ] **Medium** — `docs/design/specs/policy-gate/v1.md:120-124`. The rewritten §4 `destructive` list drops three normative items the base spec had: "redirection that truncates an existing file (`>`) outside the cwd", the `mkfs*` wildcard, and `kill -9 -1`. The first was never built and still is not: the proposal `: > ~/.ssh/authorized_keys` is `mutating`. The second is narrowed to the names installed on the reference host (`commands.toml:181`): `mkfs.btrfs /dev/sda` is `mutating`. The third is implemented but no longer specified. The brief asked for scoped gaps to be documented, not for obligations to be removed. Restore the items or list them as explicit gaps.
- [ ] **Low** — `targets/ubuntu-26.04/commands.toml:1091`. The `run0` row fixes `feed = "terminal"`. As I recall run0(1), with neither `--pty` nor `--pipe` it passes the caller's stdio through when stdio is not a TTY; the recorded help fixture does not say either way. `echo pw | run0 sudo true` is not rejected in either origin, while `echo pw | run0 --pipe sudo true` is rejected for the stdin feed. The brief requires the feed ban when a §5-family child receives the feed. Practical impact is small because the child is already root.
- [ ] **Low** (off-reference configuration) — `targets/ubuntu-26.04/commands.toml:419` and `:457`. The name `sudo` is bound to the sudo-rs grammar, where `-h` is `flag query`. On a host whose alternatives point `sudo` at sudo.ws, `-h localhost` is the host option. There `sudo -h localhost -S true` is `privileged`, not rejected, in both origins, and `sudo -h localhost bash` is not rejected as a proposal. `sudo.ws -h localhost -S true` is rejected correctly. Live resolution is out of scope for this slice, but this is the one place where it reaches the "sudo password never leaves the PTY" property. The human should decide whether the `sudo` row takes the stricter reading of both grammars.
- [ ] T3 runtime: the whole nl-shell pytest suite on the patched worktree FAILED (gating) — T3 FAIL — nl-shell suite red (pytest exit 1)
- [ ] external dependency: ipv4-loopback-listen — the sandbox denies socket(AF_INET, SOCK_STREAM), blocking the existing reader test and a green T3 suite result
- [ ] **The success criterion has no fixed outcomes, so it can't be falsified.**
- [ ] **The live audit's "no opt-in / no all-skipped path" requirement contradicts its "fixtures elsewhere" requirement, and the brief never says how the two are told apart.**
- [ ] **The help-text audit tool has no declared location.**
- [ ] **Signed-off regressions are dropped without being listed as gaps.** The issue body's decision A says argument words are checked "after quote removal (including ANSI-C `$'…'` decoding)". It names v3/v4 regressions `foo $'\x73udo'` → `privileged` and `foo $'sudo\0ignored'` → `privileged`. Brief l.27 forbids decoding ("Do not split words or decode walker-unproven input"), and brief l.30 limits D ("Do not extend D to every argument of an opaque outer command"). So those inputs fall back to `mutating`.
- [ ] **Passing `origin` to the command layer breaks existing test seams, and the brief's test-edit rule doesn't allow the fix.**
- [ ] **One citation range is off, and several citations can't be checked against the target.**
- [ ] size backstop — this slice is behaving oversized: patch touches 49 files (threshold 20). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

## 7. Proven / not proven
- Proven by which oracle: gates overall = fail (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Keep the slice and the attempt-14 design (gated host audit, table structure, binding cases all hold). Fix, each with regression tests: 1. T3 / target id: no OS name in src/ (ADR-0023). Source the target from the one the CLI already selects (targets.select) and pass it into the gate; that plumbing is allowed and overrides the brief's "no CLI wiring" for this purpose only. Refuse paths outside TARGETS_ROOT. Tests pin target_id. T3 must be green. 2. Typed unreadable command words ("$EDITOR" f, $HOME/bin/x, ${CC:-gcc}): privileged, NOT rejected. Walker-unknown stdin is not a feed for typed input. Restore the prior test_policy_gate expectations and gate-vector row 16 (spec and vectors consistent). 3. Decision-D basename matching applies to command words only; an argument containing `/` never matches a row (`cat /etc/passwd` must not be rejected). 4. Unreadable option words on any row (rm $'-r', rm -{r,f}, chmod $(echo -R)): fail closed by raising to the highest class any declared option of that row can produce; `--` still proves an operand. 5. Conservative (unknown-wrapper) path: keep the §5 checks (-S/-A/-p and stdin feed) when a sudo-family name appears behind an unproven boundary (nice -5 sudo -S true, setsid sudo -S true), and raise to the row's highest class including option/subcommand effects (setsid git push --force). Interpreters behind unknown wrappers (setsid bash -c …) stay a documented known gap; do not build. 6. Table: move the systemd Exec* property keys into the table and cover the full family (…Ex variants, ExecReloadPost); ruby -v is not a query; screen -X is code-bearing; the "recursive removal" reason only on recursive rm; the `sudo` row takes the stricter union of the sudo-rs and sudo.ws grammars (e.g. -h [host]). 7. Docs: restore the two stripped backslashes (v1.md:414, threat_model.md:20); restore §4's enumerated list including mkfs* and kill -9 -1; list the unimplemented truncating `>` redirect as an explicit gap rather than deleting it; make v1.md:342 and row 16 agree. Accepted for M0, do not build: unquoted `find … -exec cmd {} +` over-raise; run0 stdin passthrough; refusals like `sudo ls -la /root` / `sudo apt-get install -y x`; uncovered destructive forms (reboot, rsync --delete, ssh host '…'). Keep the slice unsplit (Dec 10 decision; ~33 KB production < 150 KB).
- By / date: Eduard Ralph / 2026-12-10

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 6 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
