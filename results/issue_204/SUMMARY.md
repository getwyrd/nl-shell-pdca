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
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (1155 of 1371 failed), green with it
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

Task under review: issue #204 (round 25). Replace the command-layer stub (`rules.py` always returned `mutating`, "not allowlisted") with target-selected, reviewed policy data for §3–§5. This round's narrow fix: make system directories also match under their merged-`/usr` `/lib/...` alias; make the `system_dirs` test non-circular; remove host-specific claude-desktop data; and fix the threat-model sentence and the direct-path reason.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief's success criterion and falsifiability are concrete: the three public verdicts, `target_id` decision C and the live audit. The round-24 carry-forward lists exact proposal/typed inputs, which makes the narrow fix checkable (brief.md:150-160). |
| C2 Reproduction (red pre-fix) | PASS | I re-ran it myself: `git stash` on $PDCA_TARGET, then `pytest -k public_stub` gives 4 failed (rm -r build / sudo true / sudo -S true proposal and typed). This matches gate-logs/C4-verify.log:45155-45158. |
| C3 Change | PASS | The diff stays inside the brief's deliverable paths: gate, cli/repl/confirm callers, targets/ubuntu-26.04 data, scripts/harvest_inventory.py, spec, threat model and tests. `system_dirs` now lists the /lib aliases (targets/ubuntu-26.04/commands.toml:7-28). The shared lookup is `system_command_path` (src/nl_shell/gate/rules.py:82-88), used by both the argv path and the command-word reason (src/nl_shell/gate/__init__.py:256). |
| C4 Verification (red→green) | PASS | The gate log shows the green leg at 1433 passed with no skips (C4-verify.log:31) and the red leg failing on `test_public_stub_verdicts` (:45155-45158). My own re-run, with the patch applied on this Ubuntu 26.04.1 host (sudo 1.9.17p2 + sudo-rs 0.2.13 installed), gave `tests/test_gate_commands.py` 607 passed and `test_reference_live_usage` PASSED with no skip. |
| C5 Causal adequacy | PASS | The cause was removed in the data and the shared lookup, not guarded. A probe of the classifier confirmed all 6 round-24 proposals are privileged+rejected (typed: same class, rejected where §5 applies). `chrt 1 /lib/cargo/bin/coreutils/rm -r /` is destructive and `/home/user/sudo` stays mutating. Extra spellings (`//lib`, `/lib/./`, `/usr/../lib`, `/lib64/../lib`, `/lib/x86_64-linux-gnu/../../lib`) also reject. Mutation test: deleting the two `/lib/cargo/bin*` entries fails 17 tests. No capability probe or guard was added. |
| T1 Structure | PASS | One shared set is loaded from reviewed data and validated as normalized absolute paths (rules.py:196-200). The old `_SYSTEM_DIRS` drift between gate/__init__.py and rules.py is gone. The loader does not enforce /usr↔/lib pairing itself (the test does, at tests/test_gate_commands.py:508-522). This is acceptable but worth knowing. |
| T2 Shape | PASS | The T2-threat-model log shows the threat model updated alongside the security paths. Threat-model command-layer gaps now name Git `-c`/`--config-env`, tar command options and ssh `-o`/`-F` (round-24 item 4a). Spec §4.1 now describes the merged-`/usr` aliases. |
| T3 Runtime | PASS | gate-logs/T3-suite.log: 2113 passed, 1 skipped (the pre-existing marker-gated test), exit 0, on the patched worktree. |
| T4 Contribution | N/A | The T4-contribution row is `deferred`: pr-description.md is not drafted yet, and contribcheck re-runs at publish. The host-docs T4 row passes (host-docs.log: immutability OK, 0 broken links, 30 ADRs with 0 problems). |
| T5 Judgment | PASS | The system_dirs test is no longer circular: an independently stated required set including the /lib aliases (tests/test_gate_commands.py:509-515) sits beside the derived-equality check. No claude-desktop strings remain in targets/, tests/fixtures or the harvester. The harvester now keeps only packages whose installed version is in the local Ubuntu archive (scripts/harvest_inventory.py:21-56). The independent set covers the cargo/dbus/openssh/snapd/gstreamer/utempter /lib aliases but not every /usr/lib/... peer; derived equality covers the rest. The direct `/usr/lib/cargo/bin/sudo` reason no longer says "outside the system directories". |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether this 25th round is fit to sign off as the #204 slice. It now rejects every reproduced merged-`/usr` elevation spelling, but several approved out-of-scope gaps remain open by design and should be judged as accepted risk, not regressions: env -u/-i stripping SUDO_PROMPT, ssh -o ProxyCommand, git -c alias/pager, `sudo git -c` (privileged, not rejected), quoted payloads (#205), and the find-predicate over-rejection. Also confirm that ~31 KB of production code is still acceptable under the Dec 10 size override. |

