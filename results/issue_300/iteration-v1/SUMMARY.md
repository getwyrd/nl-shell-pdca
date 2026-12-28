# Result — issue 300 / gate-runtime-command-forwarding

## 1. Spec (from brief.md)              ← Check verifies against THIS
- Defect / goal: Reviewed shell forwarding stays opaque even when runtime argv is known. The earlier #285 attempt dropped the unreadable-code reason when the discarded zero slot could change argv cardinality and when a batched find terminator was mistaken for a forwarded word. On `931247c` the opacity is committed in three places: the text effect calls `code()` for every `-c` value (`src/nl_shell/gate/rules.py:498-501`), `code()` applies the unreadable-code floor (`:448-450`), and the clean Bash route accepts only an exact argv with no positional arguments (`:619-642`). The find action parser already leaves a batched `+` out of the argv it dispatches (`:656-667`), so the batched-find case below guards against bringing a terminator back into argv. It is not a defect on `main`.
- Success criterion: `tests/test_gate_runtime_forwarding.py` proves that reviewed `sh` and `dash -c`, clean Bash `-c`, and proven literal Bash stdin assess the effective argv at the wrapper floor. The concrete cases below cover the command-string boundary, positional field counts, find and xargs provenance, direct policy reasons and rejection, stored-code opacity and shared work limits. Unproved effective argv retains at least `destructive` and `runs code the gate cannot read` (decision B), including when the wrapper is already destructive.
- Repo + branch target: getwyrd/nl-shell @ main
- Scope (one logical fix) / out of scope: The reviewed positional grammar below, its `find` and `xargs` boundaries, corresponding vectors, and documentation for those boundaries only. In §4.1 define positions by proven runtime argv and state when cardinality or filename/stdin-derived uncertainty keeps decision B. Preserve the §4 nonliteral-inner-command floor. In the threat model’s command-layer guarantee, state that filename and stdin words remain unresolved and that a find terminator supplies no forwarded word. Out of scope are file-backed code, other positional grammars and interpreter modes, new stored-code rules, and B′. Read the script text through the pinned walker's published words and parts; do not re-lex it. This is v1 work: §4 already requires these wrappers to be classed by their inner command, and §4.1 lists the remaining command-text grammars as pending (`docs/design/specs/policy-gate/v1.md:122-125,186-187`). Update architecture §8.3 (`docs/design/architecture/08-crosscutting-concepts.md`) in the same PR if its description of the gate changes, as `AGENTS.md` (Docs currency) requires. ADRs are not edited and the walker pin does not change (ADR-0029).

## 2. Disposition claimed               ← sign-off confirms or overrides
- Outcome: new-feature
- Confidence: medium
- Recommendation: (set by Do)

## 3. Correctness (Check — chain)
- C1 Spec: none — brief.md
- C2 Reproduction (red pre-fix): none — (no gate configured)
- C3 Change: none — patch.diff
- C4 fix verified: bundle test red pre-fix, green post-fix (pytest): pass — C4 PASS — red without the fix (502 of 1102 failed), green with it
- C5 Causal adequacy: none — reviewer + human sign-off

## 4. Conformance (Check — stack)
- T1 Structure: none — (no gate configured)
- T2 security-relevant change also updates the threat model: pass — security-relevant paths touched and the threat model updated: docs/design/specs/policy-gate/v1.md src/nl_shell/gate/__in
- T3 runtime: the whole nl-shell pytest suite on the patched worktree: pass — T3 PASS — nl-shell suite green
- T4 PR body has a user-impact opener + tracker id in both artifacts: deferred — pr-description.md not drafted yet — the substantive T4 audit of the contribution artifacts runs at publish
- T4 host docs checks: immutability, checker tests, links, and ADR index: pass — adr_index: 30 ADRs, 0 problems
- T5 Judgment: none — reviewer + human sign-off
- T5 judgment: → see §5.

## 5. Advisory review (artifact-only, decorrelated)
Reviewer ran without build-notes.md. Summary:

Classify proven runtime argv forwarded by reviewed shells, find, and xargs while preserving wrapper floors and independent refusals for #300.

