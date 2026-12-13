# Result — issue 204 / gate-command-table-engine

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: On `getwyrd/nl-shell` main, the command-layer stub blindly returns `mutating`, “not allowlisted” (`src/nl_shell/gate/rules.py:26-28`, called at `src/nl_shell/gate/__init__.py:199-203`). The public gate therefore does not distinguish an ordinary mutation, a recursive removal, ordinary elevation, or a §5 forbidden sudo option. The round-16 replacement passed C4 and T3, but review found gaps that passing tests did not detect: documented destructive cases lacked independent coverage, and fixture evidence displaced available live help. This re-plan changes the structure of the evidence and the command-layer contract, not the policy boundary.
- Success criterion: On the provisioned Ubuntu 26.04.1 reference host, ordinary C4 pytest must turn the three public stub verdicts below into the exact expected verdicts, independently assert every command-owned §4 rule, and pass the binding argv, policy, trust-boundary and inventory cases plus the required live audit, which must assert evidence for every required alias and scope and equality of the normalized option-and-arity sets after applying only explicitly recorded, validated exceptions.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: Deliver the selected Ubuntu target's command-layer classifications from reviewed policy data, covering §3 builtin floors, §4 command effects, §5 command-level rejection, inventory and verification, and the corresponding published spec and threat model. Keep the approved selected-target change visible across gate, CLI, REPL and standalone confirmation. Preserve existing shell-layer, redirect, mixed-script, model-label and confirmation behavior. Out of scope: parsing changes, interpretation of code text, protected-variable and stored-code analysis, additional redirect policy, live path/session resolution, allowlist activation, sensitive paths, confirmation UI and sudo passthrough. Keep one slice. The tracker records the maintainer's 150 KB production-code threshold, and the round-16 patch added about 31 KB of `src/` and `scripts/` code. Data, tests and inherited ordering are not reasons to split.

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (1116 of 1332 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/policy-gate/v1.md src/nl_shell/cli.py sr
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

# Check review — issue 204 / gate-command-table-engine (round 23)

**Task under review:** replace the command-layer stub, which always returned `mutating`, "not allowlisted" (`src/nl_shell/gate/rules.py`, base `:26-28`), with classification driven by the selected Ubuntu 26.04 target's reviewed policy (§3 floors, §4 effects, §5 rejection, inventory, live usage audit). The narrow fix this round: in the uncertain (unknown-wrapper) scan, a `find`-mode match must no longer end `Conservative.conservative()`.

Re-run environment: `$PDCA_TARGET` (a disposable copy with the patch applied), using the instance venv interpreter. The host is the reference topology: `VERSION="26.04.1 LTS (Resolute Raccoon)"`, with `sudo 1.9.17p2-1ubuntu3.2` and `sudo-rs 0.2.13-0ubuntu1.3` both installed.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief gives exact expected verdicts for the three public cases plus a typed §5 case, a named regression seam (`test_public_stub_verdicts`), and an explicit round-22 case list. Nothing is left for the human to define. |
| C2 Reproduction (red pre-fix) | PASS | Re-derived from `gate-logs/C4-verify.log:13709-13800`: with production reverted, all four `test_public_stub_verdicts` cases fail on the verdict assertion (`('mutating', False) == ('destructive', False)` etc., `tests/test_gate_commands.py:47`), not on some unrelated error. That is the required red on the named seam. |
| C3 Change | PASS | The round-22 change is the removal of `"find"` from the early-return set in `conservative()` (`src/nl_shell/gate/rules.py:313-316`); the comment says a find match "can raise the floor without claiming the remaining argv". It sits on the rest of the slice: `rules.py` +618, `targets/ubuntu-26.04/commands.toml`, `inventory.toml`, the spec, the threat model and the callers. Production is about 26.7 KB added in `src/` plus 4 KB in `scripts/`, under the 150 KB backstop. |
| C4 Verification (red→green) | PASS | Gate log: green leg `1394 passed`, no skips (`C4-verify.log:31`); red leg `1116 failed`, including the named verdict assertions. Independent re-run: `tests/test_gate_commands.py` gives `568 passed`, and `test_reference_live_usage` PASSED (not skipped) on this reference host. Targeted red: putting `"find"` back into the return set (in a scratch copy) fails exactly the 18 new `test_find_in_uncertain_argv` cases; the controls (`stdbuf -oL find / -delete`, `foo find x rm file`, `find . -name su`) stay green. |
| C5 Causal adequacy | PASS | The fix removes the cause (the early return that let a find-mode match swallow later words) instead of adding a guard. The C5 symptom-guard smell-test does not fire. Probes beyond the listed cases also raise correctly: `foo find . -exec ls \; sudo -S true`, `foo find . -name x -o sudo -S true`, `foo find -- sudo -S true`, `foo find $X sudo -S true` and `foo find x env -S sudo true` are all privileged, and proposals reject. The three public verdicts are unchanged. |
| T1 Structure | PASS | No gate is configured. The change stays within the brief's deliverable boundary (command layer, verdict composition, selected-target callers, `targets/ubuntu-26.04/`, `scripts/harvest_inventory.py`, spec, threat model, `tests/`). No new C4/T3 harness switch. |
| T2 Shape | PASS | `gate-logs/T2-threat-model.log`: the security-relevant paths changed together with `.oss-scanner/threat_model.md`. Advisory gate, green. |
| T3 Runtime | PASS | `gate-logs/T3-suite.log`: `2074 passed, 1 skipped`. The single skip is outside the C4 bundle (the C4 green leg has 0 skips, and `test_reference_live_usage` ran), so the round-21/22 "no skips on the reference lane" requirement holds for the gate tests. |
| T4 Contribution | N/A | The `T4-contribution` row is `deferred`: `pr-description.md` has not been drafted yet, and the substantive audit re-runs at publish (`gate-logs/T4-contribution.log`). The separate `host-docs` T4 row passed: docs immutability OK, 91 links / 0 broken, 30 ADRs / 0 problems (`gate-logs/host-docs.log`). |
| T5 Judgment | NEEDS-HUMAN | Decide whether the over-rejection the fix brings in is acceptable. Because the scan now continues past `find`, a find predicate value that names an elevating command gets the whole-argument raise. `ionice -c3 find / -name sudo` and `stdbuf -oL find /usr -name su -type f` as proposals were `mutating` before the fix and are now `privileged`, **rejected**. `nice find / -name sudo` (a known argv wrapper) stays `mutating`. This matches the monotonicity rule (`foo / -name sudo` raises the same way), but an ordinary "locate sudo" proposal behind an unknown wrapper now refuses. Secondary (fail-closed, contrived input): `find_actions` → `conservative(rest)` now multiplies with the continued outer scan, so `foo` + `find $X`×10 or more exhausts the work budget and returns decision C (`could not class`, rejected even when typed); before the fix it was `destructive`. It is safe but grows exponentially; the builder can bound it if you want that. |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether this round-23 slice is ready to sign off as #204. Gates are green, the live audit ran with no skips on the 26.04.1 reference host, and the round-22 bypass is closed with an independent red→green. Still open: the T5 false-positive trade-off, and the out-of-scope items the sign-off deferred (env -u/-i stripping `SUDO_PROMPT`, ssh `-o ProxyCommand`, `git -c` alias/pager, the elevated class-7 question, quoted payloads #205). Signing off accepts those as documented gaps. The legitimacy of the exception sources and rationales in `tests/fixtures/gate-usage/exceptions.toml` is a Check judgment the brief reserves for the human (brief §Binding evidence 4). |

Prior-art: the brief records a search by affected path (merged history and closed-unmerged PRs; only #227 came back, and it is unrelated). I did not re-run that search here, because the review sandbox has no tracker access.

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 204 / gate-command-table-engine (round 23)

**Result: I could not refute this fix.** I found no concrete failing case that needs a rebuild. Details below.

## What I attacked

- **Red→green evidence (C4).** I checked this against the frozen log `gate-logs/C4-verify.log`, because `bashwalker` is not installed in this sandbox. The red leg runs the real verdict assertion at `tests/test_gate_commands.py:47`, and all four `test_public_stub_verdicts` cases fail on it: `('mutating', False) == ('destructive', False)` (log :13709-13806, :43587-43590). They fail on the verdict, not on a `TypeError` or an import error. The test goes through the real `cli.main` with `--target`, so it uses the production path. The green leg ran 1394 tests with 0 skips. `test_reference_live_usage` really ran on this lane: in the red leg it fails with `AssertionError` (log :26855, :43987), not a skip at `tests/test_gate_commands.py:668-669`, so the reference check passed and the audit body executed. **Could not refute.**
- **The round-22 fix: a `find` match no longer ends the uncertain scan.** `src/nl_shell/gate/rules.py:305-318` still checks `find` rows (`row.mode == "find"` at :308), but `find` is no longer in the early-return set at :317. The loop now goes on to later words. I traced each brief case through `conservative` → `evaluate` → `find_actions` (:503-529):
  - `foo find sudo -S true`, `foo --opt find …`, `chpst -u find …`, `stdbuf -oL find …`, `ionice -c3 find …`, `taskset -c find …`: the outer loop reaches `sudo`, and its `feed` row applies the forbidden-option rejection.
  - `foo find su`: proposal is rejected.
  - `sudo foo find su`: the elevated flag carries through.
  - `foo find x rm -rf /`: the `rm` row matches through its recursive effect (:310).
  - Tricky spellings: `foo find -name sudo -S true` (the `-name` value skip at :527-528 no longer hides anything, because the outer loop still sees `sudo`), `foo find -exec$X sudo -S true \;` (:507-509), `foo find $'sudo' -S true` (ANSI-C is accepted at :294), and `sudo foo find sudo -S true` typed.
  
  All of these keep the raise. The regression table at `tests/test_gate_commands.py:924-944` tests typed and proposal for each case. It includes the controls `foo find x rm file` → mutating and `find . -name su` → mutating, so a blanket elevation would not pass. **Could not refute.**
- **Other rows that still return early** (`argv`/`replace-argv`/`text`/`interpreter`/`shell`, `rules.py:317-318`). I looked for an argv row where a misread option value would hide a later `sudo -S`. One example is `foo ssh-agent -t sudo -S true`. An unknown option sets `unknown`, and :419-420 then runs `conservative(words)` over the full argv. An argv row that reads cleanly passes its child to `command()` (:462), which does its own unknown-command `conservative` pass (:342). I found no input where returning early drops a raise that the unknown-command path would make. **Could not refute.**

## Observations (not NEEDS-HUMAN; they fail closed)

- `src/nl_shell/gate/rules.py:308,314` together with `:507-509`: because a `find` match no longer stops the scan, nested scans can now multiply. In `conservative`, every `find` word starts a `find_actions` pass over the rest of the argv. In that pass, every non-literal word starts a new `conservative` pass, which meets the later `find` words again. So a typed `foo find $a find $b find $c …` (about 15 or more pairs) costs exponentially more work. The work budget (:269, :278-281) caps it, and the result is decision C: `privileged`, rejected, “could not class.” Nothing gets through unchecked, and the brief treats an exhausted budget as decision C. The only cost is a false rejection on contrived input. Noted for the record; I don't think a rebuild is warranted.
- `gate-logs/T3-suite.log` reports `1 skipped` but does not say which test (no `-rs`). C4 green ran all of `tests/test_gate_commands.py` with 0 skips, and the live audit ran (see above). The skip is therefore most likely one of the existing host-dependent skips (`tests/test_teacher_client.py:598,689`, `tests/test_command_provider.py:302`, …), not the live audit. This does not affect the "no skips on the reference lane" requirement.

## Where the reviewer might have rationalized

- I could not find a claim in `check-gates.json` that the evidence does not support. Two notes:
  - The C4 headline "1116 of 1332 failed" is inflated by tests that fail only because they now pass `target_id=` and production lacks it (for example `tests/test_charsafety.py:71`, `TypeError`). That count is not evidence about the classifier. The evidence the brief requires, the named `test_public_stub_verdicts` failures on the verdict assertion, is present.
  - Overall the result rests on gate-log evidence plus my static trace. I could not run the classifier myself (no `bashwalker`). My probe inputs are traced statically, but the brief's named cases are all asserted in the C4 green run.

No NEEDS-HUMAN items.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Security review (advisory): issue 204, gate-command-table-engine

**Attacker-reachable inputs this diff touches:** the model's proposal (threat model input 5) and typed command text shaped by session state (input 4). Both now reach the new command layer `rules.classify` (`src/nl_shell/gate/rules.py:615`) through `gate.classify(..., target_id=...)` (`src/nl_shell/gate/__init__.py:140-197`). That function decides class, rejection and §5 sudo handling. `commands.toml` and `inventory.toml` are repository data, not attacker input. `scripts/harvest_inventory.py` runs only on the reference host. The CLI/REPL/confirm changes only pass the selected target ID through.

Method: I ran the patched gate from `$PDCA_TARGET/src`, using a venv that has the pinned `bashwalker==0.2.0`, `tree-sitter==0.27.0` and `tree-sitter-bash==0.25.1`. I sent about 330 crafted commands through it, each as both `proposal` and `typed`.

## Findings

- NEEDS-HUMAN [human] — **High** (a privileged step is classed lower), with a **Medium** variant (a destructive step classed as mutating). The problem is at `src/nl_shell/gate/rules.py:16` and `:298-301`, and `tests/test_gate_commands.py:142` pins it. The input is the model's proposal, or typed text. When an unclassified wrapper's argument is the target's own sudo-rs path, the conservative argv check skips it. That check only counts a path whose directory is `/bin`, `/sbin`, `/usr/bin` or `/usr/sbin` (`SYSTEM_DIRS`). This patch's own `inventory.toml:584-626` records `/usr/lib/cargo/bin/sudo` as the realpath of `/bin/sudo`, `sudo-rs` and `sudoedit`, with mode `0o4755`. `harvest_inventory.py` includes `/usr/lib/cargo/bin` in `SYSTEM`, so the inventory and the classifier disagree about which directories count. The same bypass also skips the §5 rejection:
  - `chrt 1 /usr/lib/cargo/bin/sudo -S true` gives `mutating`, not rejected, for both origins.
  - `echo pw | chrt 1 /usr/lib/cargo/bin/sudo -S true` gives `mutating`, not rejected.
  - `setsid /usr/lib/cargo/bin/sudo -s` and `chrt 1 /usr/lib/cargo/bin/su` give `mutating`.
  - `chrt 1 /usr/lib/cargo/bin/coreutils/rm -r /` gives `mutating`.
  - With `/bin/sudo` in place of the cargo path, `chrt 1 /bin/sudo true` gives `privileged`, rejected for a proposal.
  - With the cargo path as the command word, `/usr/lib/cargo/bin/sudo -S true` gives `privileged`, rejected.

  The effect: a tainted proposal that elevates is not `privileged`, so it never gets clean-room re-derivation. The confirm screen labels it as a plain mutation. A `-S` or pipe feed into sudo is not rejected. The spec's §4.1 text ("a path argument qualifies only when its lexically normalized directory is /bin, /sbin, /usr/bin or /usr/sbin") allows this on purpose. The test lists `something /usr/lib/cargo/bin/sudo true` as a *permitted control*. So this is a policy-boundary choice, not an accident, and it needs a human decision. The likely fix is to accept, as elevation evidence, any path that the target inventory records as a privilege program (at least `/usr/lib/cargo/bin` and `/usr/lib/cargo/bin/coreutils`). That fix would update the spec sentence and flip that control test to an attacker-case test. Reproduce with `gate.classify("chrt 1 /usr/lib/cargo/bin/sudo -S true", origin="proposal", target_id="ubuntu-26.04")` and expect `privileged`, rejected.

## Checked, no finding

- **§5 sudo rules.** These are all rejected for both origins:
  - `-S`, `--stdin`, `-p`/`-pX`/`--prompt=`, `-A`, and bundled forms (`-kS`, `-iS`). Abbreviated long options (`--std`, `--pro=x`) are rejected as indeterminate.
  - `SUDO_ASKPASS`/`SUDO_PROMPT` set through a prefix, `env`, `run0 --setenv` or `export`.
  - A pipe, here-string or here-doc feeding sudo, su, doas, pkexec or `busybox su`, including through `time`, `env`, `nice`, `timeout`, `xargs`, `find -exec`, `screen` and unknown wrappers (`chrt`, `setsid`, `flock`, `strace`) when they name a system-directory path.
  - `-s`/`-i` with a feed.
  - Quoted, escaped and ANSI-C spellings of `sudo` (`"sudo"`, `s\udo`, `su''do`, `$'\x73udo'`) are recognised. A non-literal command word (`$SUDO`, `${S}udo`, `$(…)`) is `privileged` and rejected for a proposal.
- **§4 destructive list.** These are all `destructive` or higher:
  - `rm -r/-R/--recursive`, including permuted (`rm x -rf`), path (`/usr/bin/../bin/rm`), `\rm`, `command`/`exec` and glob/variable operand forms.
  - `chmod`/`chown -R`, with the option before or after the operand.
  - `dd`, `mkfs*`, `wipefs`, `shred`, `truncate`.
  - `find -delete`/`-exec rm`.
  - `git clean`, `git reset --hard` (also `HEAD --hard` and after `-C`/`-c`/`--git-dir`), `git push --force`/`-f`/`+ref`/`:ref`/`--mirror`/`--delete`.
  - `systemctl` stop/disable/mask/kill/isolate/poweroff/reboot/halt, with global options.
  - `kill -9`/`-KILL`/`-s KILL`/`-n 9` `-1`, also after `--`.
  - Wrappers (`env`, `nice`, `nohup`, `time`, `timeout`, `xargs`, `watch`) are classed by their inner command.
- **Known gaps the patch records in the threat model, not counted again here:**
  - Opaque executable text (#205): `sh -c 'sudo -S true'`, `env -S 'sudo -S x'` and `watch 'sudo …'` give `destructive`, not rejected.
  - `git -c core.sshCommand=…`, `tar --to-command`/`-I` and `ssh -o ProxyCommand` keep the mutating floor, as spec §4.1 says.
- **Fail-closed behaviour.**
  - A missing or invalid `target_id` (for example `confirm()` called with no classifier) makes `rules.load` raise `GateFailure`, which becomes decision C (`rules.py:193-205`).
  - The policy path is limited to `TARGETS_ROOT/<plain id>/commands.toml` with a symlink-escape check. The ID comes from CLI target selection, not from cwd or model text.
  - Edits made in the confirm loop are re-assessed with the same target (`repl.py:268`, `:319-329`).
- **Resource limits.** Worst-case 8 KiB inputs (`foo find find …`, `sudo` × 1600, nested `xargs`, `find -exec find …`) hit the 32768-unit work budget. Each takes 25–50 ms and ends as decision C (privileged, rejected), never a hang or an unhandled exception.
- **Test coverage.** `tests/test_gate_commands.py` covers the attacker cases for the system-directory paths. The one gap is the cargo-path case in the finding above, which the tests assert in the permissive direction.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] T5 Judgment — Decide whether the over-rejection the fix brings in is acceptable. Because the scan now continues past `find`, a find predicate value that names an elevating command gets the whole-argument raise. `ionice -c3 find / -name sudo` and `stdbuf -oL find /usr -name su -type f` as proposals were `mutating` before the fix and are now `privileged`, **rejected**. `nice find / -name sudo` (a known argv wrapper) stays `mutating`. This matches the monotonicity rule (`foo / -name sudo` raises the same way), but an ordinary "locate sudo" proposal behind an unknown wrapper now refuses. Secondary (fail-closed, contrived input): `find_actions` → `conservative(rest)` now multiplies with the continued outer scan, so `foo` + `find $X`×10 or more exhausts the work budget and returns decision C (`could not class`, rejected even when typed); before the fix it was `destructive`. It is safe but grows exponentially; the builder can bound it if you want that.
- [ ] Validation — fitness-to-purpose — Decide whether this round-23 slice is ready to sign off as #204. Gates are green, the live audit ran with no skips on the 26.04.1 reference host, and the round-22 bypass is closed with an independent red→green. Still open: the T5 false-positive trade-off, and the out-of-scope items the sign-off deferred (env -u/-i stripping `SUDO_PROMPT`, ssh `-o ProxyCommand`, `git -c` alias/pager, the elevated class-7 question, quoted payloads #205). Signing off accepts those as documented gaps. The legitimacy of the exception sources and rationales in `tests/fixtures/gate-usage/exceptions.toml` is a Check judgment the brief reserves for the human (brief §Binding evidence 4).
- [ ] **High** (a privileged step is classed lower), with a **Medium** variant (a destructive step classed as mutating). The problem is at `src/nl_shell/gate/rules.py:16` and `:298-301`, and `tests/test_gate_commands.py:142` pins it. The input is the model's proposal, or typed text. When an unclassified wrapper's argument is the target's own sudo-rs path, the conservative argv check skips it. That check only counts a path whose directory is `/bin`, `/sbin`, `/usr/bin` or `/usr/sbin` (`SYSTEM_DIRS`). This patch's own `inventory.toml:584-626` records `/usr/lib/cargo/bin/sudo` as the realpath of `/bin/sudo`, `sudo-rs` and `sudoedit`, with mode `0o4755`. `harvest_inventory.py` includes `/usr/lib/cargo/bin` in `SYSTEM`, so the inventory and the classifier disagree about which directories count. The same bypass also skips the §5 rejection:
- [ ] external dependency: reference-package-help — the lane must expose the installed programs' real help to the test user. Equality for nine alias/scope pairs remains unverified.
- [ ] external dependency: local-test-sockets — the restricted lane denies the socket operations required by the existing suite, blocking full C4 and T3 verification.
- [ ] external dependency: reference-vm-test-lane — the existing VM-only command-provider test skipped in this builder. Zero-skip T3 needs the designated reference test VM.
- [ ] **The target-selection design contradicts the tracker, and no thread comment records the change.** The issue body fixes the load location: "The loader takes no path argument … `TARGET_ID = "ubuntu-26.04"` a module-level constant … Choosing the target from `/etc/os-release` is out of scope". The brief reverses this. It says "No OS identity in `src/`" (Binding policy, Trusted loading) and requires selecting policy "from the same target the CLI gives to prompts (`src/nl_shell/cli.py:56-65`)". Neither maintainer re-plan comment (2026-10-27, 2026-12-10) mentions this switch. Both comments only override parse.py, decision D, text reading and splitting. Also, the CLI's target comes from `--target` or `settings.target` in the user's `config.toml` (`cli.py:63-64`). The brief separately forbids any "cwd/user/environment override" of policy. The brief needs to settle whether a user-config `target = …` choice is an allowed policy selector, or a forbidden override that the issue body's `XDG_CONFIG_HOME` test should catch.
- [ ] **The "minimal plumbing" is a hidden public-API change across four modules and about 115 existing call sites.** Today the gate has no notion of a target. `gate.classify(command, *, origin, label)` (`gate/__init__.py:147`) is called from `confirm.py:46` (whose `Classifier` Protocol at `confirm.py:41-42` has no target parameter) and `repl.py:263`. `cli.py` never passes `selection.target` to the REPL's gate path. The brief also says "A caller with no valid target must not fall through to permissive policy" (Trusted loading). Under that rule, every existing target-less call becomes decision C. Grep counts `classify(` 49× in `tests/test_policy_gate.py`, 57× in `test_failure_classes.py`, 6× in `test_gate_words.py`, and more in `test_backend.py`/`test_turn_pipeline.py`. Some of these may be `rules.classify` or other helpers, but most go through the public gate. The phrase "adapt synthetic-target and test-double seams" hides this rewrite surface. The brief should either keep a no-argument default that resolves to a reviewed target, or say outright that this changes the signature and lists the callers and tests to update.
- [ ] **The falsifiability recipe relies on a test that branches on the API version.** The text reads: "If the fixed API takes an explicit target, supply it in the patched leg with a version-compatible test call that still executes the same verdict assertions on both legs." This means the red→green test must detect, presumably by signature inspection, which production version it is running against. That is test logic conditioned on the leg under test, and a quiet way for the red leg to pass or skip by mistake. Pinning one interface in the brief would remove this.
- [ ] **Decision D for typed input is weaker than, or at least ambiguous against, the human-accepted cost.** The plan note of 2026-10-27, item 2, says: "For every origin, including typed commands, the §5 sudo rules apply to it: a pipe, here-doc or here-string feeding it is rejected … The human accepted the cost: typed `git log | $PAGER` and `$EDITOR -p a b` are rejected." The brief's §D says: "Typed input is not rejected solely for an unreadable command word … Apply the existing §5 rejections to typed input when its feed or forbidden option is identified." It does not say whether a pipe into an unreadable command word counts as a §5 feed. The 2026-12-10 re-plan keeps decision D ("Decision D handles those words") and does not withdraw this. The brief should name `git log | $PAGER` and `$EDITOR -p a b` (typed) as binding cases, in whichever direction is chosen.
- [ ] **Hidden second deliverable: a live `--help` audit inside the unit-test file.** The tracker's coverage check is a reviewer step: "Reviewer check at Check: re-run `scripts/harvest_inventory.py` on this host and diff … not run by any test". Binding evidence §4 adds a different subsystem. Plain pytest must run every inventoried elevating or wrapper alias in help mode, parse its option grammar in both directions (missing, extra, wrong arity), and treat "Unexpected or unrecognized output" as a failure. This is a help-text parser for many unrelated tools. It is large review surface, and it ties T3 to the exact package versions on the host. A distro package update would turn the suite red without any code change. The motivation ("fixture evidence displaced available live help") is a round-16 review finding, not a tracker requirement. The human should confirm that this belongs in this slice rather than in a Check-time script.
- [ ] **The target repo's test file would carry harness coupling.** §4 says "`PDCA_WORKTREE` makes it required". That puts a PDCA-harness environment variable into `getwyrd/nl-shell/tests/test_gate_commands.py`, which upstream CI and contributors will never set. The required/inapplicable switch would then depend on who runs the tests, not on what is being tested. The brief's other trigger (reference topology plus both sudo aliases present) seems sufficient on its own.
- [ ] **Parts of the success criterion cannot be checked mechanically.** "no unexplained option or arity mismatches" and "Supplement incomplete help only with … an explicit rationale" leave it to the reviewer to decide what counts as an explanation. No gate can fail on that. Either state the machine-checkable form (for example, every exclusion row must carry `source` and `rationale` fields, and the test asserts that), or move it to the reviewer checklist and out of the C4 criterion.
- [ ] **A brief citation is stale against the target.** The issue body points the threat-model edit at `.oss-scanner/threat_model.md:171-195` ("still stubs"). On the target, that sentence is now at `:232` ("stubs that fail closed: every simple command is at least `mutating`"). The brief cites only `:121-135` (the invariant) and never names the paragraph that must be replaced. That leaves room for the stale "stubs" text to survive next to the new §4.1. Cite `:232` explicitly.
- [ ] size backstop — this slice is behaving oversized: patch touches 27 files (threshold 20); 6 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: iterated-to-Do
- Iteration delta (if iterating): Keep the slice and the round-23 design. Gates are green, and the round-22 find fix was verified at Check with an independent fail-then-pass test. Do not regress it, the three public verdicts, or any earlier round's items. The size backstop stays overridden per the Dec 10 decision (about 31 KB of production code). Make one narrow fix, with typed and proposal regression tests: 1. HIGH (§5 and elevation bypass): the classifier and the inventory disagree about which directories are system directories. `SYSTEM_DIRS` in src/nl_shell/gate/rules.py (the conservative argv path check, around :16 and :298-301) accepts only /bin, /sbin, /usr/bin and /usr/sbin. But targets/ubuntu-26.04/inventory.toml records /usr/lib/cargo/bin/sudo as the realpath of /bin/sudo, sudo-rs and sudoedit (setuid 0o4755), and scripts/harvest_inventory.py's SYSTEM already includes /usr/lib/cargo/bin. Make the elevation and destruction evidence for a path argument behind an unknown wrapper cover the directories the target inventory records: at least /usr/lib/cargo/bin and /usr/lib/cargo/bin/coreutils. Ideally derive this from the inventory or one shared constant, so the two cannot drift again. Proposals `chrt 1 /usr/lib/cargo/bin/sudo -S true`, `echo pw | chrt 1 /usr/lib/cargo/bin/sudo -S true`, `setsid /usr/lib/cargo/bin/sudo -s` and `chrt 1 /usr/lib/cargo/bin/su` must be privileged and rejected; typed input must be privileged, and rejected where §5 applies. `chrt 1 /usr/lib/cargo/bin/coreutils/rm -r /` must be at least destructive. Update the spec §4.1 sentence ("lexically normalized directory is /bin, /sbin, /usr/bin or /usr/sbin") to match. Move `something /usr/lib/cargo/bin/sudo true` from test_permitted_controls to the attacker cases. Keep a non-system path control (e.g. /home/user/sudo). 2. Gate evidence: C4 and T3 green on the reference lane with no skips in the C4 bundle. The C4 log must show the red leg failing on test_public_stub_verdicts, and the live audit must run. Out of scope this round, so do not change their behaviour: the find-predicate over-rejection behind unknown wrappers (`ionice -c3 find / -name sudo`) and the repeated `find $X` work-budget blow-up (both fail closed), env -u/-i stripping SUDO_PROMPT, ssh -o ProxyCommand, git -c alias/pager, the elevated class-7 question, and quoted payloads (#205).
- By / date: Eduard Ralph / 2026-12-11

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