Notes:
- Independent evidence: I built a scratch venv in the review cwd with the pinned bashwalker 0.2.0 / tree-sitter 0.27.0 / tree-sitter-bash 0.25.1 and ran the tests on $PDCA_TARGET (patched). I then ran stash → red → pop, and a system_dirs mutation that I restored afterwards (`git status` is unchanged at 25 entries).
- Prior-art: the brief records a by-path search of merged history and closed-unmerged PRs (#227 only, unrelated), so I have not raised it as an item.
- Adjacent observations, not defects: `chrt 1 /usr/local/bin/sudo -S true` stays `mutating`. /usr/local/bin is outside the spec's system-directory set, which is the documented default for unmatched local paths. `/lib64/ld-linux-x86-64.so.2 /lib/cargo/bin/sudo -S true` classifies privileged via the argv raise.
<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review — issue 204 / gate-command-table-engine (iteration 25)

Scope: the round-24 carry-forward (the merged-`/usr` `/lib` alias, a non-circular `system_dirs` test, removing host-specific data, the threat-model sentence, the direct-path reason), plus another check of the C4 evidence. I ran the classifier on the patched `$PDCA_TARGET` source, using an existing venv's interpreter only as the toolchain. This host reports `Ubuntu 26.04.1 LTS`.

## Evidence (C4 / T3)

- I tried to refute the red→green proof and could not. In `gate-logs/C4-verify.log:45155-45158`, all four `test_public_stub_verdicts` cases fail in the red leg on the verdict assertion itself (`('mutating', False) == ('destructive', False)` / `('privileged', True)`, log :13709-13790). They do not fail on some other case. In the green leg, 1433 passed with nothing skipped (:31), so `test_reference_live_usage` ran and passed. In the red leg it fails (:45600) on the shipped-table prerequisite. The test goes through the real CLI→REPL `_assess` seam (`tests/test_gate_commands.py:15-28`, `:45-46`). T3 shows 2113 passed and 1 skipped, which is outside the C4 bundle.
- I tried to show the new `system_dirs` test is still circular and could not. `tests/test_gate_commands.py:509-515` checks against a separately written set that includes the `/lib/...` aliases, next to the equality that is derived from the inventory (:516-525). I checked all the round-24 item-1 cases at `tests/test_gate_commands.py:171-177` myself, both typed and proposal, and they match. Odd spellings also classify correctly: `/lib/cargo/bin//sudo`, `$'/lib/cargo/bin/sudo'`, `"/lib/cargo/bin/sudo"`, `/usr/lib/cargo/bin/../../../bin/sudo`, `/lib64/../usr/bin/sudo`, `/lib/cargo/bin/sudo-rs`, `/lib/cargo/bin/sudoedit-rs`.
- I found no `claude` residue under `targets/`, `tests/fixtures/` or `scripts/`. `scripts/harvest_inventory.py:23-49` now keeps only packages from the Ubuntu archive for this release. The threat-model sentence is at `.oss-scanner/threat_model.md:237-238`. The spec §4.1 wording is at `docs/design/specs/policy-gate/v1.md:136-145`.

## Refutations

- NEEDS-HUMAN [impl] — **The same bypass class through a different system directory alias: `/usr/bin/X11` and `/bin/X11` (both `-> .`, owned by the stock `x11-common` package and present on this 26.04.1 host).** `system_command_path` (`src/nl_shell/gate/rules.py:82-88`) normalizes paths only lexically and requires the parent to match `system_dirs` exactly. `targets/ubuntu-26.04/commands.toml:7-28` does not list `/usr/bin/X11` or `/bin/X11`. Results I observed on the patched tree:
  - `chrt 1 /usr/bin/X11/sudo -S true` → `mutating`, **not rejected**, both proposal and typed. The `/usr/bin/sudo` spelling gives `privileged`, rejected, "forbidden stdin option".
  - `chrt 1 /bin/X11/sudo -S true` and `chrt 1 /usr/sbin/../bin/X11/X11/sudo -S true` → `mutating`, not rejected.

  This is the same §5 and elevation bypass that rounds 23 and 24 fixed for `/usr/lib/cargo/bin` and `/lib/...`. Round 24 asked to "close the whole class, not just one spelling", but only the merged-`/usr` prefix pair was closed. The cause is that the harvester walks `SYSTEM` with `iterdir()` and `stat()` (`scripts/harvest_inventory.py:62-70`). That silently drops directory symlinks inside a system directory, so the inventory and `system_dirs` never see them. The derived-equality test (`tests/test_gate_commands.py:521-525`) therefore can't catch it either.

  A fix is data plus harvester: record the in-system-directory directory aliases (for example, add `/usr/bin/X11` and `/bin/X11`, and have the harvester note directory symlinks under `SYSTEM` that resolve to a `system_dirs` entry). It also needs one spec §4.1 sentence and proposal/typed regression cases. The direct command word `/usr/bin/X11/sudo -S true` is still rejected through the basename row, but it carries the misleading reason "command word is a path outside the system directories" (`src/nl_shell/gate/__init__.py:256`). That is the same reason defect as round-24 item 4b.

  Known wrappers (`env`, `nice`, `xargs` followed by `/usr/bin/X11/sudo -S true`) do reject, so only the unknown-wrapper conservative path is affected. If the human decides that only merged-`/usr` aliases are in scope, this becomes a §4.1 / threat-model gap to document instead.

## Verdict

- I tried to refute the C4 red leg, the green-leg live audit, the non-circular `system_dirs` assertion, the `/lib` alias cases, path-spelling variants, and the removal of host-specific data. I could not refute those.
- One concrete gap remains: the `X11` directory-symlink alias of `/usr/bin`, which the reviewer's "whole class closed" claim does not cover.

<!-- pdca:leaf-complete -->

### Advisory — security-review

# Security review (advisory): issue 204 / gate-command-table-engine

**Attacker-reachable inputs this diff touches:** the model's proposal (threat-model input 5) and, through it, any text an attacker plants for the model to read (inputs 1–3). These are the argv words, word parts, assignments, redirects and stdin facts that the new command layer (`src/nl_shell/gate/rules.py`) classifies. The other input this diff reads, `targets/ubuntu-26.04/commands.toml`, comes from the repository checkout. The threat model says that location is not yet a trust boundary, and the code fails closed when it is missing or invalid.

I rated findings against `$PDCA_TARGET/.oss-scanner/threat_model.md` and followed AGENTS.md, which has no reviewer deferrals that apply here.

## Findings

- NEEDS-HUMAN [impl] — **Medium** ("a destructive command is classed as merely mutating"). Location: `src/nl_shell/gate/rules.py:511-516`. The `kill -9 -1` rule (spec §4, `docs/design/specs/policy-gate/v1.md:120`) only fires when an operand's literal text is exactly `"-1"`. Bash's `kill` builtin parses PIDs with `strtoimax` and accepts leading and trailing whitespace. An operand that doesn't start with `-` also skips its option parsing. As a result, `kill -9 " -1"` and `kill -s KILL ' -1'` signal every process but are classed `mutating` with the reason "not allowlisted". The model's proposal controls this text, so an attacker can steer it.
  - **Reproduced:** with the patched gate, `gate.classify('kill -9 " -1"', origin="proposal", target_id="ubuntu-26.04")` returns `mutating`, not rejected. `kill -9 -1` returns `destructive`.
  - **Confirmed against bash:** `bash -c 'kill -0 " -1"; echo $?'` prints `0`, while `kill -0 " 999999"` fails with "No such process". So bash takes `" -1"` as PID -1.
  - **Impact is bounded:** `mutating` still needs a confirm, so nothing runs unconfirmed. Leading zeros (`-01`, `-00001`) and `$'\t-1'` already reach `destructive` through "indeterminate option".
  - **Fix:** in signal mode, treat any operand that isn't a plain unsigned decimal PID (after `--`) as a possible target-all, or normalise with the same whitespace and sign rules as `strtoimax` before comparing to `-1`. Add `kill -9 " -1"` and `kill -s KILL ' -1'` vectors next to the existing `kill -9 -1` vector.

## Checked, no finding

All results below were run through the patched `gate.classify` (proposal and typed origins) on the pinned bashwalker.

- **Never read-only (the "What must hold" item: nothing that isn't read-only runs without a confirm):** `_rule` refuses a `read-only` floor (`rules.py:125`). `_Assessment` starts at `mutating` and `add()` only raises. So this diff cannot make anything run without a confirm.
- **Fails closed when the policy is missing:** a missing or invalid `target_id`, or a missing, invalid or escaping `commands.toml`, raises `GateFailure` (`rules.py:218-230`), which is decision C (privileged and rejected) in `gate/__init__.py:142-150`. The CLI and REPL pass the selected target through (`cli.py:103,111`, `repl.py:268`). `confirm()` now defaults to the real gate with `target_id` (`confirm.py:82-85`).
- **§5 sudo rules:**
  - Rejected: `-S`, `-p`/`--prompt=`, `-A`, clustered forms (`-Sv`, `-kS`, `-nS`), abbreviated long options (`--std`, rejected as an indeterminate elevation option), and nested `sudo sudo -S`.
  - Rejected: a pipe or here-string into sudo (`echo pw | sudo -v`, `sudo -v <<< pw`), and `SUDO_PROMPT=`/`SUDO_ASKPASS` set by prefix or through `env`.
  - Classed `privileged`: `sudo -l`, `sudo -v` and `sudo -h`.
- **Elevation behind wrappers:** these are all classed `privileged`, and the unknown-wrapper cases are rejected for a proposal:
  - `env`, `nice`, `nohup`, `time`, `timeout`, `watch`;
  - `xargs` and `find -exec`/`-execdir`/`-ok`;
  - `command`, `exec`;
  - the unknown wrappers `stdbuf`, `setsid`, `chroot`.
  - `/usr/bin/../` path spellings normalise. Paths with a trailing slash or dot components are raised by `_shell_rules` (`gate/__init__.py:255-263`).
- **Destructive rules in §4:** all of these are `destructive`: `rm -r`/`-R`/`--recursive`/`-fr`, glob operands, abbreviated `--rec`; `chmod`/`chown -R` in any position; `dd`, `mkfs*`, `shred`, `truncate`; `git clean`, `git reset --hard`/`--har`, `git push --force`/`-f`/`--forc`/`+ref`/`:ref`; the `systemctl` verbs with options; `kill -9 -1` (with `-KILL`, `-kill`, `-s kill`, `--`, operand order); `find -delete`.
- **Known gaps, not raised on their own:** `flock … -c 'sudo id'` and `script -c` stay at `mutating`/`destructive` without seeing the inner `sudo`. This is the threat model's documented "unelevated interpreter behind an unknown wrapper" and opaque-text (#205) gap. The patch does not make it worse: before the patch, every command was `mutating`.
- **Test coverage:** C4 shows the bundle red before the fix (1155 of 1371 failing) and green after; T3 is green (2113 passed). The attacker-reachable variants are well covered, apart from the padded-PID case above.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [x] Validation — fitness-to-purpose — Decide whether this 25th round is fit to sign off as the #204 slice. It now rejects every reproduced merged-`/usr` elevation spelling, but several approved out-of-scope gaps remain open by design and should be judged as accepted risk, not regressions: env -u/-i stripping SUDO_PROMPT, ssh -o ProxyCommand, git -c alias/pager, `sudo git -c` (privileged, not rejected), quoted payloads (#205), and the find-predicate over-rejection. Also confirm that ~31 KB of production code is still acceptable under the Dec 10 size override.
- [x] **The same bypass class through a different system directory alias: `/usr/bin/X11` and `/bin/X11` (both `-> .`, owned by the stock `x11-common` package and present on this 26.04.1 host).** `system_command_path` (`src/nl_shell/gate/rules.py:82-88`) normalizes paths only lexically and requires the parent to match `system_dirs` exactly. `targets/ubuntu-26.04/commands.toml:7-28` does not list `/usr/bin/X11` or `/bin/X11`. Results I observed on the patched tree:
- [x] **Medium** ("a destructive command is classed as merely mutating"). Location: `src/nl_shell/gate/rules.py:511-516`. The `kill -9 -1` rule (spec §4, `docs/design/specs/policy-gate/v1.md:120`) only fires when an operand's literal text is exactly `"-1"`. Bash's `kill` builtin parses PIDs with `strtoimax` and accepts leading and trailing whitespace. An operand that doesn't start with `-` also skips its option parsing. As a result, `kill -9 " -1"` and `kill -s KILL ' -1'` signal every process but are classed `mutating` with the reason "not allowlisted". The model's proposal controls this text, so an attacker can steer it.
- [x] external dependency: reference-package-help — the supplied sandbox suppresses setuid behavior and audit access, preventing nine installed aliases from returning the usage evidence required at tests/test_gate_commands.py:801.
- [x] external dependency: local-test-sockets — sandbox socket creation and binding returned EPERM in the existing transport tests, preventing green C4 and T3 runs.
- [x] **The target-selection design contradicts the tracker, and no thread comment records the change.** The issue body fixes the load location: "The loader takes no path argument … `TARGET_ID = "ubuntu-26.04"` a module-level constant … Choosing the target from `/etc/os-release` is out of scope". The brief reverses this. It says "No OS identity in `src/`" (Binding policy, Trusted loading) and requires selecting policy "from the same target the CLI gives to prompts (`src/nl_shell/cli.py:56-65`)". Neither maintainer re-plan comment (2026-10-27, 2026-12-10) mentions this switch. Both comments only override parse.py, decision D, text reading and splitting. Also, the CLI's target comes from `--target` or `settings.target` in the user's `config.toml` (`cli.py:63-64`). The brief separately forbids any "cwd/user/environment override" of policy. The brief needs to settle whether a user-config `target = …` choice is an allowed policy selector, or a forbidden override that the issue body's `XDG_CONFIG_HOME` test should catch.
- [x] **The "minimal plumbing" is a hidden public-API change across four modules and about 115 existing call sites.** Today the gate has no notion of a target. `gate.classify(command, *, origin, label)` (`gate/__init__.py:147`) is called from `confirm.py:46` (whose `Classifier` Protocol at `confirm.py:41-42` has no target parameter) and `repl.py:263`. `cli.py` never passes `selection.target` to the REPL's gate path. The brief also says "A caller with no valid target must not fall through to permissive policy" (Trusted loading). Under that rule, every existing target-less call becomes decision C. Grep counts `classify(` 49× in `tests/test_policy_gate.py`, 57× in `test_failure_classes.py`, 6× in `test_gate_words.py`, and more in `test_backend.py`/`test_turn_pipeline.py`. Some of these may be `rules.classify` or other helpers, but most go through the public gate. The phrase "adapt synthetic-target and test-double seams" hides this rewrite surface. The brief should either keep a no-argument default that resolves to a reviewed target, or say outright that this changes the signature and lists the callers and tests to update.
- [x] **The falsifiability recipe relies on a test that branches on the API version.** The text reads: "If the fixed API takes an explicit target, supply it in the patched leg with a version-compatible test call that still executes the same verdict assertions on both legs." This means the red→green test must detect, presumably by signature inspection, which production version it is running against. That is test logic conditioned on the leg under test, and a quiet way for the red leg to pass or skip by mistake. Pinning one interface in the brief would remove this.
- [x] **Decision D for typed input is weaker than, or at least ambiguous against, the human-accepted cost.** The plan note of 2026-10-27, item 2, says: "For every origin, including typed commands, the §5 sudo rules apply to it: a pipe, here-doc or here-string feeding it is rejected … The human accepted the cost: typed `git log | $PAGER` and `$EDITOR -p a b` are rejected." The brief's §D says: "Typed input is not rejected solely for an unreadable command word … Apply the existing §5 rejections to typed input when its feed or forbidden option is identified." It does not say whether a pipe into an unreadable command word counts as a §5 feed. The 2026-12-10 re-plan keeps decision D ("Decision D handles those words") and does not withdraw this. The brief should name `git log | $PAGER` and `$EDITOR -p a b` (typed) as binding cases, in whichever direction is chosen.
- [x] **Hidden second deliverable: a live `--help` audit inside the unit-test file.** The tracker's coverage check is a reviewer step: "Reviewer check at Check: re-run `scripts/harvest_inventory.py` on this host and diff … not run by any test". Binding evidence §4 adds a different subsystem. Plain pytest must run every inventoried elevating or wrapper alias in help mode, parse its option grammar in both directions (missing, extra, wrong arity), and treat "Unexpected or unrecognized output" as a failure. This is a help-text parser for many unrelated tools. It is large review surface, and it ties T3 to the exact package versions on the host. A distro package update would turn the suite red without any code change. The motivation ("fixture evidence displaced available live help") is a round-16 review finding, not a tracker requirement. The human should confirm that this belongs in this slice rather than in a Check-time script.
- [x] **The target repo's test file would carry harness coupling.** §4 says "`PDCA_WORKTREE` makes it required". That puts a PDCA-harness environment variable into `getwyrd/nl-shell/tests/test_gate_commands.py`, which upstream CI and contributors will never set. The required/inapplicable switch would then depend on who runs the tests, not on what is being tested. The brief's other trigger (reference topology plus both sudo aliases present) seems sufficient on its own.
- [x] **Parts of the success criterion cannot be checked mechanically.** "no unexplained option or arity mismatches" and "Supplement incomplete help only with … an explicit rationale" leave it to the reviewer to decide what counts as an explanation. No gate can fail on that. Either state the machine-checkable form (for example, every exclusion row must carry `source` and `rationale` fields, and the test asserts that), or move it to the reviewer checklist and out of the C4 criterion.
- [x] **A brief citation is stale against the target.** The issue body points the threat-model edit at `.oss-scanner/threat_model.md:171-195` ("still stubs"). On the target, that sentence is now at `:232` ("stubs that fail closed: every simple command is at least `mutating`"). The brief cites only `:121-135` (the invariant) and never names the paragraph that must be replaced. That leaves room for the stale "stubs" text to survive next to the new §4.1. Cite `:232` explicitly.
- [x] size backstop — this slice is behaving oversized: patch touches 27 files (threshold 20); 8 round(s) already spent (threshold 2). Recommend answering `iterate-plan` at sign-off and authoring the split in the re-plan (`pdca split`), rather than `iterate-do`: a slice that is too big yields implementation-shaped findings every round, and splitting authors briefs, which is Plan's beat.

## 7. Proven / not proven
- Proven by which oracle: gates overall = pass (stub oracles).
- Unproven / needs manual run: anything flagged in §6.

## 8. Ready-to-ship attachments
- patch.diff
- tracker-comment.md     (ALWAYS, every tracker item)
- build-notes.md         (builder rationale — for the human, not the reviewer)

## 9. Check sign-off                     ← human completes Check here
- Disposition confirmed / overridden:
- Outcome: merged-wider
- Iteration delta (if iterating):
- By / date: Eduard Ralph / 2026-12-11

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 8 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
- Follow-up (issue_204, accepted gap): system-dir symlink aliases (/usr/bin/X11, /bin/X11 -> .) bypass §5/elevation behind unknown wrappers; harvester iterdir()/stat() drops dir symlinks — detect them at the root, add proposal/typed regressions.
- Follow-up (issue_204, accepted gap): kill target-all rule matches only literal "-1"; whitespace-padded PIDs (kill -9 " -1") class as mutating, not destructive — treat non-plain-unsigned PID operands as possible target-all.