| Item | Verdict | Basis |
|------|---------|-------|
| C1 Spec | PASS | The brief defines when a wrapper may use the direct command verdict and specifies cardinality, feed, launch environment, and exhaustion cases that can falsify the change in both origins (`brief.md:23`, `docs/design/specs/policy-gate/v1.md:216`). |
| C2 Reproduction (red pre-fix) | PASS | With the patch stashed, the direct-true comparisons failed on the destructive class and opacity reason, including the fd 0 case (`tests/test_gate_runtime_forwarding.py:72`, `tests/test_gate_runtime_forwarding.py:272`). |
| C3 Change | PASS | The change is confined to the reviewed positional forms and their wrapper boundaries, with the shipped policy, vectors, spec, architecture and threat model updated together (`targets/ubuntu-26.04/commands.toml:412`, `docs/design/architecture/08-crosscutting-concepts.md:82`). |
| C4 Verification (red→green) | PASS | The pinned walker and parser gave 502 failures and 600 passes with the patch stashed, then 1,102 passes after restoration. The sibling cases exercised both shared budget limits (`tests/test_gate_runtime_forwarding.py:428`, `gate-logs/C4-verify.log:15841`). |
| C5 Causal adequacy | NEEDS-HUMAN [impl] | Preserve the fixed xargs executable when it matches the replacement marker. In `xargs -I sh sh -c '"$@"' _ true`, GNU xargs starts the written shell, and the gate reports privileged for both origins and rejects the proposal as unreadable (`src/nl_shell/gate/rules.py:746`). |
| T1 Structure | PASS | Forwarded commands share the normal command rules and the root’s walker and command allowances, so sibling and nested proofs compete for the same work budget (`src/nl_shell/gate/__init__.py:242`, `src/nl_shell/gate/rules.py:804`, `src/nl_shell/gate/rules.py:811`). |
| T2 Shape | PASS | The threat model covers filename and stdin provenance, the find terminator, launch environment limits, and the unresolved earlier-session lookup, matching the affected paths in the touch check (`.oss-scanner/threat_model.md:261`, `gate-logs/T2-threat-model.log:10`). |
| T3 Runtime | PASS | The frozen whole-suite run recorded 3,645 passed and 2 skipped. The local rerun had 3,592 passes, 3 skips, and 52 reader or teacher failures caused by socket permissions (`gate-logs/T3-suite.log:72`, `tests/test_reader.py:291`, `tests/test_teacher_client.py:158`). |
| T4 Contribution | N/A | The contribution artifacts are drafted after Check and the substantive audit runs at publish. The separate host docs rerun passed all six checker tests, immutability, link resolution, and the ADR index (`gate-logs/T4-contribution.log:10`, `gate-logs/host-docs.log:18`). |
| T5 Judgment | NEEDS-HUMAN | Confirm prior-art coverage includes the changed architecture path and closed or rejected work. The brief records searches by affected gate, target, spec, threat-model, and test paths, and the review target contains one snapshot commit (`brief.md:19`, `docs/design/architecture/08-crosscutting-concepts.md:82`). |
| Validation — fitness-to-purpose | NEEDS-HUMAN | Decide whether the reviewed runtime-argv boundary meets #300’s user need, including the tradeoff of keeping destructive confirmation for scripts whose command position remains uncertain (`docs/design/specs/policy-gate/v1.md:216`). |

<!-- pdca:leaf-complete -->

### Advisory — adversary

# Adversarial review: issue 300

The red→green evidence holds. The fix has two holes. In both, a shell the input itself redirects to another file, or another library, loses the unreadable-code floor. On the pre-fix base every command below is `destructive` with `runs code the gate cannot read`. With the patch it is `mutating`, `not allowlisted`, unrejected, in both origins. I ran the shell behaviour with bash 5.3.9 and GNU xargs 4.10.0, using a harmless marker script named `sh`.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/rules.py:731`: `xargs --process-slot-var=NAME` sets an environment variable in the child, and the new `reviewed` test accepts any literal option value. Two failing cases:
  - `xargs --process-slot-var=PATH sh -c '$0' true` starts the child with `PATH=0`. With an executable `./0/sh` present, xargs ran that file and not dash.
  - `xargs --process-slot-var=LD_LIBRARY_PATH sh -c '$0' true` makes the loader search `./0`. With a junk `./0/libc.so.6`, `sh` failed with `error while loading shared libraries: 0/libc.so.6: file too short`, so a crafted library there would be loaded. The clean launcher behind the same option fails the same way in `/usr/bin/env`.

  This breaks the brief's rule that forwarding obeys #295's launch-environment rule, and the claim in `docs/design/specs/policy-gate/v1.md:255` that a literal option value is enough. No test covers the option. Suggested fix: withhold `reviewed` when this option is present, and add both cases to the opaque controls.

- NEEDS-HUMAN [impl] — `src/nl_shell/gate/parse.py:363`: `changes_path` misses builtins that write or unset `PATH`. It relies on `_NAME_WRITERS` (`src/nl_shell/gate/parse.py:280`), which omits `mapfile`, `readarray` and `wait -p`, and it does not match a subscripted name. These inputs lose the floor:
  - `wait -p PATH; sh -c '$0' true` (`wait -p` unsets its variable when no job is reported)
  - `mapfile -t PATH <<< x; sh -c '$0' true`, and `readarray` likewise
  - `read 'PATH[0]' <<< /x; sh -c '$0' true` and `printf -v 'PATH[0]' /x; sh -c '$0' true`

  In every one of these cases bash ran `./sh` from the working directory. The spec promises the opposite for a bare name: the input must neither write `PATH` nor use `unset` (`docs/design/specs/policy-gate/v1.md:243`). `test_unproven_shell_stays_opaque` covers only `export`, `read PATH` and `unset`. Suggested fix: recognise these writers and compare the name before `[`, with the cases as opaque controls.

## Attempted and not refuted

- **Evidence.** I re-ran the bundle test: 1102 pass with the fix; 502 fail and 600 pass on the pre-fix base. This matches the C4 log. The tests call the public `gate.classify`. The 600 that pass on both sides are preservation guards, as the brief says. I did not re-run the whole suite; T3's log shows it green.
- **#285 guards.** The bundle's cases for unquoted, glob and array discarded slots, and for the `{} +` terminator, pass.
- **Forwarded code in builtins.** Subscript substitutions (`let`, `test -v`, `printf -v`, `read`, `declare`, `unset`, `wait -p`), `enable -f`, `mapfile -C`, `complete -C`, `bind -x`, `trap`, `eval` and `.` all keep the opaque reason through `sh` and the launcher.
- **Other `PATH` and lookup changes.** Namerefs, `BASH_CMDS`, `for`/`select` variables, `${PATH:=…}`, `getopts`, `let`, `set -k`, a prefix `PATH=` and a subshell `PATH=` keep the floor.
- **xargs replacement.** `-I%` combined with `-l` or `-L1` stays opaque. `-i` alone, or after `-I`, is classed correctly.

<!-- pdca:leaf-complete -->

### Advisory — security-review

Attacker-reachable inputs: model-proposed command text and wrapper options, environment and session state used for executable lookup, filenames supplied by `find`, and command output or file contents supplied to `xargs`.

- NEEDS-HUMAN [impl] — Medium `src/nl_shell/gate/rules.py:731`. The model can choose the variable GNU `xargs` sets with `--process-slot-var`. The forwarding proof checks whether the option value is literal and then uses the outer shell’s unchanged launch facts for the child. A child `PATH` write changes bare-name lookup, and a loader-variable write can affect an absolute executable before its script runs. The new route can therefore return `mutating` without `runs code the gate cannot read` for an unproved launch. The cases at `tests/test_gate_runtime_forwarding.py:374` and `tests/test_gate_runtime_forwarding.py:398` cover argument provenance and option cardinality. Add a classifier-only case in both origins with a fixed harmless forwarding target and a process-slot destination of `PATH`, plus an absolute-shell case with a destination from `loader_variables`. Assert the destructive floor and the opacity reason, using an unrelated slot variable as the positive control.
- NEEDS-HUMAN [impl] — Medium `src/nl_shell/gate/rules.py:811`. A model proposal can rewrite `PATH` in the same input and launch a reviewed shell by absolute path. That proves the shell’s identity, but the shell inherits the changed `PATH` when it runs a forwarded bare external command. `run_forwarded` still applies policy to the bare name and drops the unreadable-code floor. The test at `tests/test_gate_runtime_forwarding.py:251` forwards the shell builtin `true`, which does not exercise external lookup. Extend that test in both origins with a harmless external name such as `uname`, assert `destructive` and `runs code the gate cannot read`, and use the exact absolute executable as the control. This concerns a write in the proposal being classified. The threat model already tracks inherited session state under #192.

The frozen gates confirm coverage for uncertain discarded-slot cardinality, batched `find` terminators, stdin restrictions and shared work limits. Both findings concern assessment verdicts. The shipped CLI has no execution authority.

<!-- pdca:leaf-complete -->

## 6. NEEDS-HUMAN — items the human must clear before sign-off
- [ ] C5 Causal adequacy — Preserve the fixed xargs executable when it matches the replacement marker. In `xargs -I sh sh -c '"$@"' _ true`, GNU xargs starts the written shell, and the gate reports privileged for both origins and rejects the proposal as unreadable (`src/nl_shell/gate/rules.py:746`).
- [ ] T5 Judgment — Confirm prior-art coverage includes the changed architecture path and closed or rejected work. The brief records searches by affected gate, target, spec, threat-model, and test paths, and the review target contains one snapshot commit (`brief.md:19`, `docs/design/architecture/08-crosscutting-concepts.md:82`).
- [ ] Validation — fitness-to-purpose — Decide whether the reviewed runtime-argv boundary meets #300’s user need, including the tradeoff of keeping destructive confirmation for scripts whose command position remains uncertain (`docs/design/specs/policy-gate/v1.md:216`).
- [ ] `src/nl_shell/gate/rules.py:731`: `xargs --process-slot-var=NAME` sets an environment variable in the child, and the new `reviewed` test accepts any literal option value. Two failing cases:
- [ ] `src/nl_shell/gate/parse.py:363`: `changes_path` misses builtins that write or unset `PATH`. It relies on `_NAME_WRITERS` (`src/nl_shell/gate/parse.py:280`), which omits `mapfile`, `readarray` and `wait -p`, and it does not match a subscripted name. These inputs lose the floor:
- [ ] Medium `src/nl_shell/gate/rules.py:731`. The model can choose the variable GNU `xargs` sets with `--process-slot-var`. The forwarding proof checks whether the option value is literal and then uses the outer shell’s unchanged launch facts for the child. A child `PATH` write changes bare-name lookup, and a loader-variable write can affect an absolute executable before its script runs. The new route can therefore return `mutating` without `runs code the gate cannot read` for an unproved launch. The cases at `tests/test_gate_runtime_forwarding.py:374` and `tests/test_gate_runtime_forwarding.py:398` cover argument provenance and option cardinality. Add a classifier-only case in both origins with a fixed harmless forwarding target and a process-slot destination of `PATH`, plus an absolute-shell case with a destination from `loader_variables`. Assert the destructive floor and the opacity reason, using an unrelated slot variable as the positive control.
- [ ] Medium `src/nl_shell/gate/rules.py:811`. A model proposal can rewrite `PATH` in the same input and launch a reviewed shell by absolute path. That proves the shell’s identity, but the shell inherits the changed `PATH` when it runs a forwarded bare external command. `run_forwarded` still applies policy to the bare name and drops the unreadable-code floor. The test at `tests/test_gate_runtime_forwarding.py:251` forwards the shell builtin `true`, which does not exercise external lookup. Extend that test in both origins with a harmless external name such as `uname`, assert `destructive` and `runs code the gate cannot read`, and use the exact absolute executable as the control. This concerns a write in the proposal being classified. The threat model already tracks inherited session state under #192.
- [ ] Confirm which issue this brief serves. The review is for #301, while `brief.md:19` links to #300 and `brief.md:10–11` treats #301 as a separate overlapping child. The supplied workspace has neither `notes.json` nor `sources/`, so the tracker match and the parent sign-off claimed at `brief.md:36` cannot be verified. Supply the tracker snapshot for the intended issue before carrying these acceptance cases forward.
- [ ] Pin the defect to where the target commits to opacity. `brief.md:4` points at the scanner and find action parser, but `src/nl_shell/gate/rules.py:656–667` already excludes the batched `+` from the dispatched argv. The text effect calls `code()` unconditionally (`rules.py:498–501`), and `code()` applies the opaque floor (`rules.py:448–450`). The clean Bash path separately requires an exact argv shape (`rules.py:623–636`). Name those proof boundaries in the defect statement and describe the batched-find case as a guard against reintroducing a terminator into argv.
- [ ] Specify the opacity assertion for the privileged Bash stdin case. `brief.md:26` requires opacity when stdin preservation is unproved, while `brief.md:31` groups the Bash stdin case with feed refusals that survive dropping opacity. The current proof accepts `/usr/bin/true` as the reviewed external leaf (`targets/ubuntu-26.04/commands.toml:407–415`), and `src/nl_shell/gate/__init__.py:187–191` records opacity on failed proof while continuing to assess independent refusals. State explicitly whether the Bash stdin case must report both `runs code the gate cannot read` and `forbidden stdin feed` in both origins.
- [ ] Define which shell invocations may use the new proof. `brief.md:25–26` checks script shape and argument positions, but the selected policy shares one row across `sh`, `dash`, `zsh`, `ksh`, `fish` and `static-sh` (`targets/ubuntu-26.04/commands.toml:417–425`), and lookup uses the basename (`src/nl_shell/gate/rules.py:383–386`). A rule attached to that row could pass the named positives while broadening eligibility to other shells or unreviewed paths. Specify the executable boundary and add opacity controls for an excluded shell and an unreviewed path.
- [ ] Make #295’s role in the test base explicit. `brief.md:11,32` expects #295 on the folded base and ties an acceptance case to its environment rule. `brief.md:9–10` declares it only as a conflict, and `dependency-state.json:1–12` verifies only #291 and #292. The declared repo and `main` resolve at `931247c` and contain both of those merges. Declare the required folded-base relationship for #295 or spell out how the acceptance case runs when that wave is absent.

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
- Iteration delta (if iterating): Auto-iterate (round 1): rebuilding for the implementation-level findings — C5 Causal adequacy — Preserve the fixed xargs executable when it matches the replacement marker. In `xargs -I sh sh -c '"$@"' _ true`, GNU xargs starts the written shell, and the gate reports privileged for both origins and rejects the proposal as unreadable (`src/nl_shell/gate/rules.py:746`).; `src/nl_shell/gate/rules.py:731`: `xargs --process-slot-var=NAME` sets an environment variable in the child, and the new `reviewed` test accepts any literal option value. Two failing cases:; `src/nl_shell/gate/parse.py:363`: `changes_path` misses builtins that write or unset `PATH`. It relies on `_NAME_WRITERS` (`src/nl_shell/gate/parse.py:280`), which omits `mapfile`, `readarray` and `wait -p`, and it does not match a subscripted name. These inputs lose the floor:; Medium `src/nl_shell/gate/rules.py:731`. The model can choose the variable GNU `xargs` sets with `--process-slot-var`. The forwarding proof checks whether the option value is literal and then uses the outer shell’s unchanged launch facts for the child. A child `PATH` write changes bare-name lookup, and a loader-variable write can affect an absolute executable before its script runs. The new route can therefore return `mutating` without `runs code the gate cannot read` for an unproved launch. The cases at `tests/test_gate_runtime_forwarding.py:374` and `tests/test_gate_runtime_forwarding.py:398` cover argument provenance and option cardinality. Add a classifier-only case in both origins with a fixed harmless forwarding target and a process-slot destination of `PATH`, plus an absolute-shell case with a destination from `loader_variables`. Assert the destructive floor and the opacity reason, using an unrelated slot variable as the positive control.; Medium `src/nl_shell/gate/rules.py:811`. A model proposal can rewrite `PATH` in the same input and launch a reviewed shell by absolute path. That proves the shell’s identity, but the shell inherits the changed `PATH` when it runs a forwarded bare external command. `run_forwarded` still applies policy to the bare name and drops the unreadable-code floor. The test at `tests/test_gate_runtime_forwarding.py:251` forwards the shell builtin `true`, which does not exercise external lookup. Extend that test in both origins with a harmless external name such as `uname`, assert `destructive` and `runs code the gate cannot read`, and use the exact absolute executable as the control. This concerns a write in the proposal being classified. The threat model already tracks inherited session state under #192.. Deferred, not addressed here: 6 finding(s) that need human judgment, held in deferred-findings.json for the human at handover — not build work
- By / date: auto-iterate / 2026-12-25

## 10. Act candidates (hints for the next Act review)
- Plan advisory: 5 finding(s); brief revised: yes (plan-advisory-*.md)
- (empty is the common case)
